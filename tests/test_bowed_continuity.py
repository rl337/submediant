"""A vibrating string glides on one carrier and carries drive across bow reversals."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import unittest
import numpy as np
from scipy.signal import hilbert
from submediant.bowed_continuity import ContinuousBowedOptions,ContinuousHarmonicSource,ContinuousBowedConfig
from submediant.bowed_dsp import HarmonicStringSource
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote,BowTechnique,BowStyle,BowDirection,BowedPerformer,BowedInterpretationOptions
from submediant.bowed_plan import Vibrato
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.bowed_controls import ContactDriveCurve
from submediant.performance_model import BendPoint
from submediant.phrase_directions import BeatClock
from submediant.audio_component import BlockOptions,AudioBlock

D=CelloDefinition('c','Cello',body_gain=0,bite=0)
def note(id,start,duration,pitch,**kw):
    return BowedNote(id,start,duration,pitch,kw.pop('velocity',.6),'m',bends=kw.pop('bends',()),bow=BowTechnique(string='string-4',stroke=kw.pop('stroke','shared'),style=kw.pop('style',BowStyle.SLUR),direction=kw.pop('direction',BowDirection.DOWN),vibrato=Vibrato(0),amplitude=BowAmplitudeShape.flat(),contact_curve=ContactDriveCurve.constant(0),**kw))
def resolve(notes):return BowedPerformer(BowedInterpretationOptions()).resolve(D,notes,(),BeatClock(120))
def render(cls,notes,frames,size=257,options=None):
    source=cls(D,D.strings[3],options or ContinuousBowedOptions()) if issubclass(cls,ContinuousHarmonicSource) else cls(D,D.strings[3])
    return np.concatenate([b.outputs['out'] for b in source.audio_blocks(notes,{},frames,BlockOptions(size))])
class FundamentalLegacy(HarmonicStringSource):
    def weights(self,n):return np.array([1.]),np.array([1.])
class FundamentalContinuous(ContinuousHarmonicSource):
    def weights(self,n):return np.array([1.]),np.array([1.])

class BowedContinuityTests(unittest.TestCase):
    def test_large_interval_no_two_carrier_amplitude_hole(self):
        for target in (71,73,76):
            notes=resolve((note('a',0,9600,69),note('b',9600,9600,target)))
            old=np.abs(hilbert(render(FundamentalLegacy,notes,19200)));new=np.abs(hilbert(render(FundamentalContinuous,notes,19200)))
            ratio=float(np.min(new[9600:10800])/np.median(new[8000:9400]));self.assertGreater(ratio,.8,(target,ratio))
            if target==76:self.assertLess(float(np.min(old[9600:9816])/np.median(old[8000:9400])),.3)
    def test_bow_reversal_carries_frequency_and_coefficients_then_honors_dynamics(self):
        notes=resolve((note('a',0,2400,69,stroke='down'),note('b',2400,2400,76,stroke='up',direction=BowDirection.UP,velocity=.25)))
        source=FundamentalContinuous(D,D.strings[3],ContinuousBowedOptions());state=source.block_state(notes,4800)
        try:
            source.process_block(notes,{},AudioBlock(0,2400,4800),state);frequency=state.frequency;coeff=state.coefficients.copy()
            source.process_block(notes,{},AudioBlock(2400,1,4800),state)
            self.assertEqual(state.frequency,frequency);np.testing.assert_array_equal(state.coefficients,coeff)
            source.process_block(notes,{},AudioBlock(2401,2399,4800),state)
            self.assertEqual(state.frequency,440*2**((76-69)/12));self.assertLess(state.coefficients[0],coeff[0])
        finally:source.release_block_state(state)
    def test_rapid_glides_bends_and_partition_invariance(self):
        notes=resolve((note('a',0,1300,69),note('b',1300,137,73,bends=(BendPoint(0,.2),BendPoint(136,.4))),note('c',1437,1700,76,bends=(BendPoint(0,-.1),BendPoint(1600,.1)))))
        expected=render(ContinuousHarmonicSource,notes,3400,3400)
        for size in (1,127,2048):np.testing.assert_array_equal(render(ContinuousHarmonicSource,notes,3400,size),expected)
        self.assertTrue(np.isfinite(expected).all())
    def test_real_rest_is_silent_and_no_glide_into_a_fresh_attack(self):
        notes=resolve((note('a',0,1200,69),note('b',2400,1200,76,stroke='second')))
        x=render(ContinuousHarmonicSource,notes,3800);self.assertFalse(np.any(x[1200:2400]));self.assertEqual(x[2400],0)
    def test_selected_factory_reaches_normal_spooled_export(self):
        from submediant.performance_model import MusicalSong,MusicalPart,PerformanceBinding
        from submediant.component_model import InstrumentFamily
        from submediant.equipment_model import EquipmentStudioDefinition
        from submediant.equipment_studio import EquipmentStudio
        from submediant.phrase_directions import PerformanceMode
        import tempfile
        root=Path(__file__).resolve().parents[1]
        source=(note('a',0,2400,69),note('b',2400,2400,76))
        song=MusicalSong('Continuous bow',4800,(MusicalPart('cello',InstrumentFamily.STRING,source),))
        studio=EquipmentStudioDefinition.load(root/'studios/cello-room.equipment.json');binding=PerformanceBinding.load(root/'examples/performance/grain-and-ember.binding.json')
        old=EquipmentStudio(studio).session(song,binding).render()
        session=EquipmentStudio(studio,ContinuousBowedConfig).session(song,binding)
        expected=session.render();self.assertNotEqual(old.wav,expected.wav);self.assertNotEqual(old.render_id,expected.render_id)
        class Tiny(ContinuousBowedConfig):
            def get_block_options(self):return BlockOptions(17)
        with tempfile.TemporaryDirectory() as directory:
            with EquipmentStudio(studio,Tiny).session(song,binding).export(Path(directory)/'audio.wav') as result:self.assertEqual(expected.wav,result.wav)

    def test_low_cello_retains_all_65_supported_partials(self):
        authored=replace(note('low',0,1400,36),bow=replace(note('x',0,1,36).bow,string='string-1'))
        notes=resolve((authored,));source=ContinuousHarmonicSource(D,D.strings[0],ContinuousBowedOptions())
        self.assertEqual(len(source.weights(notes[0])[0]),65)
        x=np.concatenate([r.outputs['out'] for r in source.audio_blocks(notes,{},1600,BlockOptions(17))])
        self.assertTrue(np.isfinite(x).all());self.assertGreater(float(np.max(abs(x))),.01)

    def test_crossing_keeps_independent_string_frequency_and_partitions(self):
        a=note('a',0,1200,69)
        b=replace(note('b',1200,1200,64),bow=replace(a.bow,string='string-3'))
        notes=resolve((a,b));self.assertIsNotNone(notes[1].crossing_from)
        source=ContinuousHarmonicSource(D,D.strings[2],ContinuousBowedOptions());state=source.block_state(notes,2400)
        try:
            source.process_block(notes,{},AudioBlock(1200,1,2400),state)
            self.assertEqual(state.frequency,440*2**((64-69)/12));self.assertEqual(state.glide_frames,0)
        finally:source.release_block_state(state)
        def mixed(size):
            arrays=[]
            for string in D.strings:
                c=ContinuousHarmonicSource(D,string,ContinuousBowedOptions())
                arrays.append(np.concatenate([r.outputs['out'] for r in c.audio_blocks(notes,{},2700,BlockOptions(size))]))
            return sum(arrays)
        np.testing.assert_array_equal(mixed(17),mixed(257))

    def test_policy_validation_and_options_identity(self):
        for kwargs in (dict(portamento_frames=-1),dict(coefficient_morph_frames=0),dict(glide_fraction=1)):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):ContinuousBowedOptions(**kwargs)
        from submediant.bowed_continuity import ContinuousHarmonicSourceFactory
        self.assertNotEqual(ContinuousHarmonicSourceFactory(ContinuousBowedOptions()).implementation_id,ContinuousHarmonicSourceFactory(ContinuousBowedOptions(portamento_frames=600)).implementation_id)

if __name__=='__main__':unittest.main()
