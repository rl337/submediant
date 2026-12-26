"""Observation calibration and repeatability of native reference inputs."""
import numpy as np
from pyiv import get_injector

from submediant.component_model import RATE
from submediant.luthier_acoustic_models import BowProbe, SplitBow, StationaryEnvelope
from submediant.luthier_reference_config import ReferenceVoiceConfig
from submediant.luthier_reference_voices import ReferenceVoices


OBSERVATIONS = {
    "stationary_gain": ("raw_rms", "recovered_rms", "unseen_rms", "reduction", "preserved", "line_error_db"),
    "bridge_arrival": ("arrival", "first_error", "return_frame", "prefix_repeats"),
    "dry_pair": ("frames", "nonzero", "repeatable", "different", "relative_change"),
}


class ReferenceSessions:
    def open(self):
        return get_injector(ReferenceVoiceConfig()).inject(ReferenceVoices)


class ReferenceActions:
    def __init__(self, estimator: StationaryEnvelope, bow: SplitBow, sessions: ReferenceSessions):
        self.estimator, self.bow, self.sessions = estimator, bow, sessions

    def stationary_gain(self, *, constant_db: float, shaped: bool, spacing_hz: int):
        freq = np.arange(0, RATE//2+1, 5)
        target = np.full(freq.shape, float(constant_db))
        if shaped:
            target += 4*np.cos(2*np.pi*freq/3000)-2*np.sin(2*np.pi*freq/1500)
        observations = target.copy()
        if spacing_hz:
            for i, center in enumerate(range(spacing_hz, RATE//2+1, spacing_hz), start=1):
                observations[abs(freq-center) <= 5] += 12*(-1)**i
        before = observations.copy()
        estimated = self.estimator.estimate(observations)
        if estimated.shape != target.shape:
            raise ValueError("Mismatched observation grid")

        def rms(error):
            return float(np.sqrt(np.mean(error**2)))

        unseen = (freq > 0) & (freq % 175 == 0)
        raw, corrected = rms(before-target), rms(estimated-target)
        line_error = 0.
        if spacing_hz:
            centers = (freq > 0) & (freq % spacing_hz == 0)
            changes = (before-target)[centers]
            expected = np.resize([-12., 12.], len(changes))
            line_error = float(np.max(abs(changes-expected)))
        return dict(line_error_db=line_error, raw_rms=raw, recovered_rms=corrected, unseen_rms=rms((estimated-target)[unseen]),
                    reduction=1-corrected/raw if raw else 0., preserved=np.array_equal(before, observations))

    def bridge_arrival(self, *, pressure_cc: int, position: float, first_velocity: float):
        gesture = BowProbe(pressure_cc, position=position)
        samples = self.bow.render(gesture)
        start = int(np.flatnonzero(samples)[0])
        change = int(np.flatnonzero(samples[start:] != samples[start])[0])
        return dict(arrival=start, first_error=abs(samples[start]-first_velocity),
                    return_frame=start+change,
                    prefix_repeats=np.array_equal(samples[:500], self.bow.render(gesture, 500)))

    def dry_pair(self, *, voice: str, first: dict, second: dict):
        def render(session, args):
            if voice == "piano":
                return session.strike(**args)
            if voice == "guitar":
                return session.pluck(**args)
            if voice == "cello":
                return session.stroke(**args)
            if voice == "surface":
                return session.surface(**args)
            raise ValueError("Unknown reference voice")

        session = self.sessions.open()
        a, b = render(session, first), render(session, second)
        repeat = self.sessions.open()
        # Reverse order to reject output changes caused solely by session position.
        second_repeat = render(repeat, second)
        first_repeat = render(repeat, first)
        if a.shape != b.shape or not np.isfinite([a, b]).all():
            raise ValueError("Invalid dry support")
        return dict(frames=len(a), nonzero=bool(a.any() and b.any()), different=not np.array_equal(a, b),
                    repeatable=np.array_equal(a, first_repeat) and np.array_equal(b, second_repeat),
                    relative_change=float(np.linalg.norm(b-a)/np.linalg.norm(a)))
