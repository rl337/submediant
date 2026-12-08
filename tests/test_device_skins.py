from submediant.equipment_pack_artwork import EquipmentPackArtwork
"""Device skin inheritance, injected renderers, and faithful guitar controls."""
from dataclasses import replace
import copy
import json
from pathlib import Path
import unittest

from submediant.skin_model import GUITAR,LED_CITY,ATOMCORE
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.equipment_skins import GuitarSkin
from test_equipment_performance import fixture,ROOT


class DeviceSkinTests(unittest.TestCase):
    def test_device_override_inherits_to_internal_panels_and_keeps_fallback(self):
        song,studio,binding=fixture()
        self.assertIs(studio.devices[0].skin,GUITAR)
        session=EquipmentStudio(studio).session(song,binding);result=session.render()
        board=session.video.boards.create(result,song.title,studio,None,LED_CITY)
        for path in (('guitar',),('guitar','strings'),('guitar','slide'),('guitar','lift')):
            self.assertIs(board.skin_for(path).definition,GUITAR)
        self.assertIs(board.skin_for(('amp',)).definition,LED_CITY)
        self.assertIs(board.skin_for(('cabinet',)).definition,LED_CITY)
        self.assertEqual(set(result.layout.element_ids),set(result.plan.display_ids))

    def test_unknown_override_rejected_and_skin_does_not_change_audio(self):
        data=json.loads((ROOT/'studios/cedar-room.equipment.json').read_text())
        bad=copy.deepcopy(data);bad['devices'][0]['skin']='missing'
        with self.assertRaises(ValueError): EquipmentStudioDefinition.from_dict(bad)
        song,studio,binding=fixture()
        changed=replace(studio,devices=(replace(studio.devices[0],skin=LED_CITY),*studio.devices[1:]))
        self.assertEqual(EquipmentStudio(studio).session(song,binding).render_audio(),
                         EquipmentStudio(changed).session(song,binding).render_audio())

    def test_injected_guitar_skin_is_used_by_real_board_factory(self):
        class RecordingSkin(GuitarSkin):
            groups=0
            def paint_group(self,*args,**kwargs):
                self.groups+=1
                return super().paint_group(*args,**kwargs)
        class CustomConfig(EquipmentStudioConfig):
            def get_guitar_skin_class(self): return RecordingSkin
        song,studio,binding=fixture();session=EquipmentStudio(studio,CustomConfig).session(song,binding)
        result=session.render();board=session.video.boards.create(result,song.title,studio,None,studio.skin)
        selected=board.skin_for(('guitar',)).renderer
        self.assertIsInstance(selected,RecordingSkin);self.assertEqual(selected.groups,1)
        settings=[p.element for p in result.layout.placements if p.id.path[0]=='guitar' and p.element.numeric]
        self.assertTrue(any(e.numeric.control.value=='knob' for e in settings))
        self.assertTrue(any(e.numeric.control.value=='slider' for e in settings))
        for element in settings: self.assertEqual(element.value,element.numeric.text)

    def test_legacy_full_video_rejects_unsupported_skin_before_audio(self):
        from unittest.mock import patch
        from submediant.full_song_video import render_song
        from test_audio_trace import sequence_fixture
        raw,_=sequence_fixture()
        with patch('submediant.sequence_execution.SequenceRenderer.render') as audio:
            with self.assertRaisesRegex(ValueError,'skin|Skin'): render_song(raw,'unused.wav','unused.mp4',skin=GUITAR)
            audio.assert_not_called()

    def test_numeric_metadata_handles_sign_precision_and_rejects_false_controls(self):
        from PIL import Image
        from submediant.component_model import NumericDisplay,NumericControlKind,DisplayElement,DisplayKind
        from submediant.equipment_skins import seven_segment
        from submediant.ranged_values import RangedFixedFloat
        for value in (-.125,.123,0):
            numeric=NumericDisplay(RangedFixedFloat(value,-.999,.999,3))
            element=DisplayElement('n','Numeric',DisplayKind.SETTING,value=numeric.text,numeric=numeric)
            w,h=GuitarSkin(EquipmentPackArtwork()).minimum_size(element)
            image=Image.new('RGB',(w,80))
            seven_segment(image,numeric.text,(0,0,w,40),artwork=EquipmentPackArtwork(),theme=GUITAR)
            self.assertEqual(element.value,numeric.value.text)
        with self.assertRaises(ValueError): NumericDisplay(True)
        with self.assertRaises(ValueError): NumericDisplay(.5,NumericControlKind.KNOB)
        with self.assertRaises(ValueError): DisplayElement('n','Numeric',DisplayKind.SETTING,value='other',numeric=NumericDisplay(RangedFixedFloat(.5,0,1,2)))
        with self.assertRaisesRegex(ValueError,'space'): seven_segment(Image.new('RGB',(10,10)),'12345',(0,0,10,10),artwork=EquipmentPackArtwork(),theme=GUITAR)

    def test_painter_families_change_material_and_controls_not_only_colors(self):
        from PIL import Image
        from submediant.skin_model import SkinStyle
        from equipment_render_support import skin_factory
        song,studio,binding=fixture();r=EquipmentStudio(studio).session(song,binding).render()
        group=next(g for g in r.layout.groups if g.path==('guitar',))
        images=[]
        for style in (SkinStyle.ATOMCORE,SkinStyle.LED_CITY,SkinStyle.GUITAR,SkinStyle.DIAGNOSTIC):
            definition=replace(GUITAR,style=style)
            bound=skin_factory().bind(definition);image=Image.new('RGB',(r.layout.width,r.layout.height))
            bound.renderer.paint_group(image,definition,group)
            images.append(image.crop((group.box.x,group.box.y,group.box.right,group.box.bottom)).tobytes())
        self.assertEqual(len(set(images)),4)

    def test_render_fallback_measures_selected_skin_before_audio(self):
        from unittest.mock import patch
        from submediant.equipment_skins import LedCitySkin
        from submediant.studio_video import VideoEncoder,VideoOptions
        import tempfile
        class OversizedLed(LedCitySkin):
            def minimum_size(self,element): return 4000,4000
        class Encoder(VideoEncoder):
            def preflight(self): pass
        class Custom(EquipmentStudioConfig):
            def get_led_city_skin_class(self): return OversizedLed
            def get_video_encoder_class(self): return Encoder
        song,studio,binding=fixture();session=EquipmentStudio(studio,Custom).session(song,binding)
        with tempfile.TemporaryDirectory() as directory:
            audio=Path(directory)/'song.wav';video=Path(directory)/'song.mp4'
            with patch.object(session.renderer,'render') as render,self.assertRaisesRegex(ValueError,'layout|canvas'):
                session.export(audio,video,options=VideoOptions(skin=LED_CITY))
            render.assert_not_called();self.assertFalse(audio.exists());self.assertFalse(video.exists())

    def test_injected_skin_factory_is_used_for_video_composition(self):
        from submediant.equipment_skins import EquipmentSkinFactory
        class RecordingFactory(EquipmentSkinFactory):
            calls=0
            def bind(self,definition):
                self.calls+=1
                return super().bind(definition)
        class Custom(EquipmentStudioConfig):
            def get_skin_factory_class(self): return RecordingFactory
        song,studio,binding=fixture();session=EquipmentStudio(studio,Custom).session(song,binding)
        factory=session.video.boards.skins;before=factory.calls
        session.video.boards.create(session.render(),song.title,studio,None,studio.skin)
        self.assertIsInstance(factory,RecordingFactory);self.assertGreater(factory.calls,before)

    def test_analog_vu_does_not_cover_scope_history_or_readout(self):
        from submediant.equipment_skins import AtomcoreSkin
        song,studio,binding=fixture();result=EquipmentStudio(studio).session(song,binding).render()
        placement=next(p for p in result.layout.placements if p.id.path==('amp',) and p.element.signal)
        regions=AtomcoreSkin(EquipmentPackArtwork()).signal_regions(placement);regions.validate(placement.box)
        for rectangle in (regions.wave,regions.history,regions.reading,regions.bar):
            self.assertFalse(regions.vu.overlaps(rectangle))

    def test_direct_board_factory_rejects_an_incompatible_selected_renderer(self):
        from submediant.equipment_skins import LedCitySkin
        class LargeLed(LedCitySkin):
            def minimum_size(self,element): return 4000,4000
        class Custom(EquipmentStudioConfig):
            def get_led_city_skin_class(self): return LargeLed
        song,studio,binding=fixture();session=EquipmentStudio(studio,Custom).session(song,binding)
        result=session.render()
        with self.assertRaisesRegex(ValueError,'Selected skin cannot fit'):
            session.video.boards.create(result,song.title,studio,None,LED_CITY)

    def test_metric_envelope_covers_extreme_results_and_rejects_insufficient_space(self):
        import numpy as np
        from submediant.equipment_skins import rms_peak,metric_text
        from submediant.performance_layout import Rect
        rms,peak=rms_peak(np.array([1e308,-1e308]))
        self.assertTrue(np.isfinite(rms));self.assertEqual(peak,1e308)
        db,number=metric_text(20*np.log10(rms),peak)
        self.assertLessEqual(len(db),7);self.assertLessEqual(len(number),10)
        self.assertIn('e',number)
        for value in (0.,np.nextafter(0.,1.),np.finfo(float).max):
            with self.subTest(metric=value):
                rms,peak=rms_peak(np.array([value,-value]))
                self.assertTrue(np.isfinite(rms))
                a,b=metric_text(20*np.log10(max(rms,1e-6)),peak)
                self.assertLessEqual(len(a),7);self.assertLessEqual(len(b),10)
        for value in (1.,-.125,1e-12):
            from submediant.component_model import NumericDisplay
            with self.assertRaises(ValueError): NumericDisplay(value)
        with self.assertRaisesRegex(ValueError,'metric envelope'):
            GuitarSkin(EquipmentPackArtwork()).validate_reading(Rect(0,0,100,32))
        class TightMetrics(GuitarSkin):
            def signal_regions(self,p):
                regions=super().signal_regions(p)
                return replace(regions,reading=replace(regions.reading,width=100))
        class Custom(EquipmentStudioConfig):
            def get_guitar_skin_class(self): return TightMetrics
        song,studio,binding=fixture()
        with self.assertRaisesRegex(ValueError,'metric envelope'):
            EquipmentStudio(studio,Custom).session(song,binding)

    def test_direct_factory_rejects_nonfinite_observation_before_painting(self):
        import numpy as np
        song,studio,binding=fixture();session=EquipmentStudio(studio).session(song,binding);r=session.render()
        signals=dict(r.signals);key=next(iter(signals));signals[key]=np.array([float('nan')])
        with self.assertRaisesRegex(ValueError,'Invalid actual skin signal'):
            session.video.boards.create(replace(r,signals=signals),song.title,studio,None,studio.skin)

    def test_legacy_painters_follow_the_explicit_render_family(self):
        from types import SimpleNamespace
        from submediant.skin_model import SkinStyle,MaterialStyle
        from submediant.visual import Board
        theme=replace(ATOMCORE,material=MaterialStyle.DIGITAL,style=SkinStyle.ATOMCORE)
        self.assertTrue(Board(SimpleNamespace(nodes=[]),theme,'Explicit family').tube)
