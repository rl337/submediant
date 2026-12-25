"""AIR08. Coherent dry bus measurements, foldback and phase-error controls."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from .component_model import require


@dataclass(frozen=True)
class Contact:
    key: int
    drawbar: int

    @property
    def requested(self):
        return self.key + self.drawbar


# Local wiring diagram, ordered low to high. Octave folds at both ends.
EDGES = (Contact(12, -12), Contact(12, 0), Contact(12, 12),
         Contact(35, -12), Contact(35, 0), Contact(35, 12))
EXPECTED = (12, 12, 24, 23, 35, 35)
PAIRS = ((EDGES[0], Contact(24, -12)), (EDGES[-1], Contact(23, 12)))
RATE = 24000
LEAK = .02
PROTOCOL = dict(id='AIR08-v1', rate_hz=RATE, second_gate_samples=[11, 43, 127],
                per_contact_leak=LEAK, first_gate_gain=1., second_gate_gain=.7,
                release_after_samples=512, measure_after_gate_samples=[0, 31, 511],
                reference='Local complex phasor sum on 24 continuously turning wheels',
                shaft_cycles_hz=5, local_cycles_hz=[3, 7], ripple_rad=.015,
                hypothesis='Persistent phase reduces phase and leakage errors at both folds.',
                rule='Each overlap improves both errors, max 1e-9 rad and 1e-9 dB. '
                     'Exact routing. Shaft correlation >.999 and absolute local correlation <.001.')


def frequency(wheel):
    return 110 * 2**((wheel-12)/12)


def metrics(carrier, leak, target, donor):
    require(abs(carrier) > 0 and abs(leak) > 0, 'Cannot score null phasor')
    return dict(phase_error_rad=float(abs(np.angle(carrier/target))),
                leak_error_db=abs(20*math.log10(abs(leak/donor))))


def direct(wheel, sample):
    return np.exp(2j*np.pi*frequency(wheel)*sample/RATE)


def coherent_error(angles):
    """Remove uniform rotation and measure signed correlation of residual phase."""
    residual = []
    for idx, wheel in enumerate((12, 35)):
        expected = 2*np.pi*frequency(wheel)*np.arange(RATE)/RATE
        residual.append(np.unwrap(angles[idx])-expected)
    require(all(np.std(r) > .001 for r in residual), 'No defect to measure')
    return float(np.corrcoef(residual)[0, 1])


class WheelMeasurement:
    def baseline(self):
        rows = []
        for pair, wheel, donor in zip(PAIRS, (12, 35), (19, 18), strict=True):
            for gate in PROTOCOL['second_gate_samples']:
                for age in PROTOCOL['measure_after_gate_samples']:
                    n = gate + age
                    main = direct(wheel, n)
                    side = direct(donor, n)
                    # Control starts a separate clock per contact, even at a shared wheel.
                    reset = metrics(main+.7*direct(wheel, age),
                                    LEAK*(side+.7*direct(donor, age)), 1.7*main, 1.7*LEAK*side)
                    rows.append(dict(pair=[asdict(c) for c in pair], wheel=wheel, donor=donor,
                                     gate=gate, age=age, control=reset))
        return dict(protocol=PROTOCOL, cases=rows, edge_wheels=list(EXPECTED),
                    shaft_correlation=1., eccentric_correlation=0.,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class WheelStudyConfig:
    def get_wheel_measurement_class(self): return WheelMeasurement

    def get_wheel_bank_class(self):
        from .luthier_wheel_trial import WheelBank
        return WheelBank

    def get_wheel_trial_class(self):
        from .luthier_wheel_trial import WheelTrial
        return WheelTrial

    def configure_wheel(self):
        from .luthier_wheel_trial import WheelBank, WheelTrial
        self.register(WheelMeasurement, self.get_wheel_measurement_class(), singleton=True)
        self.register(WheelBank, self.get_wheel_bank_class(), singleton=True)
        self.register(WheelTrial, self.get_wheel_trial_class(), singleton=True)
