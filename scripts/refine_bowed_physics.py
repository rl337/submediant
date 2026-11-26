"""Training-only repeated coordinate refinement of frozen playable bowed models."""
from dataclasses import replace
from pathlib import Path
import json,zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_physics_study import (read,pin,StudyConfig,load_reference,probe,rounded_model,score_frozen)
from scripts.physics_batch_study import vector
from scripts.physical_modeler import snapshot
from scripts.auto_modeler import write_new
from submediant.bowed_physics import BowedPhysicsModel,TUNINGS
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.spectral_energy import BandEnergyAnalyzer
from submediant.instrument_description import canonical_json
from submediant.component_model import require

STEPS=(.06,.02,.006)
SWEEPS=4

def coordinate_refine(start,loss):
    """Fixed training-only schedule; all moves logged, no scoring data accepted."""
    best=start;score=initial=loss(start);trace=[];rounds=[];cache={start.identity:score};calls=1
    for step in STEPS:
        before=score;sweeps=0
        for sweep in range(SWEEPS):
            improved=False;sweeps+=1
            for name,lo,hi in start.bounds:
                for sign in (-1,1):
                    candidate=rounded_model(best,**{name:min(hi,max(lo,getattr(best,name)+sign*step*(hi-lo)))})
                    cached=candidate.identity in cache
                    if not cached:cache[candidate.identity]=loss(candidate);calls+=1
                    value=cache[candidate.identity];accepted=value<score
                    trace.append(dict(step=step,sweep=sweep,parameter=name,value=getattr(candidate,name),loss=value,accepted=accepted,cached=cached))
                    if accepted:best,score=candidate,value;improved=True
            if not improved:break
        rounds.append(dict(step=step,sweeps=sweeps,before=before,after=score,model=best.payload()))
    return best,dict(initial_loss=initial,training_loss=score,unique_objective_calls=calls,proposals=len(trace),rounds=rounds,trace=trace)

def refine(source,out):
    require(not out.exists(),'Preserve refinement runs')
    complete=read(source/'complete.json');previous=read(source/'frozen.json');old=read(source/'protocol.json')
    require(pin(source/'frozen.json')==complete['frozen_sha256'] and pin(source/'protocol.json')==complete['protocol_sha256'],'Parent evidence changed')
    p=dict(old,priors={f:{path:previous['models'][f][path+'-fit'] for path in ('scratch','extended')} for f in TUNINGS},
        parent=dict(directory=str(source),frozen_sha256=pin(source/'frozen.json'),complete_sha256=pin(source/'complete.json')),
        search='Warm start from previous fits. Fixed normalized steps .06,.02,.006, up to4 complete sweeps each, stop each scale after nonimproving sweep; strict training improvements only; exact-model cache. Maximum144 scratch/72 extended proposals per family. No convergence claim.',
        exposure=old['exposure']+' A4 and pizzicato scores have already been examined; retained as development diagnostics, never optimizer inputs.')
    files=snapshot();p['code_sha256']={n:__import__('hashlib').sha256(b).hexdigest() for n,b in files.items()}
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    p['source_zip_sha256']=pin(out/'source.zip')
    write_new(out/'protocol.json',p);write_new(out/'registered.json',dict(protocol_sha256=pin(out/'protocol.json')))
    injector=get_injector(StudyConfig());factory=injector.inject(BowedInstrumentFactory);analyzer=injector.inject(BandEnergyAnalyzer)
    models={};fits={}
    try:
        for family in TUNINGS:
            rows=[r for r in p['rows'] if r['family']==family and r['role']=='train']
            require(len(rows)==2 and all(r['Articulation']=='arco' for r in rows),'Unexpected training selection')
            refs=[load_reference(r) for r in rows];targets=[vector(analyzer,x,m['f0']) for x,m in refs]
            models[family]={};fits[family]={}
            for path in ('scratch','extended'):
                start=BowedPhysicsModel.parse(canonical_json(p['priors'][family][path]));renders=0
                def loss(m):
                    nonlocal renders
                    values=[]
                    for r,y in zip(rows,targets):
                        x=probe(factory,m,r['pitch']);renders+=1
                        values.append(float(np.mean((vector(analyzer,x,440*2**((r['pitch']-69)/12))-y)**2)))
                    return float(np.mean(values))
                best,trace=coordinate_refine(start,loss)
                require(abs(trace['initial_loss']-previous['fit'][family][path]['training_loss'])<1e-14,'Parent training replay changed')
                trace['render_calls']=renders
                models[family][path+'-prior']=start.payload();models[family][path+'-fit']=best.payload();fits[family][path]=trace
                write_new(out/(family+'-'+path+'-training.json'),trace)
                print(family,path,trace['initial_loss'],'->',trace['training_loss'],'renders',renders,flush=True)
        require(pin(source/'frozen.json')==p['parent']['frozen_sha256'],'Parent changed during refinement')
        write_new(out/'frozen.json',dict(models=models,fit=fits,protocol_sha256=pin(out/'protocol.json')))
        write_new(out/'evaluation-opened.json',dict(frozen_sha256=pin(out/'frozen.json')))
        score_frozen(out,out.with_name(out.name+'-report'))
    except BaseException as e:write_new(out/'failed.json',dict(error=str(e)));raise
