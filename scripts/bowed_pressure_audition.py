"""Longer, isolated contact-versus-color auditions for pressure-model diagnosis."""
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
import json
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_pressure_study import PressureStudyConfig, audit
from scripts.urmp_phrase_study import digest, save, studio_replay
from scripts.physical_modeler import snapshot
from submediant.bowed_pressure import PressureBowedModel, PressureResponse, PressureBowedConfig
from submediant.bowed_physics import definition, TUNINGS
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.audio_component import BlockOptions
from submediant.instrument_description import canonical_json


def rms(x):return float(np.sqrt(np.mean(x*x)))


def audition(parent,out):
    import soundfile as sf
    if out.exists():raise ValueError('Preserve previous auditions')
    audit(parent);payload=json.loads((parent/'models.json').read_text())
    # One authored phrase, exact same notes and controls for every arm.
    pattern=((0,.18,0),(.3,.18,2),(.6,.35,3),(1.1,1.35,0),(2.7,.3,2),(3.2,.65,0))
    models={}
    for family,arms in payload.items():
        neutral=PressureBowedModel.parse(canonical_json(arms['neutral']))
        previous=PressureBowedModel.parse(canonical_json(arms['combined']))
        # This diagnostic isolates contact amplitude. It is not a proposed force law.
        if not 0<neutral.bite*4<=.12:raise ValueError('Fourfold diagnostic contact exceeds model bounds')
        models[family]=dict(current=neutral,previous_pressure=previous,
                            contact_4x=replace(neutral,bite=neutral.bite*4),
                            color_only=replace(neutral,pressure_response=PressureResponse(color_slope=8)))
    source=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in source.items():z.writestr(name,data)
    save(out/'models.json',{family:{arm:m.payload() for arm,m in arms.items()} for family,arms in models.items()})
    inputs={str(parent/name):digest(parent/name) for name in ('models.json','complete.json')}
    protocol=dict(inputs=inputs,pattern=pattern,pressure=.9,contact_multiplier=4,
                  model_sha256=digest(out/'models.json'),source_sha256={n:sha256(d).hexdigest() for n,d in source.items()},
                  source_zip_sha256=digest(out/'source.zip'),
                  scope='Listening diagnosis, no training or promotion. Fourfold contact is an explicitly exaggerated isolation test; color-only uses authored slope8. Original pressure response retained unchanged.')
    save(out/'protocol.json',protocol);save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')))
    try:
        factory=get_injector(PressureStudyConfig()).inject(BowedInstrumentFactory)
        performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
        class Tiny(PressureBowedConfig):
            def get_block_options(self):return BlockOptions(137)
        summaries=[]
        for family,arms in models.items():
            folder=out/family;folder.mkdir();pitch=TUNINGS[family][1]+5
            notes=tuple(BowedNote(f'n{i}',round(t*24000),round(duration*24000),pitch+offset,.7,'melody',
                                  bow=BowTechnique(string='string-2',pressure=.9,amplitude=BowAmplitudeShape.flat()))
                        for i,(t,duration,offset) in enumerate(pattern))
            stop=max(n.end_frame for n in notes);frames=stop+4*24000;listen_stop=stop+7200
            active=np.zeros(frames,dtype=bool)
            for n in notes:active[n.start_frame:n.end_frame]=True
            waves={};stems={};details={}
            for arm,m in arms.items():
                m=PressureBowedModel.parse(canonical_json(m.payload()));d=definition(m)
                resolved=performer.resolve(d,notes,(),BeatClock(120))
                full=factory.create(d).process(resolved,{},frames).outputs['out']
                np.testing.assert_array_equal(full,studio_replay(d,notes,frames,Tiny,folder))
                if not np.isfinite(full).all() or np.max(np.abs(full[-240:]))>1e-8:raise ValueError('Invalid output or truncated tail')
                child=factory.create(d).children['strings'].children['string-2']
                stem=child.process(resolved,{},frames).outputs
                stems[arm]=stem;waves[arm]=full
                gain=1. if arm=='current' else rms(waves['current'][active])/rms(full[active])
                difference=(full*gain-waves['current'])[active]
                ratio=rms(difference)/rms(waves['current'][active])
                contact_ratio=rms(stem['bite'][active])/rms(stem['pitched'][active])
                details[arm]=dict(matched_gain=gain,raw_peak=float(np.max(np.abs(full))),raw_rms=rms(full[active]),
                    contact_to_tone_db=20*np.log10(max(contact_ratio,1e-15)),
                    matched_difference_rms_fraction=ratio,matched_difference_db=20*np.log10(ratio) if ratio else None,
                    tail_peak=float(np.max(np.abs(full[-240:]))),block137_exact=True)
                sf.write(folder/(arm+'-raw.wav'),full,24000,subtype='FLOAT')
            np.testing.assert_array_equal(stems['current']['pitched'],stems['contact_4x']['pitched'])
            np.testing.assert_allclose(stems['current']['bite']*4,stems['contact_4x']['bite'],atol=0,rtol=0)
            np.testing.assert_array_equal(stems['current']['bite'],stems['color_only']['bite'])
            listening={arm:x[:listen_stop]*details[arm]['matched_gain'] for arm,x in waves.items()}
            headroom=min(1.,.9/max(float(np.max(np.abs(x))) for x in listening.values()))
            for arm in ('previous_pressure','contact_4x','color_only'):
                comparison=np.concatenate([listening['current'],np.zeros(12000),listening[arm]])*headroom
                sf.write(folder/(arm+'-comparison.wav'),comparison,24000,subtype='PCM_24')
            summary=dict(family=family,conditions=details,common_headroom=headroom,
                         order='Current response, then named alternative; identical six-note phrase, one active-RMS gain per arm.',
                         qualification='Difference energy is not a perceptual audibility score. Contact4x diagnoses existing noise capability, not real bow bite fidelity.')
            save(folder/'report.json',summary);summaries.append(summary)
            print(family,{arm:{key:round(value,3) for key,value in row.items() if key in ('contact_to_tone_db','matched_difference_rms_fraction')} for arm,row in details.items()},flush=True)
        save(out/'report.json',dict(tracks=summaries,scope=protocol['scope']))
        root=Path(__file__).resolve().parents[1]
        for name,h in inputs.items():
            if digest(Path(name))!=h:raise ValueError('Parent changed')
        for name,h in protocol['source_sha256'].items():
            if digest(root/name)!=h:raise ValueError('Code changed')
        save(out/'complete.json',{str(p.relative_to(out)):digest(p) for p in sorted(out.rglob('*')) if p.is_file()})
    except BaseException as e:
        save(out/'failed.json',dict(error=str(e)));raise
