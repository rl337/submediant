"""P30. Native linked slides, mirrored travel, bends and injected loss controls."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_slide_trial import SlideLoss, SlideTrial


class SlideTests(unittest.TestCase):
    def test_native_trajectories_and_damping(self):
        with TemporaryDirectory() as root:
            before, after = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['slide-study', '--output', str(before)]), 0)
            self.assertEqual(main(['slide-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            data = json.loads(after.read_bytes())
            self.assertEqual(data['verdicts'], {'P30a':'verified', 'P30b':'verified'})
            self.assertEqual(len(data['cases']), 6)
            for i in (0, 3):
                slide, linked, bend = data['cases'][i:i+3]
                self.assertEqual(slide['before']['native_movement_frames'], [0])
                self.assertEqual(linked['before']['native_movement_frames'], [0,150,300,450,600])
                self.assertEqual(slide['crossing_frames'], [75,225,375,525,675])
                self.assertEqual(slide['crossing_frames'], linked['crossing_frames'])
                self.assertEqual(slide['extra_attenuation_db'], linked['extra_attenuation_db'])
                self.assertEqual(bend['crossing_frames'], [])
                self.assertEqual(slide['before']['probes'], bend['before']['probes'])
                for strong, weak in zip(*slide['extra_attenuation_db'], strict=True):
                    self.assertGreater(strong['upper'], weak['upper'] + .05)
                    self.assertGreater(weak['upper'], .05)
                    self.assertLess(strong['fundamental'], .01)
            trial = get_injector(LuthierConfig()).inject(SlideTrial)
            self.assertEqual(trial.compare(before.read_bytes()), data)
            changed = json.loads(before.read_bytes())
            changed['cases'][0]['probes'][0]['upper'] *= 2
            with self.assertRaisesRegex(ValueError, 'baseline mismatch'):
                trial.compare(json.dumps(changed).encode())

    def test_injected_failure_modes_are_independent(self):
        class PitchOnly(SlideLoss):
            def travelling(self, segment):
                return True

        class NoDamping(SlideLoss):
            def trace(self, segments, block):
                frames, response, dose = super().trace(segments, block)
                return frames, response, [0.]*len(dose)

        class Control(LuthierConfig):
            def get_slide_solver_class(self):
                return solver

        for solver, failed in ((PitchOnly, 'P30b'), (NoDamping, 'P30a')):
            config = Control()
            trial = get_injector(config).inject(SlideTrial)
            data = trial.compare(json.dumps(trial.measurement.baseline()).encode())
            self.assertEqual([k for k,v in data['verdicts'].items() if v=='refuted'], [failed])
