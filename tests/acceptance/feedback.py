"""Compare isolated phase modulation against direct and memory-cleared controls."""
from dataclasses import replace
from itertools import cycle
from math import sin, tau

import numpy as np

from submediant.component_model import require
from submediant.feedback import OperatorPair, OperatorState, PhaseVoice


OBSERVATIONS = {
    "feedback_partitions": ("control_microdb", "paths", "continuous_microdb",
                            "worst_error_db", "mean_gain_db", "direct_error", "held_microdb",
                            "feedback_error"),
    "retrigger_carrier": ("free_phase", "phase_error", "sample_error"),
}


def _blocks(pattern, frames):
    require(pattern and all(type(size) is int and size > 0 for size in pattern),
            "Expected positive block lengths")
    start = 0
    for size in cycle(pattern):
        end = min(start+size, frames)
        yield range(start, end)
        if end == frames:
            break
        start = end


def _cleared(voice, blocks, gains):
    """Independent control with elapsed-time phases and per-request memory loss."""
    for block in blocks:
        old = recent = 0.
        for i in block:
            modulation = i*voice.modulator_step + voice.feedback_cycles*(old+recent)/2
            old, recent = recent, gains[i]*sin(tau*modulation)
            yield sin(tau*(i*voice.carrier_step+recent))


class FeedbackActions:
    def __init__(self, pair: OperatorPair):
        self.pair = pair

    def _path(self, voice, blocks, frames):
        state = OperatorState()
        path = np.empty((frames, 7))
        for block in blocks:
            for i, sample in zip(block, self.pair.stream(voice, state, len(block)), strict=True):
                path[i] = (state.carrier, state.modulator, state.older, state.recent,
                           state.gain, state.elapsed, sample)
        require(np.isfinite(path).all(), "Nonfinite operator state")
        return path

    def feedback_partitions(self, *, frames: int, carrier_bin: int, modulator_bin: int,
                            feedback_cycles: float, gain_min: float, gain_max: float,
                            ramp_frames: int, patterns: list, reference_db: float):
        voice = PhaseVoice(carrier_bin/frames, modulator_bin/frames, feedback_cycles,
                           gain_min, gain_max, ramp_frames)
        n = np.arange(frames)
        distance = abs((n+1) % (2*ramp_frames) - ramp_frames)
        gains = gain_max-(gain_max-gain_min)*distance/ramp_frames
        direct = np.sin(tau*(carrier_bin*n/frames + gains*np.sin(tau*modulator_bin*n/frames)))

        def ratio(wave):
            power = abs(np.fft.rfft(wave))**2
            sides = carrier_bin + modulator_bin*np.array([-2, -1, 1, 2])
            return 10*np.log10(power[sides].sum()/power[carrier_bin])

        controls, ratios, paths = [], [], set()
        reference = np.array(list(_cleared(voice, [range(frames)], gains)))
        direct_error = feedback_error = 0.
        for pattern in patterns:
            blocks = list(_blocks(pattern, frames))
            controls.append(ratio(list(_cleared(voice, blocks, gains))))
            path = self._path(voice, blocks, frames)
            paths.add(path.tobytes())
            ratios.append(ratio(path[:, -1]))
            feedback_error = max(feedback_error, np.max(abs(path[:, -1]-reference)))
            zero = self._path(replace(voice, feedback_cycles=0.), blocks, frames)
            direct_error = max(direct_error, np.max(abs(zero[:, -1]-direct)))
        held = self._path(replace(voice, interpolate=False), _blocks([ramp_frames], frames), frames)
        errors = abs(np.array(ratios)-reference_db)
        return dict(control_microdb=",".join(str(round(x*1e6)) for x in controls),
                    paths=len(paths), continuous_microdb=round(ratios[0]*1e6),
                    worst_error_db=max(errors),
                    mean_gain_db=np.mean(abs(np.array(controls)-reference_db)-errors),
                    feedback_error=feedback_error, direct_error=direct_error,
                    held_microdb=round(ratio(held[:, -1])*1e6))

    def retrigger_carrier(self, *, cycles_per_frame: float, played: int, gap: int):
        voice = PhaseVoice(cycles_per_frame, 0., 0., 0., 0., 1)
        phases, samples = [], []
        for reset in (False, True):
            state = OperatorState()
            for length in (played, gap):
                for _ in self.pair.stream(voice, state, length):
                    pass
            self.pair.retrigger(state, reset)
            phases.append(state.carrier)
            samples.append(next(self.pair.stream(voice, state, 1)))
        expected = np.array([((played+gap)*cycles_per_frame) % 1, 0.])
        return dict(free_phase=phases[0], phase_error=np.max(abs(phases-expected)),
                    sample_error=np.max(abs(samples-np.sin(tau*expected))))
