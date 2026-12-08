from submediant.equipment_pack_artwork import EquipmentPackArtwork
"""One mono-sized widget, two independent real stereo observations."""
import unittest
from dataclasses import replace
import numpy as np
from submediant.component_model import StereoLevelDisplay,SignalRef,DisplayElement,DisplayKind,DisplayOrientation,Presentation,identity
from submediant.stereo_levels import stereo_level_reading
from submediant.equipment_skins import MixerSkin


class StereoLevelWidgetTests(unittest.TestCase):
    def widget(self):return StereoLevelDisplay('level','L/R',signal=SignalRef(('mix',),'left'),right_signal=SignalRef(('mix',),'right'))
    def test_signal_contract_and_legacy_canonical_shape(self):
        widget=self.widget()
        self.assertEqual(widget.signal_refs,(widget.signal,widget.right_signal))
        self.assertIs(widget.kind,DisplayKind.STEREO_LEVEL)
        for right in (None,widget.signal,'right'):
            with self.subTest(right=right),self.assertRaises(ValueError):replace(widget,right_signal=right)
        from submediant.component_model import canonical
        legacy=DisplayElement('level','Level',DisplayKind.LED_STRIP,signal=widget.signal)
        self.assertNotIn('right_signal',canonical(legacy))
        self.assertNotEqual(identity(widget),identity(replace(widget,right_signal=SignalRef(('mix',),'other'))))
    def test_independent_levels_shared_scale_and_equal_mono_width(self):
        skin=MixerSkin(EquipmentPackArtwork());widget=self.widget()
        mono=DisplayElement('mono','M',DisplayKind.LED_STRIP,signal=widget.signal,orientation=DisplayOrientation.VERTICAL)
        for hardware in (False,True):
            self.assertEqual(skin.measure(widget,Presentation.STANDARD,hardware=hardware)[0],skin.measure(mono,Presentation.STANDARD,hardware=hardware)[0])
        tone=np.full(128,.1);zero=np.zeros(128)
        for left,right,expected in ((tone,zero,(.1,0)),(zero,tone,(0,.1)),(tone,tone,(.1,.1))):
            with self.subTest(expected=expected):np.testing.assert_allclose(stereo_level_reading(left,right).rms,expected)
        with self.assertRaises(ValueError):stereo_level_reading(tone,zero[:-1])
    def test_actual_paint_lights_only_the_driven_side(self):
        from PIL import Image
        from submediant.skin_model import MIXER
        from submediant.performance_layout import DisplayPlacement,DisplayId,Rect
        skin=MixerSkin(EquipmentPackArtwork());widget=self.widget();p=DisplayPlacement(DisplayId(('mix',),'level'),'Stereo',widget,Rect(0,0,48,188),Presentation.STANDARD,hardware=True)
        for left,right,expected in ((.1,0,(True,False)),(0,.1,(False,True)),(.1,.1,(True,True))):
            with self.subTest(expected=expected):
                im=Image.new('RGB',(48,188));skin.stereo_levels(im,MIXER,p,np.full(128,left),np.full(128,right))
                rgb=np.asarray(im).astype(int);active=(rgb[:,:,1]>rgb[:,:,0]+30)&(rgb[:,:,1]>80)
                self.assertEqual((bool(active[:,:24].any()),bool(active[:,24:].any())),expected)

    def test_three_digit_slider_sign_decimal_and_long_label_fit(self):
        from PIL import Image,ImageChops
        from submediant.component_model import NumericDisplay,NumericControlKind
        from submediant.ranged_values import FixedRange
        from submediant.performance_layout import DisplayPlacement,DisplayId,Rect
        from submediant.skin_model import MIXER
        skin=MixerSkin(EquipmentPackArtwork())
        for value in (-2.,-.01,0.,2.):
            for label in ('Gain','Master Right','A very long descriptive slider label'):
                with self.subTest(value=value,label=label):
                    n=NumericDisplay(FixedRange(-2,2,2,3,'dB').bind(value),NumericControlKind.SLIDER)
                    element=DisplayElement('slider',label,DisplayKind.SETTING,value=n.text,numeric=n)
                    w,h=skin.hardware_minimum_size(element);self.assertEqual(w,76)
                    p=DisplayPlacement(DisplayId(('mix',),'slider'),'Control',element,Rect(10,10,w,h),hardware=True)
                    im=Image.new('RGB',(w+20,h+20),'#ac12bb');skin.hardware_element(im,MIXER,p)
                    bounds=ImageChops.difference(im,Image.new('RGB',im.size,'#ac12bb')).getbbox()
                    self.assertTrue(bounds[0]>=10 and bounds[1]>=10 and bounds[2]<=10+w and bounds[3]<=10+h,bounds)

    def test_dual_text_values_and_missing_right_preflight(self):
        from submediant.text_flow import flow_tokens,TextRole
        from submediant.component_model import ComponentDefinition,ComponentPanel
        component=ComponentDefinition('mix','Mixer',(),panel=ComponentPanel('Mixer',(self.widget(),)))
        values=[t.observation_ref for t in flow_tokens(component,('mix',),Presentation.TINY) if t.role is TextRole.VALUE]
        self.assertEqual(values,list(self.widget().signal_refs))
        from test_recording_stereo import recording_definition,recording_session
        definition=recording_definition()
        bad=replace(self.widget(),right_signal=SignalRef(('mix',),'missing'))
        definition=replace(definition,devices=tuple(replace(d,power_displays=(bad,)) if d.id=='mix' else d for d in definition.devices))
        with self.assertRaisesRegex(ValueError,'Unresolved declared panel signal'):recording_session(definition)

    def test_compound_compact_and_projection_keep_actual_pair(self):
        from test_recording_stereo import recording_definition,recording_session
        from submediant.equipment_model import EquipmentLayoutStyle
        from submediant.skin_model import MIXER
        definition=replace(recording_definition(),layout_style=EquipmentLayoutStyle.COMPOUND)
        session=recording_session(definition);result=session.render()
        board=session.video.boards.create(result,'Stereo',result.plan.effective_studio,None,result.plan.effective_studio.skin)
        board.frame(0,24)
        self.assertTrue(any(isinstance(p.element,StereoLevelDisplay) for p in result.layout.placements))
        # Explicit parent selection preserves the subtype and right endpoint.
        custom=replace(definition,devices=tuple(replace(d,power_displays=(self.widget(),)) if d.id=='mix' else d for d in definition.devices))
        result=recording_session(custom).render()
        selected=next(p.element for p in result.layout.placements if p.id.path==('mix',) and p.id.element=='level')
        self.assertEqual(selected.signal_refs,self.widget().signal_refs)
    def test_json_selection_retains_both_typed_endpoints(self):
        import json
        from pathlib import Path
        from submediant import EquipmentStudioDefinition
        root=Path(__file__).resolve().parents[1]
        data=json.loads((root/'studios/session-ensemble.equipment.json').read_text())
        console=next(d for d in data['devices'] if d['id']=='mix')
        console['powerDisplays']=[dict(id='pair',label='Stereo',kind='stereo-level',path=['mix'],port='left',rightPath=['mix'],rightPort='right')]
        definition=EquipmentStudioDefinition.from_dict(data)
        from submediant.equipment_binding_resolution import resolve_equipment
        from submediant.parameter_bindings import ParameterResolver
        device=resolve_equipment(next(d for d in definition.devices if d.id=='mix'),ParameterResolver())
        selected=next(e for e in device.component.panel.elements if e.id=='pair')
        self.assertIsInstance(selected,StereoLevelDisplay)
        self.assertEqual(selected.signal_refs,self.widget().signal_refs)
        del console['powerDisplays'][0]['rightPort']
        with self.assertRaisesRegex(ValueError,'rightPath/rightPort'):EquipmentStudioDefinition.from_dict(data)
    def test_tabletop_hardware_footprint_survives_inherited_compact_mode(self):
        from unittest.mock import patch
        from submediant import StereoMixerDefinition
        from test_recording_stereo import recording_session
        original=StereoMixerDefinition.component.fget
        def compact(console):return replace(original(console),children_presentation=Presentation.COMPACT)
        with patch.object(StereoMixerDefinition,'component',property(compact)):
            session=recording_session();result=session.render()
            board=session.video.boards.create(result,'Compact hardware',result.plan.effective_studio,None,result.plan.effective_studio.skin)
            board.frame(0,24)
            placements=[p for p in result.layout.placements if isinstance(p.element,StereoLevelDisplay)]
            self.assertTrue(any(p.presentation is Presentation.COMPACT for p in placements))
            self.assertTrue(all(p.box.width==48 and p.box.height==188 for p in placements))
