"""STR02 passive contact, finite pull and independent reference checks."""
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.luthier_landing_study import LandingMeasurement
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_landing_trial import LandingContact, LandingTrial


class LandingTests(unittest.TestCase):
    def test_incoming_velocity_matches_native_free_partial(self):
        study = get_injector(LuthierConfig()).inject(LandingMeasurement)
        baseline = study.baseline()
        p = baseline['protocol']
        model = GuitarPhysicsModel(scale=study.scale)
        modes = study.compiler.string_modes(model, model.tuning[0], 'string-1')
        mode = modes[1]
        # Reapply triangular displacement and aperture to the SI state.
        n = mode.harmonic*math.pi
        corner = model.pluck_fraction
        pluck = 2*math.sin(n*corner)/(n*n*corner*(1-corner))
        width = n*model.pickup_width/2
        pickup = math.sin(n*model.pickup_fraction)*math.sin(width)/width
        norm = 2*math.pi*modes[0].frequency_hz*p['initial_modal_m']
        for row in baseline['cases']:
            t = row['age_frames']/p['rate_hz']
            native = (mode.velocity_coefficient*math.exp(-mode.gamma*t)
                      *math.sin(2*math.pi*mode.frequency_hz*t))
            observed = row['v_m_s']*pluck*pickup*model.output_scale/norm
            self.assertAlmostEqual(observed, native, places=14)

    def test_energy_and_separation(self):
        with TemporaryDirectory() as tmp:
            before, after = [Path(tmp)/name for name in ('before.json', 'after.json')]
            self.assertEqual(main(['landing-study', '--output', str(before)]), 0)
            self.assertEqual(main(['landing-study', '--baseline', str(before),
                                   '--output', str(after)]), 0)
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdict'], 'verified')
            self.assertEqual(len(result['cases']), 8)
            for row in result['cases']:
                self.assertLessEqual(row['max_gain_fraction'], 1e-12)
                if row['position'] == .5:
                    self.assertLess(abs(row['delta_j'])/row['incoming_j'], 1e-8)
                else:
                    self.assertLess(row['final_j'], row['free_j']/2)
            self.assertEqual(len(result['picks']), 4)
            for ramp, coupled in zip(result['picks'][:2], result['picks'][2:], strict=True):
                self.assertAlmostEqual(ramp['time_s']*ramp['speed_m_s'], .00025, places=13)
                self.assertGreater(coupled['time_s'], ramp['time_s'])
                self.assertGreater(coupled['work_j'], ramp['work_j'])
            trial = get_injector(LuthierConfig()).inject(LandingTrial)
            self.assertEqual(result, trial.compare(before.read_bytes()))
            with self.assertRaisesRegex(ValueError, 'replay mismatch'):
                trial.compare(b'{}')

    def test_injected_uniform_damper_fails_node(self):
        class Uniform(LandingContact):
            def land(self, mode, x, v, position):
                return super().land(mode, x, v, .25)

        class Control(LuthierConfig):
            def get_landing_contact_class(self): return Uniform

        trial = get_injector(Control()).inject(LandingTrial)
        evidence = json.dumps(trial.measurement.baseline()).encode()
        result = trial.compare(evidence)
        self.assertEqual(result['verdict'], 'refuted')
        self.assertEqual([r['passed'] for r in result['cases']], [True, False]*4)
