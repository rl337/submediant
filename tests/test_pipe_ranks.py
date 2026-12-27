import unittest

import numpy as np
from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from submediant.pipe_ranks import (PipeAttack, ChimneyModes, FlowKinematics, ManualRouting,
                                   PipeRankConfig)


class PipeRankTests(unittest.TestCase):
    def test_limits(self):
        services = get_injector(PipeRankConfig())
        with self.assertRaises(ValueError):
            services.inject(ChimneyModes).matched(344., 172., .4, .01, 10)
        with self.assertRaises(ValueError):
            services.inject(PipeAttack).response([0, 2], [0, 1], 24000, .003, .1, 220., .1)
        with self.assertRaises(ValueError):
            services.inject(ManualRouting).request(0, -12, 9)
        flow = services.inject(FlowKinematics)
        with self.assertRaises(ValueError):
            flow.lip_flow([1.], [0.], 24000)
        with self.assertRaises(ValueError):
            flow.period_spread([0., .01, .01])

    def test_stages(self):
        class Late(PipeAttack):
            def response(self, *args):
                noise, hz = super().response(*args)
                return np.r_[np.zeros(100), noise[:-100]], hz

        class Closed(ChimneyModes):
            def matched(self, speed, target, chimney_m, area_ratio, count):
                return super().matched(speed, target, chimney_m, 0., count)

        class Fixed(FlowKinematics):
            def lip_flow(self, through, swept_m3, rate):
                return np.asarray(through)

        class Full(ManualRouting):
            def request(self, key, offset, position):
                return super().request(key, offset, 8)

        class Adverse(AcceptanceConfig):
            def get_pipe_attack_class(self): return Late
            def get_chimney_modes_class(self): return Closed
            def get_flow_kinematics_class(self): return Fixed
            def get_manual_routing_class(self): return Full

        stories = {s.id: s for s in read_stories()}
        for name in ('folded_manual', 'wind_isolation', 'chimney_pitch', 'rank_attack'):
            with self.subTest(name=name):
                stage = stories['taloneth_'+name]
                new_runner().run(stage)
                with self.assertRaisesRegex(AssertionError, 'expected'):
                    new_runner(Adverse).run(stage)
