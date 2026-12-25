"""RE01. Test the prescribed pressure integral after isolating the return paths."""
from hashlib import sha256
import json
from math import sqrt, tanh
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_jet_growth_study import JetGrowthMeasurement, JetProbe, PROTOCOL
from .luthier_jet_study import JetAttack


class JetGrowthDesign:
    def growth_ms(self, attack: JetAttack, calibration: JetAttack, transit_ms):
        # Integrate the normalized pressure ramp up to the calibration crossing.
        end = calibration.onset_ms - transit_ms
        ramp = calibration.ramp_ms
        dose = end**2/(2*ramp) if end <= ramp else end-ramp/2
        needed = dose * calibration.distance_mm/attack.distance_mm
        ramp = attack.ramp_ms
        return sqrt(2*ramp*needed) if needed <= ramp/2 else needed+ramp/2

    def through_drive(self, probe: JetProbe):
        latency = probe.bore_frames + probe.jet_frames
        pressure = [0.] * (4 * latency)
        pressure[probe.jet_frames] = tanh(probe.breath)
        for i in range(latency, len(pressure)):
            pressure[i] = tanh(PROTOCOL['reflection'] * pressure[i-latency])
        return pressure

    def membrane(self, probe: JetProbe, coupled: bool):
        # Unit mass damped membrane mode. Dimensionless stiffness and damping per frame.
        position = velocity = 0.
        pressure, output = [], []
        for i in range(4 * (probe.jet_frames + probe.bore_frames)):
            drive = tanh(probe.breath) if i == probe.jet_frames else 0.
            if i >= probe.bore_frames:
                drive += PROTOCOL['reflection'] * pressure[i-probe.bore_frames]
            p = drive - (.1 * velocity if coupled else 0.)
            pressure.append(p)
            velocity += p - .04 * position - .12 * velocity
            position += velocity
            output.append(p + .1 * velocity)
        return pressure, output


def difference(a, b):
    return max(abs(x-y) for x,y in zip(a,b,strict=True))


class JetGrowthTrial:
    def __init__(self, measurement: JetGrowthMeasurement, design: JetGrowthDesign):
        self.measurement = measurement
        self.design = design

    def controls(self, rows):
        results = []
        for row in rows:
            probe = JetProbe(**row['input'])
            original = probe.bypass()
            post, radiated = self.design.membrane(probe, False)
            loaded, _ = self.design.membrane(probe, True)
            jet = probe.observe(self.design.through_drive(probe))
            first = probe.jet_frames
            returning = first + probe.bore_frames
            bypass = row['bypass']
            output_delta = difference(radiated, original)
            pressure_delta = difference(loaded, original)
            arrival = bypass['first']==jet['first']==first and bypass['echo']==returning
            membrane = (post == original and probe.observe(loaded)['first']==first and
                        min(output_delta, pressure_delta) > PROTOCOL['min_membrane_delta'])
            results.append(dict(before=row, through=jet, output_delta=output_delta,
                                pressure_delta=pressure_delta, arrival=arrival, membrane=membrane,
                                delayed=jet['echo']==returning+first))
        for low, high in zip(results[::2],results[1::2],strict=True):
            bypass = abs(low['before']['bypass']['gain'] - high['before']['bypass']['gain'])
            nonlinear = abs(low['through']['gain'] - high['through']['gain'])
            for row in (low, high):
                row['level_test'] = (bypass <= PROTOCOL['max_bypass_gain_delta'] and
                                     nonlinear > PROTOCOL['min_jet_gain_delta'])
        return results

    def group(self, group, calibration_transit):
        calibration = JetAttack(**PROTOCOL['calibration'])
        cases = []
        for row in group['cases']:
            attack = JetAttack(**row['target'])
            growth = self.design.growth_ms(attack, calibration, calibration_transit)
            score = self.measurement.measurement.score(
                attack, row['transit_ms']+growth, calibration.peak_hz)
            cases.append(dict(before=row, growth_ms=growth, **score,
                              reduction_ms=row['error_ms']-score['error_ms']))
        leads = []
        for short,long in zip(cases[::2],cases[1::2],strict=True):
            a,b = short['before']['target'],long['before']['target']
            leads.append(dict(ramp_ms=a['ramp_ms'], observed_ms=a['onset_ms']-b['onset_ms'],
                              predicted_ms=short['prediction_ms']-long['prediction_ms']))
        misses = sum(c['register_miss'] for c in cases)
        error = median(c['error_ms'] for c in cases)
        reduction = group['median_ms']-error
        passed = (reduction > PROTOCOL['onset_bin_ms'] and misses <= group['misses'] and
                  all(l['predicted_ms'] > 0 for l in leads if l['observed_ms'] > 0))
        return dict(hiss=group['hiss'], role=group['role'], cases=cases, leads=leads,
                    previous_ms=group['median_ms'], current_ms=error, reduction_ms=reduction,
                    misses=misses, passed=passed)

    def compare(self, evidence):
        before = self.measurement.baseline()
        require(json.loads(evidence)==before, 'RE01 baseline replay mismatch')
        controls = self.controls(before['controls'])
        groups = [self.group(g, before['calibration_transit_ms']) for g in before['groups']]
        arrival = all(c['arrival'] for c in controls)
        paths = all(c['delayed'] and c['level_test'] for c in controls)
        wind = arrival and all(c['membrane'] for c in controls)
        timing = all(g['passed'] for g in groups if g['role']=='validation')
        verdicts = {name: 'verified' if ok else 'refuted' for name,ok in
                    (('P67a', arrival), ('P67b', paths), ('WIND05', wind), ('RE01', timing))}
        if not (wind and paths):
            verdicts['RE01'] = 'inconclusive'
        return dict(study=PROTOCOL['id'], controls=controls, groups=groups, verdicts=verdicts,
                    verdict=verdicts['RE01'], implementation=type(self.design).__qualname__,
                    baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
