"""Hard panel neighbors and bounded, deterministic soft proximity preferences."""
from dataclasses import replace
import unittest
from submediant.layout_tension import LayoutTension,TensionKind,validate_tensions,pack_with_tensions
from submediant.component_model import identity


class LayoutTensionTests(unittest.TestCase):
    def test_adjacency_and_attraction_use_the_actual_amp_not_group_center(self):
        items=(('instrument',900,100),('amp',100,80),('mic',100,60))
        relations=(LayoutTension('instrument','amp',TensionKind.ADJACENT),LayoutTension('amp','mic'))
        packed,height=pack_with_tensions(items,1200,relations,gap=75,priority=lambda key:dict(instrument=0,amp=1,mic=2)[key])
        boxes=dict(packed)
        self.assertEqual(boxes['amp'].x-boxes['instrument'].right,75)
        self.assertEqual(boxes['amp'].y,boxes['instrument'].y)
        self.assertLess(abs(boxes['mic'].x-boxes['amp'].x),100)
        self.assertEqual((packed,height),pack_with_tensions(items,1200,relations,gap=75,priority=lambda key:dict(instrument=0,amp=1,mic=2)[key]))
        self.assertTrue(all(not a.overlaps(b) for i,(_,a) in enumerate(packed) for _,b in packed[i+1:]))

    def test_validation_rejects_invalid_hard_graph_but_accepts_soft_cycles(self):
        ids=('a','b','c')
        validate_tensions((LayoutTension('a','b'),LayoutTension('b','a')),ids)
        validate_tensions((LayoutTension('a','b'),LayoutTension('b','c'),LayoutTension('c','a')),ids)
        bad=(
            (LayoutTension('a','missing'),),
            (LayoutTension('a','b'),LayoutTension('a','b')),
            (LayoutTension('a','b',TensionKind.ADJACENT),LayoutTension('b','a',TensionKind.ADJACENT)),
            (LayoutTension('a','b',TensionKind.ADJACENT),LayoutTension('a','c',TensionKind.ADJACENT)))
        for relations in bad:
            with self.subTest(relations=relations),self.assertRaises(ValueError):validate_tensions(relations,ids)
        for make in (lambda:LayoutTension('a','a'),lambda:LayoutTension('a','b',weight=True),lambda:LayoutTension('a','b',weight=0),lambda:LayoutTension('a','b',TensionKind.ADJACENT,weight=2)):
            with self.assertRaises(ValueError):make()
        with self.assertRaisesRegex(ValueError,'Adjacent.*width'):
            pack_with_tensions((('a',200,80),('b',200,80)),300,(LayoutTension('a','b',TensionKind.ADJACENT),))

    def test_three_panel_chain_and_weighted_shared_microphone(self):
        items=(('a',170,90),('b',110,150),('c',130,70),('mic',160,60))
        relations=(LayoutTension('a','b',TensionKind.ADJACENT),LayoutTension('b','c',TensionKind.ADJACENT),LayoutTension('a','mic',weight=.5),LayoutTension('c','mic',weight=4))
        boxes=dict(pack_with_tensions(items,1000,relations)[0])
        for a,b in (('a','b'),('b','c')):self.assertEqual(boxes[a].right+75,boxes[b].x)
        self.assertGreater(boxes['mic'].x,boxes['a'].x)

    def test_soft_target_can_use_the_right_boundary_when_center_alignment_cannot_fit(self):
        items=(('instrument',900,100),('amp',100,80),('mic',500,60))
        relations=(LayoutTension('instrument','amp',TensionKind.ADJACENT),LayoutTension('amp','mic'))
        boxes=dict(pack_with_tensions(items,1200,relations)[0])
        self.assertEqual(boxes['mic'].x,700)

    def test_presentation_preferences_preserve_audio_and_change_diagram(self):
        from test_recording_stereo import recording_definition,recording_session
        base=recording_definition()
        changed=replace(base,layout_tensions=(LayoutTension('a','mic-a',TensionKind.ADJACENT),LayoutTension('b','mic-b')))
        self.assertEqual(identity(base),identity(changed))
        a=recording_session(base).render();b=recording_session(changed).render()
        self.assertEqual(a.wav,b.wav);self.assertEqual(a.render_id,b.render_id)
        self.assertNotEqual(a.layout.diagram_identity,b.layout.diagram_identity)
        for before,after in zip(base.devices,changed.devices):self.assertEqual(before,after)
    def test_empty_preferences_keep_legacy_packing_exactly(self):
        from submediant.tabletop_layout import _pack
        items=(('a',120,80),('b',150,130),('c',95,60))
        self.assertEqual(pack_with_tensions(items,600,()),_pack(items,600,gap=75))

    def test_json_versions_and_room_compilation_retain_preferences(self):
        import json
        from pathlib import Path
        from submediant import EquipmentStudioDefinition
        from submediant.room_capture import RoomScene,RoomCaptureConfig
        root=Path(__file__).resolve().parents[1]
        for filename in ('cedar-room','session-ensemble'):
            with self.subTest(filename=filename):
                path=root/'studios'/f'{filename}.equipment.json';data=json.loads(path.read_text())
                data['layoutStyle']='tabletop';data.pop('layoutTensions',None)
                before=EquipmentStudioDefinition.from_dict(data)
                data['layoutTensions']=[dict(anchor=data['devices'][0]['id'],member=data['devices'][1]['id'],kind='near',weight=.5)]
                after=EquipmentStudioDefinition.from_dict(data)
                self.assertEqual(identity(before),identity(after));self.assertEqual(after.layout_tensions[0].weight,.5)
                self.assertEqual(after.layout_tensions,replace(after).layout_tensions)
        template=EquipmentStudioDefinition.load(root/'studios/session-ensemble.equipment.json')
        compiled=RoomCaptureConfig().compile(template,RoomScene.load(root/'studios/rooms/rickshaw-stop.room.json'))
        self.assertEqual(compiled.layout_tensions,template.layout_tensions)

    def test_cable_inventory_failure_remains_authoritative(self):
        from submediant import EquipmentStudioConfig
        from submediant.tabletop_cable_lengths import CablePolicy
        from test_recording_stereo import recording_definition,recording_session
        class ShortCables(EquipmentStudioConfig):
            def get_cable_policy(self):return CablePolicy(metres=(.1,))
        definition=replace(recording_definition(),layout_tensions=(LayoutTension('a','mic-a',TensionKind.ADJACENT),))
        with self.assertRaisesRegex(ValueError,'[Cc]able|length'):
            recording_session(definition,ShortCables)
