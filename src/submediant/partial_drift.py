"""Amplitude of a single slowly drifting mode with resolved phase motion."""
from math import log, pi

import numpy as np
from scipy.signal.windows import blackmanharris

from .component_model import require
from .partial_motion import PartialMotionConfig, PartialTracker


class PartialEnvelope:
    """Track a linear chirp across a set of symmetric analysis windows."""

    def __init__(self, tracker: PartialTracker):
        self.tracker = tracker

    def amplitudes(self, signal, rate_hz: int, nominal_hz: float, centers_s, width_s: float):
        """Return coherent amplitudes at the nearest sample centers.

        Assumes an isolated real tone away from DC and Nyquist. The short
        window averages the envelope, so rapid attacks are outside scope.
        """
        return self.harmonics(signal, rate_hz, nominal_hz, 1, centers_s, width_s)[0]

    def harmonics(self, signal, rate_hz: int, nominal_hz: float, count: int, centers_s, width_s: float):
        """Return one coherent amplitude series per resolved partial.

        Search all carriers against a single nominal fundamental so a stronger
        neighboring harmonic cannot become the center of a wider search.
        """
        tracks = self.tracker.measure(signal, rate_hz, nominal_hz, count, centers_s, width_s)
        require(len(tracks) == count, 'Missing carrier track')
        samples = np.asarray(signal, float)
        centers = np.rint(np.asarray(centers_s, float)*rate_hz).astype(int)
        t = centers/rate_hz
        radius = round(width_s*rate_hz/2)
        offset = np.arange(-radius, radius+1)/rate_hz
        weight = blackmanharris(len(offset))
        weight *= 2/weight.sum()
        return tuple(self._project(track, rate_hz, samples, centers, t, offset, weight)
                     for track in tracks)

    @staticmethod
    def _project(track, rate_hz, samples, centers, t, offset, weight):
        radius = len(offset)//2
        # The tracker's cents rate is normalized by Hz at mean time.
        relative = track.cents_per_second*log(2)/1200
        denominator = 1-relative*t.mean()
        require(denominator > 0, 'Unresolved initial carrier')
        slope = track.initial_hz*relative/denominator
        hz = track.initial_hz+slope*t
        half_span = abs(slope)*radius/rate_hz
        require(hz.min() > half_span and hz.max()+half_span < rate_hz/2,
                'Carrier outside the sampled band')
        result = np.empty(len(centers))
        for i, (m, frequency) in enumerate(zip(centers, hz, strict=True)):
            cycles = offset*(frequency+.5*slope*offset)
            projection = weight*np.exp(-2j*pi*cycles)
            result[i] = abs(samples[m-radius:m+radius+1] @ projection)
        return result


class PartialDriftConfig(PartialMotionConfig):
    def get_partial_envelope_class(self): return PartialEnvelope

    def configure(self):
        super().configure()
        self.register(PartialEnvelope, self.get_partial_envelope_class(), singleton=True)
