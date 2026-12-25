"""AIR09. Numeric controls for two operators and a separate envelope clock."""
from hashlib import sha256
from math import sin, tau
from pathlib import Path

import numpy as np

from .component_model import require


COUNT = 4096
PARTITIONS = ((4096,), (64,), (1,), (7, 52, 128, 3))
TARGET = -4.3454488265
PROTOCOL = dict(id='AIR09-v1', samples=COUNT, carrier_bin=223, modulator_bin=31,
                feedback_cycles=.5, gain_period=64, gain_endpoints=[1/16, 3/16],
                max_error_db=.001, max_direct_error=1e-10, max_sync_error_cycles=1e-12,
                source='jyrkialakuijala/pajupilli@066976b4340ef19eb4c53dccdb098b36f41644bf',
                sha256='f14e859594dd43e2a54a210d5f3dd7180fe0aa88beb4abae2c78b36d231dd2af',
                rights='Apache-2.0. Local scalar probe of operator 6 into 5',
                rule='Improve mean absolute sideband ratio error. All tolerances and identical states.')


def blocks(partition):
    start = k = 0
    while start < COUNT:
        end = min(COUNT, start+partition[k % len(partition)])
        yield range(start, end)
        start = end
        k += 1


def ratio_db(values):
    power = abs(np.fft.rfft(values))**2
    return float(10*np.log10(power[[161, 192, 254, 285]].sum()/power[223]))


def analytic():
    n = np.arange(COUNT)
    gain = 1/16 + (64-abs((n+1) % 128-64))/512
    return np.sin(tau*(223*n/COUNT + gain*np.sin(tau*31*n/COUNT)))


def reset_control(partition):
    values = []
    for block in blocks(partition):
        past = recent = 0.
        for n in block:
            gain = 1/16 + (64-abs((n+1) % 128-64))/512
            past, recent = recent, gain*sin(tau*(31*n/COUNT + .25*(past+recent)))
            values.append(sin(tau*(223*n/COUNT + recent)))
    return ratio_db(values)


class FeedbackMeasurement:
    def baseline(self):
        rows = []
        for partition in PARTITIONS:
            value = reset_control(partition)
            rows.append(dict(blocks=list(partition), ratio_db=value, error_db=abs(value-TARGET)))
        return dict(protocol=PROTOCOL, reference_db=TARGET, control=rows,
                    direct_db=ratio_db(analytic()), gaps=[17, 137],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class FeedbackStudyConfig:
    def get_feedback_measurement_class(self): return FeedbackMeasurement

    def get_operator_pair_class(self):
        from .luthier_feedback_trial import OperatorPair
        return OperatorPair

    def get_feedback_trial_class(self):
        from .luthier_feedback_trial import FeedbackTrial
        return FeedbackTrial

    def configure_feedback(self):
        from .luthier_feedback_trial import FeedbackTrial, OperatorPair
        self.register(FeedbackMeasurement, self.get_feedback_measurement_class(), singleton=True)
        self.register(OperatorPair, self.get_operator_pair_class(), singleton=True)
        self.register(FeedbackTrial, self.get_feedback_trial_class(), singleton=True)
