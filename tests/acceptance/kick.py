"""Independent event timing for a prescribed double kick."""
from functools import lru_cache
from itertools import product
from math import isfinite, tau

from scipy.integrate import solve_ivp

from submediant.component_model import require
from submediant.kick_motion import KickHead, KickMotion, PedalStroke


OBSERVATIONS = {
    "repeat_kick": ("heel_earlier", "buried_longer", "buried_energy", "improved",
                    "timing_frames", "first_error", "velocity_error", "energy_error"),
}


class KickActions:
    def __init__(self, motion: KickMotion):
        self.motion = motion

    def repeat_kick(self, *, rate: int, fast_ms: int, slow_ms: int, hold_ms: int):
        plans = list(product((slow_ms, fast_ms), (0, hold_ms)))
        targets = [_reference(*plan) for plan in plans]
        fixed = targets[0][2]
        baseline = sum(abs(row[2]-fixed) for row in targets)
        head = KickHead(.06, 65., 6., 2000.)
        results = []
        for rise, hold in plans:
            board = PedalStroke(3., 2/3, .002/3, -.024/3, hold/1000, rise/1000, .024)
            results.append(self.motion.solve(board, head, rate, 24*rate//1000, rate//10))
        down, held_down, up, held_up = results
        heel_pairs = ((up, down), (held_up, held_down))
        buried_pairs = ((held_down, down), (held_up, up))
        current = timing = velocity = energy = 0.
        for r, (sep, back, next_hit, v, e) in zip(results, targets, strict=True):
            require(all(map(isfinite, vars(r).values())), "Nonfinite kick response")
            current += abs(r.second_frame/rate-next_hit)
            timing = max(timing, abs(r.separation_frame-rate*sep), abs(r.return_frame-rate*back),
                         abs(r.second_frame-rate*next_hit))
            velocity = max(velocity, abs(r.head_speed_m_s-v))
            energy = max(energy, abs(r.head_energy_j-e))
        return dict(heel_earlier=all(a.return_frame < b.return_frame and a.second_frame < b.second_frame
                                     for a, b in heel_pairs),
                    buried_longer=all(a.separation_frame > b.separation_frame and a.second_frame > b.second_frame
                                      for a, b in buried_pairs),
                    buried_energy=all(a.head_energy_j > b.head_energy_j for a, b in buried_pairs),
                    improved=current < baseline, timing_frames=timing,
                    first_error=max(abs(r.initial_speed_m_s-2) for r in results),
                    velocity_error=velocity, energy_error=energy)


@lru_cache(maxsize=16)
def _reference(rise_ms, hold_ms):
    """Compute the continuous tip path directly in metres, independently of board gearing."""
    release = (2+hold_ms)/1000
    back = (2+hold_ms+rise_ms)/1000

    def gap(t, state):
        if t < .002:
            tip = 2*t-500*t*t
        elif t < release:
            tip = .002
        elif t < back:
            u = (back-t)/(back-release)
            tip = -.024+.026*(3*u**2-2*u**3)
        else:
            tip = -.024+(t-back)**2/.024
        return state[0]-tip

    def rhs(t, state):
        x, v = state
        force = 2000*max(-gap(t, state), 0.)
        return v, force/.06-(tau*65)**2*x-12*v

    sol = solve_ivp(rhs, (0., back+.025), (0., 0.), method="DOP853", max_step=1/12000,
                    rtol=1e-10, atol=1e-12, dense_output=True, events=gap)
    events = sol.t_events[0]
    require(sol.success and len(events) == 3 and events[1] < back < events[2],
            "Unexpected reference contacts")
    x, v = sol.sol(.024)
    return float(events[1]), back, float(events[2]), float(v), float(.03*(v*v+(tau*65*x)**2))
