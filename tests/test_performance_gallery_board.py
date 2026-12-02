"""Native showcase projection, complete gear inventory and actual mastering clocks."""
import sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from performance_gallery_board import PerformanceMicrophone,RetainedStageMeter
from render_purpose_gallery import CASES,microphone_projection
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant import EquipmentStudioDefinition
from submediant.component_model import DisplayKind
from submediant.observation_plan_model import SampleRequirement
from types import SimpleNamespace


class PerformanceGalleryBoardTests(unittest.TestCase):
    def test_microphone_projection_preserves_boundaries_fields_and_actual_signals(self):
        for name in ('solo','small','large'):
            with self.subTest(case=name):
                p=ROOT/'examples/performance/purpose-gallery'/name;scene=RoomScene.load(p/'room.json')
                original=RoomCaptureConfig().compile(EquipmentStudioDefinition.load(p/'studio.json'),scene);projected=microphone_projection(original)
                self.assertEqual(original.routing,projected.routing);self.assertEqual(original.emitters,projected.emitters)
                for before,after in zip(original.devices,projected.devices):
                    if not isinstance(after,PerformanceMicrophone):self.assertEqual(before,after);continue
                    a,b=before.component,after.component
                    self.assertEqual(a.ports,b.ports);self.assertEqual(a.connections,b.connections);self.assertEqual(a.children,b.children)
                    self.assertEqual([(e.id,e.signal_refs) for e in a.panel.elements],[(e.id,e.signal_refs) for e in b.panel.elements])
                    self.assertTrue(all(e.kind is DisplayKind.LED_STRIP for e in b.panel.elements if e.signal is not None))
    def test_retained_master_meters_use_native_clock_and_bounded_real_windows(self):
        for rate in (24000,48000,192000):
            with self.subTest(rate=rate):
                count=rate//2+19
                class Reader:
                    largest=0
                    def read(self,id,a,b):
                        self.largest=max(self.largest,b-a)
                        return np.full((b-a,1),.25 if id=='left' else -.5)
                reader=Reader();offers=tuple(SimpleNamespace(id=p,data=SimpleNamespace(window=SimpleNamespace(rate=rate,frames=count))) for p in ('left','right'))
                meter=RetainedStageMeter(reader,offers);reading=meter.window(.1,.3)
                np.testing.assert_array_equal(reading.peak,[.25,.5]);np.testing.assert_array_equal(reading.rms,[.25,.5]);self.assertLessEqual(reader.largest,4096)
                np.testing.assert_array_equal(meter.window(1,2).rms,[0,0]);np.testing.assert_array_equal(meter.window(.5,.6).rms,[.25,.5])
    def test_performance_modes_select_native_4k_and_complete_authored_packing(self):
        for c in CASES:
            with self.subTest(case=c.id):
                if c.id=='comparison':self.assertEqual((c.width,c.height),(1920,1080));continue
                self.assertEqual((c.width,c.height),(3840,2160))
                if c.packing_order:
                    import json
                    studio=json.loads((ROOT/'examples/performance/purpose-gallery'/c.id/'studio.json').read_text())
                    self.assertEqual(set(c.packing_order),{d['id'] for d in studio['devices']});self.assertEqual(len(c.packing_order),len(studio['devices']))
    def test_explicit_packing_rejects_missing_or_duplicate_native_modules(self):
        from test_purpose_gallery_profiles import profile_fixture
        from submediant.tabletop_layout import build_tabletop
        session,_=profile_fixture('solo','uke');studio=microphone_projection(session.plan.effective_studio)
        for order in ((),('uke',),('uke','uke','mix')):
            with self.subTest(order=order),self.assertRaisesRegex(ValueError,'every native module'):
                build_tabletop(studio,session.layout.skins,packing_order=order)

    def test_selected_parent_join_rejects_alternate_capture_or_mix(self):
        from render_purpose_gallery import parent_revisions,require_parent_revisions,PARENT_STAGES
        parent=SimpleNamespace(fragments={s:SimpleNamespace(identity='selected-'+s) for s in PARENT_STAGES})
        expected=parent_revisions(parent);require_parent_revisions(parent,expected)
        for changed in PARENT_STAGES:
            with self.subTest(stage=changed):
                child=SimpleNamespace(fragments={s:SimpleNamespace(identity=('different-' if s==changed else 'selected-')+s) for s in PARENT_STAGES})
                with self.assertRaisesRegex(ValueError,'different selected recording'):require_parent_revisions(child,expected)

    def test_native_camera_accounts_for_physical_cable_strokes_and_explicit_replay(self):
        from performance_gallery_board import NativePerformanceCanvas
        from PIL import Image
        class Renderer:
            def background(self,image,theme):image.paste('#333333',(0,0,*image.size))
        layout=SimpleNamespace(poses=(SimpleNamespace(key='instrument',bounds=(50,50,100,100)),),
            connections=(SimpleNamespace(points=((50,75),(160,75)),physical_path=((50,75),(200,75))),),width=800,diagram_identity='native-proof')
        native=SimpleNamespace(result=SimpleNamespace(layout=layout,plan=SimpleNamespace(effective_studio=SimpleNamespace(routing=()),devices=())),
            base=Image.new('RGB',(800,300)),studio_skin=SimpleNamespace(renderer=Renderer(),definition=None))
        self.assertEqual(NativePerformanceCanvas(native).crop,(0,0,212,162))
        with self.assertRaisesRegex(ValueError,'clip equipment or cable'):
            NativePerformanceCanvas(native,camera=(0,0,207,200))
        self.assertEqual(NativePerformanceCanvas(native,camera=(0,0,210,200)).crop,(0,0,210,200))
