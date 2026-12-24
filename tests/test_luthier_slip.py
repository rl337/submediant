"""STR04. First-return clock, reference control, frozen replay and lift."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_slip_study import BowDrive, StringGrid, classify, measure
from submediant.luthier_slip_trial import ReturningBow, SlipTrial


class SlipTests(unittest.TestCase):
    def test_arrival_before_any_return_and_lift(self):
        drive = BowDrive(1., .1, .1)
        for period in (80, 160, 320):
            with self.subTest(period=period):
                grid = StringGrid().solve([drive], period)[0]
                closed = ReturningBow().solve(drive, period)
                for trace in (grid, closed):
                    # Two semi-infinite strings require 2Zv to move at speed v.
                    self.assertAlmostEqual(trace.tangential_n[0], .08)
                    first = np.flatnonzero(abs(trace.bridge_n) > 1e-9)[0]
                    self.assertEqual(first, period//20)
                    self.assertAlmostEqual(trace.bridge_n[first], .08)
                    self.assertEqual(measure(trace, period)['lift_peak_n'], 0.)
                    self.assertGreater(np.max(abs(trace.bridge_n[30*period:])), .01)
                np.testing.assert_allclose(grid.bridge_n, closed.bridge_n, atol=1e-10)
        for count, label in enumerate(('no sustained onset', 'one', 'multiple')):
            self.assertEqual(classify([count]*21), label)
        self.assertEqual(classify([0, 2]*10+[1]), 'irregular')

    def test_cli_and_negative_controls(self):
        class NoReturn(ReturningBow):
            def solve(self, drive, period):
                trace = super().solve(drive, period)
                return replace(trace, relative_m_s=np.full(31*period, drive.speed_m_s))

        class Control(LuthierConfig):
            def get_slip_solver_class(self): return NoReturn

        with TemporaryDirectory() as tmp:
            before, after = Path(tmp)/'before.json', Path(tmp)/'after.json'
            self.assertEqual(main(['slip-study', '--output', str(before)]), 0)
            self.assertEqual(main(['slip-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            report = json.loads(after.read_bytes())
            self.assertEqual((report['stable'], report['matches']), (24, 24))
            self.assertEqual(report['verdict'], 'verified')
            self.assertTrue(all(c['before']['prescribed']['regime'] is None
                                for c in report['cases']))
            trial = get_injector(Control()).inject(SlipTrial)
            control = trial.compare(before.read_bytes())
            self.assertEqual(control['verdict'], 'refuted')
            self.assertEqual(control['matches'], 9)
            changed = json.loads(before.read_bytes())
            changed['cases'][0]['refined']['regime'] = 'one'
            with self.assertRaisesRegex(ValueError, 'replay mismatch'):
                trial.compare(json.dumps(changed).encode())
