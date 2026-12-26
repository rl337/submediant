"""Compare two moving hi-hat edges against independent relative motion."""
from math import fsum, isfinite

from scipy.integrate import solve_ivp

from submediant.component_model import require
from submediant.rim_contact import RimContact, RimPair


OBSERVATIONS = {
    "close_rims": ("reference_refinement", "elastic_error", "contact", "first_error_s",
                   "duration_error_frames", "impulse_error", "impulse_ns", "drift_ns", "transfer_error_ns"),
}


def _reference(pair, speed, first, horizon, step):
    """Integrate relative compression and force up to first separation."""
    mass = 1/(1/pair.upper_kg + 1/pair.lower_kg)

    def motion(t, state):
        compression, velocity, _ = state
        load = pair.stiffness * max(0., compression)**1.5
        return velocity, -load/mass, load

    def opening(t, state):
        return state[0]

    opening.direction = -1
    opening.terminal = True
    solution = solve_ivp(motion, (first, horizon), (0., speed, 0.), method="DOP853",
                         events=opening, max_step=step, rtol=1e-11, atol=1e-14)
    require(solution.status == 1, "Reference never separated")
    impulse = solution.y[2, -1]
    return solution.t[-1]-first, impulse, abs(impulse/(2*mass*speed)-1)


class HatsActions:
    def __init__(self, contact: RimContact):
        self.contact = contact

    def close_rims(self, *, upper_m_s: float, lower_m_s: float, gap_m: float,
                   upper_kg: float, lower_kg: float, stiffness: float, rate_hz: int,
                   frames: int):
        pair = RimPair(gap_m, upper_kg, lower_kg, stiffness)
        horizon = frames/rate_hz
        speed = upper_m_s-lower_m_s
        impact = speed*horizon > gap_m
        if impact:
            first = gap_m/speed
            coarse = _reference(pair, speed, first, horizon, 20e-6)
            duration, target, elastic = _reference(pair, speed, first, horizon, 10e-6)
            refinement = max(abs(coarse[0]/duration-1), abs(coarse[1]/target-1))
            elastic = max(elastic, coarse[2])

        trace = list(self.contact.motion(pair, upper_m_s, lower_m_s, rate_hz, frames))
        require(len(trace) == frames+1, "Incomplete rim trajectory")
        initial = upper_kg*upper_m_s + lower_kg*lower_m_s
        transferred = previous = mismatch = 0.
        for point in trace:
            require(isfinite(point.force_n) and point.force_n >= 0
                    and isfinite(point.upper_m_s) and isfinite(point.lower_m_s),
                    "Invalid contact trajectory")
            transferred += (previous+point.force_n)/(2*rate_hz)
            previous = point.force_n
            mismatch = max(mismatch, abs(upper_kg*(upper_m_s-point.upper_m_s)-transferred),
                           abs(lower_kg*(point.lower_m_s-lower_m_s)-transferred))
        drift = max(abs(initial-upper_kg*p.upper_m_s-lower_kg*p.lower_m_s) for p in trace)
        hits = [i for i, p in enumerate(trace) if p.force_n > 0]
        require(bool(hits) == impact, "Wrong contact state")
        if not hits:
            return dict(contact=False, drift_ns=drift, impulse_ns=transferred, transfer_error_ns=mismatch)
        require(0 < hits[0] and hits[-1] < frames and len(hits) == hits[-1]-hits[0]+1,
                "Expected a single complete collision")
        # Both endpoint forces vanish, so the sum is the trapezoidal integral.
        impulse = fsum(p.force_n for p in trace)/rate_hz
        return dict(contact=True, drift_ns=drift, impulse_ns=impulse,
                    transfer_error_ns=mismatch,
                    reference_refinement=refinement, elastic_error=elastic,
                    first_error_s=abs(hits[0]/rate_hz-first),
                    duration_error_frames=abs(len(hits)-duration*rate_hz),
                    impulse_error=abs(impulse/target-1))
