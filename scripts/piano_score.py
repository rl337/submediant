"""Render a native Submediant phrase score through a Luthier piano candidate."""
from dataclasses import asdict, replace
from hashlib import sha256
import json

import numpy as np
from pyiv import get_injector

from scripts.auto_modeler import wav_file
from submediant.audio_component import AudioBlock
from submediant.component_model import identity, require
from submediant.family_expression import ExpressionEvaluator, ExpressionFamily, FamilyExpressionOptions, FrameDirection
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.performance_model import MusicalSong
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.piano_action import PianoPedal
from submediant.struck_string_keyboard import StruckStringKeyboardProfile


class PianoScoreConfig(CandidateConfig):
    def get_candidate_playback_options(self):
        return replace(super().get_candidate_playback_options(), max_strike_work=384_000_000)


def render_score(candidate_path, score_path, pedals_path, output, mode):
    candidate = InstrumentCandidate.parse(candidate_path.read_text())
    require(isinstance(candidate.model, StruckStringKeyboardProfile) and candidate.model.action is not None,
            'Piano score requires an action-enabled piano candidate')
    song = MusicalSong.load(score_path)
    require(len(song.parts)==1 and not song.parts[0].events and song.tempo_bpm is not None,
            'Expected one pitched piano part with tempo')
    part = song.parts[0]
    pedal_data = json.loads(pedals_path.read_text())
    require(type(pedal_data) is list and len(pedal_data)<=512, 'Expected bounded piano pedal score')
    pedals = tuple(PianoPedal.parse(row) for row in pedal_data)
    require(all(p.frame < song.duration_frames for p in pedals), 'Pedal outside score duration')
    clock = BeatClock(song.tempo_bpm)
    spans = tuple(FrameDirection(p.id,p.profile,clock.frame(p.start_beat),clock.frame(p.end_beat),
                                 p.intensity.as_dsp_float(),clock.frame(p.ramp_beats)) for p in song.phrases)
    options = FamilyExpressionOptions()
    evaluator = ExpressionEvaluator(options)
    starts = sorted({n.start_frame for n in part.notes if n.velocity})
    ordinals = {frame:i for i,frame in enumerate(starts)}
    resolved = tuple(replace(n,velocity=n.velocity*evaluator.factor(
        ExpressionFamily.PLUCKED,n.start_frame,ordinals[n.start_frame],spans,mode))
        if n.velocity else n for n in part.notes)
    config = PianoScoreConfig()
    factory = get_injector(config).inject(CandidateFactory)
    instrument = factory.create_audio_component(candidate,piano_pedals=pedals)
    frames = song.duration_frames + instrument.tail_frames(candidate.model.low_pitch)
    state = instrument.block_state(resolved,frames)
    signal = instrument.process_block(resolved,{},AudioBlock(0,frames,frames),state)
    samples = signal.outputs['out']
    # Independently partition the prepared sources as a replay check.
    for start in range(0,frames,1543):
        count = min(1543,frames-start)
        block = instrument.process_block(resolved,{},AudioBlock(start,count,frames),state)
        np.testing.assert_array_equal(block.outputs['out'],samples[start:start+count])
    output.mkdir(parents=True,exist_ok=False)
    wav_file(output/'etude.wav',samples)
    wav_file(output/'sympathetic.wav',signal.internal['sympathetic'])
    trace = [dict(id=before.id, frame=before.start_frame, pitch=before.pitch, authored=before.velocity,
                  rendered=after.velocity,
                  phrase=next((p.id for p in spans if p.start<=before.start_frame<p.stop),None))
             for before,after in zip(part.notes,resolved)]
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    result = dict(title=song.title,mode=mode.value,renderer=instrument.implementation_id,
                  evaluator=evaluator.implementation_id,expression_voicing=ExpressionFamily.PLUCKED.value,
                  expression_options=identity(options),candidate=candidate.identity,
                  score_sha256=digest(score_path),pedals_sha256=digest(pedals_path),
                  wav_sha256=digest(output/'etude.wav'),frames=frames,
                  sample_rate=song.sample_rate,peak=float(np.max(abs(samples))),
                  pedal_events=[asdict(p) for p in pedals],notes=trace,block_replay='exact')
    with (output/'performance.json').open('x') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    print(output/'etude.wav')
