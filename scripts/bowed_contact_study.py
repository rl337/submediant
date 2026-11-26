"""Matched-parameter bow-position and contact-footprint equation ablation."""
import argparse,json,zipfile,time
from pathlib import Path
from hashlib import sha256
from itertools import product
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from scripts.bowed_physics_study import ROOT,read,pin
from scripts.bowed_end_to_end_study import optimize,train_inventory
from scripts.bowed_ablation_study import AblationStudyConfig,recording_loss,summary as audit_summary
from scripts.expanded_bowed_study import protocol,qualified,weights,render
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new
from scripts.bowed_metadata_audit import audit as metadata_audit
from submediant.bowed_contact import ContactState,BowedContactFactory,BowedContactConfig,parse_contact_candidate
from submediant.bowed_physics import TUNINGS
from submediant.bowed_dsp import HarmonicSourceFactory,BowedInstrumentFactory
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require

CELLS=(('00',False,False),('01',False,True),('10',True,False),('11',True,True))
STEPS=(.20,.10,.06,.03,.015,.005)

class ContactStudyConfig(AblationStudyConfig):
    def get_contact_factory_class(self):return BowedContactFactory
    def configure(self):
        super().configure();self.register(HarmonicSourceFactory,self.get_contact_factory_class(),singleton=True)


def register(parent,metadata,out):
    require(not out.exists(),'Preserve registered experiments');old=read(parent/'protocol.json');complete=read(parent/'complete.json');f=read(parent/'frozen.json');inputs=[]
    for name in ('protocol','frozen','analysis'):
        path=parent/(name+'.json');require(pin(path)==complete[name+'_sha256'],'Parent completion mismatch');inputs.append(path)
    for name in ('training-inventory','training-qualification'):
        path=parent/(name+'.json');require(pin(path)==f[name.replace('-','_')+'_sha256'],'Parent training evidence changed');inputs.append(path)
    inputs.extend((parent/'complete.json',parent/'evaluation-inventory.json',metadata/'metadata.json',metadata/'complete.json'))
    m=read(metadata/'metadata.json');require(pin(metadata/'metadata.json')==read(metadata/'complete.json')['metadata_sha256'],'Metadata audit changed')
    bodies={};references={};preflight=[]
    for family in TUNINGS:
        bodies[family]=f['models'][family]['fit00'];body=parse_contact_candidate(canonical_json(bodies[family]))
        references[family]={key:f['models'][family][oldkey] for key,oldkey in (('previous-naive','fit00'),('previous-source','fit10'))}
        for cell,position,width in CELLS:
            state=ContactState.initial(body,position,width)
            for values in product(*[(lo,hi) for name,lo,hi in state.bounds]):
                candidate=replace(state,**{name:v for (name,lo,hi),v in zip(state.bounds,values)})
                preflight.append(dict(family=family,cell=cell,model_identity=candidate.compile().identity))
    p=dict(old,format='submediant.bowed-contact-law-study',parent=str(parent),fixed_bodies=bodies,references=references,candidate_preflight=preflight,
        input_sha256={**old['input_sha256'],**m['inputs'],**{str(path):pin(path) for path in inputs}},
        selection='Same31qualified Iowa training recordings;12fresh source-only fits. Fixed body from previous training-fitted00; common initial fractions/bounds and independent position/width laws.',
        search=dict(cap_unique_objective_evaluations_per_arm=49,steps=STEPS,active_parameters=ContactState.initial(body,False,False).bounds),
        contrasts='First digit scales position, second scales width by inverse nominal stopped length. Compare common priors and refits separately.',
        limits=old['limits']+['Conditional on the previously naive-fitted fixed body; not source superiority over all bodies.',
            'Common position .04..16 and width .002..018 intervals keep every mixed law valid; differing previous bounds/priors are not reused.',
            'Pizzicato is fixed and exactly invariant across prior/fitted cells; no pluck learning.',
            'No measured contact metadata: effective positions/widths remain latent, not recovered recording measurements.'])
    files=snapshot();p['code_sha256']={name:sha256(data).hexdigest() for name,data in files.items()};out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p['source_zip_sha256']=pin(out/'source.zip');write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    print('Registered12source fits;192parameter corners and all supported contact registers valid',flush=True)


def fit(out):
    p=protocol(out);write_new(out/'started.json',dict(phase='training'))
    injector=get_injector(ContactStudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    rows,inventory=train_inventory(out,p);good,bad=qualified(rows,inventory,analyzer)
    require({r['key'] for r,x,m,y in good}=={r['key'] for r in read(Path(p['parent'])/'training-qualification.json')['qualified']},'Training qualification drift')
    write_new(out/'training-qualification.json',dict(qualified=[dict(key=r['key'],**m) for r,x,m,y in good],rejected=bad))
    models={};fits={}
    for family in TUNINGS:
        refs=[r for r in good if r[0]['family']==family];w=weights([r[0] for r in refs]);models[family]={};fits[family]={}
        body=parse_contact_candidate(canonical_json(p['fixed_bodies'][family]))
        for cell,position,width in CELLS:
            state=ContactState.initial(body,position,width);cache={};renders=0;hits=0;began=time.monotonic();models[family]['prior'+cell]=state.compile().payload()
            def loss(model):
                nonlocal renders,hits
                if model.identity in cache:hits+=1;return cache[model.identity]
                require(len(cache)<49,'Objective cap exceeded');values=[]
                for row,x,meta,target in refs:
                    y=render(factory,model,row);renders+=1;values.append(recording_loss(analyzer,y,target,meta['f0']))
                value=float(np.dot(w,values));require(np.isfinite(value),'Nonfinite training objective');cache[model.identity]=value;return value
            selected,best,trace=optimize(state,lambda s:s.compile(),loss,STEPS)
            require(best.resolved_profile==body.resolved_profile and best.body_gain==body.body_gain and best.color==body.color and best.bite==body.bite,'Fixed body changed')
            trace.update(state=selected.report(),unique_objective_evaluations=len(cache),cached_objective_calls=hits,render_calls=renders,
                elapsed_seconds=time.monotonic()-began,weights={r[0]['key']:v for r,v in zip(refs,w)})
            models[family]['fit'+cell]=best.payload();fits[family]['fit'+cell]=trace;write_new(out/(family+'-fit'+cell+'.json'),dict(model=best.payload(),fit=trace))
            print(family,'fit'+cell,trace['initial_loss'],'->',trace['training_loss'],'calls',len(cache),flush=True)
        models[family].update(p['references'][family])
    protocol(out);write_new(out/'frozen.json',dict(models=models,fit=fits,protocol_sha256=pin(out/'protocol.json'),training_inventory_sha256=pin(out/'training-inventory.json'),training_qualification_sha256=pin(out/'training-qualification.json')))
    write_new(out/'fit-complete.json',dict(frozen_sha256=pin(out/'frozen.json')));print('All12source fits frozen',flush=True)


def contrasts(losses,prefix):
    a,b,c,d=(losses[prefix+cell] for cell in ('00','01','10','11'))
    return dict(position_with_fixed_width=c-a,position_with_scaled_width=d-b,width_with_fixed_position=b-a,width_with_scaled_position=d-c,interaction=d-c-b+a)


def strata(row):
    s=row.get('source_metadata',{});offset=row['pitch']-TUNINGS[row['family']][int(row['physical_string'][-1])-1]
    return dict(dynamic=row['dynamic'],string=row['physical_string'],register='open' if offset==0 else '1-7' if offset<=7 else '8-12' if offset<=12 else '13-24',
        retuned=str(row.get('processed','unknown')),instance=s.get('Instance ID','unknown'),official_fold=str(row.get('official_fold','unknown')))


def evaluate(out):
    p=protocol(out);f=read(out/'frozen.json');require(f['protocol_sha256']==pin(out/'protocol.json'),'Frozen protocol changed')
    require(pin(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256'],'Frozen selection changed')
    for name in ('training-inventory','training-qualification'):require(pin(out/(name+'.json'))==f[name.replace('-','_')+'_sha256'],'Training evidence changed')
    write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
    rows=[r for r in p['rows'] if r['role'] in ('train','development','evaluation') and not r.get('excluded')]
    source=read(Path(p['parent'])/'evaluation-inventory.json');inventory={r['key']:source[r['key']] for r in rows};write_new(out/'evaluation-inventory.json',inventory)
    injector=get_injector(ContactStudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
    good,bad=qualified(rows,inventory,analyzer);write_new(out/'evaluation-qualification.json',dict(qualified=len(good),rejected=bad))
    previous={r['source']['key']:r for r in read(Path(p['parent'])/'analysis.json')['rows']};require({r['key'] for r,x,m,y in good}==set(previous),'Evaluation qualification drift')
    details=out/'diagnostics';details.mkdir();reports=[];pizz_checks=0
    for i,(row,x,meta,target) in enumerate(good):
        comparisons={};pizz=None
        for arm,payload in f['models'][row['family']].items():
            model=parse_contact_candidate(canonical_json(payload));y=render(factory,model,row);value=recording_loss(analyzer,y,target,meta['f0'])
            if arm.startswith('previous'):
                oldkey='fit00' if arm=='previous-naive' else 'fit10'
                require(abs(value-previous[row['key']]['comparisons'][oldkey]['loss'])<1e-14,'Historical replay drift')
            elif row['articulation']=='pizz':
                if pizz is None:pizz=y
                else:np.testing.assert_array_equal(y,pizz);pizz_checks+=1
            comparisons[arm]=dict(loss=value,timbre=timbre.compare(x,y,sample_rate=24000,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Unchanged independent multiwindow pitch qualification'))
        detail=details/(sha256(row['key'].encode()).hexdigest()+'.json');write_new(detail,dict(source=row,preprocessing=meta,comparisons=comparisons))
        reports.append(dict(source=row,strata=strata(row),preprocessing=meta,comparisons={arm:dict(loss=v['loss']) for arm,v in comparisons.items()},diagnostics=dict(path=str(detail.relative_to(out)),sha256=pin(detail))))
        if (i+1)%50==0:print('Scored',i+1,'of',len(good),flush=True)
    groups={}
    for row in reports:
        s=row['source'];base=(s['family'],s['role'],s['source'],s['articulation'])
        for dimension,value in (('all','all'),*row['strata'].items()):groups.setdefault((*base,dimension,value),[]).append(row)
    summaries=[]
    for (family,role,source,articulation,dimension,value),subset in sorted(groups.items()):
        w=weights([r['source'] for r in subset]);losses={arm:float(np.dot(w,[r['comparisons'][arm]['loss'] for r in subset])) for arm in f['models'][family]}
        summaries.append(dict(family=family,role=role,source=source,articulation=articulation,stratum=dimension,value=value,dynamic=value if dimension=='dynamic' else 'all' if dimension=='all' else 'stratified',
            count=len(subset),losses=losses,contrasts={kind:contrasts(losses,kind) for kind in ('prior','fit')}))
    write_new(out/'analysis.json',dict(rows=reports,rejected=bad,summary=summaries,pizzicato_exact_comparisons=pizz_checks,limits=p['limits']));protocol(out)
    require(pin(out/'frozen.json')==read(out/'evaluation-opened.json')['frozen_sha256'],'Models changed during evaluation')
    write_new(out/'complete.json',dict(frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('metadata');r.add_argument('iowa',type=Path);r.add_argument('tinysol',type=Path);r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    r=s.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('metadata',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','summary'):s.add_parser(name).add_argument('output',type=Path)
    r=s.add_parser('audition');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='metadata':metadata_audit(a.iowa.resolve(),a.tinysol.resolve(),a.output.resolve(),a.study.resolve())
    elif a.action=='register':register(a.parent.resolve(),a.metadata.resolve(),a.output.resolve())
    elif a.action=='fit':fit(a.output.resolve())
    elif a.action=='evaluate':evaluate(a.output.resolve())
    elif a.action=='summary':audit_summary(a.output.resolve())
    else:
        from scripts.georgia_bowed_physics import render as georgia
        georgia(a.study.resolve(),ROOT.parent/'submediant/build/georgia-flowing-conversation',a.output.resolve(),model_parser=parse_contact_candidate,candidate_config=BowedContactConfig,arms=tuple('fit'+cell for cell,s,b in CELLS))
