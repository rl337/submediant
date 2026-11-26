"""Bounded model-owned pressure trials and auditions; no corpus fitting."""
from scripts.bowed_contact_study import ContactStudyConfig
from submediant.bowed_pressure import PressureExcitation, PressureHarmonicFactory, PressureContactFactory
from submediant.bowed_dsp import ContactNoiseFactory

class PressureStudyConfig(ContactStudyConfig):
    def get_pressure_excitation_class(self):return PressureExcitation
    def get_contact_factory_class(self):return PressureHarmonicFactory
    def get_pressure_contact_factory_class(self):return PressureContactFactory
    def configure(self):
        super().configure()
        self.register(PressureExcitation,self.get_pressure_excitation_class(),singleton=True)
        self.register(ContactNoiseFactory,self.get_pressure_contact_factory_class(),singleton=True)

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from hashlib import sha256
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.urmp_expression_study import audit as audit_expression, verify as verify_expression
from scripts.urmp_phrase_study import digest, save, studio_replay
from scripts.physical_modeler import snapshot
from scripts.bow_bite_study import descriptors
from submediant.bow_bite import BowBiteConfig, BowBiteAnalyzer, BiteNote
from submediant.bowed_pressure import PressureResponse, PressureBowedModel, PressureBowedConfig
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition, TUNINGS
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.phrase_directions import PerformanceMode, BeatClock
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json, fields

ROOT=Path(__file__).resolve().parents[1]


def run(parent,out,response_path=None):
    import soundfile as sf
    if out.exists():raise ValueError('Preserve previous experiments')
    audit_expression(parent);_,base,_=verify_expression(parent)
    proposed=PressureResponse(attack_exponent=-.5,color_slope=4,contact_exponent_delta=1)
    if response_path:
        raw=json.loads(response_path.read_text());fields(raw,tuple(PressureResponse.__dataclass_fields__),'pressure response')
        proposed=PressureResponse(**raw)
    responses=dict(neutral=PressureResponse(),attack=replace(PressureResponse(),attack_seconds=proposed.attack_seconds,attack_exponent=proposed.attack_exponent,reference_pressure=proposed.reference_pressure),
                   color=replace(PressureResponse(),color_slope=proposed.color_slope,reference_pressure=proposed.reference_pressure),
                   contact=replace(PressureResponse(),contact_exponent_delta=proposed.contact_exponent_delta,reference_pressure=proposed.reference_pressure),combined=proposed)
    # Optional sustain coefficient is shown separately so it is not hidden in the combined arm.
    if proposed.sustain_exponent_delta:responses['sustain']=replace(PressureResponse(),sustain_exponent_delta=proposed.sustain_exponent_delta,reference_pressure=proposed.reference_pressure)
    models={}
    for family in TUNINGS:
        seed=parse_contact_candidate(canonical_json(base['models'][family]['fitted']))
        models[family]={arm:PressureBowedModel.from_contact(seed,r) for arm,r in responses.items()}
    files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,raw in files.items():z.writestr(name,raw)
    save(out/'models.json',{family:{arm:m.payload() for arm,m in arms.items()} for family,arms in models.items()})
    save(out/'response.json',asdict(proposed))
    inputs={str(parent/'complete.json'):digest(parent/'complete.json'),str(parent/'protocol.json'):digest(parent/'protocol.json')}
    if response_path:inputs[str(response_path)]=digest(response_path)
    protocol=dict(inputs=inputs,source_sha256={name:sha256(raw).hexdigest() for name,raw in files.items()},source_zip_sha256=digest(out/'source.zip'),models_sha256=digest(out/'models.json'),
                  pressures=[.3,.6,.9],response=asdict(proposed),family_seed_identities={family:parse_contact_candidate(canonical_json(base['models'][family]['fitted'])).identity for family in TUNINGS},
                  scope='Authored effective-response hypotheses on frozen contact models. No recordings fitted, no recovered force, no promotion.',
                  pressure_units='Normalized performance input, clipped .05..1; not Newtons.',
                  laws='tau=attack_seconds*r**attack_exponent; sustain multiplier=r**sustain_exponent_delta; color delta=color_slope*log2(r); extra contact multiplier=r**contact_exponent_delta; r=pressure/reference_pressure. Legacy (pressure/.6)**.55 retained exactly once.',
                  handoff='Outgoing pressure-shaped attack/base is frozen; outgoing sustain/contact response evaluated live once. Harmonic handoffs interpolate already shaped coefficients.')
    save(out/'protocol.json',protocol);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    try:
        inj=get_injector(PressureStudyConfig());factory=inj.inject(BowedInstrumentFactory)
        analyzer=get_injector(BowBiteConfig()).inject(BowBiteAnalyzer)
        performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        class Tiny(PressureBowedConfig):
            def get_block_options(self):return BlockOptions(137)
        summaries=[]
        for family,arms in models.items():
            folder=out/family;folder.mkdir();pitch=TUNINGS[family][1]+5;hz=440*2**((pitch-69)/12)
            waves={};rows=[]
            for arm,m in arms.items():
                # Reload every candidate from its portable JSON before execution.
                m=PressureBowedModel.parse(canonical_json(m.payload()));d=definition(m)
                for p in protocol['pressures']:
                    key=f'{arm}-{p}'
                    n=BowedNote('probe',0,24000,pitch,.7,'melody',bow=BowTechnique(string='string-2',pressure=p,amplitude=BowAmplitudeShape.flat()))
                    resolved=performer.resolve(d,(n,),(),BeatClock(120))
                    wave=factory.create(d).process(resolved,{},120000).outputs['out']
                    replay=studio_replay(d,(n,),120000,Tiny,folder);np.testing.assert_array_equal(wave,replay)
                    if not np.isfinite(wave).all():raise ValueError('Nonfinite pressure render')
                    if p==.6 and proposed.reference_pressure==.6 and proposed.attack_seconds==.026 and arm!='neutral':
                        np.testing.assert_array_equal(wave,waves[f'neutral-{p}'])
                    waves[key]=wave
                    sf.write(folder/(key+'-raw.wav'),wave,24000,subtype='FLOAT')
                    # One common target level for every arm/pressure isolates the texture response.
                    target=float(np.sqrt(np.mean(waves['neutral-0.3'][4800:19200]**2)))
                    rms=float(np.sqrt(np.mean(wave[4800:19200]**2)));gain=target/rms
                    report=analyzer.analyze(wave[:24000]*gain,(BiteNote('probe',0,24000,hz),),include_series=True)
                    response=m.pressure_response;r=p/response.reference_pressure
                    row=dict(arm=arm,pressure=p,model_identity=m.identity,raw_rms=rms,matched_gain=gain,
                             raw_peak=float(np.max(np.abs(wave))),tail_peak=float(np.max(np.abs(wave[-240:]))),block137_exact=True,
                             attack_seconds=response.attack_seconds*r**response.attack_exponent,
                             additional_color=response.color_slope*np.log2(r),extra_contact_gain=r**response.contact_exponent_delta,
                             effective_color=float(np.clip(m.color+response.color_slope*np.log2(r),-12,12)),
                             color_saturated=bool(abs(m.color+response.color_slope*np.log2(r))>12),
                             attack=descriptors([v for v in report['timeseries'] if v['seconds']<.08]),
                             sustain=descriptors([v for v in report['timeseries'] if .2<=v['seconds']<.8]))
                    save(folder/(key+'.json'),dict(summary=row,diagnostics=report));rows.append(row)
                    print(family,key,'complete',flush=True)
            by_key={f"{r['arm']}-{r['pressure']}":r for r in rows};segments=[]
            for p in protocol['pressures']:
                for arm in ('neutral','combined'):
                    key=f'{arm}-{p}';clip=waves[key][:28800]*by_key[key]['matched_gain']
                    segments.extend((clip,np.zeros(6000)))
            montage=np.concatenate(segments);headroom=min(1.,.9/max(float(np.max(np.abs(montage))),1e-12))
            sf.write(folder/'pressure-comparison.wav',montage*headroom,24000,subtype='PCM_24')
            summary=dict(family=family,pitch=pitch,cases=rows,common_headroom=headroom,order='pressure .3, .6, .9; each neutral then combined; one constant gain per clip to common sustain RMS')
            save(folder/'summary.json',summary);summaries.append(summary)
        save(out/'report.json',dict(tracks=summaries,scope=protocol['scope']))
        for name,h in protocol['inputs'].items():
            if digest(Path(name))!=h:raise ValueError('Input changed')
        for name,h in protocol['source_sha256'].items():
            if digest(ROOT/name)!=h:raise ValueError('Code changed')
        save(out/'complete.json',{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file()})
    except BaseException as e:
        save(out/'failed.json',dict(error=str(e)));raise


def audit(out):
    p=json.loads((out/'protocol.json').read_text())
    if digest(out/'protocol.json')!=json.loads((out/'registered.json').read_text())['protocol_sha256']:raise ValueError('Protocol changed')
    for name,h in p['inputs'].items():
        if digest(Path(name))!=h:raise ValueError('Input changed')
    for name,h in json.loads((out/'complete.json').read_text()).items():
        if digest(out/name)!=h:raise ValueError('Artifact changed')
    print('Pressure models, source, inputs, renders and diagnostics verified.')


def summary(out):
    for t in json.loads((out/'report.json').read_text())['tracks']:
        print(t['family'])
        for r in t['cases']:
            print(r['arm'],r['pressure'],'attack ms',round(r['attack_seconds']*1000,2),'contact',round(r['extra_contact_gain'],3),
                  'high/off',*[round(r['sustain'][key]['median'],6) if r['sustain'][key] else None for key in ('high_share','off_harmonic_share')])


def main(argv):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    r=s.add_parser('run');r.add_argument('parent',type=Path);r.add_argument('output',type=Path);r.add_argument('--response',type=Path)
    r=s.add_parser('audition');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('audit','summary'):s.add_parser(name).add_argument('output',type=Path)
    a=p.parse_args(argv)
    if a.action=='run':run(a.parent.resolve(),a.output.resolve(),a.response.resolve() if a.response else None)
    elif a.action=='audition':
        from scripts.bowed_pressure_audition import audition
        audition(a.parent.resolve(),a.output.resolve())
    elif a.action=='audit':audit(a.output.resolve())
    else:summary(a.output.resolve())
