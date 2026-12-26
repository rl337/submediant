"""Opt-in air noise timing from paired observations of the same breath.

The Pajupilli flute's direct edge hiss control motivated separating the noise
power and its signed interaction with the dry sound. See the capture protocol
and source credit in docs/inspiration/luthier2-residual.md.
"""
from dataclasses import dataclass
from math import isfinite
from statistics import median

from .component_model import require
from .wind_envelope import WindEnvelope
from .wind_lag import RampCurve


@dataclass(frozen=True)
class NoiseTiming:
    """Predicted arrival in milliseconds before and after adding interference."""
    separate_ms: float
    combined_ms: float


class WindHiss:
    """Estimate two onset corrections for one geometry and one energy threshold."""
    implementation_id = "submediant.paired-hiss-timing-v1"

    def __init__(self, envelope: WindEnvelope, curves: RampCurve):
        self.envelope = envelope
        self.curves = curves

    def energy(self, dry: float, noise: float, cross: float) -> float:
        """Combine mean squares and twice the mean product on a common scale."""
        require(all(isfinite(x) for x in (dry, noise, cross)) and min(dry, noise) >= 0,
                "Invalid power observations")
        return dry + noise + cross

    def predict_ms(self, ramps_ms: tuple[float, ...], pressure: tuple[tuple[float, ...], ...],
                   dry: tuple[tuple[float, ...], ...], separate: tuple[tuple[float, ...], ...],
                   combined: tuple[tuple[float, ...], ...], ramp_ms: float) -> NoiseTiming:
        """Predict from training times only, in ms, indexed by ramp then take.

        The separate signal sums powers. The combined signal includes the
        signed cross term. Preserve pairing before taking median time shifts.
        """
        base = self.curves.predict_ms(ramps_ms, pressure, dry, ramp_ms)

        def shift(before, after):
            offsets = []
            for a, b in zip(before, after, strict=True):
                require(all(isfinite(t) and t >= 0 for t in b), "Invalid output timing")
                offsets.append(median(y-x for x, y in zip(a, b, strict=True)))
            return self.envelope.curve(ramps_ms, tuple(offsets), ramp_ms)

        independent = base + shift(dry, separate)
        return NoiseTiming(independent, independent + shift(separate, combined))
