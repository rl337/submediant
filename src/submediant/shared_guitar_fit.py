"""Bounded offline two-specimen damping experiment; no runtime model changes."""
from dataclasses import replace
import math
from .component_model import require
from .guitar_candidate import GuitarPhysicsModel
from .guitar_modeling import PHYSICS_PARAMETERS

STEPS=(.1,.04,.015)

def fit_models(models,score,shared,cancel=lambda:False):
    require(len(models)==2 and all(isinstance(m,GuitarPhysicsModel) for m in models),'Expected two magnetic guitar hypotheses')
    require(not shared or models[0].damping_slope==models[1].damping_slope,'Shared start must have equal slopes')
    cache={};calls=0;hits=0;trials=[];rejected=0
    def loss(index,model):
        nonlocal calls,hits
        if cancel():raise InterruptedError('Shared fitting cancelled')
        key=(index,model)
        if key not in cache:
            value=float(score(index,model));require(math.isfinite(value) and value>=0,'Invalid fitting loss')
            cache[key]=value;calls+=1
        else:hits+=1
        return cache[key]
    def objective(ms):return sum(loss(i,m) for i,m in enumerate(ms))/2
    current=tuple(models);best=objective(current);baseline=best
    coordinates=[(name,lo,hi,digits,indices) for name,lo,hi,digits in PHYSICS_PARAMETERS
        for indices in ([(0,1)] if shared and name=='damping_slope' else [(0,),(1,)])]
    for step in STEPS:
        for name,lo,hi,digits,indices in coordinates:
            for direction in (-1,1):
                value=round(min(hi,max(lo,getattr(current[indices[0]],name)+direction*step*(hi-lo))),digits)
                if all(getattr(current[i],name)==value for i in indices):continue
                proposed=list(current)
                try:
                    for i in indices:proposed[i]=replace(current[i],**{name:value})
                except ValueError:
                    rejected+=1;continue
                candidate=tuple(proposed);value_loss=objective(candidate)
                accepted=value_loss<best-1e-12
                trials.append(dict(step=step,parameter=name,specimens=list(indices),direction=direction,value=value,loss=value_loss,accepted=accepted))
                if accepted:current,best=candidate,value_loss
    return current,dict(loss=best,baseline_loss=baseline,specimen_losses=[loss(i,m) for i,m in enumerate(current)],
        proposals=len(trials),specimen_objective_calls=calls,cache_hits=hits,rejected_geometry=rejected,trials=trials,
        parameter_count=len(coordinates),termination='fixed-schedule-complete; not convergence',
        bound_contacts=[[name for name,lo,hi,d in PHYSICS_PARAMETERS if min(abs(getattr(m,name)-lo),abs(getattr(m,name)-hi))<=10**(-d)] for m in current])
