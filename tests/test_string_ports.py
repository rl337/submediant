import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.string_ports import BridgeTransfer, StringPortsConfig


class StringPortTests(unittest.TestCase):
    def test_signed_axes_support_and_reset(self):
        bridge = get_injector(StringPortsConfig()).inject(BridgeTransfer)
        kernels = [[1., .5], [0., -2.]]
        drive = [[0., 2., 0., 0.], [0., 0., 1., 0.]]
        for _ in range(2):
            np.testing.assert_allclose(bridge.response(kernels, drive), [0., 2., 1., -2.], atol=1e-12)
        self.assertEqual(bridge.events(np.sign(drive)), (1, 2))
        for invalid in ([], [1, 2], [[0, 1]], [[float('nan')], [0]]):
            with self.assertRaises(ValueError):
                bridge.response(kernels, invalid)
        with self.assertRaises(ValueError):
            bridge.events([[0, 1], [0, 0]])

    def test_shifted_observer_cannot_pass(self):
        class Delayed(BridgeTransfer):
            def response(self, kernels, drive):
                return np.roll(super().response(kernels, drive), 1)

        class Adverse(AcceptanceConfig):
            def get_bridge_transfer_class(self): return Delayed

        for story_id in ('taloneth_harp_markers', 'taloneth_guitar_axes'):
            story = next(s for s in read_stories() if s.id == story_id)
            new_runner().run(story)
            with self.assertRaisesRegex(AssertionError, 'expected'):
                new_runner(Adverse).run(story)
