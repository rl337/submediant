"""RE06. Freeze both W01 controls over the exact CORE05 phase grid."""
from hashlib import sha256
import json
from pathlib import Path

from .luthier_fade_trial import FadeTrial

PROTOCOL = dict(id='RE06-v1', max_increment=1/120, tolerance_fs=1e-14,
                hypothesis='An offline bounded phase-aware transition can meet W01 at all '
                'original and swept positions without increasing any cosine peak.',
                rule='Monotone exact endpoints, absolute and relative gates at every start, '
                'at least one strict improvement. Check feasibility independently.')


class MinimaxMeasurement:
    def __init__(self, fade: FadeTrial):
        self.fade = fade

    def baseline(self):
        control = self.fade.measurement.baseline()
        raw = (json.dumps(control, indent=2, allow_nan=False)+'\n').encode()
        paired = self.fade.compare(raw)
        for a,b in zip(control['cases'],paired['cases'],strict=True):
            a['positions'] = b['positions']
        return dict(protocol=PROTOCOL, controls=control, cosine=paired['implementation'],
                    abrupt_sha256=paired['baseline_sha256'], cosine_source=paired['trial_sha256'],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class MinimaxStudyConfig:
    def get_minimax_measurement_class(self): return MinimaxMeasurement
    def get_minimax_switch_class(self):
        from .luthier_minimax_trial import BoundedSwitch
        return BoundedSwitch

    def get_minimax_trial_class(self):
        from .luthier_minimax_trial import MinimaxTrial
        return MinimaxTrial

    def configure_minimax(self):
        from .luthier_minimax_trial import MinimaxTrial, BoundedSwitch
        self.register(MinimaxMeasurement, self.get_minimax_measurement_class(), singleton=True)
        self.register(BoundedSwitch, self.get_minimax_switch_class(), singleton=True)
        self.register(MinimaxTrial, self.get_minimax_trial_class(), singleton=True)
