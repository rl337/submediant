"""Saddle-relative pluck controls through model export and native playback."""
from dataclasses import replace
from types import SimpleNamespace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.luthier_strings import InstrumentCondition, SaddlePickup
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig
from submediant.luthier_family_config import FamilyCandidateConfig
from test_luthier_scale import request as guitar_request


class HandTests(unittest.TestCase):
    def test_fixed_saddle_distance_preserves_tuning_and_moves_pluck_null(self):
        compiler = get_injector(CandidateConfig()).inject(GuitarPhysicsCompiler)
        fractional = replace(guitar_request().hypothesis,pluck_fraction=.1)
        anchored = replace(fractional,pluck_anchor='saddle')
        for i, pitch in enumerate(fractional.tuning,1):
            voice = f'string-{i}'
            with self.subTest(voice=voice):
                self.assertEqual(compiler.string_modes(fractional,pitch,voice),
                                 compiler.string_modes(anchored,pitch,voice))
                a,b = [compiler.string_modes(m,pitch+12,voice) for m in (fractional,anchored)]
                self.assertEqual([(m.frequency_hz,m.gamma) for m in a],
                                 [(m.frequency_hz,m.gamma) for m in b])
                self.assertGreater(abs(a[4].velocity_coefficient),1e-6)
                self.assertLess(abs(b[4].velocity_coefficient),1e-12)

    def test_geometry(self):
        old = GuitarPhysicsModel(scale=guitar_request().hypothesis.scale)
        self.assertNotIn('pluck_anchor',old.payload())
        self.assertEqual(GuitarPhysicsModel.parse(old.payload()),old)
        for value in [None,'unknown',False]:
            with self.assertRaises(ValueError):
                GuitarPhysicsModel.parse(dict(old.payload(),pluck_anchor=value))
        with self.assertRaises(ValueError):
            GuitarPhysicsModel(pluck_anchor='saddle')
        with self.assertRaises(ValueError):
            replace(old,pluck_anchor='saddle',pluck_fraction=.25)
        self.assertEqual(replace(old,pluck_anchor='saddle').pluck_position(24),.8)

    def test_export_and_replay(self):
        old = guitar_request().derive({'hypothesis':{'profile':{'pluck_fraction':.1}}})
        anchored = old.derive({'hypothesis':{'profile':{'pluck_anchor':'saddle'}}})
        modeler = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        factory = get_injector(CandidateConfig()).inject(CandidateFactory)
        traces = []
        for request in (old,anchored):
            self.assertEqual(ModelingRequest.parse(request.to_json()),request)
            candidate,report = modeler.run(request)
            restored = InstrumentCandidate.parse(candidate.to_json())
            self.assertEqual(candidate,restored)
            bank = factory.create_audio_component(restored)
            samples = []
            for pitch in (40,52):
                note = Note('n',0,1000,pitch,.5,'string-1')
                samples.append(bank.process((note,),{},4096).outputs['out'])
            traces.append(samples)
        self.assertAlmostEqual(report['physics']['courses'][0]['pluck_distance_m'],.0648)
        np.testing.assert_array_equal(traces[0][0],traces[1][0])
        self.assertFalse(np.array_equal(traces[0][1],traces[1][1]))
        pickup = get_injector(FamilyCandidateConfig()).inject(SaddlePickup)
        modes = pickup.modes(anchored.hypothesis,note,InstrumentCondition(loss=.1))
        self.assertLess(abs(modes[4].velocity_coefficient),1e-12)

    def test_grid_skips_unreachable_hand(self):
        model = GuitarPhysicsModel(scale=guitar_request().hypothesis.scale,pluck_anchor='saddle')
        adapter = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler).guitars
        entry = SimpleNamespace(pitch=45,voice='string-2',fundamental_hz=110.)
        samples = adapter.factory.render_note(model,entry.pitch,entry.voice)
        _,report = adapter.fit(model,[(entry,samples)],2,lambda:False)
        self.assertGreater(report['rejected_geometry_proposals'],0)
