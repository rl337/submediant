"""Bounded post-hoc compromise after the full decay fit failed balance guards."""
from pathlib import Path
import json
import zipfile
import numpy as np
from pyiv import get_injector
from submediant.component_model import require
from submediant.sonic_model import SonicModel,SonicNote
from scripts.marimba_damping_study import ROOT,OUT as PRIOR,BASE,checked,inputs,DampingConfig,DampingStudy
from scripts.instrument_timbre_study import write_new
from scripts.mallet_timbre_backfill import checksum

OUT=ROOT/'build/marimba-damping-blend-v1'
ALPHAS=(0.,.025,.05,.075,.1,.15,.2,.3,.4,.5,.75,1.)


def gates(rows,baseline,policy):
    def mean(records,key):return float(np.mean([r[key] for r in records]))
    return dict(decay=mean(rows,'decayLoss')<=policy['checkDecayRatio']*mean(baseline,'decayLoss'),
        original=mean(rows,'originalLoss')<=policy['checkOriginalLossRatio']*mean(baseline,'originalLoss'),
        perNote=all(r['originalLoss']<=policy['perCheckNoteOriginalLossRatio']*max(b['originalLoss'],policy['lossFloor']) for r,b in zip(rows,baseline)),
        brightness=mean(rows,'centroidHzMAE')<=mean(baseline,'centroidHzMAE')+policy['attackCentroidMeanAbsoluteErrorIncreaseHz'],
        highShare=mean(rows,'above4F0ShareMAE')<=mean(baseline,'above4F0ShareMAE')+policy['attackAbove4F0MeanAbsoluteErrorIncrease'],
        headroom=all(r['peak']<1 for r in rows))


def run():
    p=checked();require(not OUT.exists(),'Blend experiment exists; preserve it')
    failed=json.loads((PRIOR/'evaluation.json').read_text());require(not failed['accepted'],'Expected failed full correction')
    fitted=json.loads((PRIOR/'fit.json').read_text());model,hits,sources=inputs()
    start=np.array(p['starts'][0]);end=np.array(fitted['parameters']);engine=get_injector(DampingConfig()).inject(DampingStudy)
    lookup={n.pitch:n.response for n in model.notes};ratios={pitch:tuple(m.frequency_hz/r.modes[0].frequency_hz for m in r.modes) for pitch,r in lookup.items()}
    code_paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__),ROOT/'scripts/marimba_damping_study.py']
    registration=dict(alphas=ALPHAS,baselineSha256=checksum(BASE),priorProtocolSha256=checksum(PRIOR/'protocol.json'),
        priorFitSha256=checksum(PRIOR/'fit.json'),priorEvaluationSha256=checksum(PRIOR/'evaluation.json'),sources=sources,
        acceptance=p['acceptance'],training=p['training'],check=p['check'],
        code={str(path.relative_to(ROOT)):checksum(path) for path in code_paths},
        selection='Lowest even-note decay loss among nonzero blends satisfying all unchanged acceptance guards. Freeze choice before one odd-note check. Baseline fallback if none qualify or check fails.',
        qualification='Post-hoc development compromise prompted by failed full damping correction. Same previously examined recordings; odd notes are not an independent holdout. No gate relaxation.')
    OUT.mkdir(parents=True);write_new(OUT/'registration.json',registration)
    with zipfile.ZipFile(OUT/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for path in code_paths:archive.write(path,str(path.relative_to(ROOT)))
    reference={pitch:dict(features=engine.features.measure(h.samples,h.measured_f0),
        power=engine.band_power(h.samples,h.measured_f0,ratios[pitch]),
        brightness=engine.timbre.analyze(h.samples[:3600],sample_rate=24000,fundamental_hz=h.measured_f0).report()['brightness'][0]) for pitch,h in hits.items()}
    renders=0
    def response(pitch,alpha):return lookup[pitch] if alpha==0 else engine.response(lookup[pitch],(1-alpha)*start+alpha*end,pitch)
    def measure(alpha,pitches):
        nonlocal renders
        rows=[]
        for pitch in pitches:
            h=hits[pitch];samples=engine.renderer.render(response(pitch,alpha)).samples;renders+=1
            a=engine.features.measure(samples,h.measured_f0);r=(a['vector']-reference[pitch]['features']['vector'])*engine.features.scale
            d=engine.residual(reference[pitch]['power'],engine.band_power(samples,h.measured_f0,ratios[pitch]),p['masks'][str(pitch)])
            bright=engine.timbre.analyze(samples[:3600],sample_rate=24000,fundamental_hz=h.measured_f0).report()['brightness'][0]
            old=reference[pitch]['brightness']
            rows.append(dict(pitch=pitch,decayLoss=float(d@d),originalLoss=float(r@r),peak=float(abs(samples).max()),
                centroidHzMAE=abs(bright['centroidHz']-old['centroidHz']),above4F0ShareMAE=abs(bright['above4F0Share']-old['above4F0Share'])))
        return rows
    trials=[];baseline=measure(0,p['training'])
    for alpha in ALPHAS[1:]:
        rows=measure(alpha,p['training']);passed=gates(rows,baseline,p['acceptance']);loss=float(np.mean([r['decayLoss'] for r in rows]))
        trials.append(dict(alpha=alpha,training=rows,gates=passed,loss=loss))
        print(json.dumps(dict(alpha=alpha,loss=loss,gates=passed)),flush=True)
    eligible=[t for t in trials if all(t['gates'].values())]
    chosen=min(eligible,key=lambda t:t['loss'])['alpha'] if eligible else 0.
    write_new(OUT/'selection.json',dict(alpha=chosen,baseline=baseline,trials=trials,registrationSha256=checksum(OUT/'registration.json')))
    old_check=measure(0,p['check']);new_check=measure(chosen,p['check']);passed=gates(new_check,old_check,p['acceptance'])
    accepted=chosen>0 and all(passed.values())
    candidate=SonicModel('marimba-damping-v2',tuple(SonicNote(pitch,response(pitch,chosen)) for pitch in sorted(lookup)),
        checksum(OUT/'selection.json'),registration['qualification']+' Effective envelope coefficients only; physical measurements and dataset redistribution licensing remain unresolved.')
    write_new(OUT/'candidate-model.json',json.loads(candidate.to_json()))
    require(all(checksum(ROOT/name)==h for name,h in {**sources,**registration['code']}.items()),'Inputs changed during experiment')
    write_new(OUT/'evaluation.json',dict(accepted=accepted,alpha=chosen,gates=passed,baseline=old_check,candidate=new_check,
        candidateIdentity=candidate.identity,actualRenders=renders,selectionSha256=checksum(OUT/'selection.json')))
    print(json.dumps(dict(accepted=accepted,alpha=chosen,gates=passed,actualRenders=renders,
        baseline={k:float(np.mean([r[k] for r in old_check])) for k in ('decayLoss','originalLoss')},
        candidate={k:float(np.mean([r[k] for r in new_check])) for k in ('decayLoss','originalLoss')}),indent=2))
