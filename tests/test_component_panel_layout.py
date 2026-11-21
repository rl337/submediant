"""Compound panels preserve subgroups and draw exactly the real signal flow."""
from equipment_render_support import skin_factory
from dataclasses import replace
import unittest
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_layout import required_connection_ids
from test_equipment_performance import fixture


class ComponentPanelLayoutTests(unittest.TestCase):
    def test_group_containment_and_real_edge_coverage(self):
        song,studio,binding=fixture();session=EquipmentStudio(studio).session(song,binding)
        layout=session.plan.layout
        groups={g.path:g for g in layout.groups}
        for p in layout.placements:
            self.assertTrue(groups[p.id.path].box.contains(p.box))
        for path,g in groups.items():
            if len(path)>1: self.assertTrue(groups[path[:-1]].box.contains(g.box))
        self.assertEqual({c.id for c in layout.connections},required_connection_ids(studio,binding))
        self.assertTrue(any(c.source.is_part for c in layout.connections))
        guitar=groups[('guitar',)]
        self.assertTrue(all(guitar.box.contains(groups[('guitar',id_)].box) for id_ in ('strings','neck','bridge','sum')))

    def test_adjacent_unconnected_children_have_no_invented_arrows(self):
        from submediant.equipment_model import DrumKitDefinition,MixerDefinition,EquipmentStudioDefinition,Endpoint,Connection
        from submediant.performance_layout import PerformanceLayout
        studio=EquipmentStudioDefinition('kit',(DrumKitDefinition('kit','Kit'),MixerDefinition('mix','Mix')),
            (Connection(Endpoint('kit','out'),Endpoint('mix','in')),),Endpoint('mix','out'))
        layout=PerformanceLayout(skin_factory()).build(studio)
        pairs={(c.source.path,c.target.path) for c in layout.connections}
        self.assertNotIn((('kit','kick'),('kit','snare')),pairs)
        self.assertIn((('kit','kick'),('kit','sum')),pairs)

    def test_missing_or_fabricated_flow_is_rejected_before_audio(self):
        from submediant.equipment_studio import EquipmentStudioConfig
        from submediant.performance_layout import PerformanceLayout
        class MissingFlow(PerformanceLayout):
            def build(self,studio):
                layout=super().build(studio)
                return replace(layout,connections=layout.connections[:-1])
        class BadConfig(EquipmentStudioConfig):
            def get_layout_class(self): return MissingFlow
        song,studio,binding=fixture()
        with self.assertRaisesRegex(ValueError,'connection'):
            EquipmentStudio(studio,BadConfig).session(song,binding)

    def test_altered_group_titles_and_ports_are_rejected(self):
        from submediant.equipment_studio import EquipmentStudioConfig
        from submediant.performance_layout import PerformanceLayout
        song,studio,binding=fixture()
        for field in ('title','ports'):
            class AlteredGroup(PerformanceLayout):
                def build(self,definition):
                    layout=super().build(definition);groups=list(layout.groups)
                    change={'title':'Wrong component'} if field=='title' else {'ports':tuple(reversed(groups[0].ports))}
                    groups[0]=replace(groups[0],**change)
                    return replace(layout,groups=tuple(groups))
            class AlteredConfig(EquipmentStudioConfig):
                def get_layout_class(self): return AlteredGroup
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'title or ports'):
                EquipmentStudio(studio,AlteredConfig).session(song,binding)

    def test_all_port_anchors_fit_even_on_a_leaf_without_displays(self):
        from types import SimpleNamespace
        from submediant.component_model import ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,audio_out
        from submediant.performance_layout import PerformanceLayout,port_point
        component=ComponentDefinition('many','Many ports',tuple(audio_out(f'p{i}') for i in range(12)),
            panel=ComponentPanel('Many ports',(DisplayElement('setting','Setting',DisplayKind.SETTING,value='1'),)))
        layout=PerformanceLayout(skin_factory()).build(SimpleNamespace(devices=[SimpleNamespace(component=component)]))
        group=layout.groups[0]
        self.assertTrue(all(group.box.y<=port_point(group,p.id)[1]<=group.box.bottom for p in group.ports))
