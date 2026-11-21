"""Explicit parent policies may hide tiny detail, never execution or unaccounted data."""
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest
import numpy as np

from submediant.component_model import ComponentDefinition,DescendantVisibility,Presentation
from submediant.panel_visibility import VisibilityPlan
from submediant.equipment_model import GuitarDefinition,EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
from submediant.performance_layout import PerformanceLayout
from test_equipment_performance import fixture,ROOT
from test_text_flow import leaf,branch


def hidden_studio(studio,depth=2):
    return replace(studio,devices=tuple(replace(d,string_detail=DescendantVisibility(depth)) if isinstance(d,GuitarDefinition) else d for d in studio.devices))


class PanelVisibilityTests(unittest.TestCase):
    def test_no_policy_preserves_full_coverage_and_depth_validation(self):
        song,studio,binding=fixture();plan=EquipmentStudio(studio).session(song,binding).plan
        self.assertFalse(plan.layout.visibility.hidden)
        self.assertEqual(set(plan.layout.element_ids),set(plan.display_ids))
        for value in (True,False,1,0,-1,8,2.0,'2'):
            with self.subTest(value=value),self.assertRaises(ValueError): DescendantVisibility(value)
        self.assertIsNone(DescendantVisibility().mute_tiny_from_depth)
        self.assertEqual(DescendantVisibility(7).mute_tiny_from_depth,7)

    def test_guitar_hides_only_deep_tiny_details_with_owning_policy_records(self):
        song,studio,binding=fixture();hidden=hidden_studio(studio)
        session=EquipmentStudio(hidden).session(song,binding);layout=session.plan.layout;projection=layout.visibility
        self.assertEqual(len(projection.hidden),18)
        self.assertEqual(len(projection.component_paths),18);self.assertEqual(len(projection.field_keys),120)
        self.assertEqual(len(projection.connections),36)
        self.assertEqual(len(layout.placements),49);self.assertEqual(len(layout.connections),37)
        self.assertTrue(all(r.controller==('guitar','strings') for r in projection.hidden))
        self.assertTrue(all(r.path[-1] in ('generator','slide','lift') for r in projection.hidden))
        for index in range(1,7):
            path=('guitar','strings',f'string-{index}')
            summary=projection.summary(path)
            self.assertEqual((summary.components,summary.fields),(3,20))
            self.assertTrue(any(w.token.summary==summary for f in layout.text_flows for w in f.words))
            self.assertEqual({p.id.element for p in layout.placements if p.id.path==path},{'open_note','out'})
            self.assertTrue(any(c.source.path==path and c.target.path==('guitar','strings','sum') for c in layout.connections))
        layout.validate_coverage(session.plan.display_ids);layout.validate_connections(hidden,binding)

    def test_policy_never_changes_audio_or_any_captured_signal(self):
        song,studio,binding=fixture();normal=EquipmentStudio(studio).session(song,binding).render()
        hidden=EquipmentStudio(hidden_studio(studio)).session(song,binding).render()
        self.assertEqual(normal.wav,hidden.wav)
        self.assertEqual(set(normal.signals),set(hidden.signals))
        self.assertTrue(all(np.array_equal(normal.signals[ref],hidden.signals[ref]) for ref in normal.signals))
        self.assertFalse(hidden.layout.visibility.is_hidden(('guitar','strings','string-1')))

    def test_original_modes_protect_mixed_compact_subtree_and_support_deeper_cutoff(self):
        # At relative depth2, middle is still COMPACT; only its tiny child may hide.
        middle=replace(branch('middle',leaf('detail')),children_presentation=Presentation.COMPACT)
        child=branch('child',middle)
        root=replace(branch('root',child),children_presentation=Presentation.COMPACT,descendant_visibility=DescendantVisibility(2))
        projection=VisibilityPlan.derive((root,))
        self.assertFalse(projection.is_hidden(('root','child','middle')))
        self.assertTrue(projection.is_hidden(('root','child','middle','detail')))
        deeper=VisibilityPlan.derive((replace(root,descendant_visibility=DescendantVisibility(4)),))
        self.assertFalse(deeper.hidden)

    def test_first_applicable_ancestor_owns_overlapping_policies_once(self):
        inside=replace(branch('inside',branch('nested',leaf('detail'))),descendant_visibility=DescendantVisibility(2),children_presentation=Presentation.COMPACT)
        root=replace(branch('root',inside),children_presentation=Presentation.COMPACT,descendant_visibility=DescendantVisibility(3))
        projection=VisibilityPlan.derive((root,))
        self.assertEqual(len(projection.hidden),1)
        self.assertEqual(projection.hidden[0].controller,('root',))
        self.assertEqual(projection.hidden[0].path,('root','inside','nested','detail'))

    def test_injected_layout_cannot_hide_extra_fields_or_remove_summary(self):
        song,studio,binding=fixture();studio=hidden_studio(studio)
        class MissingField(PerformanceLayout):
            def build(self,studio):
                result=super().build(studio)
                return replace(result,placements=result.placements[:-1])
        class Config(EquipmentStudioConfig):
            def get_layout_class(self): return MissingField
        with self.assertRaisesRegex(ValueError,'declared display'): EquipmentStudio(studio,Config).session(song,binding)
        session=EquipmentStudio(studio).session(song,binding);layout=session.plan.layout
        with self.assertRaisesRegex(ValueError,'visibility projection'):
            replace(layout,visibility=replace(layout.visibility,connections=layout.visibility.connections[:-1])).validate_connections(studio,binding)
        flow=layout.text_flows[0];tokens=tuple(t for t in flow.tokens if t.summary is None);words=tuple(w for w in flow.words if w.token.summary is None)
        bad=replace(flow,tokens=tokens,words=words)
        with self.assertRaisesRegex(ValueError,'declared title|summary'):
            replace(layout,text_flows=(bad,)).validate_connections(studio,binding)

    def test_json_config_and_opt_out_are_explicit_and_validated(self):
        data=json.loads((ROOT/'studios/cedar-room.equipment.json').read_text())
        data['devices'][0]['stringDetail']={'muteTinyFromDepth':2}
        studio=EquipmentStudioDefinition.from_dict(data)
        self.assertEqual(studio.devices[0].string_detail,DescendantVisibility(2))
        data['devices'][0]['stringDetail']={}
        self.assertEqual(EquipmentStudioDefinition.from_dict(data).devices[0].string_detail,DescendantVisibility())
        data['devices'][0]['stringDetail']={'muteTinyFromDepth':True}
        with self.assertRaises(ValueError): EquipmentStudioDefinition.from_dict(data)
