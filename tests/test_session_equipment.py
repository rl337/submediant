"""Bound DSP values, inherited hardware skins and real mixer channel signals."""
from dataclasses import replace
from pathlib import Path
import tempfile,unittest
import numpy as np
from submediant.component_model import *
from submediant import guitar_parameters as gp
from submediant.equipment_parameters import GAIN
from submediant.parameter_bindings import *
from submediant.equipment_model import *
from submediant.equipment_binding_resolution import resolve_equipment
from submediant.equipment_dsp import AmplifierFactory,MixerFactory,GuitarFactory
from submediant.equipment_studio import EquipmentStudioConfig
from submediant.session_equipment import *
from submediant.skin_model import AMP,BASS,MIXER,LED_CITY,ATOMCORE,GUITAR
from submediant.performance_model import StrummedChord,StringPitch,StrumDirection
from test_guitar_families import session_for

class SessionEquipmentTests(unittest.TestCase):
    def test_bound_value_reaches_factory_and_visible_alias(self):
        baseline=SixStringSimpleElectricDefinition('g','Guitar')
        binding=ParameterBinding(ParameterTarget('strings','s1-level'),baseline.strings[0].voicing.level.spec.from_dsp(.08),ParameterExposure('pluck','Pluck'))
        definition=replace(baseline,show_components=False,parameter_bindings=(binding,))
        class Capture(GuitarFactory):
            implementation_id='test.bound-parameter-receipt-v1'
            received=None
            def create(self,d):
                type(self).received=d.strings[0].voicing.level.as_dsp_float();return super().create(d)
        class Config(EquipmentStudioConfig):
            def get_guitar_factory_class(self): return Capture
        result=session_for(definition,config=Config).render()
        self.assertEqual(Capture.received,.08)
        placement=next(p for p in result.layout.placements if p.id.element=='pluck')
        self.assertEqual(placement.element.numeric.value.as_dsp_float(),.08)
        expected=replace(baseline,strings=tuple(replace(s,voicing=replace(s.voicing,level=.08)) if i==0 else s for i,s in enumerate(baseline.strings)))
        self.assertEqual(result.wav,session_for(expected).render().wav)
    def test_parent_selects_power_without_changing_audio(self):
        d=FourStringSolidWoodBassDefinition('g','Bass',show_components=False)
        only=DisplayElement('one','First string',DisplayKind.LED_STRIP,signal=SignalRef(('g','strings','string-1'),'out'))
        a=session_for(d).render();b=session_for(replace(d,power_displays=(only,))).render()
        self.assertEqual(a.wav,b.wav)
        self.assertEqual([p.element.signal for p in b.layout.placements if p.id.path[0]=='g' and p.element.signal],[only.signal])
    def test_family_skin_precedence_and_concrete_amp_filters(self):
        for cls in (GuitarAmplifierDefinition,BassAmplifierDefinition):
            d=cls('a','Amp');self.assertEqual(d.resolved_skin(LED_CITY),AMP)
            self.assertEqual(replace(d,skin=LED_CITY).resolved_skin(ATOMCORE),LED_CITY)
            effective=resolve_equipment(d,ParameterResolver())
            controls=[e.id for e in effective.component.panel.elements if e.numeric]
            self.assertEqual(set(controls),{'gain','drive'})
            with self.assertRaises(ValueError): replace(d,low_cut_hz=40)
        self.assertEqual(FourStringSolidWoodBassDefinition('b','Bass').resolved_skin(ATOMCORE),BASS)
        self.assertEqual(FourStringCedarBassDefinition('b','Bass').resolved_skin(LED_CITY),GUITAR)
        t=np.arange(24000)/24000;source=np.sin(2*np.pi*40*t)*.1
        def amplitude(cls):
            d=resolve_equipment(cls('a','Amp'),ParameterResolver());return np.sqrt(np.mean(AmplifierFactory().create(d).process((),{'in':source},len(source)).outputs['out'][1000:]**2))
        self.assertGreater(amplitude(BassAmplifierDefinition),amplitude(GuitarAmplifierDefinition))
    def test_mixer_channels_and_faders_are_real(self):
        d=ChannelMixerDefinition('mix','Mixer',channels=(MixerChannel('left','Lead',gain=.5),MixerChannel('right','Bass',gain=.25)),gain=.8)
        d=resolve_equipment(d,ParameterResolver());self.assertEqual(d.resolved_skin(ATOMCORE),MIXER)
        a=np.linspace(-.2,.2,2400);b=np.sin(np.arange(2400)*.2)*.1
        result=MixerFactory().create(d).process((),{'left':a,'right':b},2400)
        np.testing.assert_array_equal(result.outputs['out'],(a*.5+b*.25)*.8)
        self.assertFalse(np.array_equal(result.internal[SignalRef(('mix','left'),'out')],result.internal[SignalRef(('mix','right'),'out')]))
    def test_console_input_db_is_a_real_gain_stage(self):
        source=np.sin(np.arange(2400)*.1)*.01
        d=ChannelMixerDefinition('mix','Mix',channels=(MixerChannel('hat','Hat',input_db=24),),gain=1)
        effective=resolve_equipment(d,ParameterResolver())
        result=MixerFactory().create(effective).process((),{'hat':source},2400)
        np.testing.assert_array_equal(result.outputs['out'],source*10**(24/20))
        self.assertTrue(any(c.address.id=='input_db' and c.value.as_dsp_float()==24 for c in effective.parameter_projection.resolved.controls))
        with self.assertRaises(ValueError): MixerChannel('bad','Bad',input_db=24.1)

    def test_strum_direction_is_authored_and_overlap_is_rejected(self):
        pitches=tuple(StringPitch(f'string-{i}',40+i*5) for i in range(1,5))
        chord=StrummedChord('c',0,2400,.5,StrumDirection.DOWN,240,pitches)
        down=chord.expand();up=replace(chord,direction=StrumDirection.UP).expand()
        self.assertEqual(down[0].voice,'string-1');self.assertEqual(up[0].voice,'string-4')
        self.assertTrue(all(n.end_frame==2400 for n in (*down,*up)))
        with self.assertRaises(ValueError): replace(chord,spread_frames=2400)
    def test_hidden_and_renamed_pickup_controls_do_not_leak(self):
        for exposure in (None,ParameterExposure('volume','Volume')):
            d=SixStringSimpleElectricDefinition('g','Guitar',show_components=False,parameter_bindings=(ParameterBinding(ParameterTarget('neck','volume'),gp.PICKUP.bind(3),exposure),))
            effective=resolve_equipment(d,ParameterResolver())
            controls={e.id for e in effective.component.panel.elements if e.numeric}
            self.assertNotIn('neck_volume',controls)
            self.assertEqual('volume' in controls,exposure is not None)
    def test_unsupported_binding_owner_is_rejected(self):
        d=AmplifierDefinition('amp','Amp',parameter_bindings=(ParameterBinding(ParameterTarget('missing','gain'),GAIN.from_dsp(.5)),))
        for powers in (None,()):
            with self.assertRaisesRegex(ValueError,'publish parameters'): resolve_equipment(replace(d,power_displays=powers),ParameterResolver())
