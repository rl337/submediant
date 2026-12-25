"""WIND02. Linearized player feedback and short-period register detection."""
from hashlib import sha256
import json

import numpy as np

from .component_model import require
from .luthier_onset_study import (HZ, LIP, OMEGA, PROTOCOL, RATES, SEEDS, OnsetMeasurement,
                                  correlation, fixtures, peak_fit, period_only)


class PlayerFeedback:
    def traces(self, player, pressures, rate):
        """Advance pressure, its quadrature and (for lips) opening and velocity."""
        b = np.asarray(pressures)
        dim = 2 if player == 'reed' else 4
        system = np.zeros((len(b), dim, dim))
        system[:, 0, 0] = -40
        system[:, 0, 1] = OMEGA
        system[:, 1, 0] = -OMEGA
        if player == 'reed':
            system[:, 0, 0] += 120*(np.sqrt(b)-(1-b)/(2*np.sqrt(b)))
        else:
            require(player == 'lip', 'Unknown pressure driver')
            system[:, 0, 2] = 100*b
            system[:, 2, 3] = 1
            system[:, 3, 0] = system[:, 3, 2] = -LIP**2
            system[:, 3, 3] = -.24*LIP
        # Fourth-order Taylor propagator for a constant linear system.
        identity = np.eye(dim)
        step = identity
        for divisor in range(4, 0, -1):
            step = identity + (system @ step) / (rate*divisor)
        x = np.zeros((len(b), dim, len(SEEDS)))
        x[:, 0, :] = SEEDS
        pressure = np.empty((rate*4//25, len(b), len(SEEDS)))
        for sample in pressure:
            sample[:] = x[:, 0, :]
            x = step @ x
        require(np.isfinite(pressure).all(), 'Nonfinite pressure')
        return pressure


class RegisterDetector:
    def classify(self, x, period):
        label = period_only(x, period)
        if label == 'intended':
            for factor, name in ((3, 'twelfth'), (2, 'octave')):
                if correlation(x, period//factor) >= PROTOCOL['correlation_gate']:
                    return name
        return label


class OnsetTrial:
    def __init__(self, measurement: OnsetMeasurement, player: PlayerFeedback,
                 detector: RegisterDetector):
        self.measurement = measurement
        self.player = player
        self.detector = detector

    def compare(self, evidence: bytes):
        base = self.measurement.baseline()
        require(json.loads(evidence) == base, 'WIND02 evidence mismatch')
        results, locks = [], []
        pressures = PROTOCOL['relative_pressures']
        for rate in RATES:
            period = round(rate/HZ)
            for name, windows, labels in fixtures(rate):
                control = next(c for c in base['controls'] if c['rate'] == rate and c['name'] == name)
                observed = [self.detector.classify(x, period) for x in windows]
                recovery = None
                if observed[0] in ('octave', 'twelfth'):
                    recovery = next((i*PROTOCOL['window_ms'] for i in range(1, len(observed))
                                     if all(v == 'intended' for v in observed[i:])), None)
                locks.append(dict(**control, observed=observed, passed=observed == labels,
                                  recovery_ms=recovery))
            for target in base['targets']:
                player = target['player']
                signals = self.player.traces(player, pressures, rate)
                for j, seed in enumerate(SEEDS):
                    rows = []
                    for i, b in enumerate(pressures):
                        trace = signals[:, i, j]
                        growth = peak_fit(trace, rate)
                        ref = target['growth_per_s'][i]
                        labels = [self.detector.classify(x, period) for x in np.split(trace, 4)]
                        rows.append(dict(pressure_pa=3000*b, growth_per_s=growth,
                                         growth_error_per_s=growth-ref, windows=labels,
                                         failed_attack='intended' not in labels,
                                         passed=growth*ref > 0 and abs(growth-ref) <=
                                         PROTOCOL['max_growth_error_per_s']))
                    rates = [row['growth_per_s'] for row in rows]
                    require(np.all(np.diff(rates) > 0) and rates[0] < 0 < rates[-1],
                            'Unresolved stability crossing')
                    crossing = float(np.interp(0., rates, np.array(pressures)*3000))
                    error = crossing-target['crossing_pa']
                    change = None
                    if rate == RATES[1]:
                        coarse = next(r for r in results if r['player'] == player and r['seed_pa'] == seed)
                        change = crossing - coarse['crossing_pa']
                    passed = (all(r['passed'] for r in rows) and
                              abs(error) <= PROTOCOL['max_crossing_error_pa'] and
                              (change is None or abs(change) <= PROTOCOL['max_halving_change_pa']))
                    results.append(dict(rate=rate, seed_pa=seed, player=player, cases=rows,
                                        crossing_pa=crossing, error_pa=error, halving_delta_pa=change,
                                        passed=passed))
        ok = all(row['passed'] for row in results+locks)
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(evidence).hexdigest(),
                    driver=type(self.player).__qualname__, classifier=type(self.detector).__qualname__,
                    results=results, locks=locks, verdict='verified' if ok else 'refuted')


class OnsetStudyConfig:
    def get_onset_measurement_class(self): return OnsetMeasurement
    def get_player_feedback_class(self): return PlayerFeedback
    def get_register_detector_class(self): return RegisterDetector
    def get_onset_trial_class(self): return OnsetTrial

    def configure_onset(self):
        self.register(OnsetMeasurement, self.get_onset_measurement_class(), singleton=True)
        self.register(PlayerFeedback, self.get_player_feedback_class(), singleton=True)
        self.register(RegisterDetector, self.get_register_detector_class(), singleton=True)
        self.register(OnsetTrial, self.get_onset_trial_class(), singleton=True)
