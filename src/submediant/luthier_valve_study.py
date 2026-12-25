"""AIR04. Crossfade two WIND01 responses and independently solve a split bore."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import require
from .luthier_bore_study import Cylinder
from .luthier_bore_trial import BoreSolver


@dataclass(frozen=True)
class ValveBore:
    lead_m: float = .31
    bypass_m: float = .20
    slide_m: float = .40
    tail_m: float = .49
    radius_m: float = .006

    def endpoint(self, route_m):
        return Cylinder(self.lead_m + route_m + self.tail_m, self.radius_m)


BORE = ValveBore()
HZ = np.arange(20.25, 1000, .5)
PROTOCOL = dict(
    id='AIR04-v1', geometry=asdict(BORE), speed_m_s=344, density_kg_m3=1.2,
    route_area_fractions=['1-opening', 'opening'], opening_percent=[0, 100, 1],
    incidents_pa_rms=[[1., 1.], [1., -1.], [1., .5], [1., -.5]],
    foot_load='main characteristic impedance / 9', grid_hz=[20.25, 999.75, .5],
    reference='Local four-node admittance solve. No upstream data.',
    units='Pa s/m^3 at inlet, inward volume flow, exp(+i omega t)',
    uncertainty='0.5 Hz bins, first three strict magnitude peaks in ascending frequency',
    max_residual=1e-9, max_relative_l2=1e-8, max_endpoint_l2=1e-9,
    hypothesis='Returning differential power conserves energy and lowers interior peak MAE',
    rule='All power and complex bounds, identical peak bins and lower aggregate interior MAE',
)


def reference(bore, opening):
    """Solve pressure continuity and volume conservation at all four nodes."""
    k = 2*np.pi*HZ/344
    y = np.zeros((len(HZ), 4, 4), complex)
    for i, length, area in ((0, bore.lead_m, 1.), (1, bore.bypass_m, 1-opening),
                            (1, bore.slide_m, opening), (2, bore.tail_m, 1.)):
        diagonal = -1j*area/np.tan(k*length)
        cross = 1j*area/np.sin(k*length)
        y[:, i, i] += diagonal
        y[:, i+1, i+1] += diagonal
        y[:, i, i+1] += cross
        y[:, i+1, i] += cross
    y[:, 3, 3] += 9
    drive = np.zeros((len(k), 4, 1))
    drive[:, 0, 0] = bore.endpoint(bore.bypass_m).impedance
    return np.linalg.solve(y, drive)[:, 0, 0]


def peak_bins(z):
    require(z.shape == HZ.shape and np.isfinite(z).all(), 'Invalid AIR04 impedance')
    a = abs(z)
    p = HZ[1:-1][(a[1:-1] > a[:-2]) & (a[1:-1] > a[2:])][:3]
    require(len(p) == 3, 'Insufficient AIR04 resonances')
    return p


def score(z, target):
    peaks = peak_bins(z)
    return dict(peaks_hz=peaks.tolist(), peak_mae_hz=float(np.mean(abs(peaks-peak_bins(target)))),
                relative_l2=float(np.linalg.norm(z-target)/np.linalg.norm(target)),
                sha256=sha256(z.astype('<c16').tobytes()).hexdigest())


def incident(opening):
    # RMS pressure divided by sqrt(characteristic impedance) has units sqrt(W).
    z = BORE.endpoint(BORE.bypass_m).impedance
    return np.array(PROTOCOL['incidents_pa_rms'])*np.sqrt([(1-opening)/z, opening/z])


def residuals(waves, outputs):
    incoming = np.sum(abs(waves)**2, axis=1)
    outgoing = np.sum(abs(outputs)**2, axis=1)
    require(outgoing.shape == incoming.shape and np.isfinite(outgoing).all(), 'Invalid valve power')
    return abs(outgoing/incoming-1).tolist()


class ValveMeasurement:
    def __init__(self, solver: BoreSolver):
        self.solver = solver

    def baseline(self):
        straight, diverted = [self.solver.solve(BORE.endpoint(length), HZ)
                              for length in (BORE.bypass_m, BORE.slide_m)]
        rows = []
        for percent in range(101):
            v = percent/100
            target = reference(BORE, v)
            before = score((1-v)*straight + v*diverted, target)
            if percent in (0, 100):
                require(before['relative_l2'] <= PROTOCOL['max_endpoint_l2'], 'AIR04 endpoint mismatch')
            # Pressure crossfade, normalized at the main port. No return to the routes.
            pressure = np.array(PROTOCOL['incidents_pa_rms']) @ np.array([1-v, v])
            transmitted = pressure[:, None]/np.sqrt(BORE.endpoint(BORE.bypass_m).impedance)
            rows.append(dict(opening=v, control=before, reference_hz=peak_bins(target).tolist(),
                             reference_sha256=sha256(target.astype('<c16').tobytes()).hexdigest(),
                             residuals=residuals(incident(v), transmitted)))
        return dict(protocol=PROTOCOL, implementation='linear-area-crossfade-v1',
                    endpoint_solver=self.solver.implementation_id, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ValveStudyConfig:
    def get_valve_measurement_class(self): return ValveMeasurement

    def get_valve_solver_class(self):
        from .luthier_valve_trial import ValveSolver
        return ValveSolver

    def get_valve_trial_class(self):
        from .luthier_valve_trial import ValveTrial
        return ValveTrial

    def configure_valve(self):
        from .luthier_valve_trial import ValveSolver, ValveTrial
        self.register(ValveMeasurement, self.get_valve_measurement_class(), singleton=True)
        self.register(ValveSolver, self.get_valve_solver_class(), singleton=True)
        self.register(ValveTrial, self.get_valve_trial_class(), singleton=True)
