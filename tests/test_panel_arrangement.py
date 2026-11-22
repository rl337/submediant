"""Layout-only containers preserve equipment identity and measured content."""
from dataclasses import replace
from types import SimpleNamespace
import unittest

from equipment_render_support import skin_factory
from submediant.component_model import ComponentDefinition,ComponentPanel,DisplayElement,DisplayKind,identity
from submediant.performance_layout import PerformanceLayout,Rect
from submediant.panel_arrangement import RowContainer,ColumnContainer,DisplayItem,ChildPanelItem,ChildPanels


def setting(id_):return DisplayElement(id_,id_,DisplayKind.SETTING,value='1')


class PanelArrangementTests(unittest.TestCase):
    def layout(self,component,hardware=False):
        from submediant.equipment_model import EquipmentLayoutStyle
        studio=SimpleNamespace(devices=(SimpleNamespace(id=component.id,component=component,
            resolved_skin=lambda fallback:fallback),),connections=(),
            layout_style=EquipmentLayoutStyle.TABLETOP if hardware else EquipmentLayoutStyle.COMPOUND,
            tabletop_width=1420,topological_order=lambda:(component.id,))
        from submediant.skin_model import ATOMCORE
        studio.skin=ATOMCORE
        return PerformanceLayout(skin_factory()).build(studio)

    def test_nested_containers_position_controls_relative_to_bank_in_both_engines(self):
        arrangement=ColumnContainer((RowContainer((DisplayItem('s1'),DisplayItem('s2'))),
            RowContainer((DisplayItem('volume'),DisplayItem('tone')))))
        component=ComponentDefinition('g','Guitar',(),panel=ComponentPanel('Guitar',
            tuple(setting(k) for k in ('s1','s2','volume','tone'))),arrangement=arrangement)
        for hardware in (False,True):
            with self.subTest(hardware=hardware):
                layout=self.layout(component,hardware);boxes={p.id.element:p.box for p in layout.placements}
                self.assertEqual(boxes['s1'].x,boxes['s2'].x)
                self.assertLess(boxes['s1'].bottom,boxes['s2'].y)
                self.assertGreater(boxes['volume'].x,boxes['s1'].right)
                self.assertEqual(boxes['volume'].x,boxes['tone'].x)
                self.assertEqual(len(layout.groups),1)
                self.assertEqual(len(layout.placements),4)

    def test_child_layout_preserves_paths_and_controls_outside_enclosure(self):
        children=tuple(ComponentDefinition(k,k,(),panel=ComponentPanel(k,(setting('value'),))) for k in ('a','b'))
        component=ComponentDefinition('p','Parent',(),children=children,panel=ComponentPanel('Parent',(setting('level'),)),
            arrangement=ColumnContainer((ChildPanels(RowContainer((ChildPanelItem('a'),ChildPanelItem('b')))),DisplayItem('level'))))
        for hardware in (False,True):
            with self.subTest(hardware=hardware):
                layout=self.layout(component,hardware);groups={g.path:g for g in layout.groups};parent=groups[('p',)]
                a,b=groups[('p','a')],groups[('p','b')]
                self.assertEqual(a.box.x,b.box.x)
                self.assertLess(a.box.bottom,b.box.y)
                control=next(p for p in layout.placements if p.id.path==('p',))
                self.assertGreater(control.box.x,parent.enclosure.right)
                self.assertEqual(len(parent.dividers),1)

    def test_complete_typed_bounded_layout_contract(self):
        base=ComponentDefinition('p','P',(),panel=ComponentPanel('P',(setting('a'),setting('b'))))
        for arrangement in (RowContainer((DisplayItem('a'),)),
                            RowContainer((DisplayItem('a'),DisplayItem('a'),DisplayItem('b'))),
                            RowContainer((DisplayItem('a'),DisplayItem('unknown'))),
                            RowContainer((DisplayItem('a'),ChildPanelItem('b')))):
            with self.subTest(arrangement=arrangement),self.assertRaises(ValueError):replace(base,arrangement=arrangement)
        for value in ((),('wrong',)):
            with self.assertRaises(ValueError):RowContainer(value)
        nested=DisplayItem('a')
        with self.assertRaises(ValueError):
            for _ in range(20):nested=RowContainer((nested,))

    def test_arrangement_is_not_execution_identity(self):
        base=ComponentDefinition('p','P',(),panel=ComponentPanel('P',(setting('a'),setting('b'))))
        changed=replace(base,arrangement=RowContainer((DisplayItem('a'),DisplayItem('b'))))
        self.assertEqual(identity(base),identity(changed))

    def test_skin_minimum_sizes_and_no_silent_wrapping(self):
        component=ComponentDefinition('wide','Wide',(),panel=ComponentPanel('Wide',tuple(setting(f'v{i}') for i in range(32))),
            arrangement=ColumnContainer(tuple(DisplayItem(f'v{i}') for i in range(32))))
        for hardware in (False,True):
            with self.subTest(hardware=hardware),self.assertRaises(ValueError):self.layout(component,hardware)

    def test_controls_can_surround_child_region_on_all_four_sides(self):
        child=ComponentDefinition('child','Child',(),panel=ComponentPanel('Child',(setting('value'),)))
        arrangement=RowContainer((DisplayItem('top'),
            ColumnContainer((DisplayItem('left'),ChildPanels(RowContainer((ChildPanelItem('child'),))),DisplayItem('right'))),
            DisplayItem('bottom')))
        root=ComponentDefinition('p','Parent',(),children=(child,),panel=ComponentPanel('Parent',
            tuple(setting(k) for k in ('top','left','right','bottom'))),arrangement=arrangement)
        for hardware in (False,True):
            with self.subTest(hardware=hardware):
                layout=self.layout(root,hardware);enclosure=layout.groups[0].enclosure
                boxes={p.id.element:p.box for p in layout.placements if p.id.path==('p',)}
                self.assertLess(boxes['top'].bottom,enclosure.y)
                self.assertLess(boxes['left'].right,enclosure.x)
                self.assertGreater(boxes['right'].x,enclosure.right)
                self.assertGreater(boxes['bottom'].y,enclosure.bottom)

    def test_invalid_child_region_and_untyped_arrangement_rejected(self):
        child=ComponentDefinition('child','Child',())
        for arrangement in ('row',RowContainer((ChildPanelItem('child'),))):
            with self.subTest(arrangement=arrangement),self.assertRaises(ValueError):
                ComponentDefinition('p','P',(),children=(child,),arrangement=arrangement)
        with self.assertRaises(ValueError):ChildPanels(RowContainer((DisplayItem('value'),)))
        with self.assertRaises(ValueError):RowContainer(tuple(DisplayItem(f'v{i}') for i in range(257)))

    def test_hidden_child_region_is_removed_without_extra_space_or_groups(self):
        from submediant.component_model import Presentation
        child=ComponentDefinition('child','Child',(),panel=ComponentPanel('Child',(setting('value'),)))
        root=ComponentDefinition('p','Parent',(),children=(child,),panel=ComponentPanel('Parent',(setting('level'),)),
            children_presentation=Presentation.COMPACT,exposed_interface_only=True,
            arrangement=RowContainer((DisplayItem('level'),ChildPanels(RowContainer((ChildPanelItem('child'),))))))
        for hardware in (False,True):
            with self.subTest(hardware=hardware):
                layout=self.layout(root,hardware)
                self.assertEqual(len(layout.groups),1)
                self.assertIsNone(layout.groups[0].enclosure)
                self.assertEqual(len(layout.visibility.hidden),1)
                self.assertEqual(len(layout.placements),1)

    def test_arranged_descendant_survives_ancestor_tiny_text_compaction(self):
        from submediant.component_model import Presentation
        child=ComponentDefinition('child','Child',(),panel=ComponentPanel('Child',(setting('a'),setting('b'))),
            arrangement=RowContainer((DisplayItem('a'),DisplayItem('b'))))
        middle=ComponentDefinition('middle','Middle',(),children=(child,),children_presentation=Presentation.COMPACT)
        root=ComponentDefinition('p','P',(),children=(middle,),children_presentation=Presentation.COMPACT)
        layout=self.layout(root);group=next(g for g in layout.groups if g.path==('p','middle','child'))
        self.assertIs(group.presentation,Presentation.TINY)
        self.assertIsNone(group.text_flow)
        self.assertFalse(layout.text_flows)
        boxes={p.id.element:p.box for p in layout.placements}
        self.assertLess(boxes['a'].bottom,boxes['b'].y)

    def test_parameter_projection_transforms_only_authorized_display_changes(self):
        from submediant.equipment_binding_resolution import project_component,ParameterProjection
        from submediant.parameter_bindings import ParameterNode,ParameterResolver
        from submediant.component_model import SignalRef
        root=ComponentDefinition('p','P',(),panel=ComponentPanel('P',(setting('kept'),
            DisplayElement('out','Output',DisplayKind.METER,signal=SignalRef(('p',),'out')))),
            arrangement=RowContainer((DisplayItem('out'),DisplayItem('kept'))))
        alias=DisplayElement('alias','Alias',DisplayKind.METER,signal=SignalRef(('p',),'out'))
        projection=ParameterProjection(ParameterResolver().resolve(ParameterNode('p')),'p',root_displays=(alias,))
        projected=project_component(root,projection)
        layout=self.layout(projected)
        self.assertEqual({p.id.element for p in layout.placements},{'kept','alias'})
        self.assertIsNotNone(projected.arrangement)

    def test_real_instrument_banks_keep_audio_paths_and_skin_minima(self):
        import numpy as np
        from unittest.mock import patch
        from submediant import EquipmentStudio
        from submediant.xylophone_equipment import XylophoneDefinition
        from submediant.component_model import DisplayOrientation
        from test_xylophone_equipment import fixture
        song,definition,binding=fixture();original=XylophoneDefinition.component
        arranged=EquipmentStudio(definition).session(song,binding).render()
        with patch.object(XylophoneDefinition,'component',property(lambda self:replace(original.fget(self),arrangement=None))):
            plain=EquipmentStudio(definition).session(song,binding).render()
        self.assertEqual(arranged.wav,plain.wav)
        self.assertEqual(arranged.render_id,plain.render_id)
        for ref in arranged.signals:np.testing.assert_array_equal(arranged.signals[ref],plain.signals[ref])
        self.assertNotEqual(arranged.layout.diagram_identity,plain.layout.diagram_identity)
        bars=[p for p in arranged.layout.placements if p.id.element.startswith('bar-')]
        self.assertEqual(len(bars),19)
        self.assertEqual(len({p.box.y for p in bars}),1)
        self.assertTrue(all(a.box.right<b.box.x for a,b in zip(bars,bars[1:])))
        self.assertTrue(all(p.element.orientation is DisplayOrientation.VERTICAL and p.box.height>p.box.width for p in bars))
        from test_equipment_performance import fixture as guitar_fixture
        from submediant.equipment_model import GuitarDefinition
        song,definition,binding=guitar_fixture()
        definition=replace(definition,devices=tuple(replace(d,string_leds=True,show_components=False) if isinstance(d,GuitarDefinition) else d for d in definition.devices))
        session=EquipmentStudio(definition).session(song,binding)
        strings=[p for p in session.plan.layout.placements if p.id.element.startswith('string_')]
        self.assertEqual(len(strings),6)
        self.assertEqual(len({p.box.x for p in strings}),1)
        self.assertTrue(all(a.box.bottom<b.box.y for a,b in zip(strings,strings[1:])))
        session.plan.layout.validate_connections(session.plan.effective_studio,binding)
        original=GuitarDefinition.component
        arranged=session.render()
        with patch.object(GuitarDefinition,'component',property(lambda self:replace(original.fget(self),arrangement=None))):
            plain=EquipmentStudio(definition).session(song,binding).render()
        self.assertEqual(arranged.wav,plain.wav)
        self.assertEqual(arranged.render_id,plain.render_id)
        for ref in arranged.signals:np.testing.assert_array_equal(arranged.signals[ref],plain.signals[ref])

    def test_packing_keeps_gap_on_every_side_after_filling_holes(self):
        from submediant.tabletop_layout import _pack
        items=[('bass',374,344),('drums',690,312),('lead',387,539),('rhythm',387,539),
               ('bass-amp',360,241),('lead-amp',366,250),('rhythm-amp',364,247),
               ('mix',2637,1272),('room',359,138),('master',361,199)]
        priority={key:i for i,(key,_,_) in enumerate(items)}
        packed,_=_pack(items,2800,gap=75,priority=priority.__getitem__)
        for i,(key,box) in enumerate(packed):
            for other,peer in packed[:i]:
                self.assertTrue(box.right+75<=peer.x or peer.right+75<=box.x or box.bottom+75<=peer.y or peer.bottom+75<=box.y,(key,other))

    def test_hidden_tiny_summaries_survive_arrangements_and_world_translation(self):
        from submediant.component_model import Presentation,DescendantVisibility
        from submediant.panel_visibility import VisibilityPlan
        detail=ComponentDefinition('detail','Detail',(),panel=ComponentPanel('Detail',(setting('value'),)))
        child=ComponentDefinition('child','Child',(),children=(detail,),panel=ComponentPanel('Child',(setting('level'),)),
            children_presentation=Presentation.COMPACT,
            arrangement=RowContainer((DisplayItem('level'),ChildPanels(RowContainer((ChildPanelItem('detail'),))))))
        root=ComponentDefinition('p','Parent',(),children=(child,),children_presentation=Presentation.COMPACT,
            descendant_visibility=DescendantVisibility(2))
        for hardware in (False,True):
            with self.subTest(hardware=hardware):
                layout=self.layout(root,hardware)
                group=next(g for g in layout.groups if g.path==('p','child'))
                self.assertEqual(group.summary.record,VisibilityPlan.derive((root,)).summary(('p','child')))
                self.assertIsNone(group.enclosure)
                control=next(p for p in layout.placements if p.id.path==group.path)
                self.assertGreater(group.summary.flow.y,control.box.bottom)
                self.assertTrue(group.box.contains(Rect(
                    group.summary.flow.x,group.summary.flow.y,group.summary.flow.width,group.summary.flow.height)))
                self.assertEqual(' '.join(t.text for t in group.summary.flow.tokens),group.summary.record.label)
                with self.assertRaisesRegex(ValueError,'duplicated'):
                    replace(group,text_flow=group.path)
        # An explicitly arranged ancestor must also retain the child's summary.
        root=replace(root,arrangement=RowContainer((ChildPanels(RowContainer((ChildPanelItem('child'),))),)))
        for hardware in (False,True):
            layout=self.layout(root,hardware)
            self.assertIsNotNone(next(g for g in layout.groups if g.path==('p','child')).summary)

    def test_orientation_affects_diagram_identity_even_with_unchanged_geometry(self):
        from submediant.component_model import SignalRef,DisplayOrientation
        meter=DisplayElement('out','Output',DisplayKind.LED_STRIP,signal=SignalRef(('p',),'out'))
        root=ComponentDefinition('p','P',(),panel=ComponentPanel('P',(meter,)))
        layout=self.layout(root)
        placement=layout.placements[0]
        changed=replace(layout,placements=(replace(placement,element=replace(meter,orientation=DisplayOrientation.VERTICAL)),))
        self.assertEqual(identity(layout),identity(changed))
        self.assertNotEqual(layout.diagram_identity,changed.diagram_identity)

    def test_guitar_pickup_control_columns_with_output_below(self):
        from submediant.equipment_model import GuitarDefinition
        from submediant.skin_model import GUITAR
        component=GuitarDefinition('g','Guitar',show_components=False,string_leds=True,skin=GUITAR).component
        for hardware in (False,True):
            with self.subTest(hardware=hardware):
                layout=self.layout(component,hardware)
                boxes={p.id.element:p.box for p in layout.placements}
                dials=[boxes[k] for k in ('neck_volume','neck_tone','bridge_volume','bridge_tone')]
                self.assertEqual(dials[0].x,dials[1].x)
                self.assertEqual(dials[2].x,dials[3].x)
                self.assertEqual(dials[0].y,dials[2].y)
                self.assertLess(dials[0].bottom,dials[1].y)
                self.assertLess(dials[2].bottom,dials[3].y)
                self.assertEqual(dials[2].x-dials[0].right,8)
                self.assertEqual(dials[1].y-dials[0].bottom,8)
                self.assertGreater(dials[0].x,max(boxes[f'string_{i}'].right for i in range(1,7)))
                self.assertGreater(boxes['out'].y,max(b.bottom for b in dials))
                self.assertEqual(boxes['out'].x,dials[0].x)
