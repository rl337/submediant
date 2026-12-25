"""CORE04. Preserve S01's exact frame boundary and isolate matched thermal states."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_cold_study import ColdMeasurement
from submediant.luthier_rosin_study import RosinMeasurement
from submediant.luthier_cold_trial import ColdTrial
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_equipment import RosinContact
from submediant.luthier_rosin_trial import RosinDesign


class ColdTests(unittest.TestCase):
    def test_reference_requires_exact_bytes(self):
        class Modified(ColdMeasurement):
            def reference_bytes(self):
                return super().reference_bytes() + b' '

        with self.assertRaisesRegex(ValueError, 'S01 reference drift'):
            Modified().baseline()

    def test_native_s01_agrees_with_frozen_measurements(self):
        frozen = ColdMeasurement().baseline()['cases']
        live = RosinMeasurement().baseline()['cases']
        for index, (row, current) in enumerate(zip(frozen, live, strict=True)):
            original = row['original']
            with self.subTest(case=index):
                for key in ('rest_s', 'speed_m_s', 'surface', 'reference_frame',
                            'onset_frame', 'error_frames'):
                    self.assertEqual(current[key], original[key], key)
                for key in ('hot', 'recovered', 'cooling_error', 'reference_s', 'drive_work_j'):
                    self.assertAlmostEqual(current[key], original[key], delta=1e-12, msg=key)

    def test_subframe_resolution(self):
        with TemporaryDirectory() as root:
            a, b = Path(root)/'before', Path(root)/'after'
            self.assertEqual(main(['cold-study','--output',str(a)]),0)
            self.assertEqual(main(['cold-study','--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'],'verified')
            rows = report['cases']
            self.assertEqual(len(rows),16)
            self.assertAlmostEqual(rows[2]['observed_frame'],15.)
            self.assertAlmostEqual(rows[2]['before']['target_frame'],15.)
            for i in (0,8):
                for row, torsion in zip(rows[i:i+4],rows[i+4:i+8],strict=True):
                    self.assertEqual(row['before']['heat'],torsion['before']['heat'])
                    self.assertGreater(torsion['observed_frame'],row['observed_frame'])
                    self.assertEqual(row['time_delta_frames'],0.)
            for group in report['groups']:
                self.assertGreater(group['previous_frames'],1.)
                self.assertLess(group['current_frames'],.02)
            trial = get_injector(LuthierConfig()).inject(ColdTrial)
            with self.assertRaisesRegex(ValueError,'mismatch'):
                trial.compare(b'{}')

    def test_original_solver_cannot_improve_on_itself(self):
        class Original(RosinDesign):
            def create(self, surface): return RosinContact(surface)

        class Control(LuthierConfig):
            def get_rosin_design_class(self): return Original

        trial = get_injector(Control()).inject(ColdTrial)
        result = trial.compare(json.dumps(trial.measurement.baseline()).encode())
        self.assertEqual(result['verdict'],'refuted')
        for group in result['groups']:
            self.assertEqual(group['previous_frames'],group['current_frames'])
