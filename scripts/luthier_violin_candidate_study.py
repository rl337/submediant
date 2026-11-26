"""Fit, check, export and audition two unparented offline violin hypotheses."""
import argparse
import math
import multiprocessing
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy import signal
from pyiv import get_injector
from scripts import luthier_fixed_boundary_study as fixed
from scripts import luthier_source_inference_study as prior
from scripts import bowed_matched_analysis as matched
from scripts.bowed_source_response_study import NativeProbe
from scripts.urmp_phrase_study import save,digest
from submediant.instrument_description import canonical_json
from submediant.luthier_violin_candidate import ViolinCandidateConfig,ViolinFitAnalyzer,ViolinKernelRenderer
from submediant.luthier_fixed_boundary import EnrichedBodyCompiler,FixedCutBoundary,FixedBoundaryGeometry,FixedBoundaryPlateSolver
from submediant.luthier_fholes import CutPlateOptions,FHoleShape
from submediant.luthier_cut_body import CutBodyOptions,volume_load
from submediant.luthier_wideband import WidebandMechanics
from submediant.luthier_oversampled_body import OversampledBodyRenderer
from submediant.luthier_body_assembly import RadiationSnapshot
from submediant.bowed_source_response import SourceResponseModel
from submediant.bowed_physics import definition
from submediant.bowed_performance import BowedNote,BowTechnique
from submediant.phrase_directions import BeatClock
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer

SOURCES=('iowa','tinysol')
read=fixed.read
ROOT=Path(__file__).resolve().parents[1]


def register(geometry,broad,out):
    if out.exists():raise ValueError('Preserve attempts; choose a new output')
    prior.verify(geometry);gp=fixed.protocol(geometry,False)
    prior.verify(broad);bp=read(broad/'protocol.json');prepared=Path(bp['prepared']);prior.verify(prepared)
    prep=read(prepared/'preparation.json');controls=Path(bp['controls']);matched.audit(controls)
    for path,h in prep['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Changed source/control: '+path)
    selections=read(broad/'frozen-cross.json')['selections']
    models={s:bp['excitation'][selections[s]['excitation']] for s in SOURCES}
    models['common']=prep['sourceModel']
    parent=Path(gp['parent']);fp=fixed.protocol(parent,False)
    out.mkdir(parents=True);code=prior.archive(out)
    pins={str(p.resolve()):digest(p) for p in (geometry/'complete.json',geometry/'protocol.json',geometry/'source.zip',broad/'complete.json',broad/'protocol.json',broad/'frozen-cross.json',prepared/'complete.json',prepared/'preparation.json',controls/'controls-complete.json')}
    pins.update(prep['inputs'])
    save(out/'protocol.json',dict(version='violin-body-coefficients-v1',geometry=str(geometry.resolve()),prepared=str(prepared.resolve()),
        controls=str(controls.resolve()),fixedParent=str(parent.resolve()),inputs=pins,code=code,archiveHash=digest(out/'source.zip'),models=models,cases=fp['cases'],
        objective='harmonic-envelope-30-3600-v2-channel-power: 0.5*sum((sqrt(reference/sum(reference))-sqrt(predicted/sum(predicted)))**2), reference-only joint harmonic masks H1..24 plus all residual in30..3600Hz; silentpredictionloss1. 8192 symmetric Hann, perwindow demean, one-sided Parseval, five complete sustained windows starts4800..12992 hop2048, channel-power mean. Equal pitches then played strings/repeats then four receivers. All nine train pairs; no reference-strength exclusions.',
        search=dict(sobol=ViolinFitAnalyzer.grid().tolist(),localCount=16,localRule='Always16 Sobol offsets +/-37500N/m,+/-.0175 damping about training minimum of broad+baseline+zero; clip to registered bounds. Strict index tie-break.',
            bounds=[[0,300000],[.01,.15]],meshFactors=[2,3],tiers=[96,144],workers=6,maximumBodies=164,maximumKernelMeasurements=190),
        selection='Trainonly: top4 broad/local plus baseline atfactor2/144; recompute atfactor3/144 and3/96. Mesh<=5%,reduction<=5% worstinterval/receiver30..900,900..1800,1800..3600. Choosefine trainingminimum amongpassing finalists onlyifgainpositiveatbothmeshes andfinegain>2*absolutechangeingain; otherwise baseline. FullFEcheckselectedcandidatebeforefreeze: <=5% worstinterval/receiver at210,735,1515,2735Hz plus strongest meanreceiver response on0.5Hzgrid ineachof3intervals. Failure meanspreviouslyFEcheckedbaseline, preservedfailure. Baselinegatefailure aborts. Nontraining cannot change selection.',
        calibration='Afterselection onegainpertargetsource sqrt(equalpitchweightedreferenceinbandpower / equalpitchweightedmeanreceiverrawinbandpower), clip[.01,100]. No pernoteorreceivergain. Reportideal,bound,andraw. Candidategainkeptunchangedoncrosssource.',
        controlsPolicy='Frozen source laws, geometry, matched pitch/amplitude/timing. Solepitchedstem drivesphysicalbody; no oldbody, drymix orcontactnoise. Commonlaw andpooledbody diagnosticcontrols; no source-specificequations. Flatperformancecounterfactuals. Reconstructedbaseline withnew renderer/objective, not archived waveform identity.',
        preprocessing='Reloadoriginalchannels inoriginalorder (micidentityunknown),scipyresample_poly alongtimeaxis up24000/gcd downoriginalrate/gcd,defaultKaiser5/constantzeroextension. Slice inherited24k onset index for24000frames. Keepfrozenoldmono-derivedperformancecontrols; no retracking. Meanpowers notmeanwaveforms. Rawchannels andoldmono powerdifferences disclosed.',
        reporting='Primary reference-only11percentilebands fullDC..Nyquist perreference; fine/harmonicshape,raw/calibratedmagnitude,missing/excess. Sameupdatedsupport andweights forreal-real benchmark. Previouslyexposed nontraining data, notfreshvalidation.',
        licensing=prep['licensing'],limits=[*prep['limits'],'Source labels are recording sets, not known physical instruments. Geometry/coefficients are hypotheses, not recovered measurements.',
            'Frozen raster, flat plate, one back mode and simplified cavity/radiation; 30..3600Hz numerically supported for checked approximation. Full-band auditions extrapolate above3600Hz.',
            'Offline finite-waveform research adapter; no native VM/hierarchy promotion. No famous violin identity. Recording-chain effects remain confounded.'],
        sourceRenderBudget=324,authoredPhraseRenderBudget=4,
        auditions=[r['index'] for r in prep['records'] if r['role']=='evaluation'][:3]))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered nine training pairs, shared64+16 search per source',flush=True)


def protocol(out,live=True):return fixed.protocol(out,live)


def prepare(out):
    import soundfile as sf
    p=protocol(out);folder=out/'prepared';folder.mkdir()
    prep=read(Path(p['prepared'])/'preparation.json');mp=matched.protocol(Path(p['controls']),False)
    inventory=read(Path(mp['parent'])/'protocol.json')['inventory'];probe=matched.MatchedProbe(matched.control_data(Path(p['controls'])))
    analyzer=get_injector(ViolinCandidateConfig()).inject(ViolinFitAnalyzer);records=[]
    for record in prep['records']:
        arrays={};meta=[]
        old=np.load(Path(p['prepared'])/f"pair-{record['index']:03d}.npz")
        for source,row in zip(SOURCES,record['rows']):
            item=inventory[row['key']];path=Path(item['path'])
            if digest(path)!=item['sha256']:raise ValueError('Source changed')
            with sf.SoundFile(path) as f:
                if not(1<=f.channels<=2 and f.frames<=30*f.samplerate and 8000<=f.samplerate<=96000):raise ValueError('Unsupported source')
                rate=f.samplerate;x=f.read(dtype='float64',always_2d=True)
            g=math.gcd(24000,rate);x=signal.resample_poly(x,24000//g,rate//g,axis=0)
            onset=row['preprocessing']['onset_frame'];x=x[onset:onset+24000]
            arrays['reference_'+source]=x;arrays['power_'+source]=analyzer.power(x)
            np.testing.assert_allclose(x.mean(axis=1),old['reference_'+source],rtol=1e-10,atol=1e-12)
            from hashlib import sha256
            meta.append(dict(source=source,channels=x.shape[1],originalRate=rate,path=str(path),sha256=item['sha256'],onset=onset,
                preparedWaveHash=sha256(np.asarray(x,dtype='<f8').tobytes()).hexdigest(),preparedEncoding='f64le interleavedoriginalchannelorder',shape=list(x.shape),
                stereoToHistoricalMonoPower=float(arrays['power_'+source].sum()/old['power_'+source].sum())))
            for law,payload in p['models'].items():
                model=SourceResponseModel.parse(canonical_json(payload))
                for arm,is_matched in (('matched',True),('flat',False)):
                    outputs,d,_=probe.outputs(row,model,is_matched)
                    arrays[f'{law}_{source}_{arm}']=outputs['pitched']*d.level.as_dsp_float()
        evidence,masks=analyzer.masks(record['evidence']['anchors'],record['evidence']['ranges'])
        if len(evidence['harmonics'])<2:raise ValueError('Insufficient reference-defined harmonic support')
        for source,mask in zip(SOURCES,masks):arrays['mask_'+source]=mask
        np.savez_compressed(folder/f"pair-{record['index']:03d}.npz",**arrays)
        records.append(dict(**record,newEvidence=evidence,channels=meta))
        old.close();print('Prepared pair',record['index'],flush=True)
    if probe.calls>p['sourceRenderBudget']:raise ValueError('Source render budget exceeded')
    save(folder/'records.json',dict(records=records,nativeRenders=probe.calls,tracking='Inherited36tracked/18fallback; unchanged historical mono-derived controls'))
    prior.finish(folder)


def compile_body(p,source,coefficients,factor=2,tier=144):
    folder=Path(p['geometry'])/f'{source}-{factor}';meta=read(folder/'metadata.json')
    plate=CutPlateOptions(**{k:v for k,v in meta['plate'].items() if k not in ('format','version')})
    with np.load(folder/'projection.npz') as a:
        k=a[f'k{tier}'];reduced=SimpleNamespace(system=SimpleNamespace(options=plate),stiffness=k,projected_ports=a[f'ports{tier}'],basis=np.eye(len(k)))
        patches=a[f'patches{tier}'],a['xy']
    case=meta['case'];options=CutBodyOptions(rib_depth_m=case['body']['depth'],post_stiffness_n_m=float(coefficients[0]),damping_ratio=float(coefficients[1]))
    return get_injector(ViolinCandidateConfig()).inject(EnrichedBodyCompiler).compile(reduced,patches,16,options,case['body']['back'],meta['conductance'])


def training(out):
    records=read(out/'prepared/records.json')['records'];records=[r for r in records if r['role']=='train']
    return records,{r['index']:dict(np.load(out/f"prepared/pair-{r['index']:03d}.npz")) for r in records}


def score_kernel(analyzer,renderer,kernel,records,data,source,law=None,arm='matched'):
    law=law or source;losses=[];totals=[]
    for r in records:
        a=data[r['index']];mask=a['mask_'+source];v,_=analyzer.vector(a['power_'+source],mask)
        ys=renderer.render(a[f'{law}_{source}_{arm}'],kernel);ll=[];pp=[]
        for y in ys:
            u,power=analyzer.vector(analyzer.power(y),mask);ll.append(analyzer.loss(v,u));pp.append(power)
        losses.append(float(np.mean(ll)));totals.append(float(np.mean(pp)))
    return dict(loss=analyzer.score(losses,records),pairLosses=losses,pairPowers=totals)


def candidate_task(args):
    output,source,index,coeff,factor,tier=args;out=Path(output);p=read(out/'protocol.json')
    folder=out/'training'/f'{source}-{index:03d}-{factor}-{tier}'
    if (folder/'complete.json').exists():prior.verify(folder);return read(folder/'score.json')
    folder.mkdir(parents=True);inj=get_injector(ViolinCandidateConfig());analyzer=inj.inject(ViolinFitAnalyzer);renderer=inj.inject(ViolinKernelRenderer)
    bank=compile_body(p,source,coeff,factor,tier);kernels=renderer.measure(bank,fixed.RECEIVERS)
    records,data=training(out);result=score_kernel(analyzer,renderer,kernels,records,data,source)
    result.update(source=source,index=index,coefficients=list(map(float,coeff)),factor=factor,tier=tier,bankIdentity=bank.case_identity)
    fixed.save_bank(folder/'bank',bank);np.save(folder/'kernel.npy',kernels);save(folder/'score.json',result);prior.finish(folder)
    print('Scored',source,index,factor,tier,round(100*np.sqrt(result['loss']),3),flush=True);return result


def fit(out):
    p=protocol(out);prior.verify(out/'prepared');(out/'training').mkdir()
    inventory={};tasks=[]
    for source in SOURCES:
        case=next(c for c in p['cases'] if c['name']==source);baseline=[case['body']['post'],case['body']['damping']]
        coefficients=[baseline,[0.,baseline[1]],*p['search']['sobol']];inventory[source]=coefficients
        tasks.extend((str(out),source,i,c,2,144) for i,c in enumerate(coefficients))
    save(out/'search.json',inventory)
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('spawn')) as pool:
        results=list(pool.map(candidate_task,tasks))
        localtasks=[]
        for source in SOURCES:
            best=min((v for v in results if v['source']==source),key=lambda v:(v['loss'],v['index']))
            offset=len(inventory[source]);local=ViolinFitAnalyzer.local(best['coefficients']).tolist();inventory[source]+=local
            localtasks.extend((str(out),source,offset+i,c,2,144) for i,c in enumerate(local))
        save(out/'search-local.json',inventory);results+=list(pool.map(candidate_task,localtasks))
    save(out/'training-scores.json',results)
    save(out/'training-complete.json',dict(scoresHash=digest(out/'training-scores.json'),searchHash=digest(out/'search-local.json')))


def folder_for(out,source,index,factor=2,tier=144):return out/'training'/f'{source}-{index:03d}-{factor}-{tier}'


def gate(out):
    p=protocol(out);results=read(out/'training-scores.json');search=read(out/'search-local.json');finalists={};tasks=[]
    for source in SOURCES:
        best=sorted((v for v in results if v['source']==source),key=lambda v:(v['loss'],v['index']))[:4]
        finalists[source]=sorted({0,*[r['index'] for r in best]})
        for i in finalists[source]:
            tasks.extend((str(out),source,i,search[source][i],3,t) for t in (96,144))
    save(out/'finalists.json',finalists)
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('spawn')) as pool:list(pool.map(candidate_task,tasks))
    selected={};checks={}
    for source in SOURCES:
        rows=[]
        for i in finalists[source]:
            folders=[folder_for(out,source,i,f,t) for f,t in ((2,144),(3,144),(3,96))]
            for folder in folders:prior.verify(folder)
            banks=[fixed.load_bank(f/'bank') for f in folders];responses=[fixed.bank_response(b) for b in banks]
            mesh=fixed.intervals(responses[0],responses[1],fixed.HZ);reduction=fixed.intervals(responses[2],responses[1],fixed.HZ)
            worst=lambda d:max(r['relativeL2'] for v in d.values() for r in v)
            rows.append(dict(index=i,mesh=mesh,reduction=reduction,passed=worst(mesh)<=.05 and worst(reduction)<=.05,
                coarseLoss=read(folders[0]/'score.json')['loss'],fineLoss=read(folders[1]/'score.json')['loss']))
        baseline=next(r for r in rows if r['index']==0)
        if not baseline['passed']:raise ValueError('Baseline numerical gate failed')
        eligible=[]
        for row in rows:
            coarse_gain=baseline['coarseLoss']-row['coarseLoss'];fine_gain=baseline['fineLoss']-row['fineLoss']
            row.update(coarseGain=coarse_gain,fineGain=fine_gain,gainVariation=abs(fine_gain-coarse_gain))
            row['stableGain']=bool(row['index']==0 or coarse_gain>0 and fine_gain>2*abs(fine_gain-coarse_gain))
            if row['passed'] and row['stableGain']:eligible.append(row)
        winner=min(eligible,key=lambda r:(r['fineLoss'],r['index']))
        selected[source]=dict(index=winner['index'],coefficients=search[source][winner['index']],trainingLoss=winner['fineLoss'])
        checks[source]=rows
    save(out/'numerical-gates.json',checks);save(out/'provisional.json',selected)
    print('Numerically gated training choices',selected,flush=True)


def direct_task(args):
    output,source=args;out=Path(output);p=read(out/'protocol.json');selection=read(out/'provisional.json')[source]
    fp=read(Path(p['fixedParent'])/'protocol.json');gp=read(Path(fp['geometryProtocol']));old=RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    case=next(c for c in p['cases'] if c['name']==source);plate,options,conductance=fixed.case_options(old,gp,case)
    options=replace(options,post_stiffness_n_m=selection['coefficients'][0],damping_ratio=selection['coefficients'][1])
    inj=get_injector(ViolinCandidateConfig());geometry=inj.inject(FixedBoundaryGeometry);mechanics=inj.inject(WidebandMechanics)
    boundary=FixedCutBoundary.from_shape(plate,FHoleShape(**gp['shape']),fp['baseSpacing'],gp['area'])
    system=FixedBoundaryPlateSolver(plate,boundary,3,geometry.options).assemble_fixed(fp['baseSpacing'],gp['area'])
    matrix,_=geometry.patches(system,boundary,3,16);patches=matrix,fixed.base_positions(boundary,16)
    bank=fixed.load_bank(folder_for(out,source,selection['index'],3)/'bank')
    dense=fixed.bank_response(bank);energy=np.mean(abs(dense)**2,axis=0);hz=[210.,735.,1515.,2735.]
    for lo,hi in ((30,900),(900,1800),(1800,3600)):
        ids=np.flatnonzero((fixed.HZ>=lo)&(fixed.HZ<=hi));hz.append(float(fixed.HZ[ids[np.argmax(energy[ids])]]))
    hz=np.array(sorted(set(hz)));observed=[];residual=[]
    for f in hz:
        state=mechanics.direct(system,volume_load(system),plate,options,case['body']['back'],conductance,f)
        observed.append(mechanics.pressure(system,patches,16,plate,options.rib_depth_m,state,fixed.RECEIVERS,f));residual.append(state[-1])
    error=fixed.intervals(fixed.bank_response(bank,hz),np.array(observed).T,hz)
    passed=max(r['relativeL2'] for v in error.values() for r in v)<=.05
    save(out/f'direct-{source}.json',dict(hz=hz.tolist(),error=error,passed=passed,equilibriumResidual=max(residual)))
    print('Full FE',source,passed,flush=True)


def freeze(out):
    p=protocol(out)
    with ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context('spawn')) as pool:list(pool.map(direct_task,[(str(out),s) for s in SOURCES]))
    selections=read(out/'provisional.json');records,data=training(out);inj=get_injector(ViolinCandidateConfig())
    analyzer=inj.inject(ViolinFitAnalyzer);renderer=inj.inject(ViolinKernelRenderer);rng=np.random.default_rng(923)
    for source in SOURCES:
        s=selections[source]
        if not read(out/f'direct-{source}.json')['passed']:
            baseline=read(folder_for(out,source,0,3)/'score.json');s.update(index=0,coefficients=baseline['coefficients'],trainingLoss=baseline['loss'],fallback='Selected fullFE failure; retain separatelychecked baseline')
        folder=folder_for(out,source,s['index'],3);bank=fixed.load_bank(folder/'bank');kernel=np.load(folder/'kernel.npy')
        impulse=np.zeros(24000);impulse[[0,12000,23999]]=[1.,-.5,.25]
        drives=[impulse,rng.standard_normal(24000)*.1,data[records[0]['index']][f'{source}_{source}_matched']]
        s['cacheRelativeErrors']=renderer.check(bank,kernel,fixed.RECEIVERS,drives)
        score=read(folder/'score.json');ref=[analyzer.vector(data[r['index']]['power_'+source],data[r['index']]['mask_'+source])[1] for r in records]
        ideal=np.sqrt(analyzer.score(ref,records)/analyzer.score(score['pairPowers'],records));gain=float(np.clip(ideal,.01,100))
        s.update(idealTrainingGain=float(ideal),gain=gain,gainBound=bool(ideal!=gain),bankIdentity=bank.case_identity,kernelHash=digest(folder/'kernel.npy'))
    save(out/'frozen.json',dict(selections=selections,trainingHash=digest(out/'training-scores.json'),gateHash=digest(out/'numerical-gates.json'),
        protocolHash=digest(out/'protocol.json'),statement='Frozen before nontraining scoring; previouslyexposedcohort'))
    save(out/'freeze-complete.json',dict(frozenHash=digest(out/'frozen.json')))
    print('Frozen',selections,flush=True)


def export(out):
    p=protocol(out);frozen=read(out/'frozen.json');folder=out/'candidates';folder.mkdir()
    for source,s in frozen['selections'].items():
        bundle=folder/source;bundle.mkdir();original=folder_for(out,source,s['index'],3)
        for name in ('bank.json','bank.npz','kernel.npy'):shutil.copyfile(original/name,bundle/name)
        projection=Path(p['geometry'])/f'{source}-3';meta=read(projection/'metadata.json')
        with np.load(projection/'projection.npz') as a:np.save(bundle/'boundary.npy',a['boundary'])
        save(bundle/'candidate.json',dict(format='submediant.offline-violin-candidate',version=1,id=source+'-reference-violin-v1',parent=None,status='experimental-unparented',
            source=p['models'][source],geometry=meta,bodyCoefficients=dict(postStiffnessNPerM=s['coefficients'][0],rayleighDampingRatio=s['coefficients'][1]),
            recordingGain=s['gain'],idealRecordingGain=s['idealTrainingGain'],gainBound=s['gainBound'],renderer=dict(sampleRate=24000,internalRate=192000,kernelOnset=1024,receiverScenarios=fixed.RECEIVERS.tolist(),phraseReceiver=0),
            testedDomainHz=[30,3600],provenance=dict(protocolHash=digest(out/'protocol.json'),frozenHash=digest(out/'frozen.json'),sourceArchiveHash=p['archiveHash']),
            licensing=p['licensing'],limits=p['limits'],files={name:digest(bundle/name) for name in ('bank.json','bank.npz','kernel.npy','boundary.npy')}))
        prior.finish(bundle)


def audition(bundle,output):
    """Fresh process reads only bundle+code; no corpus, control files or study parent."""
    import soundfile as sf
    if output.exists():raise ValueError('Preserve audition output')
    prior.verify(bundle);p=read(bundle/'candidate.json')
    if p['format']!='submediant.offline-violin-candidate' or p['version']!=1:raise ValueError('Unsupported research candidate')
    for name,h in p['files'].items():
        if digest(bundle/name)!=h:raise ValueError('Candidate artifact changed')
    model=SourceResponseModel.parse(canonical_json(p['source']));probe=NativeProbe();d=definition(model)
    pitches=[55,59,62,67,69,67,64,62];notes=[]
    for i,pitch in enumerate(pitches):
        string=1 if pitch<62 else 2 if pitch<69 else 3
        notes.append(BowedNote(f'phrase-{i}',i*14400,13200,pitch,.6+(.15 if i in (0,4) else 0),'melody',bow=BowTechnique(string=f'string-{string}')))
    kernel=np.load(bundle/'kernel.npy')
    performed=probe.performer.resolve(d,tuple(notes),(),BeatClock(120));frames=14400*8+kernel.shape[1]
    outputs=probe.factory.create(d).process(performed,{},frames).outputs;drive=outputs['pitched']*d.level.as_dsp_float()
    repeat=probe.factory.create(d).process(performed,{},frames).outputs['pitched']*d.level.as_dsp_float()
    np.testing.assert_array_equal(drive,repeat)
    renderer=get_injector(ViolinCandidateConfig()).inject(ViolinKernelRenderer)
    y=renderer.render(drive,kernel[:1])[0]*p['recordingGain']
    np.testing.assert_array_equal(y,renderer.render(repeat,kernel[:1])[0]*p['recordingGain'])
    tail=float(np.max(abs(y[-256:])))
    if tail>max(float(np.max(abs(y))),1e-30)*1e-9:raise ValueError('Authored phrase tail insufficient')
    output.parent.mkdir(parents=True,exist_ok=True);sf.write(output,y,24000,subtype='FLOAT')
    save(output.with_suffix('.json'),dict(candidate=digest(bundle/'candidate.json'),audio=digest(output),peak=float(np.max(abs(y))),frames=frames,
        pitchSequence=pitches,velocity=[n.velocity for n in notes],gain=p['recordingGain'],normalization='None;32bitfloat retains raw calibrated level',corpusAccess=False,deterministicReplay=True,tailPeak=tail))
    print('Authored phrase',output,flush=True)


def evaluate(out):
    import soundfile as sf
    p=protocol(out);frozen=read(out/'frozen.json')
    if digest(out/'frozen.json')!=read(out/'freeze-complete.json')['frozenHash']:raise ValueError('Selection changed')
    records=read(out/'prepared/records.json')['records'];inj=get_injector(ViolinCandidateConfig());analyzer=inj.inject(ViolinFitAnalyzer);renderer=inj.inject(ViolinKernelRenderer)
    audition_dir=out/'auditions';audition_dir.mkdir();summaries={};details=[];kernel_cache={}
    for source,s in frozen['selections'].items():
        for arm,index in (('selected',s['index']),('baseline',0)):
            kernel_cache[source+'-'+arm]=np.load(folder_for(out,source,index,3)/'kernel.npy')
    pooled=fixed.load_bank(Path(p['fixedParent'])/'iowa-pooled-fixed-3/pooled-actual');kernel_cache['pooled']=renderer.measure(pooled,fixed.RECEIVERS)
    train_records,train_data=training(out);gain_controls={}
    timbre=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
    reference_gain=float(np.clip(np.sqrt(analyzer.score([train_data[r['index']]['power_iowa'].sum() for r in train_records],train_records)/analyzer.score([train_data[r['index']]['power_tinysol'].sum() for r in train_records],train_records)),.01,100))
    save(out/'reference-gain.json',dict(tinysolToIowa=reference_gain,scope='One trainingonly equalpitch fullspectrum recording scalar; not performance matching'))
    for target in SOURCES:
        ref=[analyzer.vector(train_data[r['index']]['power_'+target],train_data[r['index']]['mask_'+target])[1] for r in train_records]
        for arm,kernel,law in (('baseline',kernel_cache[target+'-baseline'],target),('common-source',kernel_cache[target+'-selected'],'common'),('pooled',kernel_cache['pooled'],'iowa')):
            scored=score_kernel(analyzer,renderer,kernel,train_records,train_data,target,law)
            gain_controls[target+'-'+arm]=float(np.clip(np.sqrt(analyzer.score(ref,train_records)/analyzer.score(scored['pairPowers'],train_records)),.01,100))
    save(out/'control-gains.json',gain_controls)
    clips={s:[] for s in SOURCES}
    for r in records:
        a=dict(np.load(out/f"prepared/pair-{r['index']:03d}.npz"));pair=dict(index=r['index'],role=r['role'],pitch=r['pitch'],string=r['string'],sources={})
        vectors=[analyzer.vector(a['power_'+s],a['mask_'+s])[0] for s in SOURCES];pair['realRealLoss']=analyzer.loss(*vectors)
        pair['realRealFullBand']=dict(raw=analyzer.report(a['power_iowa'],a['power_tinysol'],'TinySOL raw'),calibrated=analyzer.report(a['power_iowa'],a['power_tinysol']*reference_gain**2,'TinySOL training-calibrated'))
        for target in SOURCES:
            reference=a['power_'+target];mask=a['mask_'+target];v,_=analyzer.vector(reference,mask);arms={};audio={}
            choices=[('selected',target,kernel_cache[target+'-selected'],frozen['selections'][target]['gain'],'matched'),
                ('baseline',target,kernel_cache[target+'-baseline'],gain_controls[target+'-baseline'],'matched'),
                ('flat',target,kernel_cache[target+'-selected'],frozen['selections'][target]['gain'],'flat'),
                ('common-source','common',kernel_cache[target+'-selected'],gain_controls[target+'-common-source'],'matched'),
                ('pooled','iowa',kernel_cache['pooled'],gain_controls[target+'-pooled'],'matched')]
            other=next(s for s in SOURCES if s!=target)
            choices.append(('cross-source',other,kernel_cache[other+'-selected'],frozen['selections'][other]['gain'],'matched'))
            for arm,law,kernel,gain,performance in choices:
                ys=renderer.render(a[f'{law}_{target}_{performance}'],kernel);powers=np.array([analyzer.power(y) for y in ys]);q=powers.mean(axis=0)
                losses=[analyzer.loss(v,analyzer.vector(power,mask)[0]) for power in powers]
                arms[arm]=dict(harmonicLoss=float(np.mean(losses)),gain=gain,raw=analyzer.report(reference,q,arm+'raw'),calibrated=analyzer.report(reference,q*gain**2,arm),
                    observerLosses=losses,aggregation='Shapeobjective meanloss acrossreceivers; percentile display meanspowers acrossreceivers')
                audio[arm]=ys[0]*gain
            scale=min(1.,.95/max(np.max(abs(a['reference_'+target])),*[np.max(abs(y)) for y in audio.values()],1e-30))
            for arm in ('baseline','selected'):
                arms[arm]['attackDecayEnergyByChannel']=[timbre.compare(a['reference_'+target][:,channel]*scale,audio[arm]*scale,
                    sample_rate=24000,fundamental_hz=r['evidence']['anchors'][SOURCES.index(target)],partial_ratios=tuple(range(1,9)),
                    anchor_source='Frozen reference F0; perchannel diagnostics, no waveform downmix; matched pitch/amplitude controls') for channel in range(a['reference_'+target].shape[1])]
                arms[arm]['diagnosticHeadroom']=scale
            pair['sources'][target]=arms
            if r['index'] in p['auditions']:
                # Preserve stereo references; duplicate mono predictions. One shared display gain is applied later per source reel.
                ref=a['reference_'+target];ref=np.repeat(ref,2,axis=1) if ref.shape[1]==1 else ref
                clips[target].extend([ref,np.zeros((4800,2)),np.repeat(audio['baseline'][:,None],2,axis=1),np.zeros((4800,2)),np.repeat(audio['selected'][:,None],2,axis=1),np.zeros((12000,2))])
        details.append(pair)
    for source in SOURCES:
        summaries[source]={}
        for role in ('train','development','evaluation'):
            rows=[r for r in details if r['role']==role];meta=[r for r in records if r['role']==role];summary={}
            for arm in ('selected','baseline','flat','common-source','pooled','cross-source'):
                vals=[r['sources'][source][arm] for r in rows]
                summary[arm]=dict(harmonicPercent=100*np.sqrt(analyzer.score([v['harmonicLoss'] for v in vals],meta)),
                    fineShapePercent=float(np.sqrt(analyzer.score([v['calibrated']['fineShapePercent']**2 for v in vals],meta))),
                    magnitudePercent=float(np.sqrt(analyzer.score([v['calibrated']['magnitudePercent']**2 for v in vals],meta))))
            summary['realRealHarmonicPercent']=100*np.sqrt(analyzer.score([r['realRealLoss'] for r in rows],meta));summaries[source][role]=summary
        reel=np.concatenate(clips[source]);gain=min(1.,.9/max(np.max(abs(reel)),1e-30));sf.write(audition_dir/f'{source}-reference-baseline-selected.wav',reel*gain,24000,subtype='PCM_16')
        save(audition_dir/f'{source}-reel.json',dict(order='For eachregisterednote: reference,baseline,selected; no perclip normalization',pairs=p['auditions'],commonDisplayGain=gain,receiver=0))
    save(out/'diagnostics.json',details);save(out/'summary.json',summaries)
    for source in SOURCES:
        command=[sys.executable,str(ROOT/'scripts/instrument_study.py'),'luthier','violin-candidates','audition',str(out/'candidates'/source),str(audition_dir/f'{source}-new-phrase.wav')]
        subprocess.run(command,check=True)
    report(out)
    protocol(out);prior.finish(out)
    print('Evaluation complete',summaries,flush=True)


def report(out):
    import html
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    results=read(out/'summary.json');frozen=read(out/'frozen.json')['selections'];scores=read(out/'training-scores.json')
    fig,axes=plt.subplots(1,2,figsize=(12,5),layout='constrained')
    for ax,source in zip(axes,SOURCES):
        rows=[r for r in scores if r['source']==source];v=ax.scatter([r['coefficients'][0]/1000 for r in rows],[r['coefficients'][1] for r in rows],c=[100*np.sqrt(r['loss']) for r in rows],cmap='viridis_r',s=40)
        s=frozen[source];ax.scatter(s['coefficients'][0]/1000,s['coefficients'][1],marker='*',s=240,c='red',label='Frozen after numerical checks')
        ax.set(title=source,xlabel='Soundpost stiffness (kN/m)',ylabel='Rayleigh damping ratio');ax.legend(fontsize=8);fig.colorbar(v,ax=ax,label='Training envelope distance (0–100)')
    fig.savefig(out/'coefficient-search.png',dpi=150);plt.close(fig)
    body='<!doctype html><meta charset="utf-8"><title>Luthier violin candidates</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px}img{width:100%}audio{width:100%}pre{white-space:pre-wrap}</style><h1>Two offline reference violin candidates</h1><p>Same physics, source-specific coefficients. Experimental unparented models; not identified historical instruments. Previously examined nontraining notes, not fresh validation.</p><p><a href="diagnostics.json">Primary per-reference energy-percentile diagnostics</a> retain full-spectrum missing/excess energy and raw/calibrated level errors. The training objective separately measures the harmonic envelope over30–3600Hz. New stereo power averaging and wider objective make old study scores non-comparable.</p><img src="coefficient-search.png">'
    for source in SOURCES:
        s=frozen[source];body+=f'<h2>{source}</h2><p>Post stiffness {s["coefficients"][0]:.1f}N/m; damping {s["coefficients"][1]:.6f}; training recording gain {s["gain"]:.4f}.</p>'
        for role in ('train','development','evaluation'):
            r=results[source][role];body+=f'<p>{role}: baseline {r["baseline"]["harmonicPercent"]:.2f}, selected {r["selected"]["harmonicPercent"]:.2f}, real-versus-real {r["realRealHarmonicPercent"]:.2f} (envelope distance, not perceptual error percentage).</p>'
        body+=f'<p>Three notes: each reference → reconstructed baseline → selected. One common display gain across this reel.</p><audio controls src="auditions/{source}-reference-baseline-selected.wav"></audio><p>New authored phrase, rendered from the self-contained bundle without corpus access:</p><audio controls src="auditions/{source}-new-phrase.wav"></audio><p><a href="candidates/{source}/candidate.json">Candidate definition</a></p>'
    body+='<p>Full-band audio above3600Hz is diagnostic extrapolation. Geometry, recording chain, body simplifications, frozen excitation, and limited reference coverage remain unresolved. Real-real discrepancy is a contextual benchmark, not a universal acceptance floor.</p><p><a href="protocol.json">Frozen protocol</a> · <a href="numerical-gates.json">Numerical checks</a> · <a href="frozen.json">Selection and cache proofs</a> · <a href="summary.json">Control comparisons</a></p>'
    (out/'report.html').write_text(body)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('geometry',type=Path);r.add_argument('broad',type=Path);r.add_argument('output',type=Path)
    for name in ('prepare','fit','gate','freeze','export','evaluate','audit','run'):sub.add_parser(name).add_argument('output',type=Path)
    a=sub.add_parser('audition');a.add_argument('bundle',type=Path);a.add_argument('output',type=Path)
    args=parser.parse_args(argv)
    if args.command=='register':register(args.geometry,args.broad,args.output)
    elif args.command=='audition':audition(args.bundle,args.output)
    elif args.command=='run':
        for step in (prepare,fit,gate,freeze,export,evaluate):step(args.output)
    elif args.command=='audit':protocol(args.output,False);prior.verify(args.output);print('Audit passed')
    else:globals()[args.command](args.output)

if __name__=='__main__':main()
