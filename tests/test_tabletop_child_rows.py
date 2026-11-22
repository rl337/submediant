"""Tabletop row packing uses the same declared layout as compound panels."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
from pyiv import get_injector
from submediant.component_model import ComponentDefinition,ChildLayout,Presentation,DescendantVisibility
from submediant.equipment_model import panel
from submediant.equipment_skin_config import EquipmentSkinConfig
from submediant.equipment_skins import EquipmentSkinFactory
from submediant.skin_model import ATOMCORE
from submediant.tabletop_layout import build_tabletop


def leaf(id_,settings=1):
    return ComponentDefinition(id_,id_,(),panel=panel(('unit',id_),id_,settings=tuple((f'value-{i}','setting') for i in range(settings)),signals=()))


def layout(mode,tree=None):
    root=tree or ComponentDefinition('unit','Unit',(),children=(leaf('a'),leaf('b',5),leaf('c')),panel=panel(('unit',),'Unit',settings=(('setting','value'),),signals=()),child_layout=mode,child_columns=2)
    device=SimpleNamespace(id='unit',component=root,resolved_skin=lambda fallback:ATOMCORE)
    studio=SimpleNamespace(devices=(device,),skin=ATOMCORE,tabletop_width=1800,connections=(),topological_order=lambda:('unit',))
    skins=get_injector(EquipmentSkinConfig()).inject(EquipmentSkinFactory)
    return build_tabletop(studio,skins)


class TabletopChildRowTests(unittest.TestCase):
    def test_flow_grid_partial_row_and_column_geometry(self):
        widths={}
        for mode in (ChildLayout.FLOW,ChildLayout.GRID,ChildLayout.COLUMN):
            with self.subTest(mode=mode):
                result=layout(mode);g={x.path:x for x in result.groups};root=g[('unit',)];a,b,c=[g[('unit',k)] for k in ('a','b','c')];widths[mode]=root.box.width
                self.assertGreater(b.box.height,a.box.height)
                if mode is ChildLayout.FLOW:
                    self.assertEqual(a.box.y,b.box.y);self.assertEqual(b.box.y,c.box.y);self.assertEqual(len(root.dividers),2)
                elif mode is ChildLayout.GRID:
                    self.assertEqual(a.box.y,b.box.y);self.assertGreaterEqual(c.box.y,max(a.box.bottom,b.box.bottom)+32)
                    horizontal=[(x,y) for x,y in root.dividers if x[1]==y[1]];self.assertEqual(len(horizontal),1)
                    vertical=[(x,y) for x,y in root.dividers if x[0]==y[0]];self.assertEqual(len(vertical),1);self.assertLessEqual(vertical[0][1][1],c.box.y-32)
                else:self.assertGreaterEqual(b.box.y,a.box.bottom+32);self.assertGreaterEqual(c.box.y,b.box.bottom+32)
                self.assertTrue(all(root.box.contains(x.box) for x in (a,b,c)))
        self.assertGreater(widths[ChildLayout.FLOW],widths[ChildLayout.GRID]);self.assertGreater(widths[ChildLayout.GRID],widths[ChildLayout.COLUMN])

    def test_nested_rows_use_visible_children_in_measurement_and_placement(self):
        inner=ComponentDefinition('inner','Inner',(),children=(leaf('deep-a'),leaf('deep-b',3)),panel=panel(('unit','inner'),'Inner',signals=()),child_layout=ChildLayout.COLUMN,children_presentation=Presentation.COMPACT)
        tree=ComponentDefinition('unit','Unit',(),children=(leaf('a'),inner,leaf('c')),panel=panel(('unit',),'Unit',settings=(('setting','value'),),signals=()),child_layout=ChildLayout.GRID,child_columns=2,children_presentation=Presentation.COMPACT)
        full=layout(ChildLayout.GRID,tree)
        hidden=layout(ChildLayout.GRID,replace(tree,descendant_visibility=DescendantVisibility(2)))
        full_groups={g.path:g for g in full.groups};hidden_groups={g.path:g for g in hidden.groups}
        for name in ('deep-a','deep-b'):
            path=('unit','inner',name);self.assertIn(path,full_groups);self.assertNotIn(path,hidden_groups);self.assertTrue(hidden.visibility.is_hidden(path))
        for result in (full,hidden):
            g={x.path:x for x in result.groups}
            self.assertGreaterEqual(g[('unit','c')].box.y,max(g[('unit','a')].box.bottom,g[('unit','inner')].box.bottom)+32)
