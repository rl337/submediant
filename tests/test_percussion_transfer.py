"""Prove that the mechanical controls discriminate between transfer paths."""
from dataclasses import replace
import unittest

import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.percussion_transfer import DrumMode, PlateTransfer, WireCoupling, WireLink


class Disconnected(WireCoupling):
    def solve(self, link, *args):
        return super().solve(replace(link, link_n_m=0.), *args)


class Linear(PlateTransfer):
    def release(self, pair, *args):
        return super().release(replace(pair, potential=(0.,)*5), *args)


class EnergySpike(PlateTransfer):
    def release(self, pair, *args):
        motion = super().release(pair, *args)
        motion[-1, 2] += 1.
        return motion


class TransferTests(unittest.TestCase):
    def test_disconnected_velocity(self):
        class Moving(WireCoupling):
            def solve(self, link, tom, head, *args):
                trace = super().solve(link, tom, head, *args)
                if not link.link_n_m and not head:
                    trace[2][:] = 1.
                return trace

        class Broken(AcceptanceConfig):
            def get_wire_coupling_class(self): return Moving

        story = next(s for s in read_stories() if s.id == 'taloneth_wire_buzz')
        with self.assertRaisesRegex(AssertionError, 'Disconnected wire velocity'):
            new_runner(Broken).run(story)

    def test_disconnected_heads_lose_sympathetic_buzz(self):
        class Broken(AcceptanceConfig):
            def get_wire_coupling_class(self): return Disconnected

        story = next(s for s in read_stories() if s.id == 'taloneth_wire_buzz')
        with self.assertRaisesRegex(AssertionError, 'expected onset_frame'):
            new_runner(Broken).run(story)

    def test_detect_missing_transfer_and_nonpassive_release(self):
        story = next(s for s in read_stories() if s.id == 'taloneth_plate_exchange')
        for solver, metric in ((Linear, 'error_ratio'), (EnergySpike, 'max_step_gain')):
            class Broken(AcceptanceConfig):
                def get_plate_transfer_class(self): return solver

            with self.subTest(solver=solver), self.assertRaisesRegex(AssertionError, 'expected '+metric):
                new_runner(Broken).run(story)

    def test_reject_nonconservative_or_nonfinite_forces(self):
        forces = np.zeros((4, 2))
        for value in (1., np.nan):
            forces[2, 1] = value
            with self.assertRaises(ValueError):
                PlateTransfer().fit((2., 3.), (1., 1.), forces)

    def test_initial_gap_blocks_weak_strike(self):
        mode = DrumMode(.02, 100.)
        link = WireLink(mode, mode, mode, 10., .001, 500., 100.)
        head, wire, speed = WireCoupling().solve(link, 0., .01, 24000, 500)
        self.assertGreater(head.max(), 0.)
        self.assertLess(head.max(), link.gap_m)
        np.testing.assert_array_equal(wire, 0.)
        np.testing.assert_array_equal(speed, 0.)
