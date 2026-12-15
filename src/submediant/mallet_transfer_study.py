"""Controlled offline fitting and measurements for the registered mallet trial.

The numerical service receives one analyzer and response renderer through Config.
It never opens corpus files or changes the frozen production instrument models.
"""
from dataclasses import dataclass,replace
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from scipy.optimize import least_squares
from scipy.signal import find_peaks
from pyiv import Config
from .component_model import RATE,integer,number,require
from .spectral_energy import BandAnalysisConfig,BandAnalysisOptions,BandEnergyAnalyzer
from .instrument_timbre import InstrumentTimbreAnalyzer,TimbreAnalysisConfig
from .mallet_response_graph import RATIOS
from .reference_audio import read_reference_audio
from .mallet_response_graph import MODEL_KINDS,ResponseParameters,MalletResponseRenderer
from .instrument_description import canonical_json


@dataclass(frozen=True)
class TransferOptions:
    train: tuple[int,...]=(72,74,76,77,79,81)
    validation: tuple[int,...]=(73,75,78,80,82,83)
    test: tuple[int,...]=tuple(range(65,72))
    max_nfev: int=60
    extension_nfev: int=120
    relative_centers: tuple[float,...]=(.5,.75,1.,1.25,1.5,2.,2.5,3.,3.5,4.,5.)
    def __post_init__(self):
        for name in ('train','validation','test'):
            values=tuple(getattr(self,name))
            require(values and all(type(p) is int and 53<=p<=108 for p in values),'Invalid experiment pitches')
            object.__setattr__(self,name,values)
        all_pitches=self.train+self.validation+self.test
        require(len(set(all_pitches))==len(all_pitches),'Experiment pitch splits overlap')
        integer(self.max_nfev,1,120,'fitting budget');integer(self.extension_nfev,self.max_nfev,120,'extension budget')
        require(self.relative_centers==(.5,.75,1.,1.25,1.5,2.,2.5,3.,3.5,4.,5.),'Unsupported v1 relative bank')


@dataclass(frozen=True)
class MalletHit:
    pitch: int
    mallet: str
    samples: np.ndarray
    measured_f0: float
    onset: int
    def __post_init__(self):
        integer(self.pitch,53,108,'reference pitch')
        require(self.mallet in ('hardrubber','rosewood'),'Unknown reference mallet')
        require(isinstance(self.samples,np.ndarray) and self.samples.shape==(12000,)
                and self.samples.dtype.kind=='f' and np.isfinite(self.samples).all()
                and 0<np.max(np.abs(self.samples))<1,'Invalid reference hit waveform')
        number(self.measured_f0,20,RATE/2,'measured reference frequency');integer(self.onset,0,10**9,'reference onset')
        object.__setattr__(self,'samples',np.frombuffer(self.samples.astype('<f8').tobytes(),dtype='<f8'))


def estimate_reference_f0(samples):
    """Conservative strongest-peak gate, not a general fundamental estimator.

    Broad search excludes submusical drift; the expected MIDI pitch is never
    supplied to this function. Strong upper partials can intentionally fail the
    later independent label check.
    """
    require(isinstance(samples,np.ndarray) and samples.shape==(12000,) and np.isfinite(samples).all(),
            'Expected a finite reference window')
    values=samples[480:]-samples[480:].mean()
    spectrum=np.abs(np.fft.rfft(values*np.hanning(len(values)),n=65536))
    frequencies=np.fft.rfftfreq(65536,1/RATE);indices=np.flatnonzero((frequencies>=50)&(frequencies<11000))
    require(np.max(spectrum[indices])>1e-10,'Reference has no usable pitch energy')
    return float(frequencies[indices[np.argmax(spectrum[indices])]])


def read_scale(path,mallet,first_pitch,count=12):
    """Frozen detector; callers enforce the holdout gate before opening reserved files."""
    samples,conversion=read_reference_audio(path)
    usable=len(samples)//240*240
    rms=np.sqrt(np.mean(samples[:usable].reshape(-1,240)**2,axis=1))
    require(len(rms)>0 and max(rms)>0,'Silent reference scale')
    peaks,_=find_peaks(rms,height=max(rms)*.1,prominence=max(rms)*.08,distance=50)
    integer(count,1,12,'expected scale notes')
    require(len(peaks)==count,f'{Path(path).name}: detector found {len(peaks)} peaks, expected {count}')
    hits=[];quality=[]
    for pitch,peak in zip(range(first_pitch,first_pitch+count),peaks):
        first=max(0,int(peak-10)*240);last=int(peak+1)*240
        energy=np.sqrt(np.mean(samples[first:last].reshape(-1,24)**2,axis=1))
        starts=np.flatnonzero(np.convolve((energy>max(energy)*.03).astype(int),np.ones(3,dtype=int),'valid')==3)
        require(len(starts)>0,f'{pitch}: no stable onset')
        onset=first+int(starts[0])*24;hit=samples[onset:onset+12000]
        require(len(hit)==12000,f'{pitch}: incomplete 500 ms reference window')
        frequency=estimate_reference_f0(hit)
        cents=float(1200*np.log2(frequency/(440*2**((pitch-69)/12))))
        require(abs(cents)<=50,f'{pitch}: pitch mismatch {cents:.2f} cents')
        hits.append(MalletHit(pitch,mallet,hit,float(frequency),onset))
        quality.append(dict(pitch=pitch,onset_frame=onset,measured_f0_hz=float(frequency),pitch_cents=cents,
            rms=float(np.sqrt(np.mean(hit**2))),peak=float(np.max(np.abs(hit)))))
    return tuple(hits),dict(file=Path(path).name,raw_sha256=sha256(Path(path).read_bytes()).hexdigest(),
                           conversion=conversion,quality=quality,
                           pitch_method='demeaned symmetric-Hann strongest peak, broad 50–11000 Hz; conservative label check')


@dataclass(frozen=True)
class TransferMeasurement:
    vector: np.ndarray
    absolute_share: np.ndarray
    relative_share: np.ndarray
    coverage: tuple[float,float,float]
    rms_db: float
    early_late_db: float
    timbre: dict | None=None


class TransferFeatures:
    implementation_id='submediant.mallet-contrast-features-v1'
    def __init__(self,analyzer: BandEnergyAnalyzer,options: TransferOptions,timbre: InstrumentTimbreAnalyzer):
        self.analyzer,self.options=analyzer,options;self.relative_weights={}
        self.timbre=timbre
        self.scale=np.sqrt(np.r_[np.full(6,.25/6),np.full(11,.25/11),np.full(11,.25/11),.25])

    def measure(self,samples,reference_f0,*,diagnostics=False):
        window=np.zeros(12000);window[:min(len(samples),12000)]=samples[:12000]
        energy=float(np.dot(window,window));require(energy>1e-20,'Silent candidate response')
        analysis=self.analyzer.analyze_samples(window,sample_rate=RATE)
        absolute=analysis.composition_share;require(absolute is not None,'Undefined absolute distribution')
        spectrum=analysis.mean_power_spectrum
        if reference_f0 not in self.relative_weights:
            ratios=np.fft.rfftfreq(self.analyzer.options.window_frames,1/RATE)/reference_f0
            centers=self.options.relative_centers;covered=(ratios>=.5)&(ratios<=5)
            require(5*reference_f0<RATE/2,'Insufficient common ratio bandwidth')
            weights=np.zeros((11,len(ratios)))
            weights[0,ratios<=centers[0]]=1;weights[-1,ratios>=centers[-1]]=1
            for i,(left,right) in enumerate(zip(centers[:-1],centers[1:])):
                mask=(ratios>left)&(ratios<right);u=np.log(ratios[mask]/left)/np.log(right/left)
                weights[i,mask]=1-u;weights[i+1,mask]=u
                weights[i,ratios==left]=1;weights[i+1,ratios==right]=1
            weights[:,~covered]=0
            require(np.allclose(weights.sum(0),covered.astype(float),atol=2e-15,rtol=0),'Invalid relative partition')
            self.relative_weights[reference_f0]=(weights,ratios)
        weights,ratios=self.relative_weights[reference_f0]
        bands=weights@spectrum;total=float(spectrum.sum());inside=float(bands.sum())
        require(inside>1e-20,'Undefined relative distribution')
        relative=bands/inside
        coverage=(inside/total,float(spectrum[ratios<.5].sum()/total),float(spectrum[ratios>5].sum()/total))
        edges=(0,240,720,1920,3840,7680,12000)
        temporal=np.array([np.dot(window[a:b],window[a:b]) for a,b in zip(edges[:-1],edges[1:])])/energy
        rms_db=float(10*np.log10(energy/12000))
        early=float(np.mean(window[240:1920]**2));late=float(np.mean(window[3840:12000]**2))
        early_late=float(10*np.log10(max(late,1e-20)/max(early,1e-20)))
        vector=np.r_[np.log10(np.maximum(np.r_[temporal,absolute,relative],1e-6)),rms_db/6]
        diagnostic=self.timbre.analyze(window,sample_rate=RATE,fundamental_hz=reference_f0,
            partial_ratios=RATIOS[:4],anchor_source='measured reference f0; uniform beam prior ratios').report() if diagnostics else None
        return TransferMeasurement(vector,absolute,relative,coverage,rms_db,early_late,diagnostic)

    def loss(self,residual):return float(np.sum((residual*self.scale)**2))


class MalletTransferStudy:
    def __init__(self,options: TransferOptions,features: TransferFeatures,renderer: MalletResponseRenderer):
        self.options,self.features,self.renderer=options,features,renderer

    def paired_references(self,hits,pitches):
        lookup={(h.pitch,h.mallet):h for h in hits}
        require(len(lookup)==len(hits),'Duplicate corpus hit')
        references={};anchors={}
        for pitch in pitches:
            require(all((pitch,m) in lookup for m in ('hardrubber','rosewood')),f'Missing reference pair {pitch}')
            anchors[pitch]=lookup[pitch,'hardrubber'].measured_f0
            for mallet in ('hardrubber','rosewood'):
                references[pitch,mallet]=self.features.measure(lookup[pitch,mallet].samples,anchors[pitch],diagnostics=True)
        return references,anchors

    def predictions(self,parameters,pitches,anchors,*,diagnostics=False):
        return {(p,m):self.features.measure(self.renderer.render(parameters,p,m).samples,anchors[p],diagnostics=diagnostics)
                for p in pitches for m in ('hardrubber','rosewood')}

    def metrics(self,parameters,references,anchors,pitches):
        start=perf_counter();predicted=self.predictions(parameters,pitches,anchors,diagnostics=True);rows=[]
        for p in pitches:
            a,b=(predicted[p,m] for m in ('hardrubber','rosewood'))
            ra,rb=(references[p,m] for m in ('hardrubber','rosewood'))
            residual=(b.vector-a.vector)-(rb.vector-ra.vector)
            rows.append(dict(pitch=p,contrast_loss=self.features.loss(residual),
                rendition_loss=(self.features.loss(a.vector-ra.vector)+self.features.loss(b.vector-rb.vector))/2,
                contrast_residual=residual.tolist(),
                reference_level_contrast_db=rb.rms_db-ra.rms_db,predicted_level_contrast_db=b.rms_db-a.rms_db,
                reference_early_late_contrast_db=rb.early_late_db-ra.early_late_db,
                predicted_early_late_contrast_db=b.early_late_db-a.early_late_db,
                pitch_error_cents=float(1200*np.log2(self.renderer.mode_frequencies(parameters,p)[0]/anchors[p])),
                absolute_contrast_residual_pp=(100*((b.absolute_share-a.absolute_share)-(rb.absolute_share-ra.absolute_share))).tolist(),
                relative_contrast_residual_pp=(100*((b.relative_share-a.relative_share)-(rb.relative_share-ra.relative_share))).tolist(),
                reference_absolute_shares=[ra.absolute_share.tolist(),rb.absolute_share.tolist()],
                predicted_absolute_shares=[a.absolute_share.tolist(),b.absolute_share.tolist()],
                reference_relative_shares=[ra.relative_share.tolist(),rb.relative_share.tolist()],
                predicted_relative_shares=[a.relative_share.tolist(),b.relative_share.tolist()],
                reference_relative_coverage=[ra.coverage,rb.coverage],predicted_relative_coverage=[a.coverage,b.coverage],
                timbre=dict(reference=[ra.timbre,rb.timbre],predicted=[a.timbre,b.timbre],order=['hardrubber','rosewood'])))
        return dict(rows=rows,mean_contrast_loss=float(np.mean([r['contrast_loss'] for r in rows])),
                    median_contrast_loss=float(np.median([r['contrast_loss'] for r in rows])),
                    mean_rendition_loss=float(np.mean([r['rendition_loss'] for r in rows])),
                    seconds_per_hit=(perf_counter()-start)/(2*len(pitches)),
                    render_checks=dict(finite=True,unclipped=True,complete_convolution_support=True))

    def fit(self,hits):
        pitches=self.options.train+self.options.validation
        references,anchors=self.paired_references(hits,pitches)
        corrections=[1200*np.log2(anchors[p]/(440*2**((p-69)/12))) for p in self.options.train]
        tuning=float(np.median(corrections));require(abs(tuning)<=50,'Training tuning exceeds prior bound')
        count=len(self.options.train);width=29
        def one_fit(kind,budget):
            print(f'Fitting {kind}: max_nfev={budget}',flush=True)
            x0=np.r_[.3,.16,.07,.5,.25,.16,.1,.15,0.]
            lower=np.r_[.001,.001,.001,.06,.06,.06,.06,.005,-12.]
            upper=np.r_[1.,1.,1.,1.2,1.2,1.2,1.2,.25,12.]
            if kind!='level-only':
                x0=np.r_[x0,-4. if kind=='contact-pulse' else 0.]
                lower=np.r_[lower,-5. if kind=='contact-pulse' else -6.]
                upper=np.r_[upper,-3. if kind=='contact-pulse' else 6.]
            def unpack(x):
                return ResponseParameters(kind,(1.,*(float(v) for v in x[:3])),tuple(float(v) for v in x[3:7]),
                    float(x[7]),float(x[8]),float(x[9]) if len(x)>9 else 0.,tuning)
            def residuals(x):
                try: pred=self.predictions(unpack(x),self.options.train,anchors)
                except ValueError as exc:
                    if 'headroom' in str(exc) or 'normalized float' in str(exc):return np.full(count*3*width,1000.)
                    raise
                residual=[]
                for p in self.options.train:
                    a,b=(pred[p,m].vector for m in ('hardrubber','rosewood'))
                    ra,rb=(references[p,m].vector for m in ('hardrubber','rosewood'))
                    # Squared norm equals 0.5*mean rendition + 0.5*mean contrast.
                    residual.extend(((a-ra)*self.features.scale*np.sqrt(.25/count),
                                     (b-rb)*self.features.scale*np.sqrt(.25/count),
                                     ((b-a)-(rb-ra))*self.features.scale*np.sqrt(.5/count)))
                return np.concatenate(residual)
            solved=least_squares(residuals,x0,bounds=(lower,upper),max_nfev=budget,diff_step=1e-3,
                                 ftol=1e-5,xtol=1e-5,gtol=1e-5)
            parameters=unpack(solved.x)
            print(f'Finished {kind}: nfev={solved.nfev}, converged={solved.success}',flush=True)
            return dict(parameters=parameters.to_dict(),parameter_identity=parameters.identity,
                budget=budget,nfev=int(solved.nfev),converged=bool(solved.success),termination=str(solved.message),
                training_objective=float(np.dot(solved.fun,solved.fun)),
                parameter_bounds=[dict(index=i,value=float(v),lower=float(lo),upper=float(hi),
                    at_bound=bool(abs(v-lo)<1e-4 or abs(hi-v)<1e-4)) for i,(v,lo,hi) in enumerate(zip(solved.x,lower,upper))],
                validation=self.metrics(parameters,references,anchors,self.options.validation))
        candidates={kind:one_fit(kind,self.options.max_nfev) for kind in MODEL_KINDS}
        extended=any(not item['converged'] for item in candidates.values())
        if extended and self.options.extension_nfev>self.options.max_nfev:
            candidates={kind:one_fit(kind,self.options.extension_nfev) for kind in MODEL_KINDS}
        ranking=sorted(candidates,key=lambda kind:candidates[kind]['validation']['mean_contrast_loss'])
        return dict(candidates=candidates,validation_ranking=ranking,common_budget_extension=extended,
                    training_tuning_cents=tuning,all_candidates_frozen=True)


class MalletTransferConfig(TimbreAnalysisConfig):
    """Compose controlled offline fitting and measurements for the registered mallet trial.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_transfer_options()``: ``TransferOptions()``.
        * ``get_response_renderer_class()``: ``MalletResponseRenderer``.

    Examples:
        >>> config = MalletTransferConfig()
        >>> type(config.get_transfer_options()).__name__
        'TransferOptions'"""
    def get_transfer_options(self):return TransferOptions()
    def get_response_renderer_class(self):return MalletResponseRenderer
    def configure(self):
        super().configure()
        self.register_instance(TransferOptions,self.get_transfer_options())
        self.register(MalletResponseRenderer,self.get_response_renderer_class(),singleton=True)
        self.register(TransferFeatures,TransferFeatures,singleton=True)
        self.register(MalletTransferStudy,MalletTransferStudy,singleton=True)


def frozen_digest(document):
    return sha256(canonical_json({k:v for k,v in document.items() if k!='freeze_sha256'}).encode()).hexdigest()


def validate_freeze(document,protocol_hash,code_hashes,source_hashes):
    require(isinstance(document,dict) and document.get('freeze_sha256')==frozen_digest(document),'Invalid or missing freeze manifest')
    require(document.get('protocol_sha256')==protocol_hash,'Protocol changed after fitting')
    require(document.get('code_sha256')==code_hashes,'Experiment code changed after fitting')
    require(document.get('source_sha256')==source_hashes,'Corpus bytes changed after fitting')
    require(document.get('fit',{}).get('all_candidates_frozen') is True,'All three candidates must be frozen before evaluation')
    require(set(document['fit']['candidates'])==set(MODEL_KINDS),'Incomplete candidate freeze')
    for kind,item in document['fit']['candidates'].items():
        parameters=ResponseParameters(**item['parameters'])
        require(parameters.kind==kind and parameters.identity==item['parameter_identity'],'Frozen parameters were altered')
        validation=item.get('validation',{})
        for name in ('mean_contrast_loss','median_contrast_loss','mean_rendition_loss'):
            number(validation.get(name),0,1e15,'frozen validation loss')
        checks=validation.get('render_checks',{})
        require(all(checks.get(k) is True for k in ('finite','unclipped','complete_convolution_support')),
                'Frozen candidate lacks successful validation renders')
