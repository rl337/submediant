"""Reference-conditioned expressive controls for frozen URMP phrase comparisons."""
import argparse,json,math,zipfile
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from pyiv import get_injector
from scripts.urmp_phrase_study import digest,save,load_protocol,studio_replay
from scripts.bowed_contact_study import ContactStudyConfig
from scripts.physical_modeler import snapshot
from submediant.performance_energy import PerformanceEnergyAnalyzer,EnergySpan

@dataclass(frozen=True)
class ObservationOptions:
    rate: int=24000
    onset_margin: float=.06
    offset_margin: float=.05


def compress_curve(x,y,limit,tolerance):
    if len(x)<2 or not np.isfinite(y).all() or np.any(np.diff(x)<=0):raise ValueError('Invalid curve')
    chosen=[0,len(x)-1]
    while len(chosen)<min(limit,len(x)):
        error=np.abs(y-np.interp(x,x[chosen],y[chosen]));i=int(np.argmax(error))
        if error[i]<=tolerance:break
        chosen=sorted([*chosen,i])
    reconstructed=np.interp(x,x[chosen],y[chosen]);error=y-reconstructed
    return chosen,dict(max_error=float(np.max(np.abs(error))),rms_error=float(np.sqrt(np.mean(error**2))),budget_used=len(chosen),budget_limit=limit,
        original_90_10_depth=float(np.percentile(y,90)-np.percentile(y,10)),reconstructed_90_10_depth=float(np.percentile(reconstructed,90)-np.percentile(reconstructed,10)))


def modulation(values,step,minimum_depth):
    y=np.asarray(values);span=(len(y)-1)*step
    unavailable=dict(status='unresolved',reason='Insufficient contiguous interior or periodic evidence')
    if len(y)<8 or span<.5:return unavailable
    t=np.arange(len(y))*step;trend=np.polyval(np.polyfit(t,y,1),t);z=y-trend
    depth=float((np.percentile(z,90)-np.percentile(z,10))/2)
    if depth<minimum_depth:return unavailable
    power=np.abs(np.fft.rfft(z*np.hanning(len(z))))**2;freq=np.fft.rfftfreq(len(z),step)
    band=np.flatnonzero((freq>=3)&(freq<=10)&(freq*span>=2.5))
    if not len(band):return unavailable
    k=int(band[np.argmax(power[band])]);total=float(power[(freq>=1)&(freq<=20)].sum())
    concentration=float(power[max(1,k-1):k+2].sum()/max(total,1e-20));lag=round(1/(freq[k]*step))
    a,b=z[:-lag],z[lag:]
    correlation=float(a@b/max(float(np.linalg.norm(a)*np.linalg.norm(b)),1e-20)) if len(a)>2 else 0.
    if concentration<.65 or correlation<.45:return unavailable
    return dict(status='candidate',rate_hz=float(freq[k]),half_90_10_depth=depth,power_concentration=concentration,lag_correlation=correlation,
        qualification='Periodic observed modulation; not identification of bow technique or player intent.')


class PerformanceObserver:
    def __init__(self,options:ObservationOptions,energy:PerformanceEnergyAnalyzer):self.options=options;self.energy=energy
    def envelope(self,audio,events,lo):
        spans=tuple(EnergySpan(str(n['index']),n['start_frame']-lo,n['start_frame']-lo+n['duration_frames']) for n in events)
        t=self.energy.measure(audio,spans)
        return t.centers,t.rms,t.energy_db,t.baseline,t.residual_db,t.active
    def pitch(self,n,f0):
        o=self.options;start=n['start_frame']/o.rate;duration=n['duration_frames']/o.rate
        # Restrict observations to the declared note and reject before computing coverage.
        absolute_frames=np.rint(f0[:,0]*o.rate).astype(np.int64)
        inside=f0[(absolute_frames>=n['start_frame'])&(absolute_frames<n['start_frame']+n['duration_frames'])];valid=inside[:,1]>0
        cents=np.full(len(inside),np.nan);cents[valid]=1200*np.log2(inside[valid,1]/n['hz'])
        valid&=np.isfinite(cents)&(np.abs(cents)<=100);accepted=inside[valid];relative=cents[valid]
        expected=max(1,round(duration/.01));coverage=min(1.,len(accepted)/expected)
        gaps=np.diff(np.r_[start,accepted[:,0],start+duration]);largest=float(gaps.max()) if len(gaps) else duration
        report=dict(coverage=coverage,largest_gap_seconds=largest,rejected_points=int(len(inside)-len(accepted)),source='Published frame-level F0; no octave correction')
        if len(accepted)<3 or coverage<.8 or largest>.040001:
            return [dict(offset_frames=0,semitones=n['cents']/100)],dict(**report,status='fallback',reason='Insufficient valid F0 coverage or gap too long')
        frames=np.rint((accepted[:,0]-start)*o.rate).astype(int);values=relative+n['cents'];frames=np.r_[0,frames,n['duration_frames']-1];values=np.r_[values[0],values,values[-1]]
        unique,indices=np.unique(frames,return_index=True);values=values[indices];selected,error=compress_curve(unique,values,64,1.)
        points=[dict(offset_frames=int(unique[i]),semitones=float(values[i]/100)) for i in selected]
        # A low-frequency pitch contour is preserved even if not periodic.
        mod=modulation(relative,.01,3.) if largest<=.011001 else dict(status='unresolved',reason='Irregular F0 support')
        return points,dict(**report,status='tracked',compression_cents=error,modulation=mod)
    def analyze(self,audio,events,lo,f0):
        o=self.options
        if audio.ndim!=1 or not np.isfinite(audio).all() or len(audio)>o.rate*30:raise ValueError('Invalid bounded reference')
        c,rms,db,base,residual,active=self.envelope(audio,events,lo);interiors=[]
        for n in events:
            start=n['start_frame']-lo;end=start+n['duration_frames'];margin=min(round(o.onset_margin*o.rate),n['duration_frames']//4);tail=min(round(o.offset_margin*o.rate),n['duration_frames']//4)
            use=(c>=start+margin)&(c<=end-tail)
            if np.count_nonzero(use)<2:raise ValueError('Insufficient note envelope support')
            interiors.append((start,end,margin,tail,use))
        scale=max(float(rms[u].max()) for *_,u in interiors)
        if scale<=1e-8:raise ValueError('Silent performance')
        notes=[]
        for n,(start,end,margin,tail,use) in zip(events,interiors):
            x=(c[use]-start)/n['duration_frames'];y=rms[use]/scale;x=np.r_[0,x,1];y=np.r_[y[0],y,y[-1]]
            selected,error=compress_curve(x,y,16,.015);at=np.round(x[selected],3);levels=np.round(y[selected],3)
            if len(np.unique(at))!=len(at):raise ValueError('Quantized amplitude times collide')
            actual=np.interp(x,at,levels);error.update(quantized_max_error=float(np.max(np.abs(y-actual))),quantized_90_10_depth=float(np.percentile(actual,90)-np.percentile(actual,10)))
            points=[dict(at=float(a),level=float(v)) for a,v in zip(at,levels)]
            local=db[use];quarter=max(1,len(local)//4);change=float(np.median(local[-quarter:])-np.median(local[:quarter]));emphasis=float(np.nanmedian(residual[use]))
            tags=[]
            if np.isfinite(emphasis) and emphasis>=2:tags.append('local-energy-emphasis')
            if change<=-3:tags.append('fade-out')
            if change>=3:tags.append('swell')
            am=modulation(local,self.energy.options.hop_frames/o.rate,.5)
            if am['status']=='candidate':tags.append('periodic-amplitude-modulation-candidate')
            bends,pitch=self.pitch(n,f0)
            if pitch.get('modulation',{}).get('status')=='candidate':tags.append('periodic-pitch-modulation-candidate')
            notes.append(dict(index=n['index'],tags=tags,velocity=.7,amplitude=dict(points=points),bends=bends,
                evidence=dict(interior_change_db=change,local_emphasis_db=emphasis if np.isfinite(emphasis) else None,amplitude_modulation=am,pitch=pitch),
                amplitude_compression=error,excluded_edge_frames=[margin,tail],measured_interior=dict(fractions=x.tolist(),relative_amplitude=y.tolist())))
        def finite_list(x):return [float(v) if np.isfinite(v) else None for v in x]
        return dict(notes=notes,energy_context=self.energy.analyze(audio,tuple(EnergySpan(str(n['index']),n['start_frame']-lo,n['start_frame']-lo+n['duration_frames']) for n in events)),amplitude_reference_scale=scale,timeseries=dict(source_seconds=((c+lo)/o.rate).tolist(),rms=rms.tolist(),energy_db=db.tolist(),local_mean_power=finite_list(base),residual_db=finite_list(residual),active=active.tolist()),
            method='40ms RMS/10ms hop; centered2s active-weighted mean power, >=100ms active support, separated across rests>.3s. Observations distinct from bounded interior amplitude controls; native attack/release retained.')


class ObservationConfig(ContactStudyConfig):
    def get_observation_options(self):return ObservationOptions()
    def get_observer_class(self):return PerformanceObserver
    def configure(self):
        super().configure();self.register_instance(ObservationOptions,self.get_observation_options());self.register(PerformanceObserver,self.get_observer_class(),singleton=True)


def extract(parent,out):
    import soundfile as sf
    if out.exists():raise ValueError('Preserve experiments')
    p=load_protocol(parent);complete=json.loads((parent/'complete.json').read_text())
    for name,h in complete.items():
        if digest(parent/name)!=h:raise ValueError('Parent changed')
    out.mkdir(parents=True);observer=get_injector(ObservationConfig()).inject(PerformanceObserver);tracks=[]
    for t in p['tracks']:
        reference_path=parent/t['family']/'reference-raw.wav';audio,rate=sf.read(reference_path,dtype='float64')
        if rate!=24000:raise ValueError('Reference rate')
        f0path=Path(p['source'])/f"Dataset/{t['folder']}/F0s_{t['track']}.txt";f0=np.loadtxt(f0path)
        if f0.ndim!=2 or f0.shape[1]!=2 or not np.isfinite(f0).all() or np.any(np.diff(f0[:,0])<=0):raise ValueError('Invalid F0 annotations')
        report=observer.analyze(audio,t['notes'],t['start_frame'],f0);save(out/(t['family']+'-controls.json'),report)
        tracks.append(dict(family=t['family'],reference_sha256=digest(reference_path),f0_sha256=digest(f0path),controls_sha256=digest(out/(t['family']+'-controls.json'))))
        print(t['family'],'tags', {tag:sum(tag in n['tags'] for n in report['notes']) for tag in sorted({tag for n in report['notes'] for tag in n['tags']})},'F0 tracked',sum(n['evidence']['pitch']['status']=='tracked' for n in report['notes']),flush=True)
    files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    save(out/'protocol.json',dict(parent=str(parent),parent_complete_sha256=digest(parent/'complete.json'),parent_protocol_sha256=digest(parent/'protocol.json'),tracks=tracks,
        source_sha256={name:__import__('hashlib').sha256(data).hexdigest() for name,data in files.items()},source_zip_sha256=digest(out/'source.zip'),
        limits=['Target-conditioned performance reconstruction; not new instrument training or independent validation.',
            'Amplitude modulation may be beating, vibrato through resonances, bowing, room or recording effects; no physical tremolo identification.',
            'Controls retain the measured interior envelope, not only its local residual. Native attack/release remain; excluded edges and16knot compression may lose fast detail.',
            'Performer pressure/speed, slurs, actual fingering and intent remain unknown. Same inferred string/timing and same extracted controls for both models.',
            'F0 holes/large excursions reject tracking; no silent octave correction. Pitch bends are observed pitch, not claimed finger vibrato on open strings.']))
    save(out/'extracted.json',dict(protocol_sha256=digest(out/'protocol.json')))


def verify(out):
    p=json.loads((out/'protocol.json').read_text());parent=Path(p['parent'])
    if digest(out/'protocol.json')!=json.loads((out/'extracted.json').read_text())['protocol_sha256']:raise ValueError('Protocol changed')
    if digest(parent/'complete.json')!=p['parent_complete_sha256'] or digest(parent/'protocol.json')!=p['parent_protocol_sha256']:raise ValueError('Parent changed')
    base=load_protocol(parent)
    for t in p['tracks']:
        if digest(out/(t['family']+'-controls.json'))!=t['controls_sha256'] or digest(parent/t['family']/'reference-raw.wav')!=t['reference_sha256']:raise ValueError('Controls/reference changed')
    return p,base,parent


def render(out):
    import soundfile as sf
    from dataclasses import replace
    from submediant.bowed_contact import parse_contact_candidate,BowedContactConfig
    from submediant.bowed_physics import definition
    from submediant.bowed_performance import BowedPerformer,BowedInterpretationOptions,BowedNote,BowTechnique
    from submediant.bowed_amplitude import BowAmplitudeShape
    from submediant.phrase_directions import BeatClock,PerformanceMode
    from submediant.performance_model import BendPoint
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.instrument_description import canonical_json
    from submediant.component_model import identity
    from submediant.audio_component import BlockOptions
    class Study(ObservationConfig):
        def configure(self):
            super().configure();self.register_instance(BowedInterpretationOptions,BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    class Tiny(BowedContactConfig):
        def get_block_options(self):return BlockOptions(137)
        def get_bowed_interpretation_options(self):return BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)
    p,base,parent=verify(out);root=Path(__file__).resolve().parents[1]
    for name,h in p['source_sha256'].items():
        if digest(root/name)!=h:raise ValueError('Implementation changed')
    save(out/'started.json',dict(protocol_sha256=digest(out/'protocol.json')))
    inj=get_injector(Study());factory=inj.inject(BowedInstrumentFactory);performer=inj.inject(BowedPerformer);observer=inj.inject(PerformanceObserver);reports=[]
    for t in base['tracks']:
        family=t['family'];folder=out/family;folder.mkdir();controls=json.loads((out/(family+'-controls.json')).read_text());by_id={n['index']:n for n in controls['notes']};lo,hi=t['start_frame'],t['stop_frame'];events=t['notes']
        reference,rate=sf.read(parent/family/'reference-raw.wav');audio={'reference':reference};mask=np.zeros(len(reference),dtype=bool)
        for n in events:mask[n['start_frame']-lo:n['start_frame']-lo+n['duration_frames']]=True
        target_rms=float(np.sqrt(np.mean(reference[mask]**2)));report={};signatures={}
        flat=tuple(BowedNote(f"note-{n['index']}",n['start_frame'],n['duration_frames'],n['pitch'],.7,'melody',bends=(BendPoint(0,n['cents']/100),),bow=BowTechnique(string=n['string'])) for n in events)
        amp=tuple(replace(n,bow=replace(n.bow,amplitude=BowAmplitudeShape.from_dict(by_id[e['index']]['amplitude']))) for n,e in zip(flat,events))
        expressive=tuple(replace(n,bends=tuple(BendPoint(**b) for b in by_id[e['index']]['bends'])) for n,e in zip(amp,events))
        frames=max(hi,max(n.end_frame for n in flat))+24000*4
        for arm in ('parent','fitted'):
            model=parse_contact_candidate(canonical_json(base['models'][family][arm]));d=definition(model)
            for condition,notes in (('flat',flat),('amplitude',amp),('expressive',expressive)):
                key=arm+'-'+condition;resolved=performer.resolve(d,notes,(),BeatClock(120));signature=identity(resolved)
                if condition in signatures and signatures[condition]!=signature:raise ValueError('Model-dependent performance controls')
                signatures[condition]=signature
                full=factory.create(d).process(resolved,{},frames).outputs['out'];replay=studio_replay(d,notes,frames,Tiny,folder);np.testing.assert_array_equal(full,replay)
                if not np.isfinite(full).all():raise ValueError('Nonfinite render')
                y=full[lo:hi];audio[key]=y
                if condition=='flat':
                    historical,_=sf.read(parent/family/(arm+'-raw.wav'));np.testing.assert_array_equal(y.astype(np.float32).astype(float),historical)
                sf.write(folder/(key+'-full-prefix.wav'),full,24000,subtype='FLOAT')
                report[key]=dict(performance_identity=signature,block137_exact=True,raw_peak=float(np.max(np.abs(full))),tail_peak_last10ms=float(np.max(np.abs(full[-240:]))))
        gains={key:target_rms/float(np.sqrt(np.mean(y[mask]**2))) for key,y in audio.items()};headroom=min(1.,.9/max(float(np.max(np.abs(y*gains[key]))) for key,y in audio.items()))
        fade=np.ones(len(reference));fade[:240]=np.linspace(0,1,240);fade[-240:]=np.linspace(1,0,240);listening={}
        _,_,ref_db,_,_,active=observer.envelope(reference,events,lo)
        for key,y in audio.items():
            sf.write(folder/(key+'-raw.wav'),y,24000,subtype='FLOAT');listening[key]=y*gains[key]*headroom*fade;sf.write(folder/(key+'.wav'),listening[key],24000,subtype='PCM_24')
            if key!='reference':
                _,_,db,_,_,_=observer.envelope(y*gains[key],events,lo)
                report[key].update(envelope_db_rmse=float(np.sqrt(np.mean((db[active]-ref_db[active])**2))),listening_gain=gains[key])
        for arm in ('parent','fitted'):
            sf.write(folder/(arm+'-comparison.wav'),np.concatenate([listening['reference'],np.zeros(24000),listening[arm+'-flat'],np.zeros(24000),listening[arm+'-expressive']]),24000,subtype='PCM_24')
        save(folder/'report.json',dict(conditions=report,common_headroom=headroom,comparison_order=['reference','flat','expressive'],metric='Same-reference reconstruction RMS-envelope dB RMSE after one active-RMS gain; not independent validation or timbre score.'))
        reports.append(dict(family=family,conditions=report));print(family,'complete', {k:round(v['envelope_db_rmse'],3) for k,v in report.items()},flush=True)
    verify(out);save(out/'report.json',dict(tracks=reports,limits=p['limits']))
    save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file()})


def audit(out):
    verify(out)
    for name,h in json.loads((out/'complete.json').read_text()).items():
        if digest(out/name)!=h:raise ValueError('Artifact changed')
    print('Expression controls, inputs, complete artifacts and unchanged models verified.')


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('extract');a.add_argument('parent',type=Path);a.add_argument('output',type=Path)
    for name in ('render','audit'):s.add_parser(name).add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='extract':extract(a.parent.resolve(),a.output.resolve())
    elif a.action=='render':render(a.output.resolve())
    else:audit(a.output.resolve())
