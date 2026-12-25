"""AIR03 dimensionless inward reed and one bore resonance."""
from bisect import bisect_right
from hashlib import sha256
from math import sqrt, tau
from pathlib import Path

import numpy as np
from scipy.integrate import odeint

from .component_model import require

PRESSURE_PA = 3000
STEPS = 128
PERIODS = 40
WINDOW = 12
HELD = (1650, 1950, 2250, 2550)
GATE_DB = .25


class LinearContact:
    """Local comparator. One contact spring at mean engagement."""
    implementation_id = 'reed-one-spring-v1'

    def closure(self, drop):
        return drop if drop <= .85 else (drop + .85) / 2


class DistributedLay:
    """Independent finite contact target. Tabulate load at every new spring."""
    def __init__(self, count):
        self.count = count
        self.offsets = [0.]
        self.loads = []
        for i in range(count):
            depth = .70 + .30*(i+.5)/count
            self.loads.append(depth*(1+i/count) - self.offsets[-1])
            self.offsets.append(self.offsets[-1]+depth/count)

    def closure(self, drop):
        n = bisect_right(self.loads, drop)
        return (drop+self.offsets[n]) / (1+n/self.count)


def observe(pressure):
    """Band power relative to fundamental on a Hann-windowed pressure plateau."""
    signal = np.asarray(pressure[-WINDOW*STEPS:])
    rms = float(np.sqrt(np.mean(signal**2)))
    require(np.isfinite(rms), 'Inconclusive. Nonfinite reed pressure')
    if rms < .01:
        return dict(state='silent', rms=rms)
    padded = len(signal)*32
    power = abs(np.fft.rfft(signal*np.hanning(len(signal)), n=padded))**2
    peak = int(np.argmax(power))
    ratio = peak*STEPS/padded
    if ratio > 1.5:
        return dict(state='squeal', rms=rms, ratio=ratio)
    require(peak > 0, 'Inconclusive. DC pressure peak')
    upper = power[peak*np.arange(6, 11)]/power[peak]
    return dict(state='active', rms=rms, ratio=ratio, upper_ratios=upper.tolist(),
                upper_db=10*float(np.log10(max(1e-16, upper.sum()))))


def sweep(integrate):
    state = (0., 0.)
    rows = []
    onset = extinction = None
    for leg, levels in [('up', range(450, 3151, 300)), ('down', range(2850, 449, -300))]:
        for pa in levels:
            state, pressure = integrate(state, pa/PRESSURE_PA)
            row = dict(leg=leg, pa=pa, held=pa in HELD, **observe(pressure))
            rows.append(row)
            if leg == 'up' and onset is None and row['state'] != 'silent':
                onset = pa
            if leg == 'down' and extinction is None and row['state'] == 'silent' and (
                    rows[-2]['state'] != 'silent'):
                extinction = pa
    return dict(cases=rows, onset_pa=onset, extinction_pa=extinction)


def reference(count, tolerance):
    from_lay = DistributedLay(count).closure
    times = np.linspace(0., PERIODS*tau, PERIODS*STEPS+1)

    def integrate(state, mouth):
        def rhs(values, time):
            p, q = values
            drop = float(mouth-p)
            slit = max(0., 1-from_lay(drop))
            flow = .4*slit*drop/(drop**2+.0001)**.25
            return flow-q-p/22, p

        states = odeint(rhs, state, times, rtol=tolerance, atol=tolerance, hmax=tau/24)
        return states[-1], states[1:, 0]

    return sweep(integrate)


def simulate(contact):
    h = tau/STEPS

    def integrate(state, mouth):
        def acceleration(p, q):
            d = mouth-p
            flow = .4*max(0., 1-contact.closure(d))*d/sqrt(sqrt(d*d+.0001))
            return flow-q-p/22

        p, q = state
        pressure = []
        for _ in range(PERIODS*STEPS):
            a = acceleration(p, q)
            pb = p+h*a/2
            b = acceleration(pb, q+h*p/2)
            pc = p+h*b/2
            c = acceleration(pc, q+h*pb/2)
            pd = p+h*c
            d = acceleration(pd, q+h*pc)
            q += h*(p+2*pb+2*pc+pd)/6
            p += h*(a+2*b+2*c+d)/6
            pressure.append(p)
        return (p, q), pressure

    return sweep(integrate)


def score(target, result):
    failed = squeals = 0
    errors = []
    for expected, measured in zip(target['cases'], result['cases'], strict=True):
        if expected['state'] != 'active':
            continue
        failed += measured['state'] == 'silent'
        squeals += measured['state'] == 'squeal'
        if expected['held'] and measured['state'] == 'active':
            measured['error_db'] = abs(expected['upper_db']-measured['upper_db'])
            errors.append(measured['error_db'])
    for key in ('onset_pa', 'extinction_pa'):
        result[key+'_error'] = (None if result[key] is None else abs(result[key]-target[key]))
    result.update(failed=failed, squeals=squeals, scored=len(errors),
                  mae_db=sum(errors)/len(errors) if errors else None)
    return result


class ReedMeasurement:
    def __init__(self, linear: LinearContact):
        self.linear = linear

    def baseline(self):
        coarse = reference(128, 1e-8)
        target = reference(256, 1e-10)
        changes = []
        for low, high in zip(coarse['cases'], target['cases'], strict=True):
            require(low['state'] == high['state'], 'Inconclusive. Unstable reed labels')
            if high['held'] and high['state'] == 'active':
                changes.append(abs(low['upper_db']-high['upper_db']))
        for leg in ('up', 'down'):
            require(sum(r['leg'] == leg and r['held'] and r['state'] == 'active'
                        for r in target['cases']) >= 2, 'Inconclusive. Insufficient reed activity')
        require(max(changes) <= GATE_DB, 'Inconclusive. Upper spectrum unresolved')
        require(target['onset_pa'] and target['extinction_pa'], 'Inconclusive. Missing transitions')
        control = score(target, simulate(self.linear))
        require(control['scored'] == len(changes) and control['onset_pa'] and control['extinction_pa'],
                'Inconclusive. Linear comparator missing observations')
        return dict(study='AIR03-v1', control_id=self.linear.implementation_id, control=control,
                    coarse=coarse, target=target, max_refinement_db=max(changes), gate_db=GATE_DB,
                    steps_per_period=STEPS, periods=PERIODS, window=WINDOW,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class ReedStudyConfig:
    def get_linear_reed_class(self): return LinearContact
    def get_reed_measurement_class(self): return ReedMeasurement

    def get_progressive_reed_class(self):
        from .luthier_reed_trial import ProgressiveContact
        return ProgressiveContact

    def get_reed_trial_class(self):
        from .luthier_reed_trial import ReedTrial
        return ReedTrial

    def configure_reed(self):
        from .luthier_reed_trial import ProgressiveContact, ReedTrial
        self.register(LinearContact, self.get_linear_reed_class(), singleton=True)
        self.register(ReedMeasurement, self.get_reed_measurement_class(), singleton=True)
        self.register(ProgressiveContact, self.get_progressive_reed_class(), singleton=True)
        self.register(ReedTrial, self.get_reed_trial_class(), singleton=True)
