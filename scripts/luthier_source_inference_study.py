"""Bounded source-separated inference using only physically radiated output."""
import argparse
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
import zipfile
import numpy as np
from pyiv import get_injector
from scripts import bowed_matched_analysis as matched
from scripts import luthier_dimensions_study as dimensions
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest
from submediant.instrument_description import canonical_json
from submediant.luthier_source_inference import BodyInferenceConfig,BodyInferenceAnalyzer,BodyInferenceRenderer
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceSpectrum,ReferenceBandSchema,canonical
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer
read=dimensions.read
SOURCES=('iowa','tinysol')


def archive(out):
    files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    return {name:sha256(data).hexdigest() for name,data in files.items()}


def finish(out,name='complete.json'):
    save(out/name,{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name not in (name,'source.zip')})


def verify(out,name='complete.json'):
    for path,value in read(out/name).items():
        if digest(out/path)!=value:raise ValueError('Artifact changed: '+path)


def prepare(matched_path,pairs_path,out):
    if out.exists():raise ValueError('Preserve preparation attempts')
    matched.audit(matched_path);mp=matched.protocol(matched_path,False);parent=Path(mp['parent']);base=read(parent/'protocol.json')
    rows={r['key']:r for r in read(parent/'samples.json')['rows']};controls=matched.control_data(matched_path)
    pairs=[v for v in read(pairs_path/'protocol.json')['pairs'] if v['family']=='violin' and v['pitch']<=76]
    verify(pairs_path);out.mkdir(parents=True);code=archive(out)
    service=get_injector(BodyInferenceConfig()).inject(BodyInferenceAnalyzer);bands=service.spectra.bands
    probe=matched.MatchedProbe(controls);model=matched.source.SourceResponseModel.parse(canonical_json(mp['candidates']['violin'][0]))
    records=[];training_spectra=[];input_pins={str(path.resolve()):digest(path) for path in (matched_path/'complete.json',matched_path/'controls-complete.json',parent/'samples.json',pairs_path/'protocol.json',pairs_path/'complete.json')}
    for index,pair in enumerate(pairs):
        arrays={};anchors=[];ranges=[];statuses=[];pair_rows=[]
        for source in SOURCES:
            row=rows[pair[source]];pair_rows.append(row);raw,meta=matched.source.load(row['source'],base['inventory'][row['key']])
            if meta['onset_frame']!=row['preprocessing']['onset_frame']:raise ValueError('Onset changed')
            native,d,_=probe.outputs(row,model);flat,_,_=probe.outputs(row,model,False)
            if index==0 and source=='iowa':
                repeat,_,_=probe.outputs(row,model);np.testing.assert_array_equal(native['pitched'],repeat['pitched']);np.testing.assert_array_equal(native['out'],repeat['out'])
            arrays['reference_'+source]=raw;arrays['drive_'+source]=native['pitched']*d.level.as_dsp_float();arrays['flat_'+source]=flat['pitched']*d.level.as_dsp_float();arrays['incumbent_'+source]=native['out']
            arrays['power_'+source]=service.spectra.mean_spectrum(raw)
            f=row['preprocessing']['f0'];data=controls[row['key']];track=np.array(data['tracking']['track_hz']);time=np.array(data['tracking']['times_seconds']);accepted=track[(track>0)&(time>=.2)&(time<=.9)]
            values=np.r_[f,row['preprocessing']['pitch_windows'],accepted];anchors.append(f);ranges.append([float(values.min()),float(values.max())])
            statuses.append(data['observation']['notes'][0]['evidence']['pitch']['status'])
            item=base['inventory'][row['key']];input_pins[item['path']]=item['sha256']
            c=read(matched_path/'controls-complete.json')['index'][row['key']];input_pins[str((matched_path/c['path']).resolve())]=c['sha256']
            if row['source']['role']=='train':training_spectra.append(bands.energy.analyze_samples(raw,sample_rate=24000))
        roles=[r['source']['role'] for r in pair_rows]
        if len(set(roles))!=1:raise ValueError('Pair role disagreement')
        evidence,masks=service.reference_pair([arrays['power_'+s] for s in SOURCES],anchors,ranges)
        for source,mask in zip(SOURCES,masks):arrays['mask_'+source]=mask
        np.savez_compressed(out/f'pair-{index:03d}.npz',**arrays)
        records.append(dict(index=index,**pair,role=roles[0],pitchStatuses=statuses,rows=[{k:r[k] for k in ('key','source','preprocessing','pitchCorrectionSemitones')} for r in pair_rows],evidence=evidence))
    if probe.calls>110:raise ValueError('Native preparation budget exceeded')
    first=ReferenceSpectrum.from_analysis(training_spectra[0]);aggregate=np.mean([a.mean_power_spectrum/a.mean_power_spectrum.sum() for a in training_spectra],axis=0)
    schema=bands.fit_spectrum(ReferenceSpectrum(aggregate,first.protocol_json,sha256(aggregate.astype('<f8').tobytes()).hexdigest(),canonical(dict(scope='Equal-weight training-reference normalized PSD, both sources')),window_frames=2048));save(out/'schema.json',schema.to_json())
    counts={role:dict(pairs=sum(r['role']==role for r in records),eligible=sum(r['role']==role and r['evidence']['eligible'] for r in records),eligiblePitches=sorted({r['pitch'] for r in records if r['role']==role and r['evidence']['eligible']})) for role in ('train','development','evaluation')}
    save(out/'preparation.json',dict(records=records,counts=counts,sourceModel=mp['candidates']['violin'][0],inputs=input_pins,code=code,archiveHash=digest(out/'source.zip'),nativeRenders=probe.calls,licensing=base['licensing'],limits=base['limits'],
        eligibility='Violin exact pitch/string/ff/unprocessed pairs, pitch<=76. Atleast2nonoverlapping harmonics fully30..900Hz, each>=1%inbandpower inBOTHreferences. Allpairsretaineddiagnostically. ReferenceonlyjointF0spread+2FFTbinmargin;8192FFT. No model-derived exclusions.',
        preparation='Same common source law for both recording sets. Frozen supported per-reference pitch/AM controls; output only pitched excitation feeds physical body. Existing native body/bite excluded from drive. Model/display paths retain tracked/fallback provenance.'))
    finish(out);print('Prepared cohort',counts,'native renders',probe.calls,flush=True)


def candidates():
    seed=dict(length=.355,width=.18,top=.0034,back=.0042,depth=.03)
    rows=[dict(label='nominal',length=.355,width=.16,top=.0028,back=.0035,depth=.03),dict(label='previous-boundary',**seed)]
    for name,values in dict(width=[.16,.19,.20],top=[.0028,.0037,.004],back=[.0035,.0046,.005],depth=[.028,.032,.034],length=[.34,.37]).items():
        for value in values:rows.append(dict(**{**seed,name:value},label=f'{name}-{value}'))
    rows.extend([dict(length=.355,width=.19,top=.0037,back=.0046,depth=.032,label='upper-corner-1'),dict(length=.37,width=.20,top=.004,back=.005,depth=.034,label='upper-corner-2')])
    return [dict(id=i,**r) for i,r in enumerate(rows)]


def register(prepared,geometry,out):
    if out.exists():raise ValueError('Preserve study attempts')
    verify(prepared);dimensions.prior.audit(geometry);prep=read(prepared/'preparation.json')
    if prep['counts']['train']['eligible']<2:raise ValueError('Insufficient informative training pairs')
    out.mkdir(parents=True);code=archive(out)
    save(out/'protocol.json',dict(prepared=str(prepared.resolve()),geometry=str(geometry.resolve()),inputs={str(p.resolve()):digest(p) for p in (prepared/'complete.json',geometry/'protocol.json',geometry/'complete.json')},code=code,archiveHash=digest(out/'source.zip'),candidates=candidates(),
        objective='source-inference-envelope-v1: equal eligible pairs, equal4fixedreceivers, Hellinger squared of reference-defined30..900Hz harmonic powers+residual, normalized within band. Same masks and metric for real-real benchmark. IndependentIowa/TinySOL andpooled selections; allfreeze beforedevelopment. PrimaryfinePSDreports remain reference-percentiles, fullDCNyquist.',
        calibration='AFTER shape selection: one positive scalar per target recording source and selected geometry, sqrt(sum training reference band power / meanreceiver sum training raw physical band power), using alltrainingpairs. Bound[.01,100], report ideal/used/bound status. No pernote/direction gain or EQ. Cross-transfer withtarget calibration andunchangedoriginal-sourcegain separately. ReferenceTiny-to-Iowa recording scalar fromsame aggregate trainingbandpowers, samebounds, raw andcalibratedpairedreports retained.',
        gate='Every candidate12/16reduction<=5%,1.8/1.35mmmesh<=10%,16/64patch<=5% over30..900Hz. Record failures; nominal must pass. No automatic range expansion. Atmost18bodies,36meshes (reusedtopplates),3888one-second observer renders percompletebank; preparation<=110native renders.',
        signal='ONLY physical radiation, no inheritedbody or audible dry output. Source law fixed. Mean four microphone scenarios, not favorable-angle selection. Auditions apply same700Hzlowpass toreference andoutputs. Outside900Hz diagnostic extrapolation only.',
        limitations=[*prep['limits'],'Finite18hypothesis bank, not identification offivegeometric parameters. Expanded widths/uniformthicknesses are stress tests of effectiveflatrectangle, not measured instrument dimensions.','Recording-source labels are not verified performer/specimen identity. Previously examined nontraining pitches are development evidence, not fresh validation.','Real-real benchmark includes unresolved performance and recording differences. No historical43.33threshold, no automatic acceptance or instrument promotion.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def protocol(out):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    for name,value in p['inputs'].items():
        if digest(Path(name))!=value:raise ValueError('Input changed '+name)
    root=Path(__file__).resolve().parents[1]
    for name,value in p['code'].items():
        if digest(root/name)!=value:raise ValueError('Live source changed '+name)
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Source archive changed')
    prepared=Path(p['prepared']);verify(prepared);prep=read(prepared/'preparation.json')
    if digest(prepared/'source.zip')!=prep['archiveHash']:raise ValueError('Preparation archive changed')
    for name,value in prep['inputs'].items():
        if digest(Path(name))!=value:raise ValueError('Corpus/control changed '+name)
    return p,prep


def compile_bank(out):
    p,prep=protocol(out);gp=read(Path(p['geometry'])/'protocol.json')
    if (out/'mechanics-started.json').exists():raise ValueError('Preserve mechanics attempt')
    save(out/'mechanics-started.json',dict(protocolHash=digest(out/'protocol.json')));cases=[];cache={};hz=np.geomspace(30,900,240)
    for g in sorted(p['candidates'],key=dimensions.key):
        key=dimensions.key(g)
        degrees=(int(np.ceil(g['length']/.00135))+1)*(int(np.ceil(g['width']/.00135))+1)*3
        if degrees>120000:
            cases.append(dict(id=g['id'],passed=False,reason='Existing fine-mesh DOF budget exceeded; no mesh coarsening or limit increase',requiredDegreesOfFreedom=degrees,limit=120000))
            print('Mechanics excluded',g['label'],cases[-1],flush=True);continue
        if key not in cache:
            system,low=dimensions.plate_data(gp,g,.0018,12);high=get_injector(dimensions.DimensionsConfig()).inject(dimensions.SpatialReducer).reduce(system,16);fine,ref=dimensions.plate_data(gp,g,.00135,16)
            cache={key:(system,low,high,fine,ref)}
        system,low,high,fine,ref=cache[key]
        a=dimensions.create_body(gp,g,system,low);b=dimensions.create_body(gp,g,system,high);c=dimensions.create_body(gp,g,fine,ref);d=dimensions.create_body(gp,g,fine,ref,8)
        reduction=dimensions.relative(a.regional_transfer(hz),b.regional_transfer(hz));mesh=max(dimensions.relative(b.regional_transfer(hz),c.regional_transfer(hz)),*[dimensions.relative(b.transfer(hz,r),c.transfer(hz,r)) for r in dimensions.RECEIVERS[1:]])
        patch=max(dimensions.relative(c.transfer(hz,r),d.transfer(hz,r)) for r in dimensions.RECEIVERS[1:]);passed=bool(reduction<=.05 and mesh<=.1 and patch<=.05)
        save(out/f"body-{g['id']:03d}.json",dimensions.body_payload(c));cases.append(dict(id=g['id'],reduction=reduction,mesh=mesh,patch=patch,passed=passed,states=len(c.filters)))
        print('Mechanics',g['label'],cases[-1],flush=True)
    save(out/'mechanics.json',dict(cases=cases))
    if not next(r['passed'] for r in cases if r['id']==0):raise ValueError('Nominal mechanics failed')
    save(out/'mechanics-complete.json',{f.name:digest(f) for f in out.iterdir() if f.name.startswith('body-') or f.name=='mechanics.json'})


def score_phase(out,training):
    p,prep=protocol(out);verify(out,'mechanics-complete.json');prepared=Path(p['prepared'])
    service=get_injector(BodyInferenceConfig()).inject(BodyInferenceAnalyzer);renderer=get_injector(BodyInferenceConfig()).inject(BodyInferenceRenderer)
    records=[r for r in prep['records'] if (r['role']=='train')==training];count=len(prep['records']);shape=(len(p['candidates']),count,2,4)
    losses=np.full(shape,np.nan);powers=np.full(shape,np.nan);peaks=np.full(shape,np.nan)
    valid={r['id'] for r in read(out/'mechanics.json')['cases'] if r['passed']}
    data={r['index']:np.load(prepared/f"pair-{r['index']:03d}.npz") for r in records}
    for g in p['candidates']:
        if g['id'] not in valid:continue
        body=dimensions.parse_body(read(out/f"body-{g['id']:03d}.json"));kernel=renderer.kernel(body,dimensions.RECEIVERS[1:])
        for r in records:
            i=r['index'];arrays=data[i]
            for s,source in enumerate(SOURCES):
                waves=renderer.render(arrays['drive_'+source],kernel);reference=np.array(r['evidence']['referenceVectors'][s]);mask=arrays['mask_'+source]
                for d,wave in enumerate(waves):
                    vector,power=service.vector(service.spectra.mean_spectrum(wave),mask)
                    losses[g['id'],i,s,d]=service.loss(reference,vector);powers[g['id'],i,s,d]=power;peaks[g['id'],i,s,d]=np.max(abs(wave))
        print('Scored',('training' if training else 'nontraining'),g['label'],flush=True)
    for arrays in data.values():arrays.close()
    return dict(loss=losses,power=powers,peak=peaks)


def fit(out):
    p,prep=protocol(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve fit attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')));scores=score_phase(out,True);np.savez_compressed(out/'training.npz',**scores)
    ids=[r['index'] for r in prep['records'] if r['role']=='train' and r['evidence']['eligible']];all_train=[r for r in prep['records'] if r['role']=='train']
    valid=sorted(r['id'] for r in read(out/'mechanics.json')['cases'] if r['passed']);selections={}
    for label,src in (('iowa',[0]),('tinysol',[1]),('pooled',[0,1])):
        values={g:float(scores['loss'][g,ids][:,src,:].mean()) for g in valid};winner=min(valid,key=lambda g:(values[g],g))
        selections[label]=dict(geometry=winner,loss=values[winner],scores=values)
    gains={}
    for g in sorted({r['geometry'] for r in selections.values()}):
        gains[str(g)]={}
        for s,source in enumerate(SOURCES):
            observed=sum(r['evidence']['referenceBandPowers'][s] for r in all_train);predicted=sum(float(scores['power'][g,r['index'],s].mean()) for r in all_train)
            if predicted<=1e-30:raise ValueError('Silent calibration')
            ideal=float(np.sqrt(observed/predicted));gain=float(np.clip(ideal,.01,100.));gains[str(g)][source]=dict(ideal=ideal,used=gain,bounded=ideal!=gain)
    reference_ideal=float(np.sqrt(sum(r['evidence']['referenceBandPowers'][0] for r in all_train)/sum(r['evidence']['referenceBandPowers'][1] for r in all_train)))
    reference_gain=dict(ideal=reference_ideal,used=float(np.clip(reference_ideal,.01,100.)),direction='TinySOL to Iowa, training-only aggregate in-band recording-level calibration')
    save(out/'frozen.json',dict(selections=selections,gains=gains,referenceGain=reference_gain,eligibleTrainPairs=ids));save(out/'fit-complete.json',{n:digest(out/n) for n in ('training.npz','frozen.json')})
    print('Frozen source fits',selections,'calibrations',gains,flush=True)


def evaluate(out):
    p,prep=protocol(out);verify(out,'fit-complete.json')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json',dict(fitHash=digest(out/'fit-complete.json')))
    scores=score_phase(out,False);np.savez_compressed(out/'nontraining.npz',**scores);frozen=read(out/'frozen.json');summary={}
    service=get_injector(BodyInferenceConfig()).inject(BodyInferenceAnalyzer);controls={}
    for r in prep['records']:
        arrays=np.load(Path(p['prepared'])/f"pair-{r['index']:03d}.npz");arms={}
        for s,source in enumerate(SOURCES):
            arms[source]={}
            for name,prefix in (('dry','drive'),('incumbent','incumbent'),('flatDry','flat')):
                vector,power=service.vector(service.spectra.mean_spectrum(arrays[prefix+'_'+source]),arrays['mask_'+source])
                arms[source][name]=dict(loss=service.loss(np.array(r['evidence']['referenceVectors'][s]),vector),vector=None if vector is None else vector.tolist(),power=power)
        controls[str(r['index'])]=arms;arrays.close()
    for label,role in (('training','train'),('nontraining',None)):
        records=[r for r in prep['records'] if ((r['role']=='train') if role else (r['role']!='train')) and r['evidence']['eligible']];ids=[r['index'] for r in records]
        if not ids:raise ValueError('No informative nontraining pairs')
        array=np.load(out/('training.npz' if role else 'nontraining.npz'))['loss'];benchmark=100*np.sqrt(np.mean([r['evidence']['referenceLoss'] for r in records]))
        per_pair=[dict(pair=r['index'],pitch=r['pitch'],realReferenceDistance=float(100*np.sqrt(r['evidence']['referenceLoss'])),physical={source:float(100*np.sqrt(array[frozen['selections'][source]['geometry'],r['index'],s].mean())) for s,source in enumerate(SOURCES)},dry={source:float(100*np.sqrt(controls[str(r['index'])][source]['dry']['loss'])) for source in SOURCES}) for r in records]
        summary[label]=dict(pairs=len(ids),pitches=sorted({r['pitch'] for r in records}),realReferenceDistance=float(benchmark),fits={name:{source:float(100*np.sqrt(array[v['geometry'],ids,s,:].mean())) for s,source in enumerate(SOURCES)} for name,v in frozen['selections'].items()},controls={source:{name:float(100*np.sqrt(np.mean([controls[str(i)][source][name]['loss'] for i in ids]))) for name in ('dry','incumbent','flatDry')} for source in SOURCES},perPair=per_pair)
    save(out/'control-objectives.json',controls);save(out/'cohort.json',dict(counts=prep['counts'],records=prep['records']))
    save(out/'evaluation.json',dict(summary=summary,qualification='Same paired harmonic-envelope support andmetric; reference-relative target-conditioned models versus differing real performances. Benchmark is descriptive, not universalfloor or independent physicalvalidation. All nontrainingmaterial previouslyexamined.'))
    save(out/'evaluation-complete.json',{n:digest(out/n) for n in ('nontraining.npz','evaluation.json','control-objectives.json','cohort.json')});print(summary,flush=True)


def deliver(out):
    import soundfile as sf
    p,prep=protocol(out);verify(out,'fit-complete.json');verify(out,'evaluation-complete.json')
    if (out/'delivery-started.json').exists():raise ValueError('Preserve delivery attempt')
    save(out/'delivery-started.json',dict(evaluationHash=digest(out/'evaluation-complete.json')))
    frozen=read(out/'frozen.json');prepared=Path(p['prepared']);inj=get_injector(BodyInferenceConfig());renderer=inj.inject(BodyInferenceRenderer);service=inj.inject(BodyInferenceAnalyzer);bands=service.spectra.bands
    timbre=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer);schema=ReferenceBandSchema.parse(read(prepared/'schema.json'))
    models={g:dimensions.parse_body(read(out/f'body-{g:03d}.json')) for g in {r['geometry'] for r in frozen['selections'].values()}};kernels={g:renderer.kernel(b,dimensions.RECEIVERS[1:]) for g,b in models.items()}
    waves={};proofs={};maximum=1.;references={}
    for r in prep['records']:
        arrays=np.load(prepared/f"pair-{r['index']:03d}.npz")
        for s,source in enumerate(SOURCES):
            own=frozen['selections'][source]['geometry'];other_source=SOURCES[1-s];other=frozen['selections'][other_source]['geometry'];pooled=frozen['selections']['pooled']['geometry'];key=f"{r['index']:03d}-{source}"
            gains=lambda g,target: frozen['gains'][str(g)][target]['used']
            raw=renderer.render(arrays['drive_'+source],kernels[own]);cross=renderer.render(arrays['drive_'+source],kernels[other]);joint=renderer.render(arrays['drive_'+source],kernels[pooled])
            record={'reference':arrays['reference_'+source].copy(),'incumbent':arrays['incumbent_'+source].copy(),'dry':arrays['drive_'+source].copy(),'uncalibrated':raw[0],
                'matched':raw[0]*gains(own,source),'cross-target-gain':cross[0]*gains(other,source),'cross-original-gain':cross[0]*gains(other,other_source),'pooled':joint[0]*gains(pooled,source),
                'flat':renderer.render(arrays['flat_'+source],kernels[own])[0]*gains(own,source)}
            if own not in proofs:
                check=np.array(models[own].render_many(arrays['drive_'+source],dimensions.RECEIVERS[1:]));error=float(np.max(abs(check-raw)));direct=models[own].direct_render(arrays['drive_'+source],dimensions.RECEIVERS[1]);direct_error=float(np.max(abs(direct-raw[0])))
                if max(error,direct_error)>1e-10:raise ValueError('Physical cache/direct parity failed')
                proofs[own]=dict(cacheError=error,directError=direct_error)
            maximum=max(maximum,max(float(np.max(abs(v))) for v in record.values()),float(np.max(abs(record['reference'])))*frozen['referenceGain']['used'] if source=='tinysol' else 0.);waves[key]=record
        arrays.close()
    headroom=.9/maximum;diagnostics=[];auditions=sorted([r for r in prep['records'] if r['role']!='train'],key=lambda r:(r['pitch'],r['string']));auditions=[auditions[i]['index'] for i in (0,len(auditions)//2,len(auditions)-1)]
    assembler=dimensions.BodyAssembler(dimensions.AssemblyOptions());orders=[];reference_diagnostics=[]
    listen_names=['reference','incumbent','matched','cross-target-gain','flat']
    listening={key:{name:assembler.low(record[name],'aligned-fir') for name in listen_names} for key,record in waves.items() if int(key.split('-')[0]) in auditions}
    listening_headroom=min(1.,.9/max(float(np.max(abs(wave))) for record in listening.values() for wave in record.values()))
    for r in prep['records']:
        a=waves[f"{r['index']:03d}-iowa"]['reference']*headroom;b=waves[f"{r['index']:03d}-tinysol"]['reference']*headroom
        reference_diagnostics.append(dict(pair=r['index'],role=r['role'],raw=bands.compare_samples(a,b,sample_rate=24000,schema=schema),trainingLevelCalibrated=bands.compare_samples(a,b*frozen['referenceGain']['used'],sample_rate=24000,schema=schema),qualification='Same onset support and spectral protocol; distinct real performances, not waveform-retuned or identically performed. Recording calibration fixed on training pairs.'))
        for s,source in enumerate(SOURCES):
            key=f"{r['index']:03d}-{source}";audio={name:x*headroom for name,x in waves[key].items()};ref=audio['reference'];values={}
            for name,wave in audio.items():
                if name=='reference':continue
                values[name]=timbre.compare(ref,wave,sample_rate=24000,fundamental_hz=r['evidence']['anchors'][s],partial_ratios=tuple(range(1,9)),reference_band_schema=schema,anchor_source='Frozen reference note F0; fixed bands do not track instantaneous pitch; same frozen pitch/AM controls for physical candidates')
            diagnostics.append(dict(pair=r['index'],source=source,role=r['role'],eligible=r['evidence']['eligible'],diagnostics=values))
            if r['index'] in auditions:
                names=listen_names;order=[]
                for name in names:
                    file=f'{key}-{name}-low700.wav';y=listening[key][name]*listening_headroom;sf.write(out/file,y,24000,subtype='FLOAT');order.append(file)
                sf.write(out/f'{key}-comparison.wav',np.concatenate([np.r_[listening[key][n]*listening_headroom,np.zeros(6000)] for n in names]),24000,subtype='FLOAT');orders.append(dict(pair=r['index'],source=source,files=order))
    save(out/'diagnostics.json',dict(records=diagnostics,commonHeadroom=headroom,qualification='One common scale for all observations only to meet normalized-float analysis bounds; ratios/shape unchanged. Per-source training calibration reported separately. Full-band physical extrapolation outside900Hz is not validated. No true release/T60 inference from one-second clips.'))
    save(out/'reference-diagnostics.json',dict(records=reference_diagnostics,calibration=frozen['referenceGain'],commonHeadroom=headroom))
    save(out/'render-proofs.json',dict(proofs=proofs,listening=orders,analysisHeadroom=headroom,listeningHeadroom=listening_headroom,order=['reference','incumbent','physical-source-fit','other-source-geometry-target-gain','flat-physical'],listeningFilter='Identical aligned700Hz lowpass on all listening arms; common listening headroom calculated fromactualfiltered clips only. Isolated low-band study, not full-band violin audition.'))
    report(out);protocol(out);finish(out);audit(out)


def report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p,prep=protocol(out);frozen=read(out/'frozen.json');result=read(out/'evaluation.json');train=np.load(out/'training.npz')['loss'];valid=[r['id'] for r in read(out/'mechanics.json')['cases'] if r['passed']];ids=frozen['eligibleTrainPairs']
    fig,ax=plt.subplots(figsize=(14,6));x=np.arange(len(valid))
    for s,name in enumerate(SOURCES):ax.plot(x,[100*np.sqrt(train[g,ids,s].mean()) for g in valid],'o-',label=name)
    ax.set_xticks(x,[p['candidates'][g]['label'] for g in valid],rotation=50,ha='right');ax.set_ylabel('Training harmonic-envelope distance (0–100)');ax.set_title('Shared physics; separately fitted recording sources · physical radiation only');ax.legend();fig.tight_layout();fig.savefig(out/'source-boundaries.png',dpi=150);plt.close(fig)
    import html
    body='<!doctype html><meta charset="utf-8"><title>Luthier source inference</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px}img{width:100%}pre{white-space:pre-wrap}audio{width:100%}</style><h1>Source-separated physical body inference</h1><p>18 finite geometric hypotheses; no inherited body or dry output. Physical radiation checked only30–900Hz. Source identity is not verified performer/specimen identity. Previously examined nontraining notes, not fresh validation.</p><img src="source-boundaries.png"><h2>Frozen selections and comparable reference benchmark</h2><pre>'+html.escape(str(result['summary']))+'</pre><p><a href="frozen.json">Parameters and training calibrations</a> · <a href="mechanics.json">Numerical gates</a> · <a href="diagnostics.json">Percentile, attack and partial-band reports</a> · <a href="protocol.json">Protocol and limits</a></p><h2>Low-band auditions</h2><p>Each: reference → incumbent → physical source fit → other-source geometry with target recording gain → flat physical. Identical700Hzlowpass on all arms and one common headroom factor.</p>'
    for item in read(out/'render-proofs.json')['listening']:body+=f"<p>Pair{item['pair']} {item['source']}</p><audio controls src=\"{item['pair']:03d}-{item['source']}-comparison.wav\"></audio>"
    (out/'source-inference-report.html').write_text(body)


def audit(out):
    protocol(out);verify(out);print('Verified source inference',out,flush=True)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    command=sub.add_parser('prepare');command.add_argument('matched',type=Path);command.add_argument('pairs',type=Path);command.add_argument('out',type=Path)
    command=sub.add_parser('register');command.add_argument('prepared',type=Path);command.add_argument('geometry',type=Path);command.add_argument('out',type=Path)
    for name in ('compile','fit','evaluate','deliver','audit','run'):
        command=sub.add_parser(name);command.add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.command=='prepare':prepare(a.matched,a.pairs,a.out)
    elif a.command=='register':register(a.prepared,a.geometry,a.out)
    elif a.command=='compile':compile_bank(a.out)
    elif a.command=='run':
        compile_bank(a.out);fit(a.out);evaluate(a.out);deliver(a.out)
    elif a.command=='fit':fit(a.out)
    elif a.command=='evaluate':evaluate(a.out)
    elif a.command=='deliver':deliver(a.out)
    else:audit(a.out)


if __name__=='__main__':main()
