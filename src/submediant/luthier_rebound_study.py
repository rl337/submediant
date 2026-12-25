"""MOVE05. Earliest second contact for a tip with bounded downward drive."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from pathlib import Path

from scipy.optimize import brentq

from .component_model import RATE, require


PROTOCOL = dict(id='MOVE05-v1', normal_angle_deg=0., patch_xy_m=[0.,0.],
                mass_kg=.04, restitution=.6, max_down_m_s2=24., rate_hz=RATE,
                hypothesis='After the same first contact, checking the grip lowers the apex '
                'and gives an earlier but weaker second strike.',
                reference='Local constant drive and linear drag flight solution with analytic apex.',
                rule='Every case within 1 frame on timing, 1 micrometre on height and '
                '1 micro N s on impulses. Improve checked timing versus free flight. '
                'Preserve first impulse and the predicted ordering in each pair.')


@dataclass(frozen=True)
class Stroke:
    incoming_m_s: float
    drag_per_s: float


def ballistic(stroke):
    drag = stroke.drag_per_s
    start = .6*stroke.incoming_m_s
    if drag:
        def height(t):
            return -(start+24/drag)*math.expm1(-drag*t)/drag-24*t/drag
        apex = math.log1p(drag*start/24)/drag
        peak = height(apex)
        end = brentq(height,apex,1.,xtol=1e-14)
        speed = 24/drag-(start+24/drag)*math.exp(-drag*end)
    else:
        end = 2*start/24
        peak = start**2/48
        speed = start
    require(peak>0 and 0<speed<=start, 'Invalid ballistic reference')
    return dict(height_m=peak, first_ns=.04*(stroke.incoming_m_s+start),
                second_ns=.04*1.6*speed, time_s=end,
                grip_to_apex_ns=.04*drag*peak)


class ReboundMeasurement:
    def baseline(self):
        cases = []
        for speed in (1.,2.,3.):
            for drag in (0.,12.):
                stroke = Stroke(speed,drag)
                cases.append(dict(stroke=asdict(stroke),target=ballistic(stroke),
                                  free=ballistic(Stroke(speed,0.))))
        return dict(protocol=PROTOCOL, cases=cases,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ReboundStudyConfig:
    def get_rebound_measurement_class(self): return ReboundMeasurement

    def get_rebound_solver_class(self):
        from .luthier_rebound_trial import ReboundSolver
        return ReboundSolver

    def get_rebound_trial_class(self):
        from .luthier_rebound_trial import ReboundTrial
        return ReboundTrial

    def configure_rebound(self):
        from .luthier_rebound_trial import ReboundSolver, ReboundTrial
        self.register(ReboundMeasurement, self.get_rebound_measurement_class(), singleton=True)
        self.register(ReboundSolver, self.get_rebound_solver_class(), singleton=True)
        self.register(ReboundTrial, self.get_rebound_trial_class(), singleton=True)
