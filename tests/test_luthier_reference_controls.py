"""Independent controls without distributing recordings or invoking external hosts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_reference_controls import (CASES, ReferenceControlMeasurement)
from submediant.luthier_reference_control_trial import (
    BowProbe, ControlTrialConfig, MobilityDoublet, PipeBoundary, ReferenceControlTrial,
    SplitBow, StationaryEnvelope)


class ReferenceControlTests(unittest.TestCase):
    def test_bridge_travel_and_isolation(self):
        voice = SplitBow()
        a = voice.render(BowProbe(32))
        np.testing.assert_array_equal(a[:12],0)
        self.assertAlmostEqual(a[12],.049347555062992245)
        self.assertGreater(np.linalg.norm(a-voice.render(BowProbe(96))),.01)
        np.testing.assert_array_equal(a,voice.render(BowProbe(32)))
        with self.assertRaisesRegex(ValueError,'Unsupported'):
            voice.render(BowProbe(32,frequency_hz=241))

    def test_complex_outputs(self):
        for upper in (410,424):
            (lo,r),(hi,s) = MobilityDoublet().recover(upper)
            self.assertEqual((lo,hi),(400,upper))
            self.assertAlmostEqual(r,1-.069580950680462175j)
            self.assertAlmostEqual(s.real,.75)
            self.assertGreater(s.imag,0)
        self.assertEqual(PipeBoundary().reflection('NONE',1000),-1)
        self.assertAlmostEqual(PipeBoundary().reflection('PIPE',1000),
                               -.9612280935000311+.20922478212256299j)
        with self.assertRaisesRegex(ValueError,'Unknown'):
            PipeBoundary().reflection('open',250)

    def test_synthetic_pair_and_injection(self):
        class Fixture(ReferenceControlMeasurement):
            def capture(self,root,name,expected):
                if name=='bridge':
                    return np.concatenate([SplitBow().render(BowProbe(cc)) for cc in (32,64,96)])
                if name=='doublets':
                    return np.array([[400,1,-.06958],[410,.75,.04782]]*2)
                return np.zeros((9,2))

        class Unfiltered(StationaryEnvelope):
            def estimate(self,ratio_db): return ratio_db

        class Synthetic(ControlTrialConfig):
            def get_control_measurement_class(self): return Fixture

        class Bypass(Synthetic):
            def get_envelope_class(self): return Unfiltered

        trial = get_injector(Synthetic()).inject(ReferenceControlTrial)
        prior, _ = trial.measurement.baseline(None)
        raw = json.dumps(prior).encode()
        result = trial.compare(None,raw)
        self.assertEqual(result['verdicts'],dict(REF20='verified',IR06='verified',
                                                 NF56='refuted',NF62='refuted'))
        self.assertEqual(len(result['paired']['REF20']),len(CASES))
        alternate = get_injector(Bypass()).inject(ReferenceControlTrial)
        self.assertEqual(alternate.compare(None,raw)['verdicts']['REF20'],'refuted')
        self.assertEqual(trial.compare(None,raw),result)
        with self.assertRaisesRegex(ValueError,'baseline mismatch'):
            trial.compare(None,b'{}')

    def test_capture_identity(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for label in ('original','repeat'):
                (root/label).mkdir()
                (root/label/'bridge').write_text(label)
            with self.assertRaisesRegex(ValueError,'Nonrepeatable'):
                ReferenceControlMeasurement().capture(root,'bridge','bad')
            (root/'repeat'/'bridge').write_text('original')
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                ReferenceControlMeasurement().capture(root,'bridge','bad')
