"""Dimensional string and bridge load checks through standard modeler and playback."""
from dataclasses import replace
from pathlib import Path
import unittest

import numpy as np
from pyiv import get_injector

from submediant.audio_component import BlockOptions
from submediant.guitar_candidate import GuitarPhysicsModel, GuitarPhysicsCompiler
from submediant.guitar_scale import BridgeLoad
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig


def request():
    path = Path(__file__).resolve().parents[1]/'examples/instruments/modeler-stiff-guitar.json'
    return ModelingRequest.parse(path.read_text())


class ScaleTests(unittest.TestCase):
    def test_normalized_compatibility_and_invalid_geometry(self):
        model = GuitarPhysicsModel()
        self.assertNotIn('scale',model.payload())
        self.assertNotIn('bridge_load',model.payload())
        scale = request().hypothesis.scale
        with self.assertRaises(ValueError):
            replace(model,bridge_load=request().hypothesis.bridge_load)
        with self.assertRaises(ValueError):
            replace(model,scale=scale,pickup_fraction=.25)
        with self.assertRaises(ValueError):
            replace(scale,courses=scale.courses[:-1])
        with self.assertRaises(ValueError):
            replace(model,scale=replace(scale,courses=(replace(scale.courses[0],core_diameter_m=.003),)*6))
        with self.assertRaises(ValueError):
            GuitarPhysicsCompiler().modes(replace(model,scale=scale),45)
        data = request().hypothesis.payload()
        data['scale']['courses'][0]['unmeasured'] = .4
        with self.assertRaises(ValueError):
            GuitarPhysicsModel.parse(data)

    def test_derivation_and_export(self):
        sample = request()
        model = sample.hypothesis
        base = replace(sample,hypothesis=GuitarPhysicsModel())
        derived = base.derive({'hypothesis':{'profile':model.payload()}})
        self.assertEqual(derived.hypothesis,model)
        modeler = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        candidate,report = modeler.run(derived)
        self.assertEqual(report['physics']['kind'],'pinned-stiff-guitar-v1')
        self.assertEqual(len(report['physics']['courses']),6)
        restored = InstrumentCandidate.parse(candidate.to_json())
        self.assertEqual(candidate,restored)
        factory = get_injector(CandidateConfig()).inject(CandidateFactory)
        bank = factory.create_audio_component(restored)
        notes = tuple(Note(f'n{i}',0,1500,45,.4,f'string-{i}') for i in (1,2))
        state = bank.block_state(notes,4096)
        try:
            first,second = [modes for _,modes,_ in state['entries']]
            self.assertNotEqual(first[1].frequency_hz,second[1].frequency_hz)
            self.assertNotEqual(first[1].velocity_coefficient,second[1].velocity_coefficient)
        finally:
            bank.release_block_state(state)
        actual = bank.process(notes,{},4096).outputs['out']
        split = np.concatenate([b.outputs['out'] for b in bank.audio_blocks(notes,{},4096,BlockOptions(257))])
        np.testing.assert_array_equal(actual,split)
        ref = Note('reference',0,48000,45,1,'string-2')
        whole = bank.process((ref,),{},60000).outputs['out']
        np.testing.assert_array_equal(modeler.guitars.factory.render_note(model,45,'string-2'),whole[:21600])

    def test_geometry_only_derived_request_and_load_limit(self):
        base = replace(request(),hypothesis=GuitarPhysicsModel())
        patch = {'hypothesis':{'profile':{'scale':request().hypothesis.payload()['scale']}}}
        derived = base.derive(patch)
        self.assertEqual(ModelingRequest.parse(derived.to_json()),derived)
        self.assertIsNone(derived.hypothesis.bridge_load)
        self.assertIsNone(base.hypothesis.scale)
        with self.assertRaises(ValueError):
            derived.derive({'hypothesis':{'profile':{'scale':{'version':2}}}})
        modeler = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        mode = replace(request().hypothesis.bridge_load.modes[0],mass_kg=.001,q=500.)
        excessive = replace(derived.hypothesis,bridge_load=BridgeLoad((mode,)))
        with self.assertRaisesRegex(ValueError,'weak-loading'):
            modeler.compile(replace(base,hypothesis=excessive))

    def test_loading_changes_decay_without_retuning(self):
        compiler = get_injector(CandidateConfig()).inject(GuitarPhysicsCompiler)
        loaded = request().hypothesis
        model = replace(loaded,bridge_load=None)
        muted = BridgeLoad(tuple(replace(m,shape=(0.,)*6) for m in loaded.bridge_load.modes))
        uncoupled = replace(loaded,bridge_load=muted)
        a,b = [compiler.string_modes(m,45,'string-2') for m in (model,loaded)]
        self.assertEqual(a,compiler.string_modes(uncoupled,45,'string-2'))
        self.assertEqual([m.frequency_hz for m in a],[m.frequency_hz for m in b])
        self.assertLess(b[0].frames,a[0].frames)
        self.assertGreater(b[0].gamma-a[0].gamma,50*(b[1].gamma-a[1].gamma))
        self.assertTrue(all(m.frequency_hz<11760 for m in compiler.string_modes(loaded,88,'string-6')))
