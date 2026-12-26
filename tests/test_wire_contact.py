"""Reject lost wire motion, hidden bin changes and discarded bridge or pad loads."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.luthier_bridge import BridgeSolver
from submediant.luthier_contact import HammerContact
from submediant.piano_hammer import PianoHammer


class WireContactTests(unittest.TestCase):
    def test_receding_faster_than_hammer_is_not_an_impact(self):
        contact = get_injector(AcceptanceConfig()).inject(HammerContact)
        with self.assertRaisesRegex(ValueError, "closing motion"):
            contact.force(PianoHammer(), 220., .6, crossing_m_s=3.)

    def test_ignoring_residual_velocity_or_changing_one_bin_is_detected(self):
        class Fresh(HammerContact):
            def force(self, *args, **kwargs):
                kwargs.pop("crossing_m_s", None)
                return super().force(*args, **kwargs)

        class Scrambled(HammerContact):
            def force(self, *args, **kwargs):
                trace = super().force(*args, **kwargs)
                if kwargs.get("crossing_m_s") == 0.:
                    trace[:2] = trace[1::-1]
                return trace

        story = next(s for s in read_stories() if s.id == "taloneth_moving_wire")
        for provider, metric in ((Fresh, "relative_error"), (Scrambled, "rest_parity")):
            class Broken(AcceptanceConfig):
                def get_hammer_contact_class(self): return provider

            with self.subTest(provider=provider), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Broken).run(story)

    def test_independent_coordinates_miss_shared_contact(self):
        class Independent(BridgeSolver):
            def compile(self, system):
                return super().compile(replace(system, damping=np.diag(np.diag(system.damping))))

        class Uncoupled(AcceptanceConfig):
            def get_bridge_solver_class(self): return Independent

        class NoPad(BridgeSolver):
            def compile(self, system):
                return super().compile(replace(system, damping=system.mass*[3., 4., 5., 6.]))

        class Lifted(AcceptanceConfig):
            def get_bridge_solver_class(self): return NoPad

        stories = {s.id: s for s in read_stories()}
        for config, name in ((Uncoupled, "bridge_dissipation"), (Lifted, "pad_location")):
            with self.subTest(name=name), self.assertRaisesRegex(AssertionError, "rate_error"):
                new_runner(config).run(stories["taloneth_"+name])
