"""Calibration of Submediant 122cdc8 rock-kit cymbals (native 24 kHz)."""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
import sys
import types
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution
from scipy.io import wavfile
from acoustics import describe, load, prepare, score

# Load the exact DSP modules without initializing the optional Studio/DI app.
def import_native(source):
    p = types.ModuleType("submediant")
    p.__path__ = [str(source.resolve()/ "src/submediant")]
    sys.modules["submediant"] = p
    from submediant.percussion_dsp import CymbalAudio
    from submediant.percussion_models import rock_pieces, CymbalExcitation
    from submediant.percussion_events import CymbalStrike, HatPosition, HatState, StrikeZone
    from submediant.component_model import RATE
    return CymbalAudio, rock_pieces, CymbalExcitation, CymbalStrike, HatPosition, HatState, StrikeZone, RATE

def plain(d):
    return {k:round(float(v), 2) for k,v in d.items() if np.isscalar(v)}

def fit(z):
    CymbalAudio, rock_pieces, CymbalExcitation, CymbalStrike, HatPosition, HatState, StrikeZone, rate = import_native(z.source)
    ishat=z.voice=="hat"
    ident="hi-hat" if ishat else z.voice
    raw=next(p for p in rock_pieces() if p.id==ident)
    zone = StrikeZone.EDGE if ident=="crash" else StrikeZone.BOW
    states={"hhc":1.3,"hho":3.2} if ishat else {ident:5.0}
    baseline_profile=next(x for x in raw.excitations if x.zone is zone)
    p_value=lambda p, name: getattr(p, name).as_dsp_float()
    # Decay ratio is held at the native zone value. Jointly varying it and
    # the global time gives two indistinguishable controls on each articulation.
    base_dict={"tuning":p_value(raw,"tuning"),"decay":p_value(raw,"decay"),
               "bell":p_value(baseline_profile,"bell"),"wash":p_value(baseline_profile,"wash")}
    if ishat:
        base_dict.update(closed_decay=p_value(raw,"closed_decay"),bottom_ratio=p_value(raw,"bottom_ratio"))
    bounds={"tuning":(80,999),"decay":(.1,3),"bell":(0,1),"wash":(.001,1)}
    if ishat:
        bounds.update(closed_decay=(.05,.9), bottom_ratio=(.80,1.20))
    keys=list(bounds)

    def get_piece(q):
        changes={k:round(float(v), 2) for k,v in q.items() if k not in {"bell","wash"}}
        changes["tuning"]=round(changes["tuning"])
        # Passing a quantized raw value through the model constructor exercises
        # the typed bounds rather than tuning a simulation surrogate.
        ex=tuple(replace(e, bell=round(float(q["bell"]), 3),wash=round(float(q["wash"]), 3)) if e.zone is zone else e for e in raw.excitations)
        return replace(raw,excitations=ex,**changes)

    def render(piece, state, seed):
        ev=[CymbalStrike("one-shot",0,piece.id,.8,zone)]
        if state=="hho":
            ev.insert(0,HatPosition("open",0,piece.id,HatState.OPEN))
        n=round(rate*states[state])
        if not ishat:
            return CymbalAudio(piece,seed).process(ev,{},n).outputs["out"]
        return sum(CymbalAudio(piece,seed,ratio,gain).process(ev,{},n).outputs["out"]
                   for ratio,gain in [(1,.65),(piece.bottom_ratio.as_dsp_float(),.35)])
    def describe_audio(a,key):
        return describe(prepare(a,rate,states[key]),rate)
    targets = {}
    for key,sec in states.items():
        entries = [(z.refs/f"{key}_{s}.wav",split) for split,members in
                   [("fit",z.fit),("same-kit-heldout",z.held)] for s in members]
        for f in z.independent:
            tag, sep, name=f.partition("=")
            if not sep: raise ValueError("independent references require VOICE=PATH")
            if tag==key:
                entries.append((Path(name),"independent-heldout"))
        targets[key]=[(p,split,describe_audio(load(p,rate),key)) for p,split in entries]
    train={k:[a for p,s,a in v if s=="fit"] for k,v in targets.items()}
    seeds=[338,723]
    base={k:[describe_audio(render(raw,k,sd),k) for sd in seeds] for k in states}
    n_eval=0
    best=float('inf')
    def loss(v):
        nonlocal n_eval,best
        values=dict(zip(keys,v))
        if ishat and values["closed_decay"]>values["decay"]:
            return 90+(values["closed_decay"]-values["decay"])
        piece=get_piece(values)
        rms=[]
        for key in states:
            clips=[describe_audio(render(piece,key,sd),key) for sd in seeds]
            rms += [score(a,b)["weighted_distance"] for a in clips for b in train[key]]
        n_eval += 1
        result=float(np.mean(rms))
        if result<best:
            best=result
            print("best",z.voice,n_eval,round(best,4),flush=True)
        return result
    result=differential_evolution(loss,list(bounds.values()),x0=np.array([base_dict[k] for k in keys]),
                                  maxiter=z.iters,popsize=6,rng=np.random.default_rng(337),
                                  polish=False,tol=.0015)
    piece=get_piece(dict(zip(keys,result.x)))
    params={k:p_value(piece,k) for k in keys if k not in {"bell","wash"}}
    fitted_profile=next(x for x in piece.excitations if x.zone is zone)
    params.update(bell=p_value(fitted_profile,"bell"),wash=p_value(fitted_profile,"wash"),
                  zone_decay_ratio=p_value(fitted_profile,"decay_ratio"))
    z.out.mkdir(exist_ok=True,parents=True)
    table={}
    for key in states:
        out=render(piece,key,seeds[0])
        wavfile.write(z.out/f"{key}-native-baseline.wav",rate,render(raw,key,seeds[0]).astype(np.float32))
        wavfile.write(z.out/f"{key}-native-fit.wav",rate,out.astype(np.float32))
        fitted=[describe_audio(render(piece,key,sd),key) for sd in seeds]
        comparisons=[]
        for path,split,target in targets[key]:
            average = lambda d: {k:float(np.mean([x[k] for x in d])) for k in d[0]}
            comparisons.append(dict(file=str(path),split=split,target=plain(target),
                               baseline=average([score(v,target) for v in base[key]]),
                               fitted=average([score(v,target) for v in fitted])))
        within = [score(t,v)["weighted_distance"] for i,t in enumerate(train[key]) for v in train[key][:i]]
        table[key]=dict(baseline=plain(base[key][0]),fitted=plain(fitted[0]),comparisons=comparisons,
                        target_pair_distance_mean=float(np.mean(within)),duration=states[key])
    report=dict(commit="122cdc86719d0b819dd15e66b72bfa13ee4409f2",
                sample_rate=rate,zone=zone.value,native_parameters=params,native_defaults=base_dict,
                valid_evaluations=n_eval,render_seeds=seeds,voices=table)
    (z.out/f"{z.voice}-native-fit.json").write_text(json.dumps(report,indent=2)+"\n")
    print("completed",z.voice,n_eval,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("voice",choices=["hat","crash","ride"])
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--refs",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path(__file__).parent)
    p.add_argument("--fit",nargs="+",default=["vl2_rr1","vl2_rr2","vl2_rr3"])
    p.add_argument("--held",nargs="+",default=["vl3_rr1","vl3_rr2","vl3_rr3"])
    p.add_argument("--independent",nargs="+",default=[])
    p.add_argument("--iters",type=int,default=32)
    fit(p.parse_args())
