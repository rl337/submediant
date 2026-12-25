"""STR06. Freeze one shared tangential contact under RB01 normal loads."""
from hashlib import sha256
from pathlib import Path
import numpy as np

from .component_model import RATE, require
from .luthier_equipment import RibbonLoad
from .luthier_ribbon_study import PROTOCOL as RB01, measure
from .luthier_slip_study import PROTOCOL as STR04

PROTOCOL = dict(
    id='STR06-v1', width_m=.01, total_n_m=2000., shear_length_m=.0005,
    layout=RB01['layouts'][0], loads_n=[.45,1.], support=0,
    rate_hz=RATE, frames=192, static_coefficient=STR04['static_coefficient'],
    mean_speed_m_s=STR04['speed_m_s'][0], gradients=[-.4,0.,.4], bands=[4,8,16],
    hypothesis='Opposite tangential speed gradients resolve opposite signed edge-slip '
               'lags relative to a common contact at fixed normal load.',
    rule='At every width resolution, normal and tangential imbalance <=1e-8 N. '
         'At zero gradient recover common force within 1e-8 N and both release frames '
         'within one frame. Otherwise both edges straddle common slip with at least '
         'one frame each side, faster edge first. RMS change 8 to 16 under 2%.',
    scope='Linear ramp of imposed travel in time. One monotonic stroke, synthetic controls.')


def common(load):
    p = PROTOCOL
    times = np.arange(1,p['frames']+1)/RATE
    elastic = p['total_n_m']*times*p['mean_speed_m_s']
    limit = p['static_coefficient']*load
    return np.minimum(elastic, limit), int(np.flatnonzero(elastic>limit)[0])+1


class ShearMeasurement:
    def __init__(self, ribbon: RibbonLoad):
        self.ribbon = ribbon

    def baseline(self):
        rows = []
        for total in PROTOCOL['loads_n']:
            normal = measure(self.ribbon,PROTOCOL['layout'],total)
            require(normal['error_n'] < 1e-9 and normal['balance_n'] < 1e-11, 'RB01 mismatch')
            load = normal['forces_n'][PROTOCOL['support']]
            force, frame = common(load)
            require(0 < frame < PROTOCOL['frames'], 'Unresolved common release')
            rows.append(dict(normal=normal, support_n=load, common_frame=frame,
                             common_rms_n=float(np.sqrt(np.mean(force**2))),
                             force_sha256=sha256(force.astype('<f8').tobytes()).hexdigest()))
        return dict(protocol=PROTOCOL, cases=rows, normal_solver=self.ribbon.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ShearStudyConfig:
    def get_shear_measurement_class(self): return ShearMeasurement

    def get_shear_solver_class(self):
        from .luthier_shear_trial import BandContact
        return BandContact

    def get_shear_trial_class(self):
        from .luthier_shear_trial import ShearTrial
        return ShearTrial

    def configure_shear(self):
        from .luthier_shear_trial import BandContact, ShearTrial
        self.register(ShearMeasurement, self.get_shear_measurement_class(), singleton=True)
        self.register(BandContact, self.get_shear_solver_class(), singleton=True)
        self.register(ShearTrial, self.get_shear_trial_class(), singleton=True)
