"""WIND08. Freeze the WIND01 cylinder and compact radiation limits."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bore_study import Cylinder
from .luthier_bore_trial import BoreSolver

TUBE = Cylinder(.43, .008)
HZ = np.arange(22.5, 500., 5.)
K = 2*np.pi*HZ/344
X = K*TUBE.radius_m
LIMITS = {'release':(0.,0.), 'unflanged':(.25,.6133), 'baffled':(.5,8/(3*np.pi))}
PROTOCOL = dict(
    id='WIND08-v1', tube=asdict(TUBE), rate_hz=24000, pulse_frames=9600,
    grid_hz=[22.5,497.5,5.], speed_m_s=344., density_kg_m3=1.2,
    drive='One Pa forward at inlet per active bin, positive flow towards bell, exp(+i omega t)',
    hypothesis='Loaded bore return and downstream observation can vary independently. '
               'Compact mutual radiation requires a joint power check.',
    rule='P62a improve both worst normalized resistance and reactance errors per boundary '
         'within 0.01, reflection magnitude <=1+1e-12. WIND08 require distinct pulse returns '
         'and changed inlet impedance with load, identical returns across listener controls, '
         'two-radius observation within 1e-10 relative. P75a change spectral shape at least '
         '6 dB under identical pressure. P58a reject both faulty matrices, converge the mutual '
         'load and pass reciprocity and positive power checks within 1e-12 normalized.',
    distances_m=[1.,2.], filter_hz=252.5, quality=4., min_pulse_delta=.001,
    quadrature_orders=[2,4,8], intervals=[8,16,32], separation_radii=50,
    mutual_kd=[1.,4.], max_angular_error=1e-7, max_grid_error=.005)


def digest(x):
    return sha256(x.astype('<c16').tobytes()).hexdigest()


def pulse(returned):
    bins = np.zeros(PROTOCOL['pulse_frames']//2+1,complex)
    bins[np.rint(HZ/2.5).astype(int)] = returned
    return np.fft.irfft(bins)


def score(z, kind):
    """Recover terminal pressure reflection from normalized inlet impedance."""
    r = (z-1)/(z+1)
    terminal = r*np.exp(2j*K*TUBE.length_m)
    load = (1+terminal)/(1-terminal)
    require(z.shape==HZ.shape and np.isfinite(load).all(), 'Unresolved bell impedance')
    a,b = LIMITS[kind]
    return dict(resistance_error=float(max(abs(load.real/X**2-a))),
                reactance_error=float(max(abs(load.imag/X-b))),
                peak_reflection=float(max(abs(r))), inlet_sha256=digest(z*TUBE.impedance),
                return_sha256=digest(pulse(r)), last_bin_load=[float(load[-1].real),float(load[-1].imag)])


def matrices():
    # With unit diagonal, the antisymmetric drive sees 1 - mutual resistance.
    return [np.array([[1., .4j],[.4j, 1.]]), np.array([[1., 1.2],[1.2,1.]]),
            np.array([[1.,.4j],[.1j,1.]])]


class BellLoadMeasurement:
    def __init__(self, bore: BoreSolver):
        self.bore = bore

    def baseline(self):
        fixed = self.bore.solve(TUBE,HZ)/TUBE.impedance
        return dict(protocol=PROTOCOL, implementation=self.bore.implementation_id,
                    controls={kind:score(fixed,kind) for kind in LIMITS},
                    diagonal_only=[bool(np.all(z.diagonal().real>=0)) for z in matrices()],
                    reference=[True,False,False], fixed_return_change=0., fixed_colour_db=0.,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class BellLoadStudyConfig:
    def get_bell_load_measurement_class(self): return BellLoadMeasurement
    def get_bell_load_trial_class(self):
        from .luthier_bell_load_trial import BellLoadTrial
        return BellLoadTrial

    def get_bell_load_solver_class(self):
        from .luthier_bell_load_trial import BellLoadSolver
        return BellLoadSolver

    def configure_bell_load(self):
        from .luthier_bell_load_trial import BellLoadSolver, BellLoadTrial
        self.register(BellLoadMeasurement,self.get_bell_load_measurement_class(),singleton=True)
        self.register(BellLoadSolver,self.get_bell_load_solver_class(),singleton=True)
        self.register(BellLoadTrial,self.get_bell_load_trial_class(),singleton=True)
