"""Registered source/body factorial experiments, frozen swaps and fresh fitting."""
import argparse,json,zipfile,time
from pathlib import Path
from hashlib import sha256
from itertools import product
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from scripts.bowed_physics_study import ROOT,read,pin
from scripts.bowed_end_to_end_study import ComparisonStudyConfig,optimize,STEPS,train_inventory
from scripts.expanded_bowed_study import protocol,qualified,weights,render,features
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new
from submediant.bowed_ablation import (SourceLaw,BodyLaw,AblationState,BowedAblationCompiler,BowedAblationFactory,BowedAblationConfig,combine_models,parse_ablation_candidate)
from submediant.geometry_first_bowed import GeometryFirstDescription
from submediant.bowed_physics import TUNINGS
from submediant.bowed_dsp import HarmonicSourceFactory,BowedInstrumentFactory
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require

CELLS=(('00',SourceLaw.LEGACY,BodyLaw.AUTHORED),('01',SourceLaw.LEGACY,BodyLaw.PHYSICAL),('10',SourceLaw.STOPPED,BodyLaw.AUTHORED),('11',SourceLaw.STOPPED,BodyLaw.PHYSICAL))
ENDPOINTS={'00':'naive-fit','11':'geometry-first-fit'}

class AblationStudyConfig(ComparisonStudyConfig):
    def get_ablation_compiler_class(self):return BowedAblationCompiler
    def get_ablation_factory_class(self):return BowedAblationFactory
    def configure(self):
        super().configure()
        self.register(BowedAblationCompiler,self.get_ablation_compiler_class(),singleton=True)
        self.register(HarmonicSourceFactory,self.get_ablation_factory_class(),singleton=True)


def register(parent,out):
    require(not out.exists(),'Preserve registered experiments');old=read(parent/'protocol.json');complete=read(parent/'complete.json');frozen=read(parent/'frozen.json')
    inputs=[]
    for name in ('protocol','frozen','analysis'):
        path=parent/(name+'.json');require(pin(path)==complete[name+'_sha256'],'Parent completion mismatch');inputs.append(path)
    for name in ('training-inventory','training-qualification','physical-translations'):
        path=parent/(name+'.json');require(pin(path)==frozen[name.replace('-','_')+'_sha256'],'Parent frozen evidence mismatch');inputs.append(path)
    inputs.extend((parent/'complete.json',parent/'evaluation-inventory.json'))
    compiler=get_injector(AblationStudyConfig()).inject(BowedAblationCompiler);donors={};preflight=[]
    for family in TUNINGS:
        naive=parse_ablation_candidate(canonical_json(frozen['models'][family]['naive-fit']));physical=parse_ablation_candidate(canonical_json(frozen['models'][family]['geometry-first-fit']))
        donors[family]={}
        for cell,source,body in CELLS:
            donors[family]['frozen'+cell]=combine_models(naive if source is SourceLaw.LEGACY else physical,naive if body is BodyLaw.AUTHORED else physical).payload()
            state=AblationState.initial(GeometryFirstDescription.parse(canonical_json(old['physical_descriptions'][family])),source,body)
            for values in product(*[(lo,hi) for name,lo,hi in state.bounds]):
                candidate=replace(state,**{name:v for (name,lo,hi),v in zip(state.bounds,values)})
                preflight.append(dict(family=family,cell=cell,model_identity=compiler.compile(candidate).identity))
    p=dict(old,format='submediant.bowed-source-body-ablation',parent=str(parent),donors=donors,candidate_preflight=preflight,
        input_sha256={**old['input_sha256'],**{str(path):pin(path) for path in inputs}},
        selection='Same31qualified Iowa training recordings;12fresh fits,4source/body combinations per family. Fixed donor swaps use the previous2fitted endpoints without additional fitting.',
        search=dict(cap_unique_objective_evaluations_per_arm=49,steps=STEPS),
        contrasts='First digit: stopped-length source; second digit: physical body. Report both directional simple effects and L11-L10-L01+L00 on common weighted recordings.',
        limits=old['limits']+['Factor contrasts compare approach packages including source priors/bounds and body gain, not equations alone.',
            'Frozen components were co-adapted in their original fits; swaps measure compatibility, not uniquely identified physical causes.',
            'Pizzicato is secondary: source factor includes a different pluck law. Recording counts are not independent instrument counts.'])
    files=snapshot();p['code_sha256']={name:sha256(data).hexdigest() for name,data in files.items()};out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p['source_zip_sha256']=pin(out/'source.zip');write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    print('Registered12fresh fits and12frozen donor combinations;768parameter corners valid',flush=True)


def same_audio_parameters(a,b):
    for name in ('family','path','bow_fraction','rolloff','contact_width','damping','body_scale','body_gain','color','bite'):
        require(getattr(a,name)==getattr(b,name),'Endpoint parameter drift: '+name)
    require(a.resolved_profile.modes==b.resolved_profile.modes,'Endpoint body drift')
    require(getattr(a,'pluck_fraction',.18)==getattr(b,'pluck_fraction',.18),'Endpoint pluck drift')



def recording_loss(analyzer,y,target,fundamental):
    require(np.isfinite(y).all() and np.isfinite(target).all(),'Nonfinite audio or target features')
    actual=features(analyzer,y,fundamental)
    require(np.isfinite(actual).all(),'Nonfinite rendered features')
    value=float(np.mean((actual-target)**2))
    require(np.isfinite(value),'Nonfinite recording loss')
    return value


def fit(out):
    p=protocol(out);require(not (out/'started.json').exists(),'Preserve started fit');write_new(out/'started.json',dict(phase='training'))
    injector=get_injector(AblationStudyConfig());compiler=injector.inject(BowedAblationCompiler);factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    rows,inventory=train_inventory(out,p);good,bad=qualified(rows,inventory,analyzer);parent=read(Path(p['parent'])/'frozen.json')
    expected={r['key'] for r in read(Path(p['parent'])/'training-qualification.json')['qualified']}
    require({r['key'] for r,x,m,y in good}==expected,'Training qualification drift')
    write_new(out/'training-qualification.json',dict(qualified=[dict(key=r['key'],**m) for r,x,m,y in good],rejected=bad))
    models={};priors={};fits={}
    for family in TUNINGS:
        refs=[r for r in good if r[0]['family']==family];w=weights([r[0] for r in refs]);models[family]=dict(p['donors'][family]);priors[family]={};fits[family]={}
        d=GeometryFirstDescription.parse(canonical_json(p['physical_descriptions'][family]))
        for cell,source,body in CELLS:
            state=AblationState.initial(d,source,body);cache={};renders=0;hits=0;began=time.monotonic();priors[family]['fit'+cell]=compiler.compile(state).payload()
            def loss(model):
                nonlocal renders,hits
                if model.identity in cache:hits+=1;return cache[model.identity]
                require(len(cache)<49,'Objective cap exceeded');values=[]
                for row,x,meta,target in refs:
                    y=render(factory,model,row);renders+=1;values.append(recording_loss(analyzer,y,target,meta['f0']))
                value=float(np.dot(w,values));require(np.isfinite(value),'Nonfinite training objective');cache[model.identity]=value;return value
            selected,best,trace=optimize(state,compiler.compile,loss,STEPS)
            trace.update(state=selected.report(),unique_objective_evaluations=len(cache),cached_objective_calls=hits,render_calls=renders,
                elapsed_seconds=time.monotonic()-began,weights={r[0]['key']:v for r,v in zip(refs,w)})
            if cell in ENDPOINTS:
                key=ENDPOINTS[cell];previous=parse_ablation_candidate(canonical_json(parent['models'][family][key]));same_audio_parameters(best,previous)
                require(abs(trace['training_loss']-parent['fit'][family][key]['training_loss'])<1e-15,'Endpoint training loss drift')
                require(abs(trace['initial_loss']-parent['fit'][family][key]['initial_loss'])<1e-15,'Endpoint prior loss drift')
                np.testing.assert_array_equal(render(factory,best,refs[0][0]),render(factory,previous,refs[0][0]))
                trace['endpoint_replay']=dict(parameters_exact=True,training_loss_tolerance=1e-15,pcm_exact=True,extra_verification_renders=2)
            models[family]['fit'+cell]=best.payload();fits[family]['fit'+cell]=trace
            write_new(out/(family+'-fit'+cell+'.json'),dict(model=best.payload(),fit=trace))
            print(family,'fit'+cell,trace['initial_loss'],'->',trace['training_loss'],'calls',len(cache),flush=True)
    protocol(out);write_new(out/'frozen.json',dict(models=models,priors=priors,fit=fits,protocol_sha256=pin(out/'protocol.json'),training_inventory_sha256=pin(out/'training-inventory.json'),training_qualification_sha256=pin(out/'training-qualification.json')))
    write_new(out/'fit-complete.json',dict(frozen_sha256=pin(out/'frozen.json')))
    print('All12fresh fits and12donor combinations frozen',flush=True)


def evaluate(out):
    p=protocol(out);f=read(out/'frozen.json');require(f['protocol_sha256']==pin(out/'protocol.json'),'Frozen protocol changed')
    require(pin(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256'],'Frozen selection changed')
    for name in ('training-inventory','training-qualification'):
        require(pin(out/(name+'.json'))==f[name.replace('-','_')+'_sha256'],'Frozen training evidence changed')
    write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
    rows=[r for r in p['rows'] if r['role'] in ('train','development','evaluation') and not r.get('excluded')]
    source=read(Path(p['parent'])/'evaluation-inventory.json');inventory={r['key']:source[r['key']] for r in rows};write_new(out/'evaluation-inventory.json',inventory)
    injector=get_injector(AblationStudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
    good,bad=qualified(rows,inventory,analyzer);write_new(out/'evaluation-qualification.json',dict(qualified=len(good),rejected=bad))
    previous={r['source']['key']:r for r in read(Path(p['parent'])/'analysis.json')['rows']};require({r['key'] for r,x,m,y in good}==set(previous),'Evaluation qualification drift')
    details=out/'diagnostics';details.mkdir();reports=[]
    for i,(row,x,meta,target) in enumerate(good):
        comparisons={}
        for arm,payload in f['models'][row['family']].items():
            model=parse_ablation_candidate(canonical_json(payload));y=render(factory,model,row);value=recording_loss(analyzer,y,target,meta['f0'])
            cell=arm[-2:]
            if cell in ENDPOINTS:require(abs(value-previous[row['key']]['comparisons'][ENDPOINTS[cell]]['loss'])<1e-14,'Historical endpoint replay drift')
            comparisons[arm]=dict(loss=value,timbre=timbre.compare(x,y,sample_rate=24000,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Unchanged independent multiwindow pitch qualification'))
        detail=details/(sha256(row['key'].encode()).hexdigest()+'.json');write_new(detail,dict(source=row,preprocessing=meta,comparisons=comparisons))
        reports.append(dict(source=row,preprocessing=meta,comparisons={arm:dict(loss=v['loss']) for arm,v in comparisons.items()},diagnostics=dict(path=str(detail.relative_to(out)),sha256=pin(detail))))
        if (i+1)%50==0:print('Scored',i+1,'of',len(good),flush=True)
    summaries=[]
    for family,role,source,articulation,dynamic in product(TUNINGS,('train','development','evaluation'),('iowa','tinysol'),('arco','pizz'),('all','pp','mf','ff')):
        subset=[r for r in reports if all(r['source'][k]==v for k,v in dict(family=family,role=role,source=source,articulation=articulation).items()) and (dynamic=='all' or r['source']['dynamic']==dynamic)]
        if not subset:continue
        w=weights([r['source'] for r in subset]);losses={arm:float(np.dot(w,[r['comparisons'][arm]['loss'] for r in subset])) for arm in f['models'][family]}
        summaries.append(dict(family=family,role=role,source=source,articulation=articulation,dynamic=dynamic,count=len(subset),losses=losses,contrasts={kind:contrasts(losses,kind) for kind in ('fit','frozen')}))
    write_new(out/'analysis.json',dict(rows=reports,rejected=bad,summary=summaries,limits=p['limits']));protocol(out)
    require(pin(out/'frozen.json')==read(out/'evaluation-opened.json')['frozen_sha256'],'Models changed during evaluation')
    write_new(out/'complete.json',dict(frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))


def contrasts(losses,prefix):
    a,b,c,d=(losses[prefix+cell] for cell in ('00','01','10','11'))
    return dict(source_on_authored=c-a,source_on_physical=d-b,body_on_legacy=b-a,body_on_stopped=d-c,interaction=d-c-b+a)


def summary(out):
    p=protocol(out);f=read(out/'frozen.json');a=read(out/'analysis.json');complete=read(out/'complete.json')
    for key in ('protocol','frozen','analysis'):require(pin(out/(key+'.json'))==complete[key+'_sha256'],'Completion changed')
    for key in ('training-inventory','training-qualification'):require(pin(out/(key+'.json'))==f[key.replace('-','_')+'_sha256'],'Frozen training evidence changed')
    require(pin(out/'source.zip')==p['source_zip_sha256'],'Source archive changed')
    require(pin(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256']==read(out/'evaluation-opened.json')['frozen_sha256'],'Freeze boundary changed')
    for family,arms in f['fit'].items():
        require(len({tuple(sorted(x['weights'].items())) for x in arms.values()})==1,'Training weights differ')
        for arm,x in arms.items():require(x['unique_objective_evaluations']<=49,'Call cap exceeded')
    for r in a['rows']:
        require(r['source']['role']!='reserved','Reserved data accessed');require(pin(out/r['diagnostics']['path'])==r['diagnostics']['sha256'],'Diagnostic changed')
    for r in a['summary']:
        if r['role']=='evaluation' and r['dynamic']=='all':print(json.dumps(r),flush=True)
    print('Evidence audit passed;',len(a['rows']),'qualified;',len(a['rejected']),'rejected',flush=True)


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','summary'):s.add_parser(name).add_argument('output',type=Path)
    r=s.add_parser('audition');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='register':register(a.parent.resolve(),a.output.resolve())
    elif a.action=='fit':fit(a.output.resolve())
    elif a.action=='evaluate':evaluate(a.output.resolve())
    elif a.action=='summary':summary(a.output.resolve())
    else:
        from scripts.georgia_bowed_physics import render as georgia
        georgia(a.study.resolve(),ROOT.parent/'submediant/build/georgia-flowing-conversation',a.output.resolve(),model_parser=parse_ablation_candidate,candidate_config=BowedAblationConfig,arms=tuple('fit'+cell for cell,s,b in CELLS))
