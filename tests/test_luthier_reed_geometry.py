"""P74a, P75b and P84a. Synthetic double-reed controls."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_reed_geometry_trial import ReedGeometrySolver, ReedGeometryTrial


class ReedGeometryTests(unittest.TestCase):
    def test_signed_flow_passive_geometry_and_recovery(self):
        with TemporaryDirectory() as root:
            a,b = Path(root)/'control', Path(root)/'paired'
            command = 'reed-geometry-study'
            self.assertEqual(main([command,'--output',str(a)]),0)
            self.assertEqual(main([command,'--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['baseline_sha256'],sha256(a.read_bytes()).hexdigest())
            self.assertEqual(report['verdicts'],dict(P74a='verified',P75b='verified',P84a='verified'))
            self.assertEqual(len(report['valves']),24)
            for row in report['valves']:
                self.assertGreater(row['drop_pa']*row['after_m3_s'],0.)
                if row['psi_m4_inverse'] and row['held']:
                    self.assertGreater(row['relative_reduction'],.05)
            self.assertGreater(report['resonance_separation'],4.)
            self.assertEqual(len(report['bores']),10)
            for row in report['bores']:
                self.assertEqual(row['target_peaks_hz'][0],row['baseline']['peaks_hz'][0])
                self.assertEqual(row['after']['peaks_hz'],row['target_peaks_hz'])
            outlet = report['taps'][-1]
            self.assertAlmostEqual(outlet['rise_pa'],74.16710643,places=6)
            self.assertAlmostEqual(outlet['total_loss_pa'],17.02195885,places=6)
            changed = json.loads(a.read_bytes())
            changed['taps'][0]['flow_m3_s'] *= 2
            with self.assertRaisesRegex(ValueError,'baseline mismatch'):
                get_injector(LuthierConfig()).inject(ReedGeometryTrial).compare(json.dumps(changed).encode())

    def test_independent_failure_controls(self):
        class Lossless(ReedGeometrySolver):
            def flow(self, area, psi, drop):
                return super().flow(area,0.,drop)

        class Rigid(ReedGeometrySolver):
            def admittance(self, volume, blade, hz):
                return super().admittance(volume,0.,hz)

        class Short(ReedGeometrySolver):
            def impedance(self, bore, opened):
                return super().impedance(replace(bore,chimneys_m=(.015,.015)),opened)

        class Static(ReedGeometrySolver):
            def pressure(self, flow, eta, x):
                rise,_ = super().pressure(flow,eta,x)
                return rise,-rise

        class Control(LuthierConfig):
            def get_reed_geometry_solver_class(self):
                return solver

        trial = get_injector(LuthierConfig()).inject(ReedGeometryTrial)
        evidence = json.dumps(trial.measurement.baseline()).encode()
        for solver,expected in ((Lossless,'P74a'),(Rigid,'P74a'),(Short,'P75b'),(Static,'P84a')):
            with self.subTest(solver=solver.__name__):
                report = get_injector(Control()).inject(ReedGeometryTrial).compare(evidence)
                self.assertEqual(report['verdict'],'refuted')
                self.assertEqual([k for k,v in report['verdicts'].items() if v=='refuted'],[expected])
