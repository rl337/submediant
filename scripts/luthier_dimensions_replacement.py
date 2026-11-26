"""User-requested, training-only no-inherited-body amendment to a geometry study."""
import argparse
from pathlib import Path
import sys
from datetime import datetime,timezone
import zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
import numpy as np
from scripts import luthier_dimensions_study as study
from scripts.urmp_phrase_study import save,digest


def register(parent,out):
    if out.exists():raise ValueError('Preserve attempts; choose new output')
    parent=parent.resolve();p=study.prior.protocol(parent);study.coupling.verify(parent,'fit-complete.json')
    inputs={str(parent/n):digest(parent/n) for n in ('protocol.json','fit-complete.json','training.npz')}
    files=study.snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,data in files.items():z.writestr(n,data)
    save(out/'protocol.json',dict(parent=str(parent),inputs=inputs,sourceHash=digest(Path(__file__)),archiveHash=digest(out/'source.zip'),created=datetime.now(timezone.utc).isoformat(),
        reason='User-requested scientific-goal amendment after inspecting original hybrid training result, before opening this experiment development scores. Original study remains unchanged.',
        selection='Training-only four-receiver mean squared loss, legacy=0 and gain in {.125,.5}; order loss,geometry,mix. Wave peak<=1, refined complete transfer<=8 at all4receivers, existing reduction/mesh/64patch gates, atmost3distinct finalist geometries. No development reselection.',
        signalPath='Direct excitation + scaled alignedLowpass700(physical radiation). No inherited body response; not a fully physically radiated instrument.',
        diagnostic='Nominal and frozen winner: remove dry output as well, retain same excitation, calibration and winner gain. No fitting. Report full-band error and fixed0..700Hz spectral discrepancy against the same reference support. Common-gain audio; no isolated-stem gain boost.',
        budget=dict(maximumFinalistGeometries=3,diagnosticGeometries=2,nativeRenders=2),
        benchmark='Real-versus-real variability is the desired adequacy benchmark, not zero error. Historical Iowa/TinySOL harmonic-share scores are not interchangeable with this percentile full-spectrum magnitude metric; no numerical floor imported.'))


def context(out):
    protocol=study.read(out/'protocol.json')
    if digest(Path(__file__))!=protocol['sourceHash'] or digest(out/'source.zip')!=protocol['archiveHash']:raise ValueError('Supplement source changed')
    for name,value in protocol['inputs'].items():
        if digest(Path(name))!=value:raise ValueError('Supplement input changed')
    parent=Path(protocol['parent']);study.coupling.verify(parent,'fit-complete.json')
    return parent,study.prior.protocol(parent),protocol


def fit(out):
    parent,p,_=context(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve fitting attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')))
    train=np.load(parent/'training.npz');rows=[]
    for g in p['geometries']:
        for mix in (0,1):
            ids=[2+g['id']*20+d*4+mix for d in range(1,5)]
            rows.append(dict(geometry=g['id'],mix=mix,loss=float(train['loss'][ids].mean()),peak=float(train['wavePeak'][ids].max())))
    gates={};attempts=[];best=None
    for row in sorted(rows,key=lambda r:(r['loss'],r['geometry'],r['mix'])):
        if row['peak']>1:continue
        gid=row['geometry'];body=study.parse_body(study.read(parent/f'geometry-{gid:03d}-body.json'))
        peaks=[study.transfer_peak(p,body,row['mix'],r) for r in p['receivers'][1:]]
        if max(peaks)>8:attempts.append(dict(candidate=row,peaks=peaks,passed=False));continue
        if gid not in gates:
            if len(gates)>=3:break
            gates[gid]=study.finalist_gate(p,p['geometries'][gid])
        passed=gates[gid]['passed'];attempts.append(dict(candidate=row,peaks=peaks,passed=passed))
        if passed:best=row;break
    save(out/'frozen.json',dict(best=best,gates=gates,attempts=attempts,trainingCandidates=rows,geometry=None if best is None else p['geometries'][best['geometry']]))
    save(out/'fit-complete.json',{'frozen.json':digest(out/'frozen.json')})
    print('Frozen no-inherited-body candidate',best,flush=True)


def flat_drive(p,stems):
    from dataclasses import replace
    from submediant.bowed_contact import parse_contact_candidate
    from submediant.bowed_physics import definition
    from submediant.instrument_description import canonical_json
    from submediant.bowed_performance import BowTechnique,BowedPerformer,BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode,BeatClock
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.luthier_geometry_body import GeometryBodyOptions
    from submediant.luthier_body_response import BodyResponseOptions
    seed=parse_contact_candidate(canonical_json(study.read(Path(p['parent'])/'source-model.json')));d=definition(seed)
    authored=study.prior.texture.notes_for(p['track']);notes=tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in authored)
    resolved=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)).resolve(d,notes,(),BeatClock(120))
    opts=GeometryBodyOptions(base=BodyResponseOptions.parse(p['base']));factory=study.get_injector(study.coupling.landscape.geo.config(opts)()).inject(BowedInstrumentFactory)
    a=factory.create(d).process(resolved,{},len(stems['reference'])).outputs;b=factory.create(d).process(resolved,{},len(stems['reference'])).outputs
    np.testing.assert_array_equal(a['out'],b['out']);np.testing.assert_array_equal(a['pitched'],b['pitched'])
    return a['pitched']*d.level.as_dsp_float()*p['track']['fixed_model_gain']


def deliver(out):
    import soundfile as sf
    parent,p,_=context(out);study.coupling.verify(out,'fit-complete.json');study.prior.audit(parent)
    if (out/'delivery-started.json').exists():raise ValueError('Preserve delivery attempt')
    save(out/'delivery-started.json',dict(parentCompleteHash=digest(parent/'complete.json'),frozenHash=digest(out/'frozen.json')))
    best=study.read(out/'frozen.json')['best']
    if best is None:raise ValueError('No physical replacement passed declared gates')
    body=study.parse_body(study.read(parent/f"geometry-{best['geometry']:03d}-body.json"));gain=study.MIXES[best['mix']][1]
    nominal=study.parse_body(study.read(parent/'pilot-nominal-body.json'));stems=study.coupling.context(p);assembler=study.BodyAssembler(study.AssemblyOptions())
    radiation=body.render_many(stems['direct'],p['receivers'][1:]);waves={'reference':stems['reference'],'baseline':stems['base'],'direct-only':stems['direct']};proofs={}
    for name,raw,receiver in zip(('front','back','side','oblique'),radiation,p['receivers'][1:]):
        error=float(np.max(abs(raw-body.direct_render(stems['direct'],receiver))))
        if error>1e-8:raise ValueError('FFT/direct disagreement')
        physical=gain*p['pressureScale']*assembler.low(raw,'aligned-fir');waves[name]=stems['direct']+physical
        if name=='front':waves['radiation-only-selected']=physical
        proofs[name]=dict(directFFTMaximumError=error,peak=float(abs(waves[name]).max()))
    waves['radiation-only-nominal']=gain*p['pressureScale']*assembler.low(nominal.render_many(stems['direct'],[p['receivers'][1]])[0],'aligned-fir')
    flat=flat_drive(p,stems);waves['flat-front']=flat+gain*p['pressureScale']*assembler.low(body.render_many(flat,[p['receivers'][1]])[0],'aligned-fir')
    if any(np.max(abs(wave))>1 for wave in waves.values()):raise ValueError('Waveform bounds failed')
    analyzer=study.get_injector(study.DimensionsConfig()).inject(study.ReferenceBandAnalyzer);schema=study.ReferenceBandSchema.parse(study.read(Path(p['parent'])/'schema.json'))
    scores={};details={}
    for role,file in (('fit','training.npz'),('validation','development.npz')):
        cached=np.load(parent/file);notes=[n for n in p['track']['notes'] if n['index'] in p['roles'][role]];scores[role]={};details[role]={}
        for name,wave in waves.items():
            if name in ('reference','flat-front'):continue
            losses=[];low_losses=[];records=[]
            for j,note in enumerate(notes):
                sl=slice(note['start_frame'],note['start_frame']+note['duration_frames'])
                a=analyzer.energy.analyze_samples(stems['reference'][sl],sample_rate=study.RATE);b=analyzer.energy.analyze_samples(wave[sl],sample_rate=study.RATE)
                result=analyzer.compare_analyses(a,b,schema);loss=sum(v['squaredDiscrepancy'] for v in result['bands'])/result['reference']['totalPower'];losses.append(loss)
                ar=np.asarray(a.mean_power_spectrum);br=np.asarray(b.mean_power_spectrum);mask=np.linspace(0,12000,len(ar))<=700
                low_losses.append(float(np.sum((np.sqrt(ar[mask])-np.sqrt(br[mask]))**2)/np.sum(ar[mask])))
                if name in ('front','back','side','oblique'):
                    d=('front','back','side','oblique').index(name)+1;index=2+best['geometry']*20+d*4+best['mix']
                    if abs(loss-cached['notes'][index,j])>1e-10:raise ValueError('Cached/direct spectral score disagreement')
                records.append(dict(note=note['index'],percentile=result))
            scores[role][name]=dict(error=float(100*np.sqrt(np.mean(losses))),low700Error=float(100*np.sqrt(np.mean(low_losses))),noteLosses=losses)
            details[role][name]=records
        mean=np.mean([scores[role][name]['noteLosses'] for name in ('front','back','side','oblique')],axis=0);base=np.array(scores[role]['baseline']['noteLosses'])
        scores[role]['scenarioMean']=dict(error=float(100*np.sqrt(mean.mean())),notesImproved=int(np.sum(mean<base-1e-12)),notesRegressed=int(np.sum(mean>base+1e-12)))
    clip=slice(p['track']['start_frame'],p['track']['start_frame']+6*study.RATE);headroom=min(1.,.95/max(np.max(abs(y[clip])) for y in waves.values()))
    for name,wave in waves.items():sf.write(out/(name+'.wav'),wave[clip]*headroom,study.RATE,subtype='FLOAT')
    order=['reference','baseline','direct-only','front','radiation-only-selected']
    sf.write(out/'comparison.wav',np.concatenate([np.r_[waves[name][clip]*headroom,np.zeros(study.RATE//2)] for name in order]),study.RATE,subtype='FLOAT')
    save(out/'report.json',dict(scores=scores,proofs=proofs,geometry=p['geometries'][best['geometry']],physicalGain=gain,order=order,commonGain=float(headroom),nativeRenders=2,
        qualification='User-requested no-inherited-body amendment; fixed direct source remains audible in replacement. Isolated radiation diagnostics remove that output too, but are limited by700Hz low-pass and simplified mechanics. Low700 score uses same spectral bins on both sides, not a new fitted target or fresh validation. Real-performance variability benchmark is not yet available in this exact protocol.'))
    save(out/'selected-details.json',details);context(out)
    save(out/'complete.json',{f.name:digest(f) for f in out.iterdir() if f.is_file() and f.name!='complete.json'})
    audit(out);print(out,flush=True)


def audit(out):
    context(out);study.coupling.verify(out,'complete.json');print('Replacement artifact audit passed',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    for name in ('fit','deliver','audit'):
        command=sub.add_parser(name);command.add_argument('out',type=Path)
    a=parser.parse_args()
    if a.command=='register':register(a.parent,a.out)
    else:globals()[a.command](a.out)


if __name__=='__main__':main()
