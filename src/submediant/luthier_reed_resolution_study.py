"""RE02. Isolate contact quadrature, leakage and progressive lay accuracy."""
from hashlib import sha256
from math import acos, cos, sin, tau
from pathlib import Path

import numpy as np
from scipy.integrate import odeint

from .component_model import require
from . import luthier_reed_study as air
from .luthier_reed_study import LinearContact

LIMIT = 1.15  # Unit closure plus integrated lay load at the stop.


def slit(contact, drop, leak):
    """Leak is an independent bypass area in units of the relaxed opening."""
    gap = max(0., 1.-contact.closure(drop))
    return gap, .4*(gap+leak)*drop/(drop*drop+.0001)**.25


def sweep(contact, levels, leak, tolerance):
    state = (0., 0.)
    times = np.linspace(0., air.PERIODS*tau, air.PERIODS*air.STEPS+1)
    rows = []
    for leg, pressures in [('up', levels), ('down', levels[-2::-1])]:
        for pa in pressures:
            mouth = pa/air.PRESSURE_PA

            def rhs(values, time):
                p, q = values
                _, flow = slit(contact, float(mouth-p), leak)
                return flow-q-p/22, p

            states = odeint(rhs, state, times, rtol=tolerance, atol=tolerance, hmax=tau/24)
            state = states[-1]
            pressure = states[1:, 0]
            drop = mouth-pressure[-air.WINDOW*air.STEPS:]
            rows.append(dict(pa=pa, leg=leg, leak=leak, peak_drop=float(drop.max()),
                             closed_fraction=float(np.mean(drop >= LIMIT)), **air.observe(pressure)))
    return rows


PROTOCOL = dict(
    id='RE02-v1', original='AIR03-v1 refuted', levels_pa=[600, 1400, 1690, 2060, 2700],
    leaks=[0., .015], max_refinement_db=.005, max_error_db=.02, grazing_margin=.05,
    reference_springs=[256, 512], tolerances=[1e-9, 1e-11],
    hypothesis='Match all reference activity labels and every active H6-10 ratio within '
               '0.02 dB. Reduce mean absolute error separately at each leakage.',
    contact='P71b. Resolve every stop impulse within 0.2% at less cost than fixed fine, '
            'reducing total absolute error versus fixed coarse.',
    steps=32, fine_steps=2048, impulse_limit=.002,
    separation='P74b. Match finite lay openings within 1e-6, improve partial gap error, '
               'preserve bypass flow and distinguish nonzero stop force at zero gap.',
    drops=[.65, .82, .96, 1.15, 1.30], gap_tolerance=1e-6)


def impulse(excess, phase, steps):
    """Midpoint integral of the positive excess load over one radian-clock cycle."""
    h = tau/steps
    total = 0.
    hits = 0
    for i in range(steps):
        force = max(0., excess+.5*(cos((i+.5)*h-phase)-1))
        hits += force > 0
        total += force
    return dict(impulse=h*total, duration=h*hits, evaluations=steps)


def pulses():
    rows = []
    for excess in (.0004, .25):
        limit = acos(1-2*excess)
        exact = 2*(excess-.5)*limit+sin(limit)
        for phase in (0., .043, .096):
            coarse = impulse(excess, phase, PROTOCOL['steps'])
            fine = impulse(excess, phase, PROTOCOL['fine_steps'])
            require(abs(fine['impulse']/exact-1) < PROTOCOL['impulse_limit'],
                    'Inconclusive. Fixed fine impulse unresolved')
            rows.append(dict(excess=excess, phase=phase, exact=exact, duration=2*limit,
                             coarse=coarse, fine=fine))
    return rows


def static(contact):
    rows = []
    for drop in PROTOCOL['drops']:
        for leak in PROTOCOL['leaks']:
            gap, flow = slit(contact, drop, leak)
            rows.append(dict(drop=drop, leak=leak, gap=gap, flow=flow,
                             stop_force=max(0., drop-LIMIT)))
    return rows


def grid(contact, tolerance):
    return [row for leak in PROTOCOL['leaks']
            for row in sweep(contact, PROTOCOL['levels_pa'], leak, tolerance)]


class ReedResolutionMeasurement:
    def __init__(self, linear: LinearContact):
        self.linear = linear

    def baseline(self):
        coarse, fine = map(air.DistributedLay, PROTOCOL['reference_springs'])
        low, high = PROTOCOL['tolerances']
        reference = grid(fine, high)
        check = grid(coarse, low)
        errors = []
        for old, new in zip(check, reference, strict=True):
            require(old['state']==new['state'], 'Inconclusive. Unstable activity')
            if new['state']=='active':
                errors.append(abs(new['upper_db']-old['upper_db']))
        for leak in PROTOCOL['leaks']:
            active = [r for r in reference if r['state']=='active' and r['leak']==leak]
            require(any(abs(r['peak_drop']-LIMIT)<PROTOCOL['grazing_margin'] for r in active)
                    and any(r['closed_fraction']>.2 for r in active),
                    'Inconclusive. Missing grazing or hard closure')
        require(max(errors)<=PROTOCOL['max_refinement_db'], 'Inconclusive. Reference unresolved')
        return dict(protocol=PROTOCOL, reference=reference, coarse=check, max_change_db=max(errors),
                    control=grid(self.linear, high), implementation=self.linear.implementation_id,
                    pulses=pulses(), target_gap=static(fine), control_gap=static(self.linear),
                    air03_sha256=sha256(Path(air.__file__).read_bytes()).hexdigest(),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ReedResolutionStudyConfig:
    def get_reed_resolution_measurement_class(self): return ReedResolutionMeasurement

    def get_reed_resolution_trial_class(self):
        from .luthier_reed_resolution_trial import ReedResolutionTrial
        return ReedResolutionTrial

    def configure_reed_resolution(self):
        from .luthier_reed_resolution_trial import ReedResolutionTrial
        self.register(ReedResolutionMeasurement, self.get_reed_resolution_measurement_class(), singleton=True)
        self.register(ReedResolutionTrial, self.get_reed_resolution_trial_class(), singleton=True)
