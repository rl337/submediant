"""Separate-source broad excitation/body screens and crossed confirmation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from itertools import product
import multiprocessing
import resource
import time
import numpy as np
from pyiv import get_injector
from scripts import luthier_dimensions_study as dimensions
from scripts import luthier_source_inference_study as prior
from scripts import bowed_matched_analysis as matched
from scripts.urmp_phrase_study import save as write_json, digest
from submediant.bowed_source_response import SourceResponseModel
from submediant.instrument_description import canonical_json
from submediant.luthier_broad_search import BroadSearchConfig, BroadSearch
from submediant.luthier_source_inference import BodyInferenceAnalyzer, BodyInferenceRenderer
from submediant.luthier_spatial_body import SpatialSnapshot, SpatialBodyCompiler, patch_ports, SpatialReducer
from submediant.luthier_body_assembly import RadiationSnapshot
from submediant.reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandSchema
from submediant.instrument_timbre import InstrumentTimbreAnalyzer, TimbreAnalysisConfig

read = dimensions.read
SOURCES = ('iowa', 'tinysol')

def save(path,value):
    temporary=path.with_name(path.name+'.tmp')
    write_json(temporary,value);temporary.replace(path)

def seal(path, out, extra=None):
    save(path.with_suffix('.seal.json'),dict(protocolHash=digest(out/'protocol.json'),resultHash=digest(path),
        dependencies={str(Path(p).resolve()):digest(Path(p)) for p in (extra or [])}))

def verified(path, out):
    if not path.exists():return False
    marker=read(path.with_suffix('.seal.json'))
    if marker['protocolHash']!=digest(out/'protocol.json') or marker['resultHash']!=digest(path):raise ValueError('Changed shard: '+str(path))
    for name,value in marker['dependencies'].items():
        if digest(Path(name))!=value:raise ValueError('Changed shard dependency: '+name)
    return True

def register(prepared, bodies, controls, out):
    if out.exists(): raise ValueError('Choose a new study directory')
    prior.verify(prepared); prior.verify(bodies); matched.audit(controls)
    prep = read(prepared/'preparation.json')
    service = get_injector(BroadSearchConfig()).inject(BroadSearch)
    models = service.excitation(SourceResponseModel.parse(canonical_json(prep['sourceModel'])))
    inputs = {str((folder/name).resolve()):digest(folder/name) for folder, names in (
        (prepared, ('complete.json','preparation.json','schema.json')),
        (bodies, ('complete.json','protocol.json','body-000.json')),
        (controls, ('complete.json','controls-complete.json'))) for name in names}
    out.mkdir(parents=True)
    code = prior.archive(out)
    save(out/'protocol.json', dict(version='broad-source-mechanisms-v1', prepared=str(prepared.resolve()),
        bodies=str(bodies.resolve()), controls=str(controls.resolve()), inputs=inputs, code=code,
        archiveHash=digest(out/'source.zip'), excitation=[m.payload() for m in models],
        geometries=service.geometries(), bodyVariants=service.bodies(),
        objective='Equal-pitch then equal-string, equal four receiver mean squared Hellinger; frozen reference-only 30–900Hz harmonic masks plus residual; eligible train pairs only. Separate Iowa/TinySOL and pooled selections. Full-range percentile reporting is diagnostic.',
        selection='Four best then maximin parameter diversity within +0.05 squared loss, at most8 per source/pooled. Include exact baseline. Cross union shortlists; freeze cross winners before nontraining. No held-out reselection.',
        sensitivity='Training-only local finite differences. Source-only baseline uses centered5%range steps limited tohalf distance toboundary; joint audit uses5%range endpoints clipped atbounds. Baseline and frozen cross winners:4excitation plus back thickness/ribdepth/poststiffness/damping. Top length/width/thickness remain discrete structural alternatives. SVD on sqrt-harmonic-share features, columns scaled by full ranges; relative rank threshold1e-3 descriptive not confidence.',
        levels='No recording gain fitted in this study. Raw percentile powers and magnitude errors uncalibrated; normalization used only for declared shape objective. Shared PCM headroom is not relative gain fitting.',
        gates='Every body:12/16reduction<=.05,1.8/1.35mmmesh<=.10,16/64patch<=.05 over30–900Hz. Additional nominal1800/3600Hz checks report-only, not radiation-physics validation.',
        scope='27 previously exposed paired violin ff recordings; no fresh validation. Four informative training pitch pairs. String dependence via stopped-length laws, not independent fitted per-string coefficients.',
        limits=prep['limits']+['Flat cut rectangular top, one back mode, point-volume freefield radiation. No solved bow friction, arching, bridge mobility or room/microphone response. Dataset is not verified specimen identity.',
            'No per-note geometry, free EQ or output dry/inherited-body branch. Unknown dimensions remain effective hypotheses. No promotion.'],
        licensing=prep['licensing'], workers=4,
        contactLaw='scale_position/scale_width multiply the open-string fraction by 2**((notePitch-openStringPitch)/12); open strings G3/D4/A4/E5. Fixed physical distance under ideal inverse-length pitch law, not measured speaking lengths. No clamping.',
        budget=dict(excitationCandidates=len(models), bodyCandidates=2025, mechanicalGroups=9,
                    maximumDriveCacheBytes=500000000, maximumArtifactsBytes=4000000000,
                    maximumCrossCombinations=625, maximumNativeRenders=5000)))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    for name in ('excitation','body','cross','drives'): (out/name).mkdir()
    print('Registered',len(models),'excitation candidates and2025body candidates',flush=True)

def protocol(out):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']: raise ValueError('Protocol changed')
    for name, expected in p['inputs'].items():
        if digest(Path(name))!=expected: raise ValueError('Input changed: '+name)
    root=Path(__file__).resolve().parents[1]
    for name, expected in p['code'].items():
        if digest(root/name)!=expected: raise ValueError('Live code changed: '+name)
    return p

def context(out, training=True):
    p=protocol(out); prep=read(Path(p['prepared'])/'preparation.json')
    rows=[r for r in prep['records'] if r['evidence']['eligible'] and (r['role']=='train')==training]
    inj=get_injector(BroadSearchConfig()); analyzer=inj.inject(BodyInferenceAnalyzer); renderer=inj.inject(BodyInferenceRenderer)
    arrays={}
    manifest=read(Path(p['prepared'])/'complete.json')
    for row in rows:
        name=f"pair-{row['index']:03d}.npz";path=Path(p['prepared'])/name
        if digest(path)!=manifest[name]:raise ValueError('Prepared arrays changed')
        with np.load(path) as a: arrays[row['index']]={k:a[k].copy() for k in a.files}
    return p, rows, arrays, analyzer, renderer

def score(body, rows, arrays, analyzer, renderer, drives=None):
    kernel=renderer.kernel(body,dimensions.RECEIVERS[1:]); losses=np.empty((len(rows),2))
    for j,r in enumerate(rows):
        for s,source in enumerate(SOURCES):
            a=arrays[r['index']]; drive=a['drive_'+source] if drives is None else drives[f"{r['index']}-{source}"]
            waves=renderer.render(drive,kernel)
            losses[j,s]=np.mean([analyzer.loss(np.array(r['evidence']['referenceVectors'][s]),
                analyzer.vector(analyzer.spectra.mean_spectrum(w),a['mask_'+source])[0]) for w in waves])
    return losses

def excitation_task(task):
    out,i=task; out=Path(out); p,rows,arrays,analyzer,renderer=context(out)
    path=out/'excitation'/f'{i:04d}.json'
    if verified(path,out): return i
    start=time.monotonic(); model=SourceResponseModel.parse(canonical_json(p['excitation'][i]))
    probe=matched.MatchedProbe(matched.control_data(Path(p['controls']))); drives={}
    for r in rows:
        for source,row in zip(SOURCES,r['rows']):
            native,d,_=probe.outputs(row,model); drive=native['pitched']*d.level.as_dsp_float()
            if i==0: np.testing.assert_allclose(drive,arrays[r['index']]['drive_'+source],rtol=0,atol=1e-14)
            drives[f"{r['index']}-{source}"]=drive
    body=dimensions.parse_body(read(Path(p['bodies'])/'body-000.json'))
    losses=score(body,rows,arrays,analyzer,renderer,drives)
    np.savez_compressed(out/'drives'/f'{i:04d}.npz',**drives)
    save(path,dict(id=i,pairs=[r['index'] for r in rows],loss=losses.tolist(),nativeRenders=probe.calls,
        seconds=time.monotonic()-start,driveHash=digest(out/'drives'/f'{i:04d}.npz')))
    seal(path,out,[out/'drives'/f'{i:04d}.npz'])
    return i

def compile_body(gp,g,variant,system,reduced,divisions,patches):
    old=RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    conductance=1/(1/old.conductance+(g['top']-old.plate.thickness_m)/gp['area'])
    options=replace(old.options,rib_depth_m=variant['depth'],post_stiffness_n_m=variant['post'],damping_ratio=variant['damping'])
    snap=SpatialSnapshot(system.options,options,conductance,tuple(map(tuple,reduced.stiffness)),tuple(map(tuple,reduced.projected_ports)))
    ports,xy=patches
    compiler=get_injector(dimensions.DimensionsConfig(variant['back'])).inject(SpatialBodyCompiler)
    return compiler.compile(snap,ports,xy,divisions)

def errors(a,b,hz):
    ar=a.regional_transfer(hz);br=b.regional_transfer(hz)
    if ar.shape!=br.shape: ar=BroadSearch.regional_sums(ar);br=BroadSearch.regional_sums(br)
    return max(dimensions.relative(ar,br),
               *[dimensions.relative(a.transfer(hz,r),b.transfer(hz,r)) for r in dimensions.RECEIVERS[1:]])

def body_task(task):
    out,gi=task; out=Path(out); p,rows,arrays,analyzer,renderer=context(out)
    folder=out/'body'/f'{gi:02d}'; folder.mkdir(exist_ok=True)
    if (folder/'complete.json').exists(): prior.verify(folder); return gi
    start=time.monotonic(); parent=read(Path(p['bodies'])/'protocol.json'); gp=read(Path(parent['geometry'])/'protocol.json'); g=p['geometries'][gi]
    system,low=dimensions.plate_data(gp,g,.0018,12)
    high=get_injector(dimensions.DimensionsConfig()).inject(SpatialReducer).reduce(system,16)
    fine,ref=dimensions.plate_data(gp,g,.00135,16)
    prepared_patches=[patch_ports(s,r.basis,n) for s,r,n in ((system,low,4),(system,high,4),(fine,ref,4),(fine,ref,8))]
    hz=np.geomspace(30,900,240); index=[]
    for v in p['bodyVariants']:
        path=folder/f"{v['id']:03d}.json"
        if verified(path,out): index.append(read(path)); continue
        a=compile_body(gp,g,v,system,low,4,prepared_patches[0]); b=compile_body(gp,g,v,system,high,4,prepared_patches[1])
        c=compile_body(gp,g,v,fine,ref,4,prepared_patches[2]); d=compile_body(gp,g,v,fine,ref,8,prepared_patches[3])
        reduction=errors(a,b,hz); mesh=errors(b,c,hz); patch=errors(c,d,hz)
        passed=reduction<=.05 and mesh<=.1 and patch<=.05
        item=dict(id=f'{gi:02d}-{v["id"]:03d}',geometry=gi,variant=v['id'],passed=passed,reduction=reduction,mesh=mesh,patch=patch)
        if passed:
            try:
                item['loss']=score(c,rows,arrays,analyzer,renderer).tolist()
                item['body']=dimensions.body_payload(c)
            except ValueError as exc:
                item['passed']=False; item['renderExclusion']=str(exc)
        if gi==0 and v['back']==.0035 and v['depth']==.03 and v['post']==60000 and v['damping']==.04:
            item['extendedNumericalDiagnostics']={str(stop):dict(reduction=errors(a,b,np.geomspace(30,stop,480)),mesh=errors(b,c,np.geomspace(30,stop,480)),patch=errors(c,d,np.geomspace(30,stop,480))) for stop in (1800,3600)}
        save(path,item);seal(path,out);index.append(item)
        if v['id']%25==0: print('Body group',gi,'variant',v['id'],'passed',passed,flush=True)
    save(folder/'resources.json',dict(seconds=time.monotonic()-start,maxRssBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,groups=1,pairs=[r['index'] for r in rows]))
    prior.finish(folder)
    return gi

def pool_tasks(function,tasks,workers):
    with ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        for i in pool.map(function,tasks): print(function.__name__,'completed',i,flush=True)

def tracks(out):
    p=protocol(out)
    # Pilot one sparse-solver worker before selecting concurrency.
    body_task((str(out),0))
    rss=read(out/'body'/'00'/'resources.json')['maxRssBytes']
    workers=max(1,min(p['workers'],int(64*1024**3/max(rss,1))))
    save(out/'resources.json',dict(pilotPeakRssBytes=rss,solverWorkers=workers,memoryBudgetBytes=64*1024**3))
    pool_tasks(body_task,[(str(out),i) for i in range(1,len(p['geometries']))],workers)
    pool_tasks(excitation_task,[(str(out),i) for i in range(len(p['excitation']))],p['workers'])
    sensitivity(out)
    freeze(out)

def sensitivity(out):
    path=out/'training-sensitivity.json'
    if verified(path,out): return
    p,rows,arrays,analyzer,renderer=context(out)
    probe=matched.MatchedProbe(matched.control_data(Path(p['controls'])))
    seed=SourceResponseModel.parse(canonical_json(p['excitation'][0]))
    body=dimensions.parse_body(read(Path(p['bodies'])/'body-000.json'));kernel=renderer.kernel(body,dimensions.RECEIVERS[1:])
    columns={s:[] for s in SOURCES};steps={}
    for name,lo,hi in (('bow_fraction',.04,.16),('contact_width',.002,.018),('rolloff',.5,2.),('damping',0.,.008)):
        center=getattr(seed,name);step=min(.05*(hi-lo),.5*(center-lo),.5*(hi-center))
        if step<=0: raise ValueError('Sensitivity center must be interior')
        steps[name]=step;vectors={s:[] for s in SOURCES}
        for sign in (-1,1):
            model=replace(seed,**{name:center+sign*step});features={s:[] for s in SOURCES}
            for r in rows:
                for source,row in zip(SOURCES,r['rows']):
                    native,d,_=probe.outputs(row,model)
                    for wave in renderer.render(native['pitched']*d.level.as_dsp_float(),kernel):
                        vector,_=analyzer.vector(analyzer.spectra.mean_spectrum(wave),arrays[r['index']]['mask_'+source])
                        if vector is None: raise ValueError('Silent sensitivity output')
                        features[source].extend(np.sqrt(vector))
            for source in SOURCES:vectors[source].append(np.array(features[source]))
        for source in SOURCES:columns[source].append((vectors[source][1]-vectors[source][0])*(hi-lo)/(2*step))
    reports={}
    for source in SOURCES:
        matrix=np.array(columns[source]).T;singular=np.linalg.svd(matrix,compute_uv=False);norm=np.linalg.norm(matrix,axis=0)
        cosine=matrix.T@matrix/np.maximum(np.outer(norm,norm),1e-30)
        reports[source]=dict(singularValues=singular.tolist(),relativeRankAtOnePerThousand=int(np.sum(singular>singular[0]*.001)),columnNorm=norm.tolist(),columnCosine=cosine.tolist())
    save(path,dict(parameterOrder=list(steps),steps=steps,reports=reports,nativeRenders=probe.calls,
        qualification='Local finite differences around common baseline, fixed nominal body and frozen performance. Derivatives scaled by full declared parameter ranges. Rank threshold is descriptive, not statistical identifiability; no fit or model selection.'))
    seal(path,out)

def freeze(out):
    p,rows,arrays,analyzer,renderer=context(out); service=get_injector(BroadSearchConfig()).inject(BroadSearch)
    if verified(out/'frozen-tracks.json',out): return
    ex=[read(out/'excitation'/f'{i:04d}.json') for i in range(len(p['excitation']))]
    bodies=[]
    for gi in range(len(p['geometries'])):
        prior.verify(out/'body'/f'{gi:02d}')
        bodies.extend(read(out/'body'/f'{gi:02d}'/f"{v['id']:03d}.json") for v in p['bodyVariants'])
    valid=[r for r in bodies if r['passed']]
    baseline=dimensions.parse_body(read(Path(p['bodies'])/'body-000.json'))
    valid.insert(0,dict(id='baseline',body=dimensions.body_payload(baseline),loss=score(baseline,rows,arrays,analyzer,renderer).tolist()))
    features_e=[[m[k] for k in ('bow_fraction','contact_width','rolloff','damping','scale_position','scale_width')] for m in p['excitation']]
    features_b=[[.355,.16,.0028,.0035,.03,60000,.04]]+[[*p['geometries'][r['geometry']].values(),*[p['bodyVariants'][r['variant']][k] for k in ('back','depth','post','damping')]] for r in valid[1:]]
    result=dict(trainingPairs=[r['index'] for r in rows],bodyPasses=len(valid)-1,bodyFailures=len(bodies)-len(valid)+1)
    for label,items,features in (('excitation',ex,features_e),('body',valid,features_b)):
        scores=service.score(np.array([r['loss'] for r in items]),[r['pitch'] for r in rows]); selections={}
        for source,values in (('iowa',scores[:,0]),('tinysol',scores[:,1]),('pooled',scores.mean(axis=1))):
            chosen=service.select(values,np.array(features,dtype=float)); selections[source]=dict(winner=items[chosen['winner']]['id'],shortlist=[items[j]['id'] for j in chosen['shortlist']],bestLoss=chosen['bestLoss'])
        result[label]=selections
    # Descriptive paired scaling-law sensitivity: same Sobol coordinates under
    # each law. This measures objective response, not parameter identification.
    evalues=np.array([r['loss'] for r in ex[1:]]).reshape(4,-1,len(rows),2)
    result['contactLawSensitivity']={str(law):dict(meanSquaredLossChangeBySource=(evalues[law]-evalues[0]).mean(axis=(0,1)).tolist(),
        rmsSquaredLossChangeBySource=np.sqrt(np.mean((evalues[law]-evalues[0])**2,axis=(0,1))).tolist()) for law in range(1,4)}
    result['bodyExclusionsByGeometry']={str(i):sum(not r['passed'] for r in bodies if r['geometry']==i) for i in range(len(p['geometries']))}
    result['bodyExclusionsByPost']={str(post):sum(not r['passed'] for r in bodies if p['bodyVariants'][r['variant']]['post']==post) for post in (0.,15000.,60000.,150000.,300000.)}
    result['bodyExclusionsByDamping']={str(d):sum(not r['passed'] for r in bodies if p['bodyVariants'][r['variant']]['damping']==d) for d in (.01,.025,.04,.08,.15)}
    chosen_b={r['winner'] for r in result['body'].values()}|{i for r in result['body'].values() for i in r['shortlist']}|{'baseline'}
    save(out/'selected-bodies.json',{r['id']:r['body'] for r in valid if r['id'] in chosen_b})
    save(out/'frozen-tracks.json',result)
    seal(out/'frozen-tracks.json',out,[out/'selected-bodies.json'])
    print('Frozen tracks',result,flush=True)

def cross_task(task):
    out,e=task;out=Path(out);p,rows,arrays,analyzer,renderer=context(out)
    path=out/'cross'/f'{e:04d}.json'
    if verified(path,out): return e
    ex=read(out/'excitation'/f'{e:04d}.json');drivepath=out/'drives'/f'{e:04d}.npz'
    if digest(drivepath)!=ex['driveHash']:raise ValueError('Drive changed')
    with np.load(drivepath) as d: drives={k:d[k] for k in d.files}
    bodies=read(out/'selected-bodies.json'); values=[]
    for b,payload in bodies.items():
        loss=score(dimensions.parse_body(payload),rows,arrays,analyzer,renderer,drives)
        values.append(dict(excitation=e,body=b,loss=loss.tolist()))
    save(path,values);seal(path,out,[out/'frozen-tracks.json',out/'selected-bodies.json',drivepath]);return e

def cross(out):
    p=protocol(out);frozen=read(out/'frozen-tracks.json');selected={0}|{i for r in frozen['excitation'].values() for i in r['shortlist']}
    if not verified(out/'frozen-tracks.json',out):raise ValueError('Tracks not frozen')
    if verified(out/'frozen-cross.json',out): return
    if len(selected)*len(read(out/'selected-bodies.json'))>p['budget']['maximumCrossCombinations']:raise ValueError('Cross budget exceeded')
    pool_tasks(cross_task,[(str(out),e) for e in sorted(selected)],p['workers'])
    rows=context(out)[1];items=[r for e in sorted(selected) for r in read(out/'cross'/f'{e:04d}.json')]
    service=get_injector(BroadSearchConfig()).inject(BroadSearch);scores=service.score(np.array([r['loss'] for r in items]),[r['pitch'] for r in rows])
    choices={}
    for source,values in (('iowa',scores[:,0]),('tinysol',scores[:,1]),('pooled',scores.mean(axis=1))):
        i=int(np.argmin(values));choices[source]=dict(excitation=items[i]['excitation'],body=items[i]['body'],trainingLoss=float(values[i]))
    save(out/'frozen-cross.json',dict(selections=choices,combinations=len(items)))
    seal(out/'frozen-cross.json',out,[out/'frozen-tracks.json',out/'selected-bodies.json'])
    print('Frozen cross',choices,flush=True)

def joint_sensitivity(out):
    path=out/'joint-sensitivity.json'
    if verified(path,out):return
    if not verified(out/'frozen-cross.json',out):raise ValueError('Freeze before sensitivity')
    p,rows,arrays,analyzer,renderer=context(out);frozen=read(out/'frozen-cross.json')['selections']
    parent=read(Path(p['bodies'])/'protocol.json');gp=read(Path(parent['geometry'])/'protocol.json')
    probe=matched.MatchedProbe(matched.control_data(Path(p['controls'])));cache={};reports={}
    arms={'baseline':dict(excitation=0,body='baseline'),**frozen}
    ranges=dict(bow_fraction=(.04,.16),contact_width=(.002,.018),rolloff=(.5,2.),damping=(0.,.008),
        back=(.0025,.005),depth=(.025,.035),post=(0.,300000.),body_damping=(.01,.15))
    def generate(model):
        values={}
        for r in rows:
            for source,row in zip(SOURCES,r['rows']):
                native,d,_=probe.outputs(row,model);values[f"{r['index']}-{source}"]=native['pitched']*d.level.as_dsp_float()
        return values
    def features(body,drives):
        kernel=renderer.kernel(body,dimensions.RECEIVERS[1:]);values={s:[] for s in SOURCES}
        for r in rows:
            for source in SOURCES:
                for wave in renderer.render(drives[f"{r['index']}-{source}"],kernel):
                    vector,_=analyzer.vector(analyzer.spectra.mean_spectrum(wave),arrays[r['index']]['mask_'+source])
                    if vector is None:raise ValueError('Silent sensitivity output')
                    values[source].extend(np.sqrt(vector))
        return {s:np.array(v) for s,v in values.items()}
    for label,arm in arms.items():
        if arm['body']=='baseline':gi=0;variant=dict(back=.0035,depth=.03,post=60000.,damping=.04)
        else:
            gi,vi=map(int,arm['body'].split('-'));variant=p['bodyVariants'][vi]
        g=p['geometries'][gi]
        if gi not in cache:
            system,reduced=dimensions.plate_data(gp,g,.00135,16)
            cache[gi]=(system,reduced,patch_ports(system,reduced.basis,4))
        system,reduced,patches=cache[gi]
        model=SourceResponseModel.parse(canonical_json(p['excitation'][arm['excitation']]))
        body=compile_body(gp,g,variant,system,reduced,4,patches);drives=generate(model)
        columns={s:[] for s in SOURCES};steps={}
        for name,(lo,hi) in ranges.items():
            is_source=name in ('bow_fraction','contact_width','rolloff','damping')
            key='damping' if name=='body_damping' else name
            center=getattr(model,name) if is_source else variant[key]
            left=max(lo,center-.05*(hi-lo));right=min(hi,center+.05*(hi-lo));steps[name]=[left,right]
            ends=[]
            for value in (left,right):
                if is_source:ends.append(features(body,generate(replace(model,**{name:value}))))
                else:ends.append(features(compile_body(gp,g,{**variant,key:value},system,reduced,4,patches),drives))
            for source in SOURCES:columns[source].append((ends[1][source]-ends[0][source])*(hi-lo)/(right-left))
        values={}
        for source in SOURCES:
            matrix=np.array(columns[source]).T;singular=np.linalg.svd(matrix,compute_uv=False);norm=np.linalg.norm(matrix,axis=0)
            values[source]=dict(singularValues=singular.tolist(),relativeRankAtOnePerThousand=int(np.sum(singular>singular[0]*.001)),
                columnNorm=norm.tolist(),columnCosine=(matrix.T@matrix/np.maximum(np.outer(norm,norm),1e-30)).tolist())
        reports[label]=dict(arm=arm,steps=steps,sources=values)
    save(path,dict(parameterOrder=list(ranges),reports=reports,nativeRenders=probe.calls,
        qualification='Training features only, no reselection. Local secants at nominal/frozen winners; clipped one-sided intervals atbounds. Top geometry discrete, not included in rank. Nearby perturbed bodies are sensitivity diagnostics, not independently converged candidate fits. SVD rank is numerical and does not establish parameter confidence.'))
    seal(path,out,[out/'frozen-cross.json'])

def evaluate(out):
    p,rows,arrays,analyzer,renderer=context(out,False); selections=read(out/'frozen-cross.json')['selections']
    if not verified(out/'frozen-cross.json',out):raise ValueError('Cross selections not frozen')
    tracks=read(out/'frozen-tracks.json');bodies=read(out/'selected-bodies.json')
    arms={'baseline':dict(excitation=0,body='baseline')}
    for source in ('iowa','tinysol','pooled'):
        arms['cross-'+source]=selections[source]
        arms['excitation-'+source]=dict(excitation=tracks['excitation'][source]['winner'],body='baseline')
        arms['body-'+source]=dict(excitation=0,body=tracks['body'][source]['winner'])
    probe=matched.MatchedProbe(matched.control_data(Path(p['controls']))); drives={}; flats={}; results={}; parity=[]
    for e in sorted({a['excitation'] for a in arms.values()}):
        model=SourceResponseModel.parse(canonical_json(p['excitation'][e]));drives[e]={};flats[e]={}
        for r in rows:
            for source,row in zip(SOURCES,r['rows']):
                native,d,_=probe.outputs(row,model);drives[e][f"{r['index']}-{source}"]=native['pitched']*d.level.as_dsp_float()
                flat,d,_=probe.outputs(row,model,False);flats[e][f"{r['index']}-{source}"]=flat['pitched']*d.level.as_dsp_float()
    for name,arm in arms.items():
        body=dimensions.parse_body(bodies[arm['body']]);loss=score(body,rows,arrays,analyzer,renderer,drives[arm['excitation']])
        mean=get_injector(BroadSearchConfig()).inject(BroadSearch).score(loss[None,...],[r['pitch'] for r in rows])[0]
        flatloss=score(body,rows,arrays,analyzer,renderer,flats[arm['excitation']])
        flatmean=get_injector(BroadSearchConfig()).inject(BroadSearch).score(flatloss[None,...],[r['pitch'] for r in rows])[0]
        results[name]=dict(arm=arm,loss=loss.tolist(),distanceBySource=dict(zip(SOURCES,(100*np.sqrt(mean)).tolist())),flatDistanceBySource=dict(zip(SOURCES,(100*np.sqrt(flatmean)).tolist())))
        drive=drives[arm['excitation']][f"{rows[0]['index']}-iowa"];cached=renderer.render(drive,renderer.kernel(body,dimensions.RECEIVERS[1:]))
        error=max(float(np.max(abs(a-body.direct_render(drive,r)))) for a,r in zip(cached,dimensions.RECEIVERS[1:]))
        if error>1e-10:raise ValueError('Cached/direct parity failed')
        parity.append(dict(arm=name,maximumAbsoluteDifference=error))
    save(out/'evaluation.json',dict(pairs=[r['index'] for r in rows],arms=results,nativeRenders=probe.calls,
        qualification='Previously examined nontraining pitches, not fresh validation; independent source fits transferred with target performance controls. Shape only, no fitted output gain.'))
    # Primary full-range percentile and shared attack/partial diagnostics for
    # frozen cross selections, without treating >900Hz as validated physics.
    bands=get_injector(BroadSearchConfig()).inject(ReferenceBandAnalyzer)
    schema=ReferenceBandSchema.parse(read(Path(p['prepared'])/'schema.json'))
    timbre=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer);details=[]
    for owner,arm in selections.items():
        body=dimensions.parse_body(bodies[arm['body']]);kernel=renderer.kernel(body,dimensions.RECEIVERS[1:])
        for r in rows:
            for s,source in enumerate(SOURCES):
                drive=drives[arm['excitation']][f"{r['index']}-{source}"];waves=renderer.render(drive,kernel);ref=arrays[r['index']]['reference_'+source]
                for observer,wave in enumerate(waves):
                    # Shared scale only if needed to satisfy diagnostic PCM
                    # bounds; never a candidate/reference relative gain fit.
                    scale=max(1.,float(np.max(abs(wave))),float(np.max(abs(ref))))
                    details.append(dict(owner=owner,pair=r['index'],source=source,observer=observer,commonScale=scale,
                        percentile=bands.compare_samples(ref/scale,wave/scale,sample_rate=24000,schema=schema),
                        timbre=timbre.compare(ref/scale,wave/scale,sample_rate=24000,fundamental_hz=r['evidence']['anchors'][s],partial_ratios=tuple(range(1,9)),reference_band_schema=schema,anchor_source='Frozen measured reference F0; fixed partial bands do not track vibrato.')))
    save(out/'diagnostics.json',details)
    save(out/'render-parity.json',parity)
    prior.finish(out)
    print('Evaluation', {k:v['distanceBySource'] for k,v in results.items()},flush=True)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register')
    for name in ('prepared','bodies','controls','out'):r.add_argument(name,type=Path)
    for name in ('tracks','cross','joint-sensitivity','evaluate','run','audit'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.prepared,a.bodies,a.controls,a.out)
    elif a.command=='run':tracks(a.out);cross(a.out);joint_sensitivity(a.out);evaluate(a.out)
    elif a.command=='joint-sensitivity':joint_sensitivity(a.out)
    elif a.command=='audit':protocol(a.out);prior.verify(a.out);print('Audit passed',a.out)
    else:globals()[a.command](a.out)

if __name__=='__main__':main()
