"""Verify that the independent wire controls reject physically different solvers."""
from dataclasses import replace
import unittest
import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.wire_mechanics import WireMechanics


class WireTests(unittest.TestCase):
    def test_alternative_wire_models_fail_their_claims(self):
        class IgnoreMeasurements(WireMechanics):
            def audit(self, *args):
                return 0., 0.

        class NoLoss(WireMechanics):
            def partials(self, wire, hz, count, loss_tangent):
                return super().partials(wire, hz, count, 0.)

        class Mistuned(WireMechanics):
            def partials(self, *args):
                hz, loss, mass = super().partials(*args)
                hz[1] *= 1.01
                return hz, loss, mass

        class Reversed(WireMechanics):
            def drive(self, *args):
                result = super().drive(*args)
                return replace(result, reaction_n=-result.reaction_n)

        class NoReturn(WireMechanics):
            def axial(self, *args):
                force, energy, axial = super().axial(*args)
                return force, np.full_like(energy, energy[0]), np.zeros_like(axial)

        stories = {s.id: s for s in read_stories()}
        for provider, key, metric in ((IgnoreMeasurements, "wire_audit", "mismatches"),
                                      (NoLoss, "core_loss", "loss"), (Mistuned, "wound_pitch", "error"),
                                      (Reversed, "winding_ends", "relative"),
                                      (NoReturn, "axial_work", "energy")):
            class Broken(AcceptanceConfig):
                def get_wire_mechanics_class(self): return provider

            with self.subTest(provider=provider), self.assertRaisesRegex(AssertionError, "expected "+metric):
                new_runner(Broken).run(stories["taloneth_"+key])
