"""Native Cedar parity and independent normalized magnetic-pickup mathematics."""
from dataclasses import replace
import math
import tempfile
from pathlib import Path
import unittest
import numpy as np
from pyiv import get_injector
from submediant.guitar_candidate import (CedarGuitarModel,GuitarPhysicsModel,GuitarPhysicsCompiler,GuitarPhysicsBank,GuitarCandidateFactory,GuitarCandidateOptions)
from submediant.instrument_candidate import CandidateConfig,CandidateFactory,InstrumentCandidate
from submediant.physical_modeler import ModelingRequest,PhysicalModeler,PhysicalModelerConfig
from submediant.performance_model import Note
from submediant.audio_component import AudioBlock,BlockOptions
from submediant.equipment_model import GuitarDefinition,RICH_CEDAR_VOICING
from submediant.guitar_strings import voiced_strings
from submediant.equipment_dsp import GuitarFactory,GuitarStringFactory


class GuitarCandidateTests(unittest.TestCase):
    def test_seed_preserves_native_cedar_exactly(self):
        model=CedarGuitarModel.seed();native=GuitarDefinition('cedar','Cedar',strings=voiced_strings((40,45,50,55,59,64),RICH_CEDAR_VOICING))
        self.assertEqual(model.definition('cedar','Cedar'),native)
        factory=get_injector(CandidateConfig()).inject(GuitarCandidateFactory)
        notes=(Note('open',0,4000,40,.6,'string-1'),Note('fretted',5000,5000,47,.6,'string-2'))
        a=GuitarFactory(GuitarStringFactory()).create(native).process(notes,{},20000)
        b=factory.create(model).process(notes,{},20000)
        np.testing.assert_array_equal(a.outputs['out'],b.outputs['out'])
        self.assertEqual(model,CedarGuitarModel.parse(model.payload()))
    def test_velocity_derivative_and_aperture_independently(self):
        model=GuitarPhysicsModel();compiler=GuitarPhysicsCompiler()
        t=.003;eps=1e-8;p=model.pluck_fraction;q=model.pickup_fraction;w=model.pickup_width
        fundamental_omega=2*math.pi*440*2**((40-69)/12)
        for index in (0,2,6):
            m=compiler.modes(model,40)[index];n=index+1;omega=2*math.pi*m.frequency_hz
            def displacement(age):
                a=2*math.sin(n*math.pi*p)/(math.pi**2*n*n*p*(1-p))
                average=(math.cos(n*math.pi*(q-w/2))-math.cos(n*math.pi*(q+w/2)))/(n*math.pi*w)
                return a*average*math.exp(-m.gamma*age)*(math.cos(omega*age)+m.gamma/omega*math.sin(omega*age))
            expected=(displacement(t+eps)-displacement(t-eps))/(2*eps)/fundamental_omega*model.output_scale
            actual=m.velocity_coefficient*math.exp(-m.gamma*t)*math.sin(omega*t)
            self.assertAlmostEqual(actual,expected,places=10)
        self.assertEqual(compiler.modes(model,64)[0].frequency_hz,440*2**((64-69)/12))
        self.assertLessEqual(sum(abs(compiler.electrical_kernel(model))),1)
        with self.assertRaises(ValueError):GuitarPhysicsModel(pickup_fraction=.03,pickup_width=.08)
        self.assertTrue(all(mode.frequency_hz<11760 for mode in compiler.modes(model,88)))
    def test_blocks_retrigger_full_tails_and_rejections(self):
        model=GuitarPhysicsModel();bank=GuitarPhysicsBank(model,GuitarPhysicsCompiler(),GuitarCandidateOptions())
        notes=(Note('a',0,2000,40,.6,'string-1'),Note('b',2100,2000,40,.6,'string-1'),Note('c',500,4000,64,.6,'string-6'))
        frames=4500+model.release_frames+127;a=bank.process(notes,{},frames).outputs['out']
        b=np.concatenate([block.outputs['out'] for block in bank.audio_blocks(notes,{},frames,BlockOptions(257))])
        np.testing.assert_array_equal(a,b)
        before=bank.process(notes[:1],{},frames).outputs['out'];np.testing.assert_array_equal(a[:500],before[:500])
        with self.assertRaises(ValueError):bank.process(notes,{},frames-1)
        with self.assertRaises(ValueError):bank.process((replace(notes[0],voice='string-7'),),{},frames)
        tiny=GuitarPhysicsBank(model,GuitarPhysicsCompiler(),GuitarCandidateOptions(max_work=1))
        with self.assertRaises(ValueError):tiny.process(notes,{},frames)
    def test_modeler_variants_reload_and_calibration_prefix(self):
        modeler=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        for model in (CedarGuitarModel.seed(),GuitarPhysicsModel()):
            request=ModelingRequest('guitar','Guitar hypothesis',model,'Unknown dimensions','none','identity',40)
            candidate,report=modeler.run(request)
            self.assertEqual(candidate,InstrumentCandidate.parse(candidate.to_json()))
            note=Note('reference',0,48000,52,1,'string-3')
            full=modeler.factory.create_audio_component(candidate).process((note,),{},60000).outputs['out']
            prefix=modeler.guitars.factory.render_note(model,52,'string-3')
            np.testing.assert_array_equal(prefix,full[:21600])
            if isinstance(model,GuitarPhysicsModel):
                with self.assertRaises(ValueError):modeler.factory.create_equipment_definition(candidate,'g','G')
            else:self.assertIsInstance(modeler.factory.create_equipment_definition(candidate,'g','G'),GuitarDefinition)
            changed=request.derive({'hypothesis':{'profile':{'qualification':'Independent derived hypothesis'}}})
            self.assertNotEqual(changed.identity,request.identity)

    def test_grid_moves_quantized_controls_and_counts_budget(self):
        from types import SimpleNamespace
        from submediant.guitar_modeling import GuitarModelingAdapter
        class Factory:
            calls=0
            def render_note(self,model,pitch,voice):
                self.calls+=1
                return np.array([model.voicing.decay_seconds.as_dsp_float()])
        class Features:
            def measure(self,samples,f0):return {'vector':samples}
        factory=Factory();adapter=GuitarModelingAdapter(factory,Features(),None)
        entry=SimpleNamespace(pitch=40,voice='string-1',fundamental_hz=82.4)
        selected,report=adapter.fit(CedarGuitarModel.seed(),[(entry,np.array([.1]))],2,lambda:False)
        self.assertEqual(report['actual_candidate_evaluations'],2)
        self.assertEqual(report['actual_render_calls'],factory.calls)
        self.assertEqual(factory.calls,3)
        self.assertLess(report['selected_training_loss'],report['baseline_loss'])
        self.assertEqual(selected.voicing.decay_seconds.as_dsp_float(),.1)
        with self.assertRaises(InterruptedError):adapter.fit(CedarGuitarModel.seed(),[(entry,np.array([.1]))],2,lambda:True)

    def test_fresh_process_guitar_playback_without_research(self):
        import subprocess,sys
        modeler=get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)
        for model in (CedarGuitarModel.seed(),GuitarPhysicsModel()):
            candidate,_=modeler.run(ModelingRequest('guitar','Guitar',model,'Unknown dimensions','none','identity',40))
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'candidate.json';path.write_text(candidate.to_json())
                result=subprocess.check_output([sys.executable,str(Path(__file__).with_name('runtime_instrument_candidate_probe.py')),str(path)],text=True)
                self.assertRegex(result.strip(),r'^[0-9a-f]{64}$')


if __name__=='__main__':unittest.main()
