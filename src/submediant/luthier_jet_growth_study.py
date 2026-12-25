"""WIND05 and RE01. Freeze the bypass impulse and AIR02 transit-only clock."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import tanh
from pathlib import Path
from statistics import median

from .component_model import require
from .luthier_jet_study import ATTACKS, JetAttack, JetMeasurement
from .luthier_jet_trial import JetTransit


REFERENCE = '1a1bfa137799be1998b2c938823860c6324bf4a614e13f01471cf30a66e2343a'
PROTOCOL = dict(
    id='RE01-v1', rate_hz=48000, calibration=asdict(ATTACKS[0]),
    hypothesis='Growth proportional to commanded pressure and edge length plus transit '
               'beats transit alone on fresh ramps in each hiss group.',
    rule='Reduce median absolute onset error by >1 ms, predict every observed longer-edge '
         'lead, add no half-octave misses. Silence or missing attacks are inconclusive.',
    controls='Exact jet and bore arrivals. Bypass echo at return, nonlinear echo one '
             'transit later. Output membrane leaves pressure intact. Coupled membrane '
             'changes pressure without moving first arrival.',
    max_bypass_gain_delta=1e-10, min_jet_gain_delta=.01, min_membrane_delta=1e-4,
    reflection=.45, lung_pa=500, fraction=.175, onset_bin_ms=1, peak_bin_hz=10)


def fresh(hiss):
    return (
        JetAttack(12, 6, 14.88654589, 15 if hiss else 16, 1820),
        JetAttack(12, 10, 14.88654589, 15, 1260),
        JetAttack(35, 6, 17.92479170, 27 if hiss else 29, 1810),
        JetAttack(35, 10, 17.92479170, 23, 1260),
        JetAttack(65, 6, 18.61536990, 52, 1810),
        JetAttack(65, 10, 18.61536990, 29, 1260),
    )


@dataclass(frozen=True)
class JetProbe:
    jet_frames: int
    bore_frames: int
    breath: float

    def bypass(self):
        p = [0.] * (4 * (self.bore_frames + self.jet_frames))
        for i in range(len(p)):
            if i == self.jet_frames:
                p[i] = tanh(self.breath)
            if i >= self.bore_frames:
                p[i] += PROTOCOL['reflection'] * p[i-self.bore_frames]
        return p

    def observe(self, pressure):
        hits = [i for i, value in enumerate(pressure) if value]
        require(len(hits) >= 2, 'Inconclusive. Missing jet or echo')
        first, echo = hits[:2]
        return dict(first=first, echo=echo, gain=pressure[echo]/pressure[first])


class JetGrowthMeasurement:
    def __init__(self, measurement: JetMeasurement, transit: JetTransit):
        self.measurement = measurement
        self.transit = transit

    def baseline(self):
        origin = self.measurement.baseline()
        calibration, *development = ATTACKS
        old = calibration.onset_ms - calibration.ramp_ms/2 - self.travel(calibration)
        csv = ''
        groups = []
        for hiss in (4, 0):
            for a in (*ATTACKS, *fresh(hiss)):
                csv += (f'{hiss},{a.ramp_ms},{a.distance_mm},{a.speed_m_s:.8f},'
                        f'{a.onset_ms},{a.peak_hz}\n')
            for role, attacks in (('development', development), ('validation', fresh(hiss))):
                rows = []
                for a in attacks:
                    delay = self.travel(a)
                    score = self.measurement.score(a, a.ramp_ms/2+old+delay, calibration.peak_hz)
                    rows.append(dict(target=asdict(a), transit_ms=delay, **score))
                groups.append(dict(hiss=hiss, role=role, cases=rows,
                                   median_ms=median(r['error_ms'] for r in rows),
                                   misses=sum(r['register_miss'] for r in rows)))
        require(sha256(csv.encode()).hexdigest()==REFERENCE, 'RE01 fixture mismatch')
        controls = []
        for jet in (13, 21):
            for bore in (37, 53):
                for breath in (.2, .8):
                    probe = JetProbe(jet, bore, breath)
                    controls.append(dict(input=asdict(probe), bypass=probe.observe(probe.bypass())))
        return dict(protocol=PROTOCOL, groups=groups, controls=controls,
                    source=origin['source'], rights=origin['rights'], target_sha256=REFERENCE,
                    calibration_transit_ms=self.travel(calibration),
                    comparator=type(self.transit).__qualname__,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())

    def travel(self, attack):
        return self.transit.delay_ms(attack.distance_mm, attack.speed_m_s, PROTOCOL['fraction'])


class JetGrowthStudyConfig:
    def get_jet_growth_measurement_class(self): return JetGrowthMeasurement

    def get_jet_growth_design_class(self):
        from .luthier_jet_growth_trial import JetGrowthDesign
        return JetGrowthDesign

    def get_jet_growth_trial_class(self):
        from .luthier_jet_growth_trial import JetGrowthTrial
        return JetGrowthTrial

    def configure_jet_growth(self):
        from .luthier_jet_growth_trial import JetGrowthDesign, JetGrowthTrial
        self.register(JetGrowthMeasurement, self.get_jet_growth_measurement_class(), singleton=True)
        self.register(JetGrowthDesign, self.get_jet_growth_design_class(), singleton=True)
        self.register(JetGrowthTrial, self.get_jet_growth_trial_class(), singleton=True)
