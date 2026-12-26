"""Adverse substitutions at external observation points."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.outlet import verify_pairs
from submediant.luthier_acoustic_models import PipeBoundary, SplitBow
from submediant.reference_outlet import ModalSeparation


class OutletTests(unittest.TestCase):
    def rejects(self, config, name, metric):
        story = next(s for s in read_stories() if s.id == 'taloneth_'+name)
        with self.assertRaisesRegex(AssertionError, 'expected '+metric):
            new_runner(config).run(story)

    def test_corrupt_last_sample_only_on_reserved_pressure(self):
        class WrongTail(SplitBow):
            def render(self, event, frames=2400):
                wave = super().render(event, frames)
                if event.pressure_cc == 96:
                    wave[-1] += .001
                return wave

        class Broken(AcceptanceConfig):
            def get_split_bow_class(self): return WrongTail

        self.rejects(Broken, 'bridge_wave', 'relative_bound')

    def test_complex_residue_and_peak_are_independently_required(self):
        class Shifted(ModalSeparation):
            def fit(self, *args):
                low, high = super().fit(*args)
                return low, replace(high, frequency_hz=high.frequency_hz+2)

        class Mirrored(ModalSeparation):
            def fit(self, *args):
                low, high = super().fit(*args)
                return low, replace(high, residue=high.residue.conjugate())

        for solver, metric in ((Shifted, 'peak_error_hz'), (Mirrored, 'residue_error')):
            class Broken(AcceptanceConfig):
                def get_modal_separation_class(self): return solver

            with self.subTest(solver=solver):
                self.rejects(Broken, 'separate_modes', metric)

    def test_opposite_phase_convention_on_held_frequency(self):
        class Reversed(PipeBoundary):
            def reflection(self, mode, hz, **kwargs):
                value = super().reflection(mode, hz, **kwargs)
                return value.conjugate() if hz == 2500 else value

        class Broken(AcceptanceConfig):
            def get_pipe_boundary_class(self): return Reversed

        self.rejects(Broken, 'exit_plane', 'distance')

    def test_invalid_fit_inputs(self):
        grid = np.arange(8)
        response = np.ones(8)
        pole = -1+2j
        for frequencies, measured, poles in (
                (grid[::-1], response, [pole]), (grid, response[:-1], [pole]),
                (grid, response*np.nan, [pole]), (grid, response, [1j]),
                (grid, response, [pole, pole])):
            with self.subTest(poles=poles), self.assertRaises(ValueError):
                ModalSeparation().fit(frequencies, measured, poles)

    def test_explicit_private_audit_cannot_fall_back(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(FileNotFoundError):
                verify_pairs(root)
            (root/'before.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Invalid archived report'):
                verify_pairs(root)
