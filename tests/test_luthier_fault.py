"""Absolute-time guitar condition switching and independent endpoint histories."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.audio_component import BlockOptions
from submediant.guitar_candidate import GuitarCandidateFactory, GuitarPhysicsModel
from submediant.luthier_fault import FaultCandidateConfig, FaultChange, SmoothSwitch
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_strings import InstrumentCondition
from submediant.performance_model import Note


class FaultTests(unittest.TestCase):
    def test_live_switch_and_independent_endpoints(self):
        model = GuitarPhysicsModel()
        frames = 6144
        start, duration = 601, 480
        clock = np.arange(frames)

        class Abrupt(SmoothSwitch):
            implementation_id = 'test.abrupt-switch'

            def weights(self, frames, start, duration):
                return (frames>=start).astype(float)

        def bank(config):
            return get_injector(config()).inject(GuitarCandidateFactory).create(model)

        for condition in (InstrumentCondition(tuning=.8), InstrumentCondition(loss=.8),
                          InstrumentCondition(exciter=.8), InstrumentCondition(noise=.8),
                          InstrumentCondition(structure=.8)):
            with self.subTest(condition=condition):
                class Worn(FamilyCandidateConfig):
                    def get_guitar_assembly(self):
                        return replace(super().get_guitar_assembly(),condition=condition)

                class Scheduled(FaultCandidateConfig):
                    def get_fault_change(self):
                        return FaultChange(condition,start,duration)

                class Sudden(Scheduled):
                    def get_fault_switch_class(self): return Abrupt

                notes = (Note('probe',0,3600,model.tuning[0],.45,'string-1'),)

                def render(component):
                    return component.process(notes,{},frames).outputs['out']

                original = render(bank(FamilyCandidateConfig))
                target = render(bank(Worn))
                self.assertFalse(np.array_equal(target,original))
                component = bank(Scheduled)
                actual = render(component)
                weight = .5-.5*np.cos(np.pi*np.clip((clock-start)/duration,0.,1.))
                np.testing.assert_array_equal(actual,original*(1-weight)+target*weight)
                split = np.concatenate([b.outputs['out'] for b in component.audio_blocks(
                    notes,{},frames,BlockOptions(337))])
                np.testing.assert_array_equal(split,actual)
                np.testing.assert_array_equal(render(bank(Sudden)),np.where(clock>=start,target,original))
                np.testing.assert_array_equal(render(component),actual)

    def test_mint_bypass_and_validation(self):
        model = GuitarPhysicsModel()
        for config in (FamilyCandidateConfig(),FaultCandidateConfig()):
            bank = get_injector(config).inject(GuitarCandidateFactory).create(model)
            self.assertEqual(bank.implementation_id,'submediant.family-guitar-bank-v1')
        with self.assertRaises(ValueError):
            FaultChange(InstrumentCondition(),1,0)
