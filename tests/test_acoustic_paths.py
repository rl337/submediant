"""Check delayed emission points and the effect of a sealed neck."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.room_capture import RoomCaptureCompiler
from submediant.wind_acoustics import BoreSolver, SideCavity


class AcousticPathTests(unittest.TestCase):
    def test_invalid_cavity(self):
        for field in ('neck_m', 'volume_m3', 'throat_m2', 'resistance_pa_s_m3'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                replace(SideCavity(.000055, .012, .000015, 10.), **{field: -1.})

    def test_remove_motion_and_seal_the_neck(self):
        class Static(RoomCaptureCompiler):
            def emission_position(self, source, receiver, velocity_m_s):
                return source

        class Sealed(BoreSolver):
            def outlet_flow(self, inlet, outlet, branch, hz, load_pa_s_m3):
                return super().outlet_flow(inlet, outlet, replace(branch, throat_m2=0.), hz, load_pa_s_m3)

        class Broken(AcceptanceConfig):
            def get_bore_solver_class(self): return Sealed
            def get_compiler_class(self): return Static

        stories = {s.id: s for s in read_stories()}
        new_runner(Broken).run(stories['pete_patch_null'])
        for name, metric in [('pete_translating_patches', 'worst_error'),
                             ('taloneth_velum_flow', 'complex_error')]:
            with self.subTest(story=name), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Broken).run(stories[name])
