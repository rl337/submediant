"""A slow clock can hide behind correct bar energy ratios."""
from dataclasses import replace
import unittest

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.mallet_contact import MalletContact


class MalletTests(unittest.TestCase):
    def test_wrong_duration_and_spectral_balance_are_rejected(self):
        class Slow(MalletContact):
            def strike(self, *args):
                result = super().strike(*args)
                return replace(result, duration_s=result.duration_s*1.1)

        class Muted(MalletContact):
            def strike(self, *args):
                result = super().strike(*args)
                energies = result.energies_j
                return replace(result, energies_j=(energies[0]*1000, *energies[1:]))

        stage = next(s for s in read_stories() if s.id == "taloneth_moving_mallet")
        for provider, field in ((Slow, "duration_error"), (Muted, "relative_error")):
            class Broken(AcceptanceConfig):
                def get_mallet_contact_class(self): return provider

            with self.subTest(field=field), self.assertRaisesRegex(AssertionError, field):
                new_runner(Broken).run(stage)
