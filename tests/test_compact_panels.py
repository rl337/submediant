"""Cumulative presentation changes widgets, never the declared equipment graph."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from equipment_render_support import skin_factory
from submediant.component_model import (ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,
    NumericDisplay,Presentation,ChildLayout,audio_out,audio_in)
from submediant.equipment_model import wire
from submediant.performance_layout import PerformanceLayout,child_presentation
from submediant.ranged_values import FixedRange
from submediant.skin_model import GUITAR


def panel(title):
    n=NumericDisplay(FixedRange(0,1,2).bind(.25))
    return ComponentPanel(title,(DisplayElement('level','Level',DisplayKind.SETTING,value=n.text,numeric=n),))


class CompactPanelTests(unittest.TestCase):
    def test_only_explicit_declarations_increment_and_saturate(self):
        leaf=ComponentDefinition('leaf','Leaf',(),panel=panel('Leaf'))
        normal=replace(leaf,children_presentation=Presentation.STANDARD)
        compact=replace(leaf,children_presentation=Presentation.COMPACT)
        matrix=((normal,Presentation.STANDARD,Presentation.STANDARD),
            (normal,Presentation.COMPACT,Presentation.COMPACT),(normal,Presentation.TINY,Presentation.TINY),
            (compact,Presentation.STANDARD,Presentation.COMPACT),(compact,Presentation.COMPACT,Presentation.TINY),
            (compact,Presentation.TINY,Presentation.TINY))
        for owner,inherited,expected in matrix:
            with self.subTest(inherited=inherited,policy=owner.children_presentation):
                self.assertIs(child_presentation(owner,inherited),expected)

    def test_nested_compaction_preserves_every_display_group_and_parent_controls(self):
        def tree(root_policy,branch_policy):
            leaf=ComponentDefinition('leaf','Leaf',(),panel=panel('Leaf'))
            branch=ComponentDefinition('branch','Branch',(),children=(leaf,),panel=panel('Branch'),children_presentation=branch_policy)
            return ComponentDefinition('root','Root',(),children=(branch,),panel=panel('Root'),children_presentation=root_policy)
        layouts=[]
        for first,second in ((Presentation.STANDARD,Presentation.STANDARD),(Presentation.COMPACT,Presentation.STANDARD),(Presentation.COMPACT,Presentation.COMPACT)):
            root=tree(first,second)
            studio=SimpleNamespace(devices=(SimpleNamespace(component=root,skin=GUITAR),))
            layouts.append(PerformanceLayout(skin_factory()).build(studio))
        for other in layouts[1:]:
            self.assertEqual(set(layouts[0].element_ids),set(other.element_ids))
            self.assertEqual({g.path for g in layouts[0].groups},{g.path for g in other.groups})
        modes={p.id.path:p.presentation for p in layouts[2].placements}
        self.assertIs(modes[('root',)],Presentation.STANDARD)
        self.assertIs(modes[('root','branch')],Presentation.COMPACT)
        self.assertIs(modes[('root','branch','leaf')],Presentation.TINY)
        for g in layouts[2].groups:
            if g.enclosure:
                self.assertTrue(all(not g.enclosure.overlaps(p.box) for p in layouts[2].placements if p.id.path==g.path))
        from PIL import Image
        skin=skin_factory().bind(GUITAR).renderer
        tiny=next(p for p in layouts[2].placements if p.presentation is Presentation.TINY)
        with patch('submediant.equipment_skins.seven_segment') as digits,patch.object(skin,'text') as text:
            skin.compact(Image.new('RGB',(1000,1000)),GUITAR,tiny)
            digits.assert_not_called()
            self.assertEqual(' '.join(call.args[3] for call in text.call_args_list),'Level: .25')

    def test_divider_markers_follow_only_real_connections_in_wrapped_grid(self):
        # a and b are adjacent independent generators; c consumes a, then all
        # three feed a sum on the next packed row. No a->b marker is invented.
        a=ComponentDefinition('a','A',(audio_out(),),panel=panel('A'))
        b=ComponentDefinition('b','B',(audio_out(),),panel=panel('B'))
        c=ComponentDefinition('c','C',(audio_in(),audio_out()),panel=panel('C'))
        d=ComponentDefinition('sum','Sum',(audio_in(),audio_out()),panel=panel('Sum'))
        root=ComponentDefinition('root','Root',(audio_out(),),(a,b,c,d),
            (wire('a','out','c','in'),wire('a','out','sum','in'),wire('b','out','sum','in'),wire('c','out','sum','in'),wire('sum','out',None,'out')),
            panel('Root'),children_presentation=Presentation.COMPACT,child_layout=ChildLayout.GRID)
        studio=SimpleNamespace(devices=(SimpleNamespace(component=root,skin=GUITAR),),connections=())
        layout=PerformanceLayout(skin_factory()).build(studio)
        layout.validate_connections(studio,SimpleNamespace(assignments=()))
        self.assertFalse(any(c.source.path==('root','a') and c.target.path==('root','b') for c in layout.connections))
        dividers=next(g for g in layout.groups if g.path==('root',)).dividers
        self.assertTrue(any(a[1]==b[1] for a,b in dividers))
        a,b=next((a,b) for a,b in dividers if a[0]==b[0])
        edge=layout.connections[0];x=a[0];middle=(a[1]+b[1])//2
        self.assertFalse(layout.divider_crossings(replace(edge,points=((x-10,a[1]),(x+10,a[1])))))
        self.assertFalse(layout.divider_crossings(replace(edge,points=(a,b))))
        self.assertEqual(len(layout.divider_crossings(replace(edge,points=((x-10,middle),(x+10,middle))))),1)
        self.assertTrue(any(layout.divider_crossings(c) for c in layout.connections))
        self.assertTrue(all(p.element.numeric.value.text=='.25' for p in layout.placements))

    def test_injected_layout_cannot_override_declared_presentation(self):
        from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
        from test_equipment_performance import fixture
        class Altered(PerformanceLayout):
            def build(self,studio):
                layout=super().build(studio)
                entries=list(layout.placements)
                i=next(i for i,p in enumerate(entries) if p.presentation is Presentation.COMPACT)
                entries[i]=replace(entries[i],presentation=Presentation.TINY)
                return replace(layout,placements=tuple(entries))
        class Config(EquipmentStudioConfig):
            def get_layout_class(self): return Altered
        song,studio,binding=fixture()
        with self.assertRaisesRegex(ValueError,'presentation'):
            EquipmentStudio(studio,Config).session(song,binding)

    def test_compact_measurement_uses_the_same_wrap_as_painting(self):
        from PIL import Image
        from submediant.performance_layout import DisplayPlacement,DisplayId,Rect
        element=replace(panel('Test').elements[0],label='abcdefghijklmnop abcdefghijklmnop')
        skin=skin_factory().bind(GUITAR).renderer
        width,height=skin.measure(element,Presentation.COMPACT)
        placement=DisplayPlacement(DisplayId(('root',),'level'),'Test',element,Rect(0,0,width,height),Presentation.COMPACT)
        with patch.object(skin,'text') as painter:
            skin.compact(Image.new('RGB',(width,height)),GUITAR,placement)
        self.assertTrue(all(call.args[2][1]+10<=height for call in painter.call_args_list))
        self.assertEqual([call.args[3] for call in painter.call_args_list],skin.compact_lines(element,Presentation.COMPACT,width))

    def test_dynamic_compact_and_tiny_values_are_never_baked_into_base(self):
        from submediant.equipment_studio import EquipmentStudio
        from test_equipment_performance import fixture
        song,studio,binding=fixture();session=EquipmentStudio(studio).session(song,binding);result=session.render()
        skin=session.video.boards.skins.bind(GUITAR).renderer
        with patch.object(skin,'compact',wraps=skin.compact) as painter:
            board=session.video.boards.create(result,song.title,studio,None,studio.skin)
            self.assertTrue(all(call.args[2].element.signal is None for call in painter.call_args_list))
            painter.reset_mock()
            with patch.object(skin,'paint_flow',wraps=skin.paint_flow) as flow_painter:
                board.frame(0,12)
                self.assertTrue(flow_painter.called)
                self.assertTrue(flow_painter.call_args.args[3])

    def test_compact_rms_boundaries_and_explicit_overrange(self):
        from submediant.equipment_skins import compact_rms_text
        cases=((0,'.00'),(.00125,'.12'),(.00135,'.14'),(.0999,'9.99'),(.09991,'10.0'),
            (.999,'99.9'),(.99901,'100'),(9.99,'999'),(9.99001,'---'))
        for rms,expected in cases:
            with self.subTest(rms=rms): self.assertEqual(compact_rms_text(rms),expected)

    def test_wide_fallback_glyphs_fit_compact_and_tiny_regions(self):
        from submediant.visual import font
        from PIL import ImageFont
        element=replace(panel('Test').elements[0],label='W'*23)
        skin=skin_factory().bind(GUITAR).renderer
        for mode in (Presentation.COMPACT,Presentation.TINY):
            width,height=skin.measure(element,mode)
            size=10 if mode is Presentation.TINY else 9
            limit=width if mode is Presentation.TINY else width-66
            lines=skin.compact_lines(element,mode,width)
            for chosen_font in (font(size),ImageFont.load_default(size=size)):
                for line in lines:
                    left,top,right,bottom=chosen_font.getbbox(line)
                    self.assertLessEqual(right-left,limit)
                self.assertLessEqual(2+(len(lines)-1)*(12 if mode is Presentation.TINY else 10)+bottom,height)
