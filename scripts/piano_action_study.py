"""Render matched piano action comparisons from an existing detailed candidate."""
from dataclasses import asdict, replace
from hashlib import sha256
import json

import numpy as np
from pyiv import get_injector

from scripts.auto_modeler import wav_file
from submediant.component_model import RATE, require
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig
from submediant.piano_action import PianoPedal
from submediant.reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandConfig
from submediant.struck_string_keyboard import PianoAction, StruckStringKeyboardProfile

START = RATE // 4
GATE = RATE // 3
LIFT = 3 * RATE // 2
FRAMES = 4 * RATE


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def action_study(candidate_path, output):
    base = InstrumentCandidate.parse(candidate_path.read_text())
    require(isinstance(base.model, StruckStringKeyboardProfile) and base.model.mechanics is not None,
            'Piano action study requires a detailed keyboard candidate')
    bass, *receivers = (45, 57, 64, 69)
    require(base.model.low_pitch <= bass and max(receivers) <= base.model.high_pitch,
            'Piano action study requires MIDI keys 45 through 69')
    model = replace(base.model, action=base.model.action or PianoAction())
    request = ModelingRequest('piano-action-study', 'Piano action comparison', model,
                              'Authored weak coupling and pedal settings; matched synthetic strikes.',
                              'none', 'identity', 1)
    factory = get_injector(CandidateConfig()).inject(CandidateFactory)
    modeler = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
    candidate, _ = modeler.run(request)
    bands = get_injector(ReferenceBandConfig()).inject(ReferenceBandAnalyzer)
    output.mkdir(parents=True, exist_ok=False)
    (output/'request.json').write_text(request.to_json() + '\n')
    (output/'candidate.json').write_text(candidate.to_json() + '\n')
    single = lambda p, a, b: (PianoPedal(a, p, True), PianoPedal(b, p, False))
    holds = tuple(Note(f'held-{p}', RATE//10, LIFT-RATE//10, p, 0., f'key-{p}') for p in receivers)
    short_holds = tuple(replace(n, duration_frames=RATE//10) for n in holds)
    cases = {
        'pedal-up': ((), ()),
        'sustain': (single('sustain', RATE//8, LIFT), ()),
        'silent-holds': ((), holds),
        'sostenuto': (single('sostenuto', 3*RATE//20, LIFT), short_holds),
        'una-corda': (single('una-corda', RATE//8, LIFT), ()),
        'una-corda-sustain': ((*single('una-corda', RATE//8, LIFT), *single('sustain', RATE//8, LIFT)), ()),
    }
    velocities = (.15, .30, .55, .78, .95)
    protocol = dict(candidate=candidate.identity, source_candidate=base.identity, key=bass,
                    receiver_keys=receivers, velocities=velocities, start_frame=START,
                    key_frames=GATE, output_frames=FRAMES, release_frame=LIFT,
                    cases={name:dict(pedals=[asdict(p) for p in pedals],holds=[asdict(n) for n in held])
                           for name,(pedals,held) in cases.items()},
                    qualification='Matched synthetic controls. Coupling and pedal settings are authored. No recorded pedal calibration.')
    (output/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
    rows, clips = [], {}
    for name,(pedals,held) in cases.items():
        instrument = factory.create_audio_component(candidate,piano_pedals=pedals)
        reference = None
        for velocity in velocities:
            strike = Note('strike', START, GATE, bass, velocity, f'key-{bass}')
            signal = instrument.process((strike,*held),{},FRAMES)
            full = signal.outputs['out']
            sympathetic = signal.internal['sympathetic']
            attack = full[START:START+RATE//5]
            power = bands.energy.analyze_samples(attack,sample_rate=RATE)
            if reference is None:
                reference = power
                schema = bands.fit(reference)
            analysis = bands.compare_analyses(reference,power,schema)
            hz = np.linspace(0,RATE/2,len(power.mean_power_spectrum))
            spectrum = power.mean_power_spectrum
            early_centroid = float((hz@spectrum)/spectrum.sum())
            tail = slice(START + GATE + RATE//12, LIFT)
            after_lift = slice(LIFT+RATE//20, LIFT+RATE//4)
            rows.append(dict(case=name, velocity=velocity,
                             attack_centroid_hz=early_centroid, attack_rms=rms(attack),
                             post_key_up_rms=rms(full[tail]), post_lift_rms=rms(full[after_lift]),
                             sympathetic_post_key_up_rms=rms(sympathetic[tail]),
                             spectral_bands=analysis))
            if velocity in (.30,.95):
                tag = 'soft' if velocity==.30 else 'hard'
                wav_file(output/f'{name}-{tag}.wav',full)
                wav_file(output/f'{name}-{tag}-sympathetic.wav',sympathetic)
                clips[name,tag] = full
    gap = np.zeros(RATE//4)
    for strength in ('soft','hard'):
        wav_file(output/f'compare-{strength}.wav', np.concatenate([
            samples for name in cases for samples in (clips[name,strength],gap)]))
    (output/'analysis.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
    pins = {path.name:sha256(path.read_bytes()).hexdigest() for path in sorted(output.iterdir())}
    (output/'complete.json').write_text(json.dumps(pins,indent=2)+'\n')
    print(output/'analysis.json')
