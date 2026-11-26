"""Bounded per-recording bow-position profiling during fitting and evaluation."""
import argparse,json,zipfile,time
from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass,replace
from itertools import product
import numpy as np
from pyiv import get_injector
from scripts.bowed_physics_study import ROOT,read,pin
from scripts.bowed_end_to_end_study import optimize,train_inventory
from scripts.bowed_ablation_study import recording_loss
from scripts.bowed_contact_study import ContactStudyConfig,strata
from scripts.expanded_bowed_study import protocol,qualified,weights,render,features
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new
from submediant.bowed_contact import BowedContactModel,BowedContactConfig,parse_contact_candidate
from submediant.bowed_physics import TUNINGS
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require,number

STEPS=(.20,.06,.015,.005)
NEAR_OPTIMAL_FRACTION=.02


def position_grid(default):
    number(default,.04,.16,'Default contact position')
    return (default,*(float(x) for x in np.linspace(.04,.16,9) if abs(float(x)-default)>1e-12))


def select_profile(curve):
    require(bool(curve),'Empty position profile')
    for entry in curve:
        number(entry['position'],.04,.16,'Profile position');require(np.isfinite(entry['loss']) and entry['loss']>=0,'Invalid profile loss')
    best=0
    for i,entry in enumerate(curve):
        if entry['loss']<curve[best]['loss']:best=i
    threshold=curve[best]['loss']+NEAR_OPTIMAL_FRACTION*max(curve[0]['loss'],1e-15)
    near=sorted(entry['position'] for entry in curve if entry['loss']<=threshold)
    beta=curve[best]['position']
    return dict(index=best,selected_position=beta,fixed_loss=curve[0]['loss'],profiled_loss=curve[best]['loss'],
        boundary=abs(beta-.04)<1e-12 or abs(beta-.16)<1e-12,near_optimal_positions=near,near_optimal_count=len(near),
        near_optimal_span=[min(near),max(near)],ambiguity_rule='Within2%of default loss above the grid minimum; not a confidence interval.')

@dataclass(frozen=True)
class PositionFitState:
    model: BowedContactModel
    rolloff: float
    contact_width: float
    damping: float
    def __post_init__(self):
        require(isinstance(self.model,BowedContactModel) and not self.model.scale_position and not self.model.scale_width,'Expected fixed-fraction contact model')
        for name,lo,hi in self.bounds:number(getattr(self,name),lo,hi,name)
    @classmethod
    def initial(cls,model):return cls(model,model.rolloff,model.contact_width,model.damping)
    @property
    def bounds(self):return (('rolloff',.5,2),('contact_width',.002,.018),('damping',0,.008))
    def compile(self):return replace(self.model,rolloff=self.rolloff,contact_width=self.contact_width,damping=self.damping)

class PositionProfiler:
    """Owning offline service; cache full training losses, never validation choices."""
    def __init__(self,factory:BowedInstrumentFactory,analyzer:BandEnergyAnalyzer):
        self.factory=factory;self.analyzer=analyzer;self.cache={};self.renders=0;self.hits=0
    def training(self,model,reference):
        require(isinstance(model,BowedContactModel) and not model.scale_position and not model.scale_width,'Position profiling requires fixed fractions')
        row,x,meta,target=reference;require(row['role']=='train' and row['articulation']=='arco','Position fitting requires training arco')
        curve=[]
        for beta in position_grid(model.bow_fraction):
            candidate=replace(model,bow_fraction=beta);key=('full-one-second-training',row['key'],meta['sha256'],meta['f0'],meta.get('onset_frame',0),len(x),candidate.identity)
            if key not in self.cache:
                y=render(self.factory,candidate,row);self.renders+=1
                self.cache[key]=recording_loss(self.analyzer,y,target,meta['f0'])
            else:self.hits+=1
            curve.append(dict(position=beta,loss=self.cache[key]))
        return dict(**select_profile(curve),curve=curve)
    def evaluation(self,model,reference):
        require(isinstance(model,BowedContactModel) and not model.scale_position and not model.scale_width,'Position profiling requires fixed fractions')
        row,x,meta,target=reference;require(row['articulation'] in ('arco','pizz'),'Unsupported profiling articulation');require(row['role'] in ('train','development','evaluation'),'Forbidden evaluation role')
        early_target=features(self.analyzer,x[:12000],meta['f0']);late_target=features(self.analyzer,x[12000:],meta['f0'])
        applicable=row['articulation']=='arco';grid=position_grid(model.bow_fraction) if applicable else (model.bow_fraction,)
        curve=[];audio=[]
        for beta in grid:
            y=render(self.factory,replace(model,bow_fraction=beta),row);self.renders+=1;audio.append(y)
            curve.append(dict(position=beta,loss=recording_loss(self.analyzer,y,target,meta['f0']),
                early_loss=recording_loss(self.analyzer,y[:12000],early_target,meta['f0']),
                late_loss=recording_loss(self.analyzer,y[12000:],late_target,meta['f0'])))
        metrics=dict(fixed_full=curve[0]['loss'],fixed_late=curve[0]['late_loss'])
        if not applicable:return dict(applicable=False,reason='Pizzicato has no bow position',metrics=metrics,curve=[]),dict(default=audio[0])
        full=select_profile(curve);early=select_profile([dict(position=c['position'],loss=c['early_loss']) for c in curve])
        metrics.update(profiled_full=full['profiled_loss'],early_calibrated_late=curve[early['index']]['late_loss'])
        return dict(applicable=True,metrics=metrics,full_profile=full,early_profile=early,curve=curve),dict(default=audio[0],profiled=audio[full['index']],early_calibrated=audio[early['index']])

class PositionStudyConfig(ContactStudyConfig):
    def get_position_profiler_class(self):return PositionProfiler
    def configure(self):
        super().configure();self.register(PositionProfiler,self.get_position_profiler_class(),singleton=True)


def register(parent,out):
    require(not out.exists(),'Preserve experiments');old=read(parent/'protocol.json');f=read(parent/'frozen.json');c=read(parent/'complete.json');inputs=[]
    for name in ('protocol','frozen','analysis'):
        path=parent/(name+'.json');require(pin(path)==c[name+'_sha256'],'Parent completion mismatch');inputs.append(path)
    for name in ('training-inventory','training-qualification'):
        path=parent/(name+'.json');require(pin(path)==f[name.replace('-','_')+'_sha256'],'Parent training evidence mismatch');inputs.append(path)
    inputs.extend((parent/'complete.json',parent/'evaluation-inventory.json'))
    priors={};preflight=[]
    for family in TUNINGS:
        model=parse_contact_candidate(canonical_json(f['models'][family]['fit00']));priors[family]=model.payload();state=PositionFitState.initial(model)
        for values in product(*[(lo,hi) for name,lo,hi in state.bounds]):
            candidate=replace(state,**{name:v for (name,lo,hi),v in zip(state.bounds,values)}).compile()
            for beta in position_grid(candidate.bow_fraction):preflight.append(replace(candidate,bow_fraction=beta).identity)
    p=dict(old,format='submediant.bowed-position-profile',parent=str(parent),priors=priors,candidate_preflight=preflight,
        input_sha256={**old['input_sha256'],**{str(path):pin(path) for path in inputs}},
        selection='Same31Iowa training arco recordings. Existingmatched00model seed; body/default position fixed. Reprofile each recording at every shared-parameter candidate; all3families freeze before validation adaptation.',
        search=dict(shared_objective_cap=25,steps=STEPS,position_grid='9uniform points .04..16 plus unchanged default, deduplicated1e-12; defaultfirst/strictimprovement',
            max_positions_per_recording=10,training_render_cap=7750,near_optimal_fraction=NEAR_OPTIMAL_FRACTION),
        observation=dict(full_frames=[0,24000],calibration_frames=[0,12000],score_frames=[12000,24000],
            conditioning='Onset and F0 qualification use the existing full clip. Temporal transfer is not independent-recording or wholly untouched validation.'),
        limits=['Retrospective recordings; reserved audio remains unopened.',
            'Full-clip profiled loss uses the target to choose position and improves by construction; it is conditional reconstruction, not blind prediction.',
            'Temporal calibration/score halves share player, instrument, recording chain and full-clip onset/F0 qualification.',
            'Best tested grid position is model-dependent and may absorb other errors; not a continuous optimum or measured bow position.',
            'Position is effective fraction of current sounding-string length; no pitch scaling. Width/body/default position fixed during each position search.',
            'Shared fitting changes rolloff, footprint and damping only; family body/default position remain frozen.',
            'Pizzicato profiling not applicable. Global model selection never uses validation; no promotion.'])
    files=snapshot();p['code_sha256']={name:sha256(data).hexdigest() for name,data in files.items()};out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p['source_zip_sha256']=pin(out/'source.zip');write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    print('Registered3profiled fits;25shared objectives each;<=7750training renders',flush=True)


def fit(out):
    p=protocol(out);write_new(out/'started.json',dict(phase='training'))
    injector=get_injector(PositionStudyConfig());profiler=injector.inject(PositionProfiler);analyzer=injector.inject(BandEnergyAnalyzer)
    rows,inventory=train_inventory(out,p);require(all(r['articulation']=='arco' for r in rows),'Unexpected training articulation');good,bad=qualified(rows,inventory,analyzer)
    parent_qualification=read(Path(p['parent'])/'training-qualification.json')['qualified']
    require({r['key']:m for r,x,m,y in good}=={r['key']:{k:v for k,v in r.items() if k!='key'} for r in parent_qualification},'Training identity or preprocessing drift')
    write_new(out/'training-qualification.json',dict(qualified=[dict(key=r['key'],**m) for r,x,m,y in good],rejected=bad))
    models={};fits={}
    for family in TUNINGS:
        refs=[r for r in good if r[0]['family']==family];w=weights([r[0] for r in refs]);model=parse_contact_candidate(canonical_json(p['priors'][family]));state=PositionFitState.initial(model)
        cache={};evaluations=[];began=time.monotonic();before=profiler.renders;hits_before=profiler.hits
        def loss(candidate):
            if candidate.identity in cache:return cache[candidate.identity]
            require(len(cache)<25,'Shared objective cap exceeded');profiles={ref[0]['key']:profiler.training(candidate,ref) for ref in refs}
            require(profiler.renders<=7750,'Training render cap exceeded')
            value=float(np.dot(w,[profiles[ref[0]['key']]['profiled_loss'] for ref in refs]));require(np.isfinite(value),'Invalid shared objective')
            cache[candidate.identity]=value;evaluations.append(dict(model_identity=candidate.identity,parameters={n:getattr(candidate,n) for n,lo,hi in state.bounds},profiled_training_loss=value,profiles=profiles));return value
        selected,best,trace=optimize(state,lambda s:s.compile(),loss,STEPS)
        require(best.bow_fraction==model.bow_fraction and best.resolved_profile==model.resolved_profile and best.body_gain==model.body_gain,'Frozen body/default changed')
        trace.update(shared_objective_evaluations=len(cache),render_calls=profiler.renders-before,position_cache_hits=profiler.hits-hits_before,elapsed_seconds=time.monotonic()-began,
            weights={ref[0]['key']:v for ref,v in zip(refs,w)},global_evaluations=evaluations)
        parent_trace=read(Path(p['parent'])/'frozen.json')['fit'][family]['fit00']
        require(trace['weights']==parent_trace['weights'],'Training weights changed')
        baseline=float(np.dot(w,[evaluations[0]['profiles'][ref[0]['key']]['fixed_loss'] for ref in refs]))
        require(abs(baseline-parent_trace['training_loss'])<1e-15,'Parent fixed training loss drift')
        trace['parent_fixed_training_loss']=baseline
        fits[family]=trace;models[family]=dict(parent=model.payload(),fitted=best.payload());write_new(out/(family+'-fit.json'),dict(models=models[family],fit=trace))
        print(family,trace['initial_loss'],'->',trace['training_loss'],'shared objectives',len(cache),'renders',trace['render_calls'],flush=True)
    protocol(out);write_new(out/'frozen.json',dict(models=models,fit=fits,protocol_sha256=pin(out/'protocol.json'),training_inventory_sha256=pin(out/'training-inventory.json'),training_qualification_sha256=pin(out/'training-qualification.json'),total_training_renders=profiler.renders))
    write_new(out/'fit-complete.json',dict(frozen_sha256=pin(out/'frozen.json')));print('All3shared models frozen',flush=True)


def evaluate(out):
    p=protocol(out);f=read(out/'frozen.json');require(f['protocol_sha256']==pin(out/'protocol.json'),'Frozen protocol changed')
    require(pin(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256'],'Frozen selection changed')
    for name in ('training-inventory','training-qualification'):require(pin(out/(name+'.json'))==f[name.replace('-','_')+'_sha256'],'Training evidence changed')
    write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
    rows=[r for r in p['rows'] if r['role'] in ('train','development','evaluation') and not r.get('excluded')]
    old_inventory=read(Path(p['parent'])/'evaluation-inventory.json');inventory={r['key']:old_inventory[r['key']] for r in rows};write_new(out/'evaluation-inventory.json',inventory)
    injector=get_injector(PositionStudyConfig());profiler=injector.inject(PositionProfiler);analyzer=injector.inject(BandEnergyAnalyzer);timbre=injector.inject(InstrumentTimbreAnalyzer)
    good,bad=qualified(rows,inventory,analyzer);write_new(out/'evaluation-qualification.json',dict(qualified=len(good),rejected=bad))
    previous={r['source']['key']:r for r in read(Path(p['parent'])/'analysis.json')['rows']};require({r['key'] for r,x,m,y in good}==set(previous),'Evaluation qualification drift')
    details=out/'diagnostics';details.mkdir();reports=[];pizz_checks=0
    render_cap=sum(20 if ref[0]['articulation']=='arco' else 2 for ref in good)
    for i,ref in enumerate(good):
        row,x,meta,target=ref;comparisons={};metrics={};parent_pizz=None
        for arm,payload in f['models'][row['family']].items():
            model=parse_contact_candidate(canonical_json(payload));result,audio=profiler.evaluation(model,ref)
            require(profiler.renders<=render_cap,'Validation render cap exceeded')
            if arm=='parent':
                require(abs(result['metrics']['fixed_full']-previous[row['key']]['comparisons']['fit00']['loss'])<1e-14,'Historical fixed loss drift')
                if row['articulation']=='pizz':parent_pizz=audio['default']
            elif row['articulation']=='pizz':np.testing.assert_array_equal(parent_pizz,audio['default']);pizz_checks+=1
            # Timbre reports use the complete aligned clip; half-window scores are not mislabeled attacks.
            comparisons[arm]=dict(profile=result,timbre={name:timbre.compare(x,y,sample_rate=24000,fundamental_hz=meta['f0'],partial_ratios=tuple(range(1,13)),anchor_source='Full-clip onset/F0 qualification retained; full-clip timbre diagnostics') for name,y in audio.items()})
            metrics[arm]=dict(**result['metrics'],position_profile={k:v for k,v in result.items() if k not in ('metrics','curve')},curve=result['curve'])
        detail=details/(sha256(row['key'].encode()).hexdigest()+'.json');write_new(detail,dict(source=row,preprocessing=meta,comparisons=comparisons))
        reports.append(dict(source=row,strata=strata(row),preprocessing=meta,comparisons=metrics,diagnostics=dict(path=str(detail.relative_to(out)),sha256=pin(detail))))
        if (i+1)%50==0:print('Scored',i+1,'of',len(good),'renders',profiler.renders,flush=True)
    groups={}
    for row in reports:
        s=row['source'];base=(s['family'],s['role'],s['source'],s['articulation'])
        for dimension,value in (('all','all'),*row['strata'].items()):groups.setdefault((*base,dimension,value),[]).append(row)
    summaries=[]
    for (family,role,source,articulation,dimension,value),subset in sorted(groups.items()):
        w=weights([r['source'] for r in subset]);arms={}
        for arm in ('parent','fitted'):
            names=('fixed_full','fixed_late','profiled_full','early_calibrated_late') if articulation=='arco' else ('fixed_full','fixed_late')
            arms[arm]={name:float(np.dot(w,[r['comparisons'][arm][name] for r in subset])) for name in names}
            if articulation=='arco':
                for selection in ('full_profile','early_profile'):
                    selections=[r['comparisons'][arm]['position_profile'][selection] for r in subset]
                    arms[arm][selection]=dict(boundary_count=sum(s['boundary'] for s in selections),default_selected_count=sum(s['index']==0 for s in selections),
                        mean_near_optimal_count=float(np.mean([s['near_optimal_count'] for s in selections])),positions=[s['selected_position'] for s in selections])
        summaries.append(dict(family=family,role=role,source=source,articulation=articulation,stratum=dimension,value=value,count=len(subset),arms=arms))
    write_new(out/'analysis.json',dict(rows=reports,rejected=bad,summary=summaries,total_renders=profiler.renders,render_cap=render_cap,pizzicato_exact_comparisons=pizz_checks,limits=p['limits']));protocol(out)
    require(pin(out/'frozen.json')==read(out/'evaluation-opened.json')['frozen_sha256'],'Models changed during evaluation')
    write_new(out/'complete.json',dict(frozen_sha256=pin(out/'frozen.json'),analysis_sha256=pin(out/'analysis.json'),protocol_sha256=pin(out/'protocol.json')))


def summary(out):
    p=protocol(out);f=read(out/'frozen.json');a=read(out/'analysis.json');c=read(out/'complete.json')
    for key in ('protocol','frozen','analysis'):require(pin(out/(key+'.json'))==c[key+'_sha256'],'Completion changed')
    require(pin(out/'source.zip')==p['source_zip_sha256'],'Source archive changed')
    require(pin(out/'frozen.json')==read(out/'fit-complete.json')['frozen_sha256']==read(out/'evaluation-opened.json')['frozen_sha256'],'Freeze changed')
    for name in ('training-inventory','training-qualification'):require(pin(out/(name+'.json'))==f[name.replace('-','_')+'_sha256'],'Training evidence changed')
    require(f['total_training_renders']<=7750 and a['total_renders']<=a['render_cap'],'Render cap exceeded')
    parent=read(Path(p['parent'])/'frozen.json')
    for family,t in f['fit'].items():
        require(t['shared_objective_evaluations']<=25,'Shared call cap exceeded')
        require(t['weights']==parent['fit'][family]['fit00']['weights'],'Training weights changed')
    for r in a['rows']:
        require(r['source']['role']!='reserved','Reserved data accessed');require(pin(out/r['diagnostics']['path'])==r['diagnostics']['sha256'],'Diagnostic changed')
        for arm in ('parent','fitted'):
            if r['source']['articulation']=='arco':require(r['comparisons'][arm]['profiled_full']<=r['comparisons'][arm]['fixed_full'],'Profile fallback failed')
    for row in a['summary']:
        if row['role']=='evaluation' and row['stratum']=='all':print(json.dumps(row),flush=True)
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
        georgia(a.study.resolve(),ROOT.parent/'submediant/build/georgia-flowing-conversation',a.output.resolve(),model_parser=parse_contact_candidate,candidate_config=BowedContactConfig,arms=('parent','fitted'))
