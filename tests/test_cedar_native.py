"""Accepted Cedar promotion, archived sound pins, native block observations."""
import unittest
from dataclasses import replace
from pathlib import Path
import tempfile
import numpy as np
from submediant.cedar_native import PhysicalCedarFactory,CedarExecutionOptions,release_data,availability
from submediant.equipment_dsp import CedarFactory
from submediant.equipment_studio import EquipmentStudioConfig,EquipmentStudio
from submediant.equipment_model import SixStringCedarElectricDefinition,EquipmentStudioDefinition,decode_device,MixerDefinition,Connection,Endpoint
from submediant.performance_model import Note,BendPoint,MusicalPart,MusicalSong,PerformanceBinding,PartAssignment
from submediant.component_model import InstrumentFamily,SignalRef
from submediant.audio_component import BlockOptions
from submediant.instrument_candidate import InstrumentCandidate,CandidateFactory,CandidateConfig

class CedarNativeTests(unittest.TestCase):
    def factory(self):
        from submediant.guitar_candidate import GuitarPhysicsCompiler,GuitarCandidateOptions
        from submediant.string_handling import StringHandlingRenderer
        from submediant.sympathetic_resonance import SympatheticResonance,ResonanceOptions
        return PhysicalCedarFactory(GuitarPhysicsCompiler(),GuitarCandidateOptions(),StringHandlingRenderer(),SympatheticResonance(ResonanceOptions()),CedarExecutionOptions())
    def test_native_default_and_strict_migration(self):
        d=decode_device(dict(id='g',label='Cedar',kind='cedar-electric-guitar'))
        self.assertIsInstance(d,SixStringCedarElectricDefinition)
        with self.assertRaisesRegex(ValueError,'obsolete'):decode_device(dict(id='g',label='Cedar',kind='cedar-electric-guitar',neckTone=4))
        self.assertEqual(len([e for e in d.component.panel.elements if e.id.startswith('string_')]),6)
    def test_blocks_and_expression(self):
        d=SixStringCedarElectricDefinition('g','Cedar');c=self.factory().create(d)
        notes=(Note('a',0,700,45,.6,'string-1',bends=(BendPoint(600,1),)),Note('b',700,1000,49,.6,'string-1',slide_from='a'),Note('open',1800,400,40,.4,'string-1'))
        frames=2200+d.tail_frames
        whole=c.process(notes,{},frames)
        for size in (257,1024):
            blocks=list(c.audio_blocks(notes,{},frames,BlockOptions(size)))
            for name in whole.outputs:np.testing.assert_array_equal(whole.outputs[name],np.concatenate([b.outputs[name] for b in blocks]))
        self.assertGreater(np.max(abs(whole.outputs['out'])),0)
    def test_native_session_and_spool(self):
        d=SixStringCedarElectricDefinition('g','Cedar');notes=(Note('n',0,1000,45,.5,'string-1'),)
        song=MusicalSong('Cedar',1200,(MusicalPart('part',InstrumentFamily.STRING,notes),))
        studio=EquipmentStudioDefinition('cedar',(d,MixerDefinition('mix','Master')),(Connection(Endpoint('g','out'),Endpoint('mix','in')),),Endpoint('mix','out'))
        binding=PerformanceBinding((PartAssignment('part','g'),))
        expected=EquipmentStudio(studio).session(song,binding).render()
        class Small(EquipmentStudioConfig):
            def get_block_options(self):return BlockOptions(257)
        with tempfile.TemporaryDirectory() as directory:
            with EquipmentStudio(studio,Small).session(song,binding).export(Path(directory)/'cedar.wav') as actual:
                self.assertEqual(actual.wav,expected.wav)
        self.assertGreater(np.max(abs(expected.signals[SignalRef(('g',),'string-1')])),0)
    def test_discrete_phase_matches_independent_sample_sum(self):
        from submediant.cedar_native import pitch_phase
        xp=[0,47,120,133];yp=[45,49,46,48]
        offsets=np.arange(200)
        hz,phase=pitch_phase((xp,yp),offsets)
        reference=440*2**((np.interp(offsets,xp,yp)-69)/12)
        np.testing.assert_allclose(hz,reference,atol=1e-12,rtol=0)
        expected=2*np.pi/24000*np.r_[0,np.cumsum(reference[:-1])]
        np.testing.assert_allclose(phase,expected,atol=2e-14,rtol=0)
    def test_short_chain_keeps_excitation_and_terminal_release(self):
        d=SixStringCedarElectricDefinition('g','Cedar');c=self.factory().create(d)
        notes=(Note('a',0,100,45,.5,'string-1'),Note('b',100,2,49,.1,'string-1',slide_from='a'),Note('c',102,150,47,.9,'string-1',slide_from='b',bends=(BendPoint(100,1),)))
        state=c.bank.block_state(notes,3000)
        self.assertEqual([length for n,modes,length in state['entries']][:2],[100,2])
        self.assertEqual(state['expression']['c']['age'],102)
        self.assertEqual(state['expression']['c']['velocity'],.5)
        self.assertEqual(state['expression']['b']['phase_end'],state['expression']['c']['phase0'])
        self.assertFalse(any(e.kind in ('contact','open-rattle') and e.start in (100,102) for e in state['handling_events']))
        c.bank.release_block_state(state)
        # A physical Cedar has no legacy independent lift residual.
        n=Note('n',0,100,45,.3,'string-1')
        a=c.process((n,),{},100+d.tail_frames).outputs['out']
        b=c.process((replace(n,finger_lift=False),),{},100+d.tail_frames).outputs['out']
        np.testing.assert_array_equal(a,b)
    def test_availability_omits_too_short_open_interval(self):
        d=SixStringCedarElectricDefinition('g','Cedar');c=self.factory().create(d)
        notes=(Note('a',0,100,40,.5,'string-1'),Note('b',100,100,45,.5,'string-1'))
        self.assertEqual(availability(notes,c.profile),())
        later=(notes[0],replace(notes[1],start_frame=1000))
        controls=availability(later,c.profile)
        self.assertEqual([(v.frame,v.open) for v in controls],[(0,True),(760,False)])

    def test_loud_chord(self):
        d=SixStringCedarElectricDefinition('g','Cedar')
        notes=tuple(Note(f'n{i}',0,2400,p,1,f'string-{i}') for i,p in enumerate(d.tuning,1))
        with self.assertRaisesRegex(ValueError,'headroom'):self.factory().create(replace(d,level=1)).process(notes,{},2400+d.tail_frames)
        result=self.factory().create(replace(d,level=.5)).process(notes,{},2400+d.tail_frames)
        self.assertLess(np.max(abs(result.outputs['out'])),1)

if __name__=='__main__':unittest.main()
