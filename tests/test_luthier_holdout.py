"""REF14. Synthetic calibration and transfer checks without private artifacts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_holdout_config import HoldoutConfig
from submediant.luthier_holdout_study import HoldoutMeasurement, HoldoutSample, normalized
from submediant.luthier_holdout_trial import FrozenObservation, HoldoutTrial
from submediant.luthier_reference_archive import digest
from submediant.luthier_reference_voices import EVENTS, ReferenceVoices


class HoldoutTests(unittest.TestCase):
    def test_manifest_and_source_rejection(self):
        pins = json.loads((Path(__file__).parents[1]/'src/submediant/data/luthier/ref14-sources.json').read_bytes())
        self.assertCountEqual(pins.keys(), [e.filename for events in EVENTS.values() for e in events])
        self.assertEqual(len(set(pins.values())),18)
        meter = get_injector(HoldoutConfig()).inject(HoldoutMeasurement)
        event = EVENTS['surface'][1]
        with TemporaryDirectory() as root:
            folder = Path(root)
            for kind in ('original','repeat'):
                (folder/kind).mkdir()
                (folder/kind/event.filename).write_bytes(kind.encode())
            with self.assertRaisesRegex(ValueError,'Nonrepeatable'):
                meter.source(folder,event)
            (folder/'repeat'/event.filename).write_bytes(b'original')
            with self.assertRaisesRegex(ValueError,'Changed REF14'):
                meter.source(folder,event)

    def test_private_free_native_render(self):
        voices = get_injector(HoldoutConfig()).inject(ReferenceVoices)
        event = EVENTS['pluck'][0]
        self.assertEqual(normalized(voices.dry('pluck',event)),normalized(voices.dry('pluck',event)))
        with self.assertRaisesRegex(ValueError,'Invalid reference event'):
            voices.dry('bow',event)

    def test_calibration_cannot_mask_failed_holdout(self):
        trial = get_injector(HoldoutConfig()).inject(HoldoutTrial)
        signal = np.zeros(24000)
        signal[300] = 1.
        taps = np.zeros(2049)
        taps[1024:1026] = .5
        expected = .5*(signal+np.roll(signal,1))
        target = normalized(expected)
        flat = normalized(signal)
        samples = [HoldoutSample(target,signal),HoldoutSample(flat,signal)]
        profile = json.dumps(dict(instrument='bow',target_sha256=digest(target),taps=taps.tolist())).encode()
        rows = [dict(calibration=i==0,target_sha256=digest(s.target),dry_sha256=digest(flat),
                     before=trial.measurement.score(s.target,flat)) for i,s in enumerate(samples)]
        before = dict(instrument='bow',profile_sha256=digest(profile),
                      reproduction_sha256=digest(target),cases=rows)
        raw = json.dumps(before).encode()
        report, audio = trial.compare(raw,before,samples,profile)
        self.assertEqual(report['verdict'],'refuted')
        self.assertEqual([r['passed'] for r in report['cases']],[True,False])
        self.assertEqual(audio,[target,target])
        with self.assertRaisesRegex(ValueError,'baseline mismatch'):
            trial.compare(b'{}',before,samples,profile)
        with self.assertRaisesRegex(ValueError,'Wrong observation'):
            trial.compare(raw,before,samples,profile+b' ')

        class Bypass(FrozenObservation):
            def apply(self, signal, taps):
                return signal

        class Control(HoldoutConfig):
            def get_observation_class(self):
                return Bypass

        with self.assertRaisesRegex(ValueError,'Calibration replay mismatch'):
            get_injector(Control()).inject(HoldoutTrial).compare(raw,before,samples,profile)
