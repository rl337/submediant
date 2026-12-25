"""Test filter controls and private-fixture independence."""
import json
from pathlib import Path
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_holdout_study import HoldoutSample, normalized
from submediant.luthier_reference_control_trial import StationaryEnvelope
from submediant.luthier_smooth_transfer_study import GUITAR, PIANO, TransferMeasurement
from submediant.luthier_smooth_transfer_trial import SmoothTransferConfig, TransferTrial


class SmoothTransferTests(unittest.TestCase):
    def test_controls_and_course_identity(self):
        path = Path(__file__).parents[1]/'src/submediant/data/luthier/re21-sources.json'
        pins = json.loads(path.read_bytes())
        self.assertCountEqual(pins,[e.filename for e in PIANO+GUITAR])
        self.assertEqual(len(set(pins.values())),12)
        self.assertEqual({e.pitch for e in GUITAR[:3]},{52})
        meter = get_injector(SmoothTransferConfig()).inject(TransferMeasurement)
        self.assertEqual(len({normalized(meter.render(e)) for e in GUITAR[:3]}),3)

    def test_delay_and_gain(self):
        trial = get_injector(SmoothTransferConfig()).inject(TransferTrial)
        taps = np.zeros(2049)
        taps[1024] = 2
        np.testing.assert_allclose(trial.smooth(taps),taps,atol=1e-13)
        with self.assertRaisesRegex(ValueError,'Invalid transfer profile'):
            trial.smooth(taps[:-1])

    def test_paired_control_and_injected_replacement(self):
        taps = np.zeros(2049)
        taps[1024] = 1
        signal = np.zeros(24000)
        signal[100] = 1
        sample = HoldoutSample(normalized(signal),signal)

        class Synthetic(TransferMeasurement):
            def baseline(self,archive,captures):
                rows = [dict(key=key,name=str(i),dry=dict(shape=10.),old=dict(shape=0.))
                        for key in ('RE21','RE22') for i in range(6)]
                return dict(rows=rows),[sample]*12,dict(RE21=taps,RE22=taps)

        class Tilt(StationaryEnvelope):
            def estimate(self,ratio_db):
                return np.linspace(0.,12.,len(ratio_db))

        class Fixture(SmoothTransferConfig):
            def get_transfer_measurement_class(self): return Synthetic

        class Altered(Fixture):
            def get_stationary_envelope_class(self): return Tilt

        trial = get_injector(Fixture()).inject(TransferTrial)
        report, _, _ = trial.measurement.baseline(None,None)
        raw = json.dumps(report).encode()
        with self.assertRaisesRegex(ValueError,'baseline mismatch'):
            trial.compare(None,None,b'{}')
        self.assertEqual(trial.compare(None,None,raw)['verdicts'],
                         dict(RE21='verified',RE22='verified'))
        other = get_injector(Altered()).inject(TransferTrial)
        self.assertEqual(other.compare(None,None,raw)['verdicts'],
                         dict(RE21='refuted',RE22='refuted'))
