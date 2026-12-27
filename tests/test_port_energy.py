from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.drum_drive import PortWork, DrumDriveConfig
from submediant.filter_transfer import ListeningPair, FilterTransferConfig


class PortEnergyTests(unittest.TestCase):
    def test_time_reversal_and_domains(self):
        observer = get_injector(DrumDriveConfig()).inject(PortWork)
        a = np.ones((3, 1))
        b = np.array([[1.], [-3.], [0.]])
        positive, negative = (observer.exchange(a, sign*b, 4)[0] for sign in (1, -1))
        self.assertEqual(positive.delivered_j, .03125)
        self.assertEqual(positive.returned_j, negative.delivered_j)
        self.assertEqual(positive.net_j, -negative.net_j)
        for velocity in (b[:-1], b.ravel(), b*np.nan):
            with self.assertRaises(ValueError):
                observer.exchange(a, velocity, 4)
        with self.assertRaises(ValueError):
            observer.exchange(a, b, 0)

    def test_level_preserves_polarity_and_tail(self):
        meter = get_injector(FilterTransferConfig()).inject(ListeningPair)
        x, y = meter.match([1, 0, 0], [0, 0, -2])
        np.testing.assert_array_equal(x, [.5, 0, 0])
        np.testing.assert_array_equal(y, [0, 0, -.5])
        for other in ([1], [0, 0], [1, np.inf], [2, 0]):
            with self.assertRaises(ValueError):
                meter.match([1, 0], other)

    def test_net_only_substitution(self):
        class NetOnly(PortWork):
            def exchange(self, *args):
                return tuple(replace(x, returned_j=0.) for x in super().exchange(*args))

        class Wrong(AcceptanceConfig):
            def get_port_work_class(self): return NetOnly

        story = next(s for s in read_stories() if s.id == 'taloneth_returned_work')
        with self.assertRaisesRegex(AssertionError, 'expected'):
            new_runner(Wrong).run(story)

    def test_ignored_block_override(self):
        from acceptance.playback import PlaybackSessions
        from acceptance.portenergy import PortenergyActions
        from submediant.audio_component import BlockOptions

        class Ignored(PlaybackSessions):
            def plan(self, config, *args):
                class Default(config):
                    def get_block_options(self): return BlockOptions()
                return super().plan(Default, *args)

        class Wrong(AcceptanceConfig):
            def get_playback_sessions_class(self): return Ignored

        observer = next(a for a, _ in new_runner(Wrong).domains if isinstance(a, PortenergyActions))
        result = observer.session_partition('kick_definition')
        self.assertFalse(result['blocks'])
        self.assertEqual(result['changed'], 0)
