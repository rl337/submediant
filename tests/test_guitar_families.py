"""Declared string counts, owned voicings and one injected string engine."""
from dataclasses import fields,replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from submediant.component_model import InstrumentFamily,SignalRef,DisplayKind,RATE
from submediant.guitar_strings import StringVoicing,GuitarStringDefinition,GuitarString,voiced_strings
from submediant.equipment_model import (StringedInstrumentDefinition,ElectricGuitarDefinition,BassDefinition,
    CedarBassDefinition,SolidWoodBassDefinition,FourStringCedarBassDefinition,FourStringSolidWoodBassDefinition,
    SixStringCedarElectricDefinition,SixStringSimpleElectricDefinition,GuitarDefinition,EquipmentStudioDefinition,
    MixerDefinition,Endpoint,Connection,decode_device)
from submediant.equipment_dsp import GuitarFactory,GuitarStringFactory,StringGenerators
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.performance_model import MusicalSong,MusicalPart,Note,PerformanceBinding,PartAssignment
from submediant.signal_spool import SpoolOptions

MODELS=(FourStringCedarBassDefinition,FourStringSolidWoodBassDefinition,SixStringSimpleElectricDefinition,SixStringCedarElectricDefinition)


def session_for(definition,notes=None,config=EquipmentStudioConfig):
    if notes is None:
        notes=tuple(Note(f'n{i}',i*1200,1000,s.open_pitch.as_int()+7,.5,s.id) for i,s in enumerate(definition.strings))
    song=MusicalSong('String families',1200*len(definition.strings)+1200,(MusicalPart('part',InstrumentFamily.STRING,notes),))
    studio=EquipmentStudioDefinition('strings',(definition,MixerDefinition('master','Master')),
        (Connection(Endpoint(definition.id,'out'),Endpoint('master','in')),),Endpoint('master','out'))
    return EquipmentStudio(studio,config).session(song,PerformanceBinding((PartAssignment('part',definition.id),)))


class GuitarFamilyTests(unittest.TestCase):
    def test_abstract_families_and_concrete_counts(self):
        for cls in (GuitarString,StringedInstrumentDefinition,ElectricGuitarDefinition,BassDefinition,CedarBassDefinition,SolidWoodBassDefinition):
            with self.subTest(abstract=cls.__name__),self.assertRaises(TypeError): cls()
        for cls in MODELS:
            definition=cls('g',cls.__name__,string_leds=True)
            with self.subTest(model=cls.__name__):
                self.assertEqual(len(definition.strings),definition.string_count)
                strips=[e for e in definition.component.panel.elements if e.kind is DisplayKind.LED_STRIP]
                self.assertEqual(len(strips),definition.string_count)
                self.assertEqual({e.signal for e in strips},{SignalRef(('g','strings',s.id),'out') for s in definition.strings})
                with self.assertRaisesRegex(ValueError,'String count'): replace(definition,strings=definition.strings[:-1])
        class FiveStringCedar(CedarBassDefinition):
            string_count=5
        five=FiveStringCedar('g','Five-string cedar',strings=voiced_strings((23,28,33,38,43),CedarBassDefinition.voicing_template))
        self.assertEqual(five.tuning[0].as_int(),23)
        self.assertEqual(len(session_for(five).render().signals)>0,True)

    def test_flat_compatibility_adapter_has_one_parameter_owner(self):
        definition=GuitarDefinition('g','Legacy',level=.2,pressure_depth_cents=6)
        self.assertNotIn('level',{f.name for f in fields(definition)})
        self.assertNotIn('tuning',{f.name for f in fields(definition)})
        self.assertTrue(all(s.voicing.level==definition.level for s in definition.strings))
        changed=replace(definition,level=.1)
        self.assertTrue(all(s.voicing.level.as_dsp_float()==.1 for s in changed.strings))
        self.assertEqual(definition.level.as_dsp_float(),.2)
        projected=replace(definition,show_components=False)
        self.assertEqual(projected.strings,definition.strings)
        self.assertTrue(all(a.voicing is b.voicing for a,b in zip(projected.strings,definition.strings)))
        with self.assertRaises(ValueError): GuitarDefinition('g','Legacy',tuning=(23,28,33,38,43,48))
        with self.assertRaises(ValueError): GuitarDefinition('g','Legacy',tuning=None)
        positional=GuitarDefinition('g','Legacy','1',.2,2.1,.2,.07,.5,.2,.1,.03,.04,.01,6)
        self.assertEqual(positional.quarter_frequency_level.as_dsp_float(),.01)
        self.assertEqual(positional.pressure_depth_cents.as_dsp_float(),6)

    def test_two_digit_voice_and_strict_count_contract(self):
        class TenString(ElectricGuitarDefinition):
            string_count=10
        definition=TenString('g','Ten strings',strings=voiced_strings(tuple(28+i*3 for i in range(10)),StringVoicing(pressure_depth_cents=9)),show_components=False,string_leds=True)
        note=Note('ten',0,1000,definition.strings[-1].open_pitch.as_int(),.5,'string-10')
        result=session_for(definition,(note,)).render()
        signal=SignalRef(('g','strings','string-10'),'out')
        self.assertTrue(np.any(result.signals[signal]))
        self.assertFalse(np.any(result.signals[SignalRef(('g','strings','string-10','lift'),'residual')]))
        self.assertTrue(all(not np.any(result.signals[SignalRef(('g','strings',f'string-{i}'),'out')]) for i in range(1,10)))
        self.assertIn(signal,{e.signal for e in definition.component.panel.elements})
        class BooleanCount(ElectricGuitarDefinition): string_count=True
        with self.assertRaisesRegex(ValueError,'declared string count'):
            BooleanCount('bad','Bad',strings=definition.strings[:1])

    def test_typed_wire_loading_and_string_records_round_trip(self):
        for cls in MODELS:
            source=cls('g',cls.__name__)
            raw=dict(id='g',label=cls.__name__,kind=source.KIND,strings=[s.to_dict() for s in source.strings])
            with self.subTest(kind=source.KIND):
                self.assertEqual(decode_device(raw),source)
                raw['strings'][0]['voicing']['pressure_depth_cents']=float('nan')
                with self.assertRaises(ValueError): decode_device(raw)
                raw['strings'][0]['voicing']={'unexpected':1}
                with self.assertRaises(ValueError): decode_device(raw)
                if source.pickup_count==1:
                    for setting,value in [('bridgeVolume',1),('bridgeTone',4)]:
                        with self.assertRaisesRegex(ValueError,'bridge path'):
                            decode_device(dict(id='g',label='Bass',kind=source.KIND,**{setting:value}))

    def test_all_models_use_normal_spooled_export_and_reject_missing_voices(self):
        class SmallCache(EquipmentStudioConfig):
            def get_spool_options(self): return SpoolOptions(cache_samples=1023,chunk_samples=509,read_samples=257)
        for cls in MODELS:
            definition=cls('g',cls.__name__)
            with self.subTest(model=cls.__name__),tempfile.TemporaryDirectory() as directory:
                session=session_for(definition,config=SmallCache);batch=session.render()
                with session.export(Path(directory)/'song.wav') as result:
                    self.assertEqual(result.wav,batch.wav)
                    self.assertEqual(set(result.signals),set(batch.signals))
                    self.assertTrue(np.any(result.signals[SignalRef(('g',),'out')][:]))
                bad=Note('bad',0,1000,69,.5,f'string-{definition.string_count+1}')
                with self.assertRaisesRegex(ValueError,'Instrument provides'): session_for(definition,(bad,))

    def test_per_string_voicing_reaches_actual_engine(self):
        source=SixStringSimpleElectricDefinition('g','Simple')
        voice=replace(source.strings[0].voicing,pressure_depth_cents=0)
        strings=tuple(replace(s,voicing=replace(voice,level=.05 if i==0 else .1)) for i,s in enumerate(source.strings))
        definition=replace(source,strings=strings,neck_tone=10)
        notes=tuple(Note(f'n{i}',0,1000,69,.5,f'string-{i+1}') for i in range(2))
        result=session_for(definition,notes).render()
        a=result.signals[SignalRef(('g','strings','string-1','generator'),'out')]
        b=result.signals[SignalRef(('g','strings','string-2','generator'),'out')]
        np.testing.assert_array_equal(a*2,b)
        self.assertFalse(np.any(result.signals[SignalRef(('g','strings','string-3','generator'),'out')]))

    def test_optional_layers_are_procedural_and_skip_inactive_work(self):
        voice=StringVoicing(level=.1,brightness=0,octave_up_level=0,sub_octave_level=0,
            fourth_harmonic_level=0,quarter_frequency_level=0,pressure_depth_cents=0)
        string=GuitarStringDefinition('string-1',45,voice)
        note=Note('a',0,RATE,57,.5,'string-1',finger_lift=False)
        original=np.sin
        with patch('submediant.equipment_dsp.np.sin',wraps=original) as sine:
            baseline=StringGenerators(string).render((note,),RATE)
            self.assertEqual(sine.call_count,1)
        layered=StringGenerators(replace(string,voicing=replace(voice,fourth_harmonic_level=.045,quarter_frequency_level=.02))).render((note,),RATE)
        offset=np.arange(RATE,dtype=float);phase=2*np.pi*np.concatenate(([0.],np.cumsum(np.full(RATE-1,220.))))/RATE
        envelope=.1*.5*np.minimum(1,(offset+1)/100)*np.exp(-offset/(RATE*2.5))
        expected=envelope*(.045*np.sin(phase*4)+.02*np.sin(phase*.25))
        np.testing.assert_allclose(layered-baseline,expected,atol=2e-17,rtol=1e-10)

    def test_simple_family_is_darker_with_more_pressure_and_lift_noise(self):
        cedar=FourStringCedarBassDefinition('g','Cedar');simple=FourStringSolidWoodBassDefinition('g','Solid')
        a,b=cedar.strings[0].voicing,simple.strings[0].voicing
        self.assertGreater(a.fourth_harmonic_level.as_dsp_float(),0)
        self.assertGreater(a.quarter_frequency_level.as_dsp_float(),0)
        self.assertEqual(b.fourth_harmonic_level.as_dsp_float(),0)
        self.assertEqual(b.quarter_frequency_level.as_dsp_float(),0)
        self.assertGreater(b.pressure_depth_cents.as_dsp_float(),a.pressure_depth_cents.as_dsp_float())
        self.assertGreater(b.lift_level.as_dsp_float(),a.lift_level.as_dsp_float())
        note=Note('a',0,2400,55,.5,'string-1')
        def output(d): return GuitarFactory(GuitarStringFactory()).create(d).process((note,),{},12000).outputs['out']
        self.assertFalse(np.array_equal(output(simple),output(replace(simple,neck_tone=10))))
        self.assertFalse(np.any(output(replace(simple,neck_volume=0))))
        for change in (dict(bridge_volume=1),dict(bridge_tone=4)):
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'bridge path'): replace(simple,**change)

    def test_injected_string_factory_is_used_and_identified(self):
        class QuietStrings(GuitarStringFactory):
            implementation_id='test.quieter-strings-v1'
            calls=0
            def create(self,definition,component):
                self.calls+=1
                return super().create(replace(definition,voicing=replace(definition.voicing,level=definition.voicing.level.as_dsp_float()/2)),component)
        class QuietConfig(EquipmentStudioConfig):
            def get_guitar_string_factory_class(self): return QuietStrings
        definition=FourStringSolidWoodBassDefinition('g','Bass')
        baseline=session_for(definition).render();session=session_for(definition,config=QuietConfig);quiet=session.render()
        self.assertEqual(session.renderer.factories.guitar.strings.calls,4)
        self.assertNotEqual(baseline.render_id,quiet.render_id)
        self.assertNotEqual(baseline.wav,quiet.wav)
        self.assertEqual(quiet.wav,session.render().wav)
