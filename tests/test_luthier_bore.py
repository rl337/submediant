"""WIND01 column conventions, analytical limits, CLI pairing and injected errors."""
from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from submediant.luthier_bore_study import CASES, ImpedanceReader, reference
from submediant.luthier_bore_trial import BoreSolver
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig


class BoreTests(unittest.TestCase):
    def test_columns(self):
        read = ImpedanceReader().read
        for columns, line in [('real-imag', '0 -2'), ('magnitude-deg', '2 -90'),
                              ('magnitude-rad', f'2 {-np.pi/2}')]:
            self.assertAlmostEqual(read('60 '+line, columns)[1][0], -2j)
        for line, columns in [('1 2 3', None), ('1 2 3', 'phase'),
                              ('1 -2 0', 'magnitude-deg'), ('1 2', 'real-imag'),
                              ('1 nan 2', 'real-imag'), ('1 2 3\n1 2 3', 'real-imag')]:
            with self.assertRaises(ValueError):
                read(line, columns)

    def test_quarter_and_half_wave(self):
        tube = CASES[0]
        z = reference(tube) / (1.2*344/(np.pi*.008**2))
        np.testing.assert_allclose(z[[180, 380]], [9, 1/9], atol=1e-12, rtol=0)

    def test_pair(self):
        class WrongConvention(BoreSolver):
            implementation_id = 'conjugated'
            def solve(self, tube, hz):
                return super().solve(tube, hz).conj()

        class Control(LuthierConfig):
            def get_bore_solver_class(self): return WrongConvention

        with TemporaryDirectory() as tmp:
            target = Path(tmp)/'reference.json'
            self.assertEqual(main(['bore-study', '--output', str(target)]), 0)
            data = json.loads(target.read_bytes())
            self.assertEqual([c['peaks_hz'] for c in data['cases']],
                             [[200,600,1000], [200,600,1000], [160,480,800]])
            args = ['bore-study', '--baseline', str(target), '--output']
            for config, expected in [(Control(), 'refuted'), (None, 'verified')]:
                output = Path(tmp)/expected
                self.assertEqual(main(args+[str(output)], config=config), 0)
                result = json.loads(output.read_bytes())
                self.assertEqual(result['verdict'], expected)
                self.assertEqual(result['area_ratio_error'], 0)
            data['cases'][0]['real'][5] += 1
            target.write_text(json.dumps(data))
            invalid = Path(tmp)/'invalid'
            with redirect_stderr(StringIO()):
                self.assertNotEqual(main(args+[str(invalid)]), 0)
            self.assertFalse(invalid.exists())
