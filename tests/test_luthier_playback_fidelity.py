"""Playback fidelity metrology and injection checks."""
import unittest

import numpy as np

from submediant.luthier_playback_fidelity_study import quantize


class PlaybackFidelityTests(unittest.TestCase):
    def test_rounding(self):
        values = np.array([-.5, .5, 1.5, -2.5])/32767
        np.testing.assert_array_equal(quantize(values,16), [0,0,2,-2])
        self.assertTrue(quantize(values,24).all())

    def test_resolution_and_silent_edit(self):
        from submediant.luthier_playback_fidelity_trial import accurate, error
        same = (dict(device=np.ones(10)),dict(device=np.ones(10)))
        result = error(same,same,'device')
        self.assertIsNone(result['edit'])
        self.assertFalse(accurate(result))

    def test_independent_controls_and_replay(self):
        from pyiv import get_injector
        from submediant.luthier_playback_budget_study import PlaybackClock
        from submediant.luthier_playback_fidelity_study import PROBES
        from submediant.luthier_playback_fidelity_trial import (FidelityTrialConfig, FidelityTrial,
                                                                ReconstructedStudio, elapsed)

        class Clock(PlaybackClock):
            def __init__(self): self.step = 0

            def now(self):
                self.step += 1000
                return self.step

        class Fixed(FidelityTrialConfig):
            def get_playback_clock_class(self): return Clock

        class NoReduction(ReconstructedStudio):
            def budget(self,probe): return probe.budget

            def build(self,probe,value,taps):
                return self.detailed.build(probe,value,taps)

        class Control(Fixed):
            def get_reconstructed_studio_class(self): return NoReduction

        trial = get_injector(Fixed()).inject(FidelityTrial)
        control = get_injector(Control()).inject(FidelityTrial)
        self.assertIsNot(trial.measurement.clock,control.measurement.clock)
        with self.assertRaisesRegex(ValueError,'timing mismatch'):
            trial.compare(b'{}')
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            elapsed([])
        for device in ('guitar','bars','rock-drum-kit'):
            with self.subTest(device=device):
                probe = next(p for p in PROBES if p.device==device)
                meter = trial.measurement
                group,times,taps = meter.measure(meter.detailed,probe,2)
                row = trial.pair(probe,group,times,taps)
                self.assertEqual(elapsed(row['timings']),[2000]*4)
                self.assertEqual(row['delta_ns'],[0]*4)
                if device=='rock-drum-kit':
                    self.assertTrue(row['passed'])
                    self.assertEqual(group['cases'],row['cases'])
                elif device=='guitar':
                    self.assertIn('bridge',row['errors'])
                    self.assertIn('pcm24',row['errors'])
                else:
                    self.assertEqual(row['retained'],32)
                    self.assertTrue(row['passed'])
                    unchanged = control.pair(probe,group,times,taps)
                    self.assertFalse(unchanged['passed'])
                    self.assertEqual(unchanged['errors']['pcm16']['edit'],0.)

    def test_preparation_budgets(self):
        from pyiv import get_injector
        from submediant.luthier_playback_fidelity_study import PROBES, session
        from submediant.luthier_playback_fidelity_trial import FidelityTrialConfig, FidelityTrial

        trial = get_injector(FidelityTrialConfig()).inject(FidelityTrial)
        for device in ('kit','piano'):
            with self.subTest(device=device):
                probe = next(p for p in PROBES if p.device==device)
                instrument, config = trial.studio.build(probe,probe.values[0],{})
                planned = session(probe,instrument,config)
                budget = trial.studio.budget(probe)
                self.assertLess(budget,probe.budget)
                if device=='kit':
                    resolved = config(planned.song,planned.studio,planned.binding)
                    self.assertEqual(resolved.get_preparation_options().mode_block_frames,budget)
                else:
                    self.assertEqual(instrument.profile.partials,budget)
