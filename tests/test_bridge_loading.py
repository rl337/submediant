import unittest
from dataclasses import replace

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.bridge_loading import (BridgeLoadingConfig, ElasticLink, LowPass, ModalLoad,
                                       ParallelLane, ParallelResponse, ResonantMode)


class BridgeLoadingTests(unittest.TestCase):
    def setUp(self):
        self.services = get_injector(BridgeLoadingConfig())

    def test_passive_connections(self):
        model = self.services.inject(ModalLoad)
        mode = ResonantMode(100., .002, 1.)
        for ends in ((0, 0, 20.), (1, 2, 100.), (0, 1, -1.)):
            with self.assertRaises(ValueError):
                model.assemble((mode, mode), (ElasticLink(*ends),))
        with self.assertRaises(ValueError):
            replace(mode, loss_per_s=-.1)

    def test_paused_bank(self):
        bank = self.services.inject(ParallelResponse)
        tone = LowPass(3000., .7, 1.)
        lane = ParallelLane(8., .75, tone, tone)
        silent = bank.observe(lane, 24000, [1., 0.], [0., 0.], [False, False])
        np.testing.assert_array_equal(silent, [0., 0.])
        with self.assertRaises(ValueError):
            bank.observe(lane, 24000, [1.], [1.], [False])

    def test_adverse_providers(self):
        class NoLinks(ModalLoad):
            def assemble(self, modes, links):
                return super().assemble(modes, ())

            def poles(self, system):
                return super().poles(system)+1j

        class AlwaysActive(ParallelResponse):
            def observe(self, lane, rate_hz, excitation, gains, active):
                return super().observe(lane, rate_hz, excitation, gains, np.ones_like(active))

        class Broken(AcceptanceConfig):
            def get_modal_load_class(self): return NoLinks
            def get_parallel_response_class(self): return AlwaysActive

        stories = {s.id: s for s in read_stories()}
        for name in ('load_split', 'idle_load', 'branch_swap', 'bank_clock'):
            with self.subTest(name=name):
                story = stories['taloneth_'+name]
                new_runner().run(story)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Broken).run(story)
