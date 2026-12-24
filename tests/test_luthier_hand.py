"""STR01 signed displacement through Luthier, modeler and native bank."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.guitar_candidate import GuitarPhysicsCompiler, GuitarPhysicsModel
from submediant.instrument_candidate import CandidateConfig, CandidateFactory, InstrumentCandidate
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_hand_study import HandMeasurement, triangle
from submediant.luthier_hand_trial import HandTrial
from submediant.luthier_scale_trial import study_scale
from submediant.luthier_strings import InstrumentCondition, SaddlePickup
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig


class HandTests(unittest.TestCase):
    def test_signed_observation(self):
        np.testing.assert_allclose(triangle(.5,32)[:3],[8/np.pi**2,0,-8/(9*np.pi**2)],atol=1e-14)
        measurement = get_injector(LuthierConfig()).inject(HandMeasurement)
        with self.assertRaisesRegex(ValueError,'near a node'):
            measurement.measure(GuitarPhysicsModel(scale=study_scale(),pickup_fraction=.125))

    def test_frozen_cli_and_negative_control(self):
        class Fractional(GuitarPhysicsCompiler):
            def string_modes(self,model,pitch,voice):
                return super().string_modes(replace(model,pluck_anchor=None),pitch,voice)

        class Control(LuthierConfig):
            def get_measurement_compiler_class(self): return Fractional

        with TemporaryDirectory() as tmp:
            before,after = Path(tmp)/'before.json',Path(tmp)/'after.json'
            self.assertEqual(main(['hand-study','--output',str(before)]),0)
            self.assertEqual(main(['hand-study','--baseline',str(before),'--output',str(after)]),0)
            result = json.loads(after.read_bytes())
            self.assertEqual(result['verdict'],'verified')
            self.assertEqual(len(result['cases']),24)
            self.assertLess(result['fretted_ratio'],.1)
            for pair in result['cases']:
                old,new = pair['before'],pair['after']
                if new['fret']==0:self.assertEqual(old,new)
                if new['fret']==12:
                    self.assertGreater(old['observed'][4],.09)
                    self.assertLess(abs(new['observed'][4]),1e-8)
            trial = get_injector(Control()).inject(HandTrial)
            self.assertEqual(trial.compare(before.read_bytes())['verdict'],'refuted')
            with self.assertRaisesRegex(ValueError,'replay mismatch'):
                trial.compare(b'{}')

    def test_geometry(self):
        old = GuitarPhysicsModel(scale=study_scale())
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
        path = Path(__file__).resolve().parents[1]/'examples/instruments/modeler-stiff-guitar.json'
        old = ModelingRequest.parse(path.read_text()).derive({'hypothesis':{'profile':{'pluck_fraction':.1}}})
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
        pickup = SaddlePickup(modeler.guitars.factory.compiler)
        modes = pickup.modes(anchored.hypothesis,note,InstrumentCondition(loss=.1))
        self.assertLess(abs(modes[4].velocity_coefficient),1e-12)

    def test_grid_skips_unreachable_hand(self):
        model = GuitarPhysicsModel(scale=study_scale(),pluck_anchor='saddle')
        adapter = get_injector(PhysicalModelerConfig()).inject(PhysicalModeler).guitars
        entry = SimpleNamespace(pitch=45,voice='string-2',fundamental_hz=110.)
        samples = adapter.factory.render_note(model,entry.pitch,entry.voice)
        _,report = adapter.fit(model,[(entry,samples)],2,lambda:False)
        self.assertGreater(report['rejected_geometry_proposals'],0)
