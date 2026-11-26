"""Compile maker-informed body hypotheses and test them without changing source DSP."""
import argparse
from dataclasses import replace
from pathlib import Path
from itertools import product
import json
import zipfile
from hashlib import sha256
import numpy as np
from pyiv import get_injector
from scripts.bowed_physics_study import ROOT,read,pin,StudyConfig
from scripts.expanded_bowed_study import protocol,qualified,weights,render,features,evaluate
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new
from submediant.bowed_geometry import BowedGeometryCompiler,BowedGeometryHypothesis
from submediant.bowed_physics import BowedPhysicsModel,TUNINGS
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require


class GeometryStudyConfig(StudyConfig):
    def get_geometry_compiler_class(self):return BowedGeometryCompiler
    def configure(self):
        super().configure()
        self.register(BowedGeometryCompiler,self.get_geometry_compiler_class(),singleton=True)


def register(parent,specs,out):
    require(not out.exists(),'Preserve geometry studies')
    old=read(parent/'protocol.json');frozen=read(parent/'frozen.json');complete=read(parent/'complete.json')
    require(pin(parent/'frozen.json')==complete['frozen_sha256'] and pin(parent/'protocol.json')==complete['protocol_sha256'],'Parent changed')
    require(pin(parent/'analysis.json')==complete['analysis_sha256'],'Parent analysis changed')
    files=[parent/'analysis.json',parent/'frozen.json',parent/'protocol.json',parent/'complete.json',parent/'training-inventory.json',parent/'training-qualification.json']
    require(pin(parent/'training-inventory.json')==frozen['training_inventory_sha256'] and pin(parent/'training-qualification.json')==frozen['training_qualification_sha256'],'Parent training evidence changed')
    hypotheses={};grids={}
    for family in TUNINGS:
        path=specs/(family+'.json');raw=path.read_text();h=BowedGeometryHypothesis.parse(raw);require(h.family==family,'Spec family mismatch')
        hypotheses[family]=json.loads(raw);files.append(path)
        grids[family]=sorted(set([h.body_length.nominal_mm,h.reference_body_length_mm,*[float(x) for x in np.linspace(h.body_length.minimum_mm,h.body_length.maximum_mm,5)]]))
    rows=[dict(r,optimizer=bool(r['optimizer'] and r['source']=='iowa')) for r in old['rows']]
    p=dict(old,format='submediant.bowed-geometry-study',parent=str(parent),rows=rows,
        priors={f:{path:frozen['models'][f][path+'-fit'] for path in ('scratch','extended')} for f in TUNINGS},
        geometry_specs=hypotheses,body_length_grids_mm=grids,input_sha256={str(path):pin(path) for path in files},
        selection='Exactly the previous metadata-selected Iowa training IDs; identical qualification. Body geometry only. Previous mixed-source fitted models are baselines. No development/evaluation/reserved selection.',
        search='Finite body-length grid:5uniform interval points plus nominal and baseline reference. Baseline included; accept strict training improvements only. Source/contact/decays/gains unchanged. No convergence or recovered-dimension claim.',
        limits=old['limits']+['All previous evaluation observations are exposed; this is retrospective evaluation.','Maker attributions apply only to Iowa; TinySOL is an unidentified-specimen diagnostic, already used in the mixed-source baseline.','Uniform body similarity is a proxy; source speaking lengths inactive. Ranges are authored, not manufacturer tolerances.'])
    # Copy only eligible training baseline losses; no evaluation criterion enters selection.
    selected={r['key'] for r in rows if r['optimizer']}
    parent_rows=read(parent/'analysis.json')['rows']
    p['baseline_training_losses']={r['source']['key']:{path:r['comparisons'][path+'-fit']['loss'] for path in ('scratch','extended')} for r in parent_rows if r['source']['key'] in selected and r['source']['role']=='train'}
    p['baseline_replay_absolute_tolerance']=1e-14
    compiler=get_injector(GeometryStudyConfig()).inject(BowedGeometryCompiler)
    preflight=[]
    for family in TUNINGS:
        h=BowedGeometryHypothesis.parse(canonical_json(hypotheses[family]))
        for path in ('scratch','extended'):
            base=BowedPhysicsModel.parse(canonical_json(p['priors'][family][path]))
            compiler.compile(base,h,h.reference_body_length_mm);compiler.compile(base,h)
            for length in grids[family]:
                try:
                    compiled=compiler.compile(base,h,length)
                    preflight.append(dict(family=family,path=path,body_length_mm=length,status='valid',model_identity=compiled.model.identity))
                except ValueError as e:preflight.append(dict(family=family,path=path,body_length_mm=length,status='rejected',reason=str(e)))
    p['candidate_preflight']=preflight
    source=snapshot();p['code_sha256']={n:sha256(b).hexdigest() for n,b in source.items()}
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in source.items():z.writestr(n,b)
    p['source_zip_sha256']=pin(out/'source.zip');write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    print('Registered',len([r for r in rows if r['optimizer']]),'Iowa training IDs; geometry grids',grids,flush=True)


def fit(out):
    p=protocol(out);require(not (out/'started.json').exists(),'Preserve started runs');write_new(out/'started.json',dict(phase='geometry-training'))
    parent=Path(p['parent']);previous_inventory=read(parent/'training-inventory.json')
    rows=[r for r in p['rows'] if r['optimizer']]
    require(all(r['source']=='iowa' and r['role']=='train' for r in rows),'Invalid geometry training access')
    inventory={r['key']:previous_inventory[r['key']] for r in rows};write_new(out/'training-inventory.json',inventory)
    injector=get_injector(GeometryStudyConfig());compiler=injector.inject(BowedGeometryCompiler);factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    good,bad=qualified(rows,inventory,analyzer)
    write_new(out/'training-qualification.json',dict(qualified=[dict(key=r['key'],**meta) for r,x,meta,y in good],rejected=bad))
    old_good={r['key'] for r in read(parent/'training-qualification.json')['qualified']}
    require({r['key'] for r,x,m,y in good}=={r['key'] for r in rows if r['key'] in old_good},'Parent training qualification drift')
    models={};fits={};translations={}
    for family in TUNINGS:
        refs=[v for v in good if v[0]['family']==family]
        require({r['physical_string'] for r,x,m,y in refs}=={'string-1','string-2','string-3','string-4'},'Missing string coverage')
        w=weights([r for r,x,m,y in refs]);h=BowedGeometryHypothesis.parse(canonical_json(p['geometry_specs'][family]));models[family]={};fits[family]={};translations[family]={}
        for path in ('scratch','extended'):
            base=BowedPhysicsModel.parse(canonical_json(p['priors'][family][path]));cache={};calls=0
            def loss(model):
                nonlocal calls
                if model.identity in cache:return cache[model.identity]
                values=[]
                for row,x,meta,target in refs:
                    y=render(factory,model,row);calls+=1;values.append(float(np.mean((features(analyzer,y,meta['f0'])-target)**2)))
                if model.identity==base.identity:
                    expected=[p['baseline_training_losses'][row['key']][path] for row,x,meta,target in refs]
                    require(np.allclose(values,expected,rtol=0,atol=p['baseline_replay_absolute_tolerance']),'Per-recording baseline replay changed')
                cache[model.identity]=float(np.dot(w,values));return cache[model.identity]
            baseline=compiler.compile(base,h,h.reference_body_length_mm);best=baseline;score=initial=loss(base)
            nominal=compiler.compile(base,h);nominal_loss=loss(nominal.model);trace=[]
            for length in p['body_length_grids_mm'][family]:
                try:c=compiler.compile(base,h,length)
                except ValueError as e:trace.append(dict(body_length_mm=length,status='rejected',reason=str(e)));continue
                value=loss(c.model);accepted=value<score;trace.append(dict(body_length_mm=length,loss=value,accepted=accepted,translation=c.report()))
                if accepted:best,score=c,value
            models[family].update({path+'-prior':base.payload(),path+'-nominal':nominal.model.payload(),path+'-fit':best.model.payload()})
            fits[family][path]=dict(initial_loss=initial,nominal_loss=nominal_loss,training_loss=score,render_calls=calls,trace=trace,selected_body_length_mm=best.body_length_mm,
                retained_baseline=best.model.identity==base.identity,weights={r['key']:v for (r,x,m,y),v in zip(refs,w)})
            translations[family][path]=dict(baseline=baseline.report(),nominal=nominal.report(),selected=best.report())
            print(family,path,'baseline',initial,'nominal',nominal_loss,'selected',score,'body_mm',best.body_length_mm,flush=True)
    protocol(out);write_new(out/'translations.json',translations)
    write_new(out/'frozen.json',dict(models=models,fit=fits,protocol_sha256=pin(out/'protocol.json'),training_inventory_sha256=pin(out/'training-inventory.json'),training_qualification_sha256=pin(out/'training-qualification.json'),translations_sha256=pin(out/'translations.json')))


def summary(out):
    f=read(out/'frozen.json');a=read(out/'analysis.json');complete=read(out/'complete.json')
    require(pin(out/'frozen.json')==complete['frozen_sha256'] and pin(out/'analysis.json')==complete['analysis_sha256'],'Completed geometry evidence changed')
    for family,path in product(TUNINGS,('scratch','extended')):
        fit=f['fit'][family][path];print(family,path,'selected mm',fit['selected_body_length_mm'],'train improvement %',round(100*(1-fit['training_loss']/fit['initial_loss']),3))
        for source in ('iowa','tinysol'):
            rows=[r for r in a['rows'] if r['source']['family']==family and r['source']['source']==source and r['source']['role']=='evaluation' and r['source']['articulation']=='arco']
            w=weights([r['source'] for r in rows]);values={arm:float(np.dot(w,[r['comparisons'][path+'-'+arm]['loss'] for r in rows])) for arm in ('prior','nominal','fit')}
            print(source,'nominal improvement %',round(100*(1-values['nominal']/values['prior']),3),'selected improvement %',round(100*(1-values['fit']/values['prior']),3))


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('specs',type=Path);r.add_argument('output',type=Path)
    for name in ('fit','evaluate','summary'):s.add_parser(name).add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='register':register(a.parent.resolve(),a.specs.resolve(),a.output.resolve())
    elif a.action=='fit':fit(a.output.resolve())
    elif a.action=='evaluate':evaluate(a.output.resolve())
    else:summary(a.output.resolve())
