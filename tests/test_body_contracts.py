"""Contracts shared across physical body implementations."""
from dataclasses import asdict, replace
import unittest
from unittest.mock import Mock

import numpy as np

from submediant.bowed_equipment import BodyMode, CelloDefinition
from submediant.component_model import RATE
from submediant.luthier_body_response import BodyResponseOptions, ReducedBowedBody, ResponseMode
from submediant.marimba_dsp import MarimbaBarBank
from submediant.xylophone_dsp import XylophoneBarBank
from test_marimba_equipment import fixture as marimba
from test_xylophone_equipment import fixture as xylophone


class BodyContracts(unittest.TestCase):
    def test_center_gain_and_amplitude_decay_with_distinct_bounds(self):
        for mode in (BodyMode(30, .65, 1), ResponseMode(4000, .02, -.5)):
            b, a = mode.coefficients()
            z = np.exp(-2j * np.pi * mode.frequency / RATE * np.arange(3))
            self.assertAlmostEqual(abs(b @ z / (a @ z)), abs(mode.gain))
            self.assertEqual(np.sign(b[0]), np.sign(mode.gain))
            self.assertAlmostEqual(a[2] ** (RATE * mode.t60 / 2), .001)
            self.assertEqual(list(asdict(mode)), ['frequency', 't60', 'gain'])
        with self.assertRaises(ValueError):
            BodyMode(500, .1, -.1)
        with self.assertRaises(ValueError):
            ResponseMode(500, .1, .6)

    def test_signed_correction_state_is_private_and_partition_independent(self):
        definition = CelloDefinition('c', 'Cello')
        options = BodyResponseOptions(1.3, (ResponseMode(512, .05, -.17),))
        body = ReducedBowedBody(definition, options)
        x = np.random.default_rng(31).normal(0, .03, 4800)
        one, split = (body.block_state((), len(x)) for _ in range(2))
        self.assertEqual(len(one.modes), len(definition.profile.modes) + 1)
        expected = body.apply(x, one)
        one.close()
        self.assertFalse(one.modes)
        for memory in [split.feed, *split.modes]:
            self.assertFalse(memory.any())
        actual = np.concatenate([body.apply(part, split) for part in np.split(x, [509, 1021])])
        np.testing.assert_array_equal(expected, actual)
        split.close()

    def test_bar_provider_plan_precedes_ring_check_and_materialization(self):
        for bank_type, fixture in ((MarimbaBarBank, marimba), (XylophoneBarBank, xylophone)):
            with self.subTest(bank=bank_type):
                song, studio, _ = fixture()
                definition = studio.devices[0]
                first, repeat, upper = song.parts[0].notes
                twin = replace(repeat, id='another')
                notes = (upper, repeat, twin, first)
                provider = Mock()
                bank = bank_type(definition, provider)
                def length(n):
                    args = (definition.mallet,) if fixture is xylophone else ()
                    return definition.profile.hit(n.pitch, *args).frames
                frames = max(n.start_frame + length(n) for n in notes)
                with self.assertRaisesRegex(ValueError, 'truncate a natural ring'):
                    bank.block_state(notes, frames - 1)
                provider.plan.assert_called_once_with(definition, notes)
                provider.prepare.assert_not_called()
                state = bank.block_state(notes, frames)
                args = (definition,) if fixture is marimba else ()
                provider.prepare.assert_called_once_with(*args, provider.plan.return_value)
                self.assertEqual(state['notes'], (first, twin, repeat, upper))
                self.assertIs(state['kernels'], provider.prepare.return_value)
                bank.release_block_state(state)
                self.assertEqual(state, {})
