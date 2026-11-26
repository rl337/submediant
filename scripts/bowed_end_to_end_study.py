"""Budget-matched naive, incremental and geometry-first bowed experiments."""
import argparse
from dataclasses import replace
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import time
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_physics_study import ROOT,StudyConfig,read,pin,rounded_model
from scripts.expanded_bowed_study import protocol,qualified,weights,render,features
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new
from submediant.bowed_physics import BowedPhysicsModel,TUNINGS,scratch_model
from submediant.bowed_geometry import BowedGeometryHypothesis,BowedGeometryCompiler
from submediant.geometry_first_bowed import (GeometryFirstDescription,GeometryFirstCompiler,GeometryFirstHarmonicFactory,GeometryFirstBowedConfig,parse_bowed_candidate)
from submediant.bowed_dsp import HarmonicSourceFactory,BowedInstrumentFactory
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require

STEPS=(.20,.06,.015,.005)
ARMS=('naive-fit','incremental-fit','geometry-first-fit')


class ComparisonStudyConfig(StudyConfig):
    def get_geometry_first_compiler_class(self):return GeometryFirstCompiler
    def configure(self):
        super().configure()
        self.register(HarmonicSourceFactory,GeometryFirstHarmonicFactory,singleton=True)
        self.register(GeometryFirstCompiler,self.get_geometry_first_compiler_class(),singleton=True)
        self.register(BowedGeometryCompiler,BowedGeometryCompiler,singleton=True)


def round_state(state,name,value):
    if name=='body_gain':value=round(value,3)
    return replace(state,**{name:value})


def optimize(start,compile_model,loss,steps):
    """Complete predeclared coordinate sweeps; no scoring corpus argument."""
    best=start;model=compile_model(start);score=initial=loss(model);trace=[]
    for step in steps:
        for name,lo,hi in start.bounds:
            for sign in (-1,1):
                candidate=round_state(best,name,min(hi,max(lo,getattr(best,name)+sign*step*(hi-lo))))
                try:m=compile_model(candidate)
                except ValueError as e:trace.append(dict(parameter=name,step=step,status='rejected',reason=str(e)));continue
                value=loss(m);accepted=value<score
                trace.append(dict(parameter=name,value=getattr(candidate,name),step=step,loss=value,accepted=accepted))
                if accepted:best,model,score=candidate,m,value
    return best,model,dict(initial_loss=initial,training_loss=score,trace=trace)


def register(parent,incremental,specs,out):
    require(not out.exists(),'Preserve registered runs');old=read(parent/'protocol.json');historical={};inputs=[]
    for label,folder in (('historical-naive',parent),('historical-incremental',incremental)):
        complete=read(folder/'complete.json')
        for name in ('protocol','frozen','analysis'):
            path=folder/(name+'.json');require(pin(path)==complete[name+'_sha256'],'Historical evidence changed');inputs.append(path)
        inputs.append(folder/'complete.json');historical[label]=read(folder/'frozen.json')['models']
    previous=read(parent/'frozen.json')
    for name in ('training-inventory','training-qualification'):
        path=parent/(name+'.json');require(pin(path)==previous[name.replace('-','_')+'_sha256'],'Training evidence changed');inputs.append(path)
    inputs.append(parent/'evaluation-inventory.json')
    body={};physical={};grids={};preflight=[];compiler=get_injector(ComparisonStudyConfig()).inject(GeometryFirstCompiler)
    for family in TUNINGS:
        body_path=ROOT/'examples/instruments/bowed-geometry'/f'{family}.json';physical_path=specs/f'{family}.json';inputs.extend((body_path,physical_path))
        h=BowedGeometryHypothesis.parse(body_path.read_text());d=GeometryFirstDescription.parse(physical_path.read_text());require(d.family==family,'Physical family mismatch')
        body[family]=json.loads(body_path.read_text());physical[family]=d.payload()
        grids[family]=sorted(set([h.body_length.nominal_mm,h.reference_body_length_mm,*[float(x) for x in np.linspace(h.body_length.minimum_mm,h.body_length.maximum_mm,10)]]))
        require(len(grids[family])<=12,'Incremental proposal budget exceeded')
        for values in product(*[(lo,hi) for name,lo,hi in d.bounds]):
            candidate=d
            for (name,lo,hi),value in zip(d.bounds,values):candidate=round_state(candidate,name,value)
            model=compiler.compile(candidate);preflight.append(dict(family=family,description_identity=sha256(canonical_json(candidate.payload()).encode()).hexdigest(),model_identity=model.identity))
    rows=[dict(r,optimizer=bool(r['optimizer'] and r['source']=='iowa')) for r in old['rows']]
    p=dict(old,format='submediant.bowed-end-to-end',parent=str(parent),historical_incremental=str(incremental),rows=rows,
        priors={f:scratch_model(f).payload() for f in TUNINGS},physical_descriptions=physical,body_hypotheses=body,body_length_grids_mm=grids,
        historical_models={f:{label:models[f]['scratch-fit'] for label,models in historical.items()} for f in TUNINGS},
        input_sha256={str(path):pin(path) for path in inputs},candidate_preflight=preflight,
        selection='Identical31previously qualified Iowa optimizer recordings for all3fresh arms; same36metadata IDs and5qualification failures. No historical fitted coefficients initialize fresh arms. TinySOL unknown-specimen retrospective diagnostics.',
        search=dict(cap_unique_objective_evaluations_per_arm=49,steps=STEPS,
            naive='Original independent prior +48coordinate proposals (4complete6parameter sweeps).',
            incremental='Same prior +36ordinary proposals (3sweeps) +at most12body-length proposals; transition uses cached stage-one model.',
            geometry_first='Independent plate/cavity physical prior +48physical/effective parameter proposals (4complete6parameter sweeps).',
            caching='Exact compiled model identity; actual evaluations/renders and rejected/cached proposals reported. No padding to equalize actual cost.'),
        limits=old['limits']+['All validation data already examined; retrospective comparison, not fresh generalization evidence.',
            'Geometry-first changes source law and body approximation together; this does not isolate initialization alone.',
            'Fixed physical assumptions are not measured specimen geometry; correction factors are not recovered material properties.',
            'Historical reference models used different data/budgets and are not budget-matched controls.',
            'All new arms start independently; maker dimensions apply as Iowa-informed priors, not established TinySOL identities.'])
    files=snapshot();p['code_sha256']={name:sha256(data).hexdigest() for name,data in files.items()}
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p['source_zip_sha256']=pin(out/'source.zip');write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    print('Registered3arms×3families; cap49objective evaluations per arm; reserved unopened',flush=True)


def train_inventory(out,p):
    rows=[r for r in p['rows'] if r['optimizer']]
    require(all(r['role']=='train' and r['source']=='iowa' for r in rows),'Forbidden training reference')
    source=read(Path(p['parent'])/'training-inventory.json');inventory={r['key']:source[r['key']] for r in rows}
    write_new(out/'training-inventory.json',inventory);return rows,inventory


def fit(out):
    p=protocol(out);require(not (out/'started.json').exists(),'Preserve started comparison');write_new(out/'started.json',dict(phase='training'))
    injector=get_injector(ComparisonStudyConfig());compiler=injector.inject(GeometryFirstCompiler);adapter=injector.inject(BowedGeometryCompiler)
    factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    rows,inventory=train_inventory(out,p);good,bad=qualified(rows,inventory,analyzer)
    expected={r['key'] for r in read(Path(p['parent'])/'training-qualification.json')['qualified']};selected={r['key'] for r in rows}
    require({r['key'] for r,x,m,y in good}==expected&selected,'Training qualification drift')
    write_new(out/'training-qualification.json',dict(qualified=[dict(key=r['key'],**m) for r,x,m,y in good],rejected=bad))
    models={};fits={};physical_fits={}
    for family in TUNINGS:
        refs=[r for r in good if r[0]['family']==family];w=weights([r[0] for r in refs]);models[family]={};fits[family]={}
        require({r[0]['physical_string'] for r in refs}=={'string-1','string-2','string-3','string-4'},'Incomplete string training coverage')
        start=BowedPhysicsModel.parse(canonical_json(p['priors'][family]));description=GeometryFirstDescription.parse(canonical_json(p['physical_descriptions'][family]));h=BowedGeometryHypothesis.parse(canonical_json(p['body_hypotheses'][family]))
        models[family]['naive-prior']=start.payload();models[family]['geometry-first-prior']=compiler.compile(description).payload()
        for arm in ARMS:
            cache={};renders=0;hits=0;began=time.monotonic()
            def loss(model):
                nonlocal renders,hits
                if model.identity in cache:hits+=1;return cache[model.identity]
                require(len(cache)<p['search']['cap_unique_objective_evaluations_per_arm'],'Objective evaluation cap exceeded')
                values=[]
                for row,x,meta,target in refs:
                    y=render(factory,model,row);renders+=1;values.append(float(np.mean((features(analyzer,y,meta['f0'])-target)**2)))
                value=float(np.dot(w,values));cache[model.identity]=value;return value
            if arm=='geometry-first-fit':
                state,best,trace=optimize(description,compiler.compile,loss,STEPS)
                physical_fits[family]=dict(prior=compiler.report(description),selected=compiler.report(state))
            else:
                state,best,trace=optimize(start,lambda m:m,loss,STEPS if arm=='naive-fit' else STEPS[:3])
                if arm=='incremental-fit':
                    stage_one=best;trace['stage_one_loss']=trace['training_loss'];models[family]['incremental-stage-one']=stage_one.payload();trace['geometry_trace']=[]
                    selected_length=h.reference_body_length_mm
                    for length in p['body_length_grids_mm'][family]:
                        try:c=adapter.compile(stage_one,h,length)
                        except ValueError as e:trace['geometry_trace'].append(dict(body_length_mm=length,status='rejected',reason=str(e)));continue
                        score=loss(c.model);accepted=score<trace['training_loss']
                        trace['geometry_trace'].append(dict(body_length_mm=length,loss=score,accepted=accepted,translation=c.report()))
                        if accepted:best=c.model;trace['training_loss']=score;selected_length=length
                    trace['selected_body_length_mm']=selected_length
            models[family][arm]=best.payload();trace.update(unique_objective_evaluations=len(cache),cached_objective_calls=hits,render_calls=renders,elapsed_seconds=time.monotonic()-began,
                weights={r[0]['key']:v for r,v in zip(refs,w)})
            fits[family][arm]=trace;write_new(out/(family+'-'+arm+'-training.json'),dict(model=best.payload(),fit=trace))
            print(family,arm,trace['initial_loss'],'->',trace['training_loss'],'calls',len(cache),'renders',renders,flush=True)
        models[family].update(p['historical_models'][family])
    protocol(out);write_new(out/'physical-translations.json',physical_fits)
    write_new(out/'frozen.json',dict(models=models,fit=fits,protocol_sha256=pin(out/'protocol.json'),training_inventory_sha256=pin(out/'training-inventory.json'),training_qualification_sha256=pin(out/'training-qualification.json'),physical_translations_sha256=pin(out/'physical-translations.json')))
    print('All9fresh selections frozen',flush=True)


def evaluate(out):
    p=protocol(out);frozen=read(out/'frozen.json');require(frozen['protocol_sha256']==pin(out/'protocol.json'),'Frozen protocol changed')
    require(not (out/'evaluation-opened.json').exists(),'Preserve opened evaluations');write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
    rows=[r for r in p['rows'] if r['role'] in ('train','development','evaluation') and not r.get('excluded')]
    source=read(Path(p['parent'])/'evaluation-inventory.json');inventory={r['key']:source[r['key']] for r in rows};write_new(out/'evaluation-inventory.json',inventory)
    injector=get_injector(ComparisonStudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
    good,bad=qualified(rows,inventory,analyzer);write_new(out/'evaluation-qualification.json',dict(qualified=len(good),rejected=bad))
    histories={label:{r['source']['key']:r for r in read(folder/'analysis.json')['rows']} for label,folder in (('historical-naive',Path(p['parent'])),('historical-incremental',Path(p['historical_incremental'])))}
    require({r['key'] for r,x,m,y in good}==set(histories['historical-naive']),'Evaluation qualification drift')
    details=out/'diagnostics';details.mkdir();reports=[]
    for i,(row,x,meta,target) in enumerate(good):
        comparisons={}
        for arm,payload in frozen['models'][row['family']].items():
            model=parse_bowed_candidate(canonical_json(payload));y=render(factory,model,row);value=float(np.mean((features(analyzer,y,meta['f0'])-target)**2))
            if arm in histories:require(abs(value-histories[arm][row['key']]['comparisons']['scratch-fit']['loss'])<1e-14,'Historical per-recording replay changed')
            comparisons[arm]=dict(loss=value,timbre=timbre.compare(x,y,sample_rate=24000,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Unchanged independent multiwindow pitch qualification'))
        detail=details/(sha256(row['key'].encode()).hexdigest()+'.json');write_new(detail,dict(source=row,preprocessing=meta,comparisons=comparisons))
        reports.append(dict(source=row,preprocessing=meta,comparisons={arm:dict(loss=v['loss']) for arm,v in comparisons.items()},diagnostics=dict(path=str(detail.relative_to(out)),sha256=pin(detail))))
        if (i+1)%25==0:print('Scored',i+1,'of',len(good),flush=True)
    summaries=[]
    for family,role,source,articulation,dynamic in product(TUNINGS,('train','development','evaluation'),('iowa','tinysol'),('arco','pizz'),('pp','mf','ff')):
        subset=[r for r in reports if all(r['source'][k]==v for k,v in dict(family=family,role=role,source=source,articulation=articulation,dynamic=dynamic).items())]
        if not subset:continue
        w=weights([r['source'] for r in subset]);summaries.append(dict(family=family,role=role,source=source,articulation=articulation,dynamic=dynamic,count=len(subset),losses={arm:float(np.dot(w,[r['comparisons'][arm]['loss'] for r in subset])) for arm in frozen['models'][family]}))
    write_new(out/'analysis.json',dict(rows=reports,rejected=bad,summary=summaries,limits=p['limits']));protocol(out)
    write_new(out/'complete.json',dict(frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))


def summary(out):
    a=read(out/'analysis.json');f=read(out/'frozen.json');c=read(out/'complete.json')
    require(pin(out/'analysis.json')==c['analysis_sha256'] and pin(out/'frozen.json')==c['frozen_sha256'],'Completed comparison changed')
    for family in TUNINGS:
        for source in ('iowa','tinysol'):
            rows=[r for r in a['rows'] if r['source']['family']==family and r['source']['source']==source and r['source']['role']=='evaluation' and r['source']['articulation']=='arco']
            w=weights([r['source'] for r in rows]);losses={arm:float(np.dot(w,[r['comparisons'][arm]['loss'] for r in rows])) for arm in (*ARMS,'historical-naive','historical-incremental')}
            print(family,source,len(rows),'arco evaluation',json.dumps(losses),flush=True)
        for arm in ARMS:
            fit=f['fit'][family][arm];print(' ',arm,'training',fit['training_loss'],'evaluations',fit['unique_objective_evaluations'],'renders',fit['render_calls'])


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('incremental',type=Path);r.add_argument('specs',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','summary'):s.add_parser(name).add_argument('output',type=Path)
    r=s.add_parser('audition');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='register':register(a.parent.resolve(),a.incremental.resolve(),a.specs.resolve(),a.output.resolve())
    elif a.action=='fit':fit(a.output.resolve())
    elif a.action=='evaluate':evaluate(a.output.resolve())
    elif a.action=='summary':summary(a.output.resolve())
    else:
        from scripts.georgia_bowed_physics import render as georgia
        georgia(a.study.resolve(),ROOT.parent/'submediant/build/georgia-flowing-conversation',a.output.resolve(),model_parser=parse_bowed_candidate,candidate_config=GeometryFirstBowedConfig,arms=ARMS)
