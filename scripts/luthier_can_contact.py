"""Can-only contact/response factorial against a frozen cave-entrance study."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import zipfile

import numpy as np
from pyiv import get_injector

from scripts import luthier_vessel_study as base
from submediant.component_model import RATE, require
from submediant.luthier_vessels import BeverageCan, VesselStudyRenderer, VesselStudyConfig
from submediant.luthier_can_contact import (
    CanContactOptions, CanContactConfig, shell_candidate, shell_candidates,
    CanStructuralVariation,
)
from submediant.instrument_timbre import TimbreAnalysisConfig, InstrumentTimbreAnalyzer

SOURCES = (*base.SOURCES,'src/submediant/luthier_can_contact.py','scripts/luthier_can_contact.py',
    'src/submediant/instrument_timbre.py','src/submediant/reference_energy_bands.py',
    'src/submediant/spectral_energy.py','src/submediant/performance_energy.py')
ARMS = ('original','contact-only','shell-only','combined')


def register(parent, out):
    parent=base.run_path(parent); base.audit(parent)
    p=base.protocol(parent)
    require(p.get('experimentType','vessel-scene')=='vessel-scene','Expected a frozen scene parent')
    out=base.run_path(out); require(not out.exists(),'Use a new comparison directory')
    p.update(experimentType='can-contact-factorial',parent=str(parent),
        parentCompletionSha256=base.digest(parent/'complete.json'),
        createdUtc=datetime.now(timezone.utc).isoformat(),
        purpose='Investigate user-reported wooden/marimba-like can timbre',
        contactStudy=dict(arms=ARMS,contact=asdict(CanContactOptions(enabled=True)),
            shellRows=shell_candidates(),contactSeeds=[337,338,339],
            comparison='Fixed event strength and common gain; separate complete-window energy-matched isolated copies. '
                       'Matching is integrated signal energy, not perceptual loudness.',
            hypotheses='Contact-only changes pulse width and weak bandpassed force texture; '
                       'shell-only tests authored mode coverage, splitting, amplitudes and losses. '
                       'No material identification or geometric shell solve.'),
        sourceFiles={name:base.digest(base.ROOT/name) for name in SOURCES},
        environment=base.environment(),
        producerCommand=['scripts/instrument_study.py','luthier','can-contact','register',str(parent),str(out)],
        retention=dict(decision='retained evidence',reason='User listening rejection and controlled can alternatives'))
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as archive:
        for name in SOURCES: archive.writestr(name,(base.ROOT/name).read_bytes())
    base.save(out/'protocol.json',p)
    base.save(out/'registered.json',dict(protocolSha256=base.digest(out/'protocol.json'),
        sourceArchiveSha256=base.digest(out/'source.zip')))
    return out


def renderer(options):
    class Selected(CanContactConfig):
        def get_contact_options(self): return options
    return get_injector(Selected()).inject(VesselStudyRenderer)


def arm_bodies(p, arm):
    if 'resolvedArmBodies' in p:
        require(arm in p['resolvedArmBodies'],'Unknown registered arm')
        return tuple(base.restore(raw) for raw in p['resolvedArmBodies'][arm])
    result=[]
    for raw in p['bodies']:
        body=base.restore(raw)
        if arm in ('shell-only','combined') and isinstance(body,BeverageCan):
            body=shell_candidate(body,p['contactStudy']['shellRows'][body.id])
        result.append(body)
    return tuple(result)


def validate_comparison(p):
    arms=tuple(p['contactStudy']['arms'])
    kind=p.get('experimentType')
    if kind=='can-structure-refinement':
        require(arms==('previous-combined','upper-resonances','body-ring','both'),
                'Unsupported structural comparison')
        for field in ('resolvedArmBodies','armContactOptions'):
            require(isinstance(p.get(field),dict) and set(p[field])==set(arms),
                    'Incomplete structural protocol: '+field)
        expected=tuple(raw['id'] for raw in p['bodies'])
        for arm in arms:
            bodies=arm_bodies(p,arm)
            require(tuple(body.id for body in bodies)==expected,'Structural body inventory changed')
            options=CanContactOptions(**p['armContactOptions'][arm])
            require(options.enabled and p['armContactOptions'][arm]==p['armContactOptions'][arms[0]],
                    'Structural study requires the same enabled interaction in every arm')
    else:
        require(kind=='can-contact-factorial' and arms==ARMS,'Unsupported contact comparison')
    return arms


def register_structure(parent, out):
    parent=base.run_path(parent);base.audit(parent)
    p=base.protocol(parent)
    require(p.get('experimentType')=='can-contact-factorial','Expected the prior can-contact comparison')
    out=base.run_path(out);require(not out.exists(),'Use a new structural-study directory')
    starting=arm_bodies(p,'combined')
    variations={
        'previous-combined':CanStructuralVariation(),
        'upper-resonances':CanStructuralVariation(upper_weight_power=.5),
        'body-ring':CanStructuralVariation(body_decay_scale=1.6),
        'both':CanStructuralVariation(upper_weight_power=.5,body_decay_scale=1.6),
    }
    resolved={name:[base.payload(variation.apply(body) if isinstance(body,BeverageCan) else body)
                    for body in starting] for name,variation in variations.items()}
    contact={**p['contactStudy']['contact'],'enabled':True}
    p.update(experimentType='can-structure-refinement',parent=str(parent),
        parentCompletionSha256=base.digest(parent/'complete.json'),parentSceneFile='scenes-float.npz',
        parentSceneKey='combined',createdUtc=datetime.now(timezone.utc).isoformat(),
        purpose='Extend the structural response after user found the prior comparison improved',
        baselineChoice='Previous combined arm is a working baseline; no exact prior arm was selected by the user.',
        resolvedArmBodies=resolved,armContactOptions={name:contact for name in variations},
        structuralStudy=dict(variations={name:asdict(v) for name,v in variations.items()},
            frequencies='All eight frequencies fixed in every arm; cavity unchanged',
            upperWeights='gain_n * max(1,frequency_n/1800)**power; no lower-mode compensation',
            selectedLoss='Amplitude T60 multiplied by1.6 for zero-based modes1,2,3,4; other losses fixed; no caps',
            selection='Four-arm two-factor comparison; no optimizer or automatic winner'),
        sourceFiles={name:base.digest(base.ROOT/name) for name in SOURCES},environment=base.environment(),
        producerCommand=['scripts/instrument_study.py','luthier','can-contact','register-structure',str(parent),str(out)],
        retention=dict(decision='retained evidence',reason='Structural response follow-up with frozen interaction'))
    p['contactStudy']={**p['contactStudy'],'arms':list(variations)}
    out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as archive:
        for name in SOURCES:archive.writestr(name,(base.ROOT/name).read_bytes())
    base.save(out/'protocol.json',p)
    base.save(out/'registered.json',dict(protocolSha256=base.digest(out/'protocol.json'),
        sourceArchiveSha256=base.digest(out/'source.zip')))
    return out


def run(out):
    out=base.run_path(out);p=base.protocol(out)
    require(p.get('experimentType') in ('can-contact-factorial','can-structure-refinement'),'Wrong experiment command')
    arms=validate_comparison(p)
    reference_arm=arms[0]
    require(p['environment']==base.environment(),'Registered environment changed')
    for name,pin in p['sourceFiles'].items():
        require(name in SOURCES and base.digest(base.ROOT/name)==pin,'Source changed: '+name)
    parent=Path(p['parent']);base.audit(parent)
    require(base.digest(parent/'complete.json')==p['parentCompletionSha256'],'Parent changed')
    base.save(out/'started.json',dict(startedUtc=datetime.now(timezone.utc).isoformat()))
    clips={}; diagnostics=[]; isolated={}; scenes={}; gains={}
    models={}; renderers={}
    for arm in arms:
        options=CanContactOptions(**(p['armContactOptions'][arm] if 'armContactOptions' in p else
            {**p['contactStudy']['contact'],'enabled':arm in ('contact-only','combined')}))
        models[arm]=arm_bodies(p,arm);renderers[arm]=renderer(options)
        result=base.render_scene(p,models[arm],renderers[arm]);scenes[arm]=result
        clips['scene-'+arm]=result[5];clips['dry-'+arm]=result[3]
        clips['stalactite-'+arm]=result[0]['stalactite'];clips['dew-'+arm]=result[0]['dew']
        for body in models[arm]:
            if not isinstance(body,BeverageCan):continue
            for source,seconds in (('stalactite',.00035),('dew',.00065)):
                pulse=np.sin(np.linspace(0,np.pi,round(seconds*RATE)));pulse/=pulse.sum()
                for seed in p['contactStudy']['contactSeeds']:
                    force,burst=renderers[arm].contact_parts(body,pulse,seed)
                    values=force+burst
                    key=f'{body.id}-{source}-{seed}-{arm}'
                    full=np.pad(values,(0,2*RATE-len(values)))*.24
                    isolated[key]=full;clips[key]=full
                    clips[key+'-pulse']=np.pad(force,(0,2*RATE-len(force)))*.24
                    clips[key+'-burst']=np.pad(burst,(0,2*RATE-len(burst)))*.24
    # The original arm must reproduce the actual archived float scene, not merely
    # agree with another path through the current implementation.
    with np.load(parent/p.get('parentSceneFile','scene-float.npz')) as frozen:
        require(np.array_equal(scenes[reference_arm][5],frozen[p.get('parentSceneKey','scene')]),
                'Baseline scene no longer reproduces parent')
    for arm in arms:
        require(np.array_equal(scenes[arm][0]['air'],scenes[reference_arm][0]['air']) and
                np.array_equal(scenes[arm][0]['vessel-wind'],scenes[reference_arm][0]['vessel-wind']),
                'Unrelated wind changed')
    # Each energy-match gain is fixed for the complete two-second impact window.
    for key,values in isolated.items():
        arm=next(a for a in arms if key.endswith('-'+a))
        original=isolated[key[:-len(arm)]+reference_arm]
        gain=float(np.sqrt(np.sum(original**2)/max(np.sum(values**2),1e-30)))
        gains[key]=gain;clips[key+'-energy-matched']=values*gain
    common=min(1.,.85/max(float(np.max(abs(v))) for v in clips.values()))
    audio=out/'audio';audio.mkdir()
    for name,values in clips.items():base.pcm16(audio/(name+'.wav'),values,common)
    analyzer=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
    for body in models[reference_arm]:
        if not isinstance(body,BeverageCan):continue
        for source in ('stalactite','dew'):
            for seed in p['contactStudy']['contactSeeds']:
                root=f'{body.id}-{source}-{seed}-'
                reference=isolated[root+reference_arm]*common
                for arm in arms:
                    candidate=isolated[root+arm]*common
                    diagnostics.append(dict(vessel=body.id,contact=source,seed=seed,arm=arm,
                        diagnostic=analyzer.compare(reference,candidate,sample_rate=RATE,
                            fundamental_hz=None,partial_ratios=(),anchor_source='Unpitched can contact; actual shared onset, two-second full-tail window')))
    base.save(out/'diagnostics.json',diagnostics)
    base.save(out/'report.json',dict(parentReplayExact=True,windUnchanged=True,
        commonListeningGain=common,energyMatchGains=gains,arms=arms,
        renderer=renderers[arms[-1]].implementation_id,
        actualBodies={arm:[base.payload(b) for b in models[arm]] for arm in arms},
        qualification='Prospective authored contact/body hypotheses after user rejection. No physical or perceptual acceptance claimed.'))
    np.savez_compressed(out/'scenes-float.npz',**{arm:scenes[arm][5] for arm in arms})
    page='<!doctype html><meta charset="utf-8"><title>Can contact comparison</title><style>body{max-width:1000px;margin:40px auto;padding:20px;background:#10232a;color:#e2eceb;font:17px system-ui}audio{width:100%}section{padding:15px;background:#19343b;margin:15px 0}a{color:#a9e5d2}</style><h1>Can contact and structural response</h1><p>Original · contact only · shell only · combined. Bottles, wind, cave, placement and event strengths stay fixed. Candidate shell modes are authored hypotheses.</p>'
    page+='<h2>Isolated can impacts — energy-matched</h2><p>Complete-window signal energy matching helps separate timbre from level; it is not a perceptual loudness calibration.</p>'
    if p['experimentType']=='can-structure-refinement':
        page=page.replace('Can contact comparison','Can structural response').replace(
            'Can contact and structural response','Can structural response').replace(
            'Original · contact only · shell only · combined.',
            'Previous combined · upper resonances · body ring · both. Contact and all eight frequencies stay fixed.')
    for body in models[reference_arm]:
        if not isinstance(body,BeverageCan):continue
        page+=f'<section><h3>{html.escape(body.label)}</h3>'
        for arm in arms:
            key=f'{body.id}-stalactite-337-{arm}'
            page+=f'<p>{arm}</p><audio controls src="audio/{key}-energy-matched.wav"></audio>'
        page+='</section>'
    page+='<h2>The same cave scene — fixed common gain</h2>'
    for arm in arms:
        page+=f'<p>{arm}</p><audio controls src="audio/scene-{arm}.wav"></audio>'
    page+='<p><a href="report.json">Resolved bodies and gains</a> · <a href="diagnostics.json">Reference-percentile and onset diagnostics</a></p><p>All three seeds, softer dew contacts, raw-gain copies, dry scenes and separate pulse/burst responses are in audio/.</p>'
    with (out/'index.html').open('x') as stream:stream.write(page)
    for name,pin in p['sourceFiles'].items():require(base.digest(base.ROOT/name)==pin,'Source changed during render')
    files={str(f.relative_to(out)):base.digest(f) for f in sorted(out.rglob('*')) if f.is_file()}
    base.save(out/'.complete.pending.json',dict(files=files,status='can-contact factorial completed; listening acceptance pending'))
    base.audit(out,pending=True)
    os.link(out/'.complete.pending.json',out/'complete.json');(out/'.complete.pending.json').unlink()
    return base.audit(out)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    registration=commands.add_parser('register');registration.add_argument('parent',type=Path);registration.add_argument('out',type=Path)
    structural=commands.add_parser('register-structure');structural.add_argument('parent',type=Path);structural.add_argument('out',type=Path)
    for name in ('run','audit'):commands.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':print(register(a.parent,a.out))
    elif a.action=='register-structure':print(register_structure(a.parent,a.out))
    elif a.action=='run':print(json.dumps(run(a.out),indent=2))
    else:print(json.dumps(base.audit(a.out),indent=2))


if __name__=='__main__':main()
