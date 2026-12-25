"""HIT07. Effective head and wire contact under direct or adjacent impacts."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import require


PROTOCOL = dict(id='HIT07-v1', hypothesis='Tom motion can drive passive wires through a shell path.',
                rate=96000, duration_s=.04, reference_steps_s=[.0002,.0001],
                reference='Local DOP853 three-coordinate mechanical simulation. No residual noise.',
                rule='All active onsets within 1 ms, contact duty within 0.05. '
                'Exact zero disconnected tom work and motion. No missing responses.',
                max_refinement_s=.00005, max_refinement_duty=.002,
                max_error_s=.001, max_duty_error=.05)


@dataclass(frozen=True)
class WireCase:
    source: str
    wire_hz: float
    link_n_m: float
    speed_m_s: float = .6
    gap_m: float = .000025
    contact_n_m: float = 4000.
    tom_kg: float = .04
    head_kg: float = .03
    wire_kg: float = .002
    tom_hz: float = 140.
    head_hz: float = 180.
    loss_s: float = 24.


def measure(c, head, wire, velocity):
    force = c.contact_n_m*np.maximum(0., head-wire-c.gap_m)
    require(np.isfinite(force).all() and np.isfinite(velocity).all(), 'Invalid snare trace')
    indices = np.flatnonzero(force > 0)
    return dict(onset_s=float(indices[0]/PROTOCOL['rate']) if indices.size else None,
                duty=float(indices.size/force.size), peak_m=float(np.max(abs(wire))),
                absolute_work_j=float(np.sum(abs(force*velocity))/PROTOCOL['rate']))


def reference(c, step):
    freq2 = (2*np.pi*np.array([c.tom_hz,c.head_hz,c.wire_hz]))**2
    masses = np.array([c.tom_kg,c.head_kg,c.wire_kg])
    def rhs(t, z):
        tom, head, wire = z[:3]
        transfer = c.link_n_m*(tom-head)
        contact = c.contact_n_m*max(head-wire-c.gap_m,0.)
        forces = np.array([-transfer, transfer-contact, contact])
        return np.concatenate((z[3:], forces/masses-z[:3]*freq2-c.loss_s*z[3:]))
    initial = np.zeros(6)
    initial[3 if c.source=='tom' else 4] = c.speed_m_s
    stop = PROTOCOL['duration_s']
    rate = PROTOCOL['rate']
    answer = solve_ivp(rhs,(0.,stop),initial,method='DOP853',max_step=step,
                       t_eval=np.arange(round(stop*rate))/rate,atol=1e-11,rtol=1e-8)
    require(answer.success, 'Unresolved wire reference')
    return measure(c,answer.y[1],answer.y[2],answer.y[5])


class SnareMeasurement:
    def baseline(self):
        rows = []
        for hz in (230., 350.):
            for source, link in (('snare',0.),('tom',0.),('tom',6000.)):
                c = WireCase(source,hz,link)
                a,b = [reference(c,step) for step in PROTOCOL['reference_steps_s']]
                active = source=='snare' or link>0
                require(all((r['onset_s'] is not None)==active for r in (a,b)) and
                        abs(a['duty']-b['duty']) <= PROTOCOL['max_refinement_duty'] and
                        (not active or abs(a['onset_s']-b['onset_s'])<=PROTOCOL['max_refinement_s']),
                        'Unresolved wire reference')
                isolated = reference(replace(c,link_n_m=0.),PROTOCOL['reference_steps_s'][1]) if link else b
                rows.append(dict(case=asdict(c), target=b, isolated=isolated, coarse=a))
        return dict(protocol=PROTOCOL, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class SnareStudyConfig:
    def get_snare_measurement_class(self): return SnareMeasurement

    def get_snare_solver_class(self):
        from .luthier_snare_trial import SnareSolver
        return SnareSolver

    def get_snare_trial_class(self):
        from .luthier_snare_trial import SnareTrial
        return SnareTrial

    def configure_snare(self):
        from .luthier_snare_trial import SnareTrial, SnareSolver
        self.register(SnareMeasurement, self.get_snare_measurement_class(), singleton=True)
        self.register(SnareSolver, self.get_snare_solver_class(), singleton=True)
        self.register(SnareTrial, self.get_snare_trial_class(), singleton=True)
