"""Fixed-mechanics assembly/observation search with percentile feature diagnostics."""
import argparse
import json
import zipfile
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import signal, optimize
from pyiv import get_injector
from scripts import luthier_geometry_study as geo
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest,studio_replay
from submediant.luthier_body_assembly import RadiationSnapshot,RadiationCompiler,combine_radiation,AssemblyOptions,BodyAssembler
from submediant.luthier_feature_analysis import FeatureAnalysisOptions,FeatureContributionAnalyzer
from submediant.luthier_geometry_body import CompiledGeometryBody,GeometryBodyOptions,GeometryBowedBody
from submediant.luthier_body_response import ReducedBowedBody
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceBandSchema
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.audio_component import BlockOptions

prior=geo.prior;read=geo.read;RATE=24000


class AssemblyStudyConfig(geo.GeometryStudyConfig):
    def get_assembly_options(self):return AssemblyOptions()
    def get_feature_analysis_options(self):return FeatureAnalysisOptions()
    def configure(self):
        super().configure()
        self.register_instance(AssemblyOptions,self.get_assembly_options())
        self.register_instance(FeatureAnalysisOptions,self.get_feature_analysis_options())
        self.register(BodyAssembler,BodyAssembler,singleton=True)
        self.register(RadiationCompiler,RadiationCompiler,singleton=True)
        self.register(FeatureContributionAnalyzer,FeatureContributionAnalyzer,singleton=True)


def register(parent,out):
    if out.exists():raise ValueError('Use a new study directory')
    parent=parent.resolve();prior.audit(parent);p=prior.protocol(parent,False)
    model=read(parent/'physical-models.json')['f']
    inputs={**p['inputs'],**{str(parent/n):digest(parent/n) for n in
        ('protocol.json','complete.json','physical-models.json','calibration.json','performance-controls.json')}}
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    save(out/'protocol.json',dict(version=1,parent=str(parent),track=p['track'],roles=p['roles'],base=p['base'],license=p['license'],
        inputs=inputs,code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        physical=model,pressureScale=read(parent/'calibration.json')['pressureScale'],assembly=asdict(AssemblyOptions()),
        methods=['iir','aligned-fir'],weights=[0.,.5,1.,2.],mix=.5,
        objective='assembly-observation-v1: equal-note normalized mean-power magnitude squared discrepancy, fully-contained2048Hann/240hop, fullDC–Nyquist; fixed inherited audio gain. Reference-percentile reporting uses the existing centered/demeaned analyzer and is separate.',
        selection='Independent strict training minimum per assembly, with exact contact-free incumbent feasible. Sixteen back/aperture pairs per method; top fixed1. Total transfer <=8; each weighted physical branch <=2times its unweighted maximum. No evaluation-driven changes.',
        controls='Freeze mechanics, drive, damping, coupled poles, common calibration, reference timing/pitch/AM, mixture0.5 and700Hz magnitude target. Observation weights change only output; cavity volume vector and loading stay fixed.',
        phase='IIR exact historical control;513tap symmetric FIR approximates same IIR magnitude, causal256frame common delay on both branches. Offline analysis removes exactly that delay, never optimizes alignment. No native zero-latency claim.',
        features='Direct source, inherited body, top, back and aperture. Frozen whole-reference percentile edges shared across conditions. Leave-one-out error changes and pair cross-power/interactions, no additive causal attribution. Whole-phrase mixed-development diagnostic only; no selection from its results.',
        gates=dict(totalTransferPeak=8.,weightedBranchMultiplier=2.,defaultTransferError=1e-8,cacheNativeError=2e-12,firMagnitudeDifference=.025),
        budget=dict(objectiveCalls=33,preparationNativeRenders=12,candidateNativeRenders=5,totalNativeRenders=24),
        stop='Fixed32candidate grid plus incumbent; freeze before development evaluation. Preserve attempts on any pins/gates failure. No promotion.',
        limits=[*p['limits'],
            'Independent output weights are bounded observation proxies for missing radiation/recording geometry or model inadequacy, not recovered physical radiation laws.',
            'FIR comparison is offline with known latency compensation; it is not a new native instrument implementation.',
            'FIR magnitude approximation is measured separately; difference is not a perfectly phase-only intervention.',
            'Feature muting removes an observed contribution while coupled mechanics stay fixed. Cancellation makes marginal errors conditional, not uniquely attributable to a physical defect.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def services(p):
    class Config(AssemblyStudyConfig):
        def get_assembly_options(self):return AssemblyOptions(**p['assembly'])
    return get_injector(Config())


def prepare(p,inj,ctx):
    compiler=inj.inject(RadiationCompiler);physical=RadiationSnapshot.from_evidence(p['physical']['evidence'])
    parts=compiler.compile(physical);combined=combine_radiation(parts)
    archived=CompiledGeometryBody.parse(p['physical']['compiled'])
    hz=np.linspace(0,12000,12001)
    error=float(np.max(abs(combined.transfer(hz)-archived.transfer(hz))))
    if error>p['gates']['defaultTransferError']:raise ValueError('Default observation reconstruction failed')
    pressure={n:p['pressureScale']*geo.physical_wave(ctx['drive'],c) for n,c in parts.items()}
    assembler=inj.inject(BodyAssembler);diagnostic=assembler.diagnostics()
    if diagnostic['maximumLowMagnitudeDifference']>p['gates']['firMagnitudeDifference']:raise ValueError('FIR magnitude approximation failed')
    basis={m:assembler.features(ctx['drive'],ctx['base']-ctx['drive'],pressure,m,p['mix']) for m in p['methods']}
    # Native IIR control must reproduce the preceding experiment independently.
    old=replace(ctx['baseOptions'],compiled=archived,pressure_scale=p['pressureScale'],mix=p['mix'])
    np.testing.assert_allclose(sum(basis['iir'].values()),geo.cached(ctx['base'],ctx['drive'],old),atol=p['gates']['cacheNativeError'],rtol=0)
    return parts,basis,dict(defaultTransferMaximumError=error,assembly=diagnostic)


def feature_weights(back,aperture):return dict(direct=1.,legacy=1.,top=1.,back=back,aperture=aperture)


def combine(features,back,aperture):
    weights=feature_weights(back,aperture)
    return {n:y*weights[n] for n,y in features.items()}


def transfer_peak(ctx,assembler,parts,method,back,aperture,scale,mix):
    old=ReducedBowedBody(ctx['definition'],ctx['baseOptions'].base)
    physical=combine_radiation(parts,back,aperture)
    def response(f):
        base=old.transfer(f);return base+mix*assembler.transfer(f,method)*(scale*physical.transfer(f)-base)
    hz=np.linspace(0,12000,12001);y=abs(response(hz));peak=float(y.max())
    for i in np.where((y[1:-1]>y[:-2])&(y[1:-1]>y[2:]))[0]+1:
        r=optimize.minimize_scalar(lambda f:-float(abs(response(np.array([f]))[0])),bounds=(hz[i-1],hz[i+1]),method='bounded')
        peak=max(peak,-float(r.fun))
    branch={n:float(np.max(abs(mix*assembler.transfer(hz,method)*scale*c.transfer(hz)))) for n,c in parts.items()}
    return peak,branch


def magnitude_loss(target,predicted):
    return float(np.sum((np.sqrt(target)-np.sqrt(predicted))**2)/np.sum(target))


def fit(out):
    p=prior.protocol(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve prior fitting attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')))
    ctx=geo.context(p);inj=services(p);parts,basis,proof=prepare(p,inj,ctx)
    training=geo.hollow.rows_for(p,ctx,'fit');assembler=inj.inject(BodyAssembler)
    baseline=float(np.mean([magnitude_loss(r['target'],prior.power(prior.transform(ctx['base'][r['sl']]*ctx['gain']))) for r in training]))
    selected={m:dict(method='baseline',back=1.,aperture=1.,loss=baseline) for m in p['methods']}
    trace=[];calls=1
    for method in p['methods']:
        transformed=[{n:prior.transform(y[r['sl']]*ctx['gain']) for n,y in basis[method].items()} for r in training]
        for back in p['weights']:
            for aperture in p['weights']:
                weights=feature_weights(back,aperture)
                loss=float(np.mean([magnitude_loss(r['target'],prior.power(sum(weights[n]*z for n,z in bank.items()))) for r,bank in zip(training,transformed)]));calls+=1
                peak,branches=transfer_peak(ctx,assembler,parts,method,back,aperture,p['pressureScale'],p['mix'])
                weighted={n:v*weights[n] for n,v in branches.items()}
                admissible=peak<=p['gates']['totalTransferPeak'] and all(weighted[n]<=p['gates']['weightedBranchMultiplier']*branches[n]+1e-12 for n in branches)
                row=dict(method=method,back=back,aperture=aperture,loss=loss,peak=peak,branchPeaks=branches,weightedBranchPeaks=weighted,admissible=admissible)
                trace.append(row)
                if admissible and loss<selected[method]['loss']:selected[method]=row
        print(method,'selected',selected[method],flush=True)
    if calls>p['budget']['objectiveCalls']:raise ValueError('Objective budget exhausted')
    save(out/'components.json',{n:c.payload() for n,c in parts.items()})
    save(out/'frozen.json',selected);save(out/'training.json',dict(objectiveCalls=calls,baselineLoss=baseline,trace=trace,proof=proof))
    save(out/'fit-complete.json',{n:digest(out/n) for n in ('components.json','frozen.json','training.json')});prior.protocol(out)


def evaluate(out):
    import soundfile as sf
    from submediant.bowed_performance import BowTechnique,BowedPerformer,BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode,BeatClock
    p=prior.protocol(out)
    for n,h in read(out/'fit-complete.json').items():
        if digest(out/n)!=h:raise ValueError('Frozen fit changed')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    if p['budget']['preparationNativeRenders']+p['budget']['candidateNativeRenders']>p['budget']['totalNativeRenders']:raise ValueError('Native budget insufficient')
    save(out/'evaluation-started.json',dict(fitCompleteHash=digest(out/'fit-complete.json')))
    ctx=geo.context(p);inj=services(p);parts,basis,proof=prepare(p,inj,ctx);chosen=read(out/'frozen.json')
    conditions={'baseline':dict(method='baseline',back=1.,aperture=1.),
        'iir-default':dict(method='iir',back=1.,aperture=1.),'aligned-default':dict(method='aligned-fir',back=1.,aperture=1.),
        'iir-selected':chosen['iir'],'aligned-selected':chosen['aligned-fir']}
    waveforms={};feature_sets={};native_proofs={}
    for name,c in conditions.items():
        features=(dict(direct=ctx['drive'],legacy=ctx['base']-ctx['drive'],top=np.zeros(ctx['frames']),back=np.zeros(ctx['frames']),aperture=np.zeros(ctx['frames']))
            if c['method']=='baseline' else combine(basis[c['method']],c['back'],c['aperture']))
        feature_sets[name]={n:y*ctx['gain'] for n,y in features.items()}
        waveforms[name]=(ctx['base'] if c['method']=='baseline' else sum(features.values()))*ctx['gain']
        if name in ('iir-default','iir-selected'):
            opts=(ctx['baseOptions'] if c['method']=='baseline' else replace(ctx['baseOptions'],compiled=combine_radiation(parts,c['back'],c['aperture']),pressure_scale=p['pressureScale'],mix=p['mix']))
            factory=get_injector(geo.config(opts)()).inject(BowedInstrumentFactory)
            native=factory.create(ctx['definition']).process(ctx['resolved'],{},ctx['frames']).outputs
            np.testing.assert_allclose(native['out']*ctx['gain'],waveforms[name],rtol=0,atol=p['gates']['cacheNativeError'])
            np.testing.assert_array_equal(native['bite'],np.zeros(ctx['frames']))
            runtime=geo.config(opts,True)
            class Tiny(runtime):
                def get_block_options(self):return BlockOptions(137)
            replay=studio_replay(ctx['definition'],ctx['notes'],ctx['frames'],Tiny,out)
            np.testing.assert_array_equal(native['out'],replay)
            native_proofs[name]=dict(block137Exact=True,cacheError=float(abs(native['out']*ctx['gain']-waveforms[name]).max()),contactZero=True)
        if not np.isfinite(waveforms[name]).all() or abs(waveforms[name][-240:]).max()>1e-8:raise ValueError('Invalid candidate tail')
        save(out/(name+'-candidate.json'),dict(format='submediant.experimental-body-assembly',version=1,parent=None,
            condition=c,base=p['base'],source=ctx['seed'].payload(),pressureScale=p['pressureScale'],mix=p['mix'],
            assembly=p['assembly'],parts=read(out/'components.json'),
            qualification='IIR can use existing geometry runtime; aligned FIR is offline with known256frame latency compensation. Observation weights do not change internal physical mechanics.'))
    rows=geo.hollow.rows_for(p,ctx,'validation');bands=inj.inject(ReferenceBandAnalyzer);timbre=inj.inject(InstrumentTimbreAnalyzer)
    f0=np.loadtxt(p['track']['f0']);f0[:,0]=np.rint(f0[:,0]*RATE)
    scores={}
    for name,y in waveforms.items():
        details=[]
        for r in rows:
            ref=r['reference'];pred=y[r['sl']];n=r['note'];power=prior.power(prior.transform(pred))
            details.append(dict(noteId=n['index'],percentile=bands.compare_samples(ref,pred,sample_rate=RATE),
                shapeLoss=prior.loss(r['target'],power),harmonic=prior.harmonic_motion(ref,pred,n,f0),
                timbre=timbre.compare_steady(ref,pred,sample_rate=RATE,fundamental_hz=n['hz'])))
        scores[name]=dict(percentileError=100*np.sqrt(float(np.mean([sum(b['squaredDiscrepancy'] for b in r['percentile']['bands'])/r['percentile']['reference']['totalPower'] for r in details]))),
            shapeError=100*np.sqrt(float(np.mean([r['shapeLoss'] for r in details]))),notes=details)
        print(name,'percentile/shape',scores[name]['percentileError'],scores[name]['shapeError'],flush=True)
    for record in scores.values():
        if [r['percentile']['schemaId'] for r in record['notes']]!=[r['percentile']['schemaId'] for r in scores['baseline']['notes']]:raise ValueError('Reference partitions changed')
    sl=slice(p['track']['start_frame'],p['track']['stop_frame'])
    reference=ctx['reference'][sl];schema=bands.fit(bands.energy.analyze_samples(reference,sample_rate=RATE))
    analyzer=inj.inject(FeatureContributionAnalyzer);feature_reports={}
    for name,features in feature_sets.items():
        clipped={n:y[sl] for n,y in features.items()}
        np.testing.assert_allclose(sum(clipped.values()),waveforms[name][sl],atol=2e-14,rtol=0)
        report=analyzer.analyze(reference,clipped,schema=schema);feature_reports[name]=report
        save(out/(name+'-features.json'),report)
        for n,y in clipped.items():sf.write(out/(name+'-feature-'+n+'.wav'),y,RATE,subtype='FLOAT')
    # One flat source execution, then exactly the selected offline assembly.
    flat=tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in ctx['notes'])
    performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    resolved=performer.resolve(ctx['definition'],flat,(),BeatClock(120))
    native=get_injector(geo.config(ctx['baseOptions'])()).inject(BowedInstrumentFactory).create(ctx['definition']).process(resolved,{},ctx['frames']).outputs
    drive=native['pitched']*ctx['definition'].level.as_dsp_float();c=chosen['aligned-fir']
    if c['method']=='baseline':flat_wave=native['out']
    else:
        pressure={n:p['pressureScale']*geo.physical_wave(drive,part) for n,part in parts.items()}
        features=inj.inject(BodyAssembler).features(drive,native['out']-drive,pressure,c['method'],p['mix'])
        flat_wave=sum(combine(features,c['back'],c['aperture']).values())
    waveforms['flat-counterfactual']=flat_wave*ctx['gain'];waveforms['reference']=ctx['reference']
    training=geo.hollow.rows_for(p,ctx,'fit');ref_power=geo.training_power(training,ctx['reference'])
    rms={n:float(np.sqrt(ref_power/geo.training_power(training,y))) for n,y in waveforms.items()}
    clip_slice=slice(p['track']['start_frame'],p['track']['start_frame']+6*RATE)
    orders=dict(assembly=['reference','iir-default','aligned-default'],selected=['reference','baseline','aligned-selected'],
        observation=['aligned-default','aligned-selected'],performance=['reference','flat-counterfactual','aligned-selected'])
    listening={}
    for mode in ('common-gain','rms-matched'):
        gains={n:(1. if n=='reference' else rms[n] if mode=='rms-matched' else rms['baseline']) for n in waveforms}
        headroom=min(1.,.9/max(float(abs(y[clip_slice]*gains[n]).max()) for n,y in waveforms.items()))
        clips={}
        for n,y in waveforms.items():
            clip=y[clip_slice].copy()*gains[n]*headroom;clip[-120:]*=np.linspace(1,0,120);clips[n]=clip
            sf.write(out/(mode+'-'+n+'.wav'),clip,RATE,subtype='PCM_24')
        for n,order in orders.items():sf.write(out/(mode+'-'+n+'.wav'),np.concatenate([v for name in order for v in (clips[name],np.zeros(RATE//2))]),RATE,subtype='PCM_24')
        listening[mode]=dict(gains=gains,headroom=headroom,orders=orders)
    for n,y in waveforms.items():sf.write(out/(n+'-full-phrase.wav'),y[sl],RATE,subtype='FLOAT')
    save(out/'evaluation.json',scores)
    save(out/'report.json',dict(scores={n:{k:v for k,v in r.items() if k!='notes'} for n,r in scores.items()},
        selected=chosen,proof=proof,nativeProofs=native_proofs,listening=listening,
        featuresScope='Whole22second excerpt, reference-frozen common partitions; mixed training/evaluation development evidence, never used to select candidates.',
        featuresSummary={n:dict(error=r['fullErrorPercent'],removalDeltas={f:v['totalRemovalDeltaSquaredOverReference'] for f,v in r['features'].items()}) for n,r in feature_reports.items()},
        flatCounterfactualShapeError=100*np.sqrt(geo.score(rows,waveforms['flat-counterfactual'])),
        renderAccounting=dict(preparation=12,wholeAndStudio=4,flat=1,total=17,budget=p['budget']['totalNativeRenders']),
        trackingDetails=str(Path(p['parent'])/'performance-controls.json'),limits=p['limits'],license=p['license']))
    plot(out,feature_reports,proof)
    prior.protocol(out)
    for n,h in read(out/'fit-complete.json').items():
        if digest(out/n)!=h:raise ValueError('Frozen selection changed')
    save(out/'complete.json',prior.pins(out))


def plot(out,reports,proof):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(14,5),layout='constrained')
    for ax,name in zip(axes,('iir-default','aligned-selected')):
        r=reports[name];names=list(r['features']);values=np.array([r['features'][n]['removalDeltaSquaredOverReference'] for n in names])
        limit=max(float(abs(values).max()),1e-6)
        image=ax.imshow(values,aspect='auto',cmap='RdBu_r',vmin=-limit,vmax=limit)
        edges=r['schema']['frequencyEdgesHz'];labels=[str(round(a))+'–'+str(round(b)) for a,b in zip(edges,edges[1:])]
        ax.set_xticks(range(len(labels)),labels,rotation=60,ha='right');ax.set_yticks(range(len(names)),names)
        ax.set(title=name,xlabel='Reference-energy percentile bands (Hz)')
        fig.colorbar(image,ax=ax,label='Removal Δ squared error / full reference power')
    fig.suptitle('Conditional feature removal · negative/blue improves error · not causal attribution')
    fig.savefig(out/'feature-errors.png',dpi=150);plt.close(fig)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    r=sub.add_parser('report');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    for n in ('fit','evaluate','run','audit','summary'):sub.add_parser(n).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='report':
        from scripts.luthier_assembly_report import report
        report(a.parent,a.out)
    elif a.action=='fit':fit(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='audit':prior.audit(a.out)
    elif a.action=='summary':prior.audit(a.out);print(json.dumps(read(a.out/'report.json'),indent=2))
    else:fit(a.out);evaluate(a.out);prior.audit(a.out)


if __name__=='__main__':main()
