"""Rich text preserves hierarchy, values and exact signal-flow identities."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from equipment_render_support import skin_factory
from submediant.component_model import ComponentDefinition,ComponentPanel,Presentation
from submediant.performance_layout import PerformanceLayout,required_connection_ids
from submediant.text_flow import (FlowFont,TextMetrics,TextRole,TextFlowBlock,
    flow_tokens,wrap_tokens,text_level)
from submediant.skin_model import GUITAR
from test_compact_panels import panel


def leaf(name): return ComponentDefinition(name,name,(),panel=panel(name))
def branch(name,*children): return ComponentDefinition(name,name,(),children=children,panel=panel(name))


def document(component,width=800,metrics=None):
    tokens=flow_tokens(component,(component.id,),Presentation.TINY)
    metrics=metrics or TextMetrics(FlowFont())
    words,height=wrap_tokens(tokens,width,metrics)
    return TextFlowBlock((component.id,),tokens,words,metrics.font,0,0,width,height)


class TextFlowTests(unittest.TestCase):
    def test_structural_separators_promote_pipe_line_and_paragraph(self):
        inline=branch('inline',leaf('a'),leaf('b'))
        lines=branch('lines',inline,branch('other',leaf('c'),leaf('d')))
        paragraphs=branch('paragraphs',lines,replace(lines,id='next',panel=panel('next')))
        for root,level in ((inline,1),(lines,2),(paragraphs,3)):
            with self.subTest(root=root.id): self.assertEqual(text_level(root,Presentation.TINY),level)
        self.assertIn(' | ',document(inline).plain_text)
        self.assertIn('\nother',document(lines).plain_text)
        self.assertIn('\n\nnext',document(paragraphs).plain_text)
        mixed=branch('mixed',leaf('a'),inline)
        self.assertIn('\ninline',document(mixed).plain_text)
        self.assertEqual(document(paragraphs,400).plain_text,document(paragraphs,1200).plain_text)

    def test_wraps_only_on_spaces_and_labels_are_bold_values_normal(self):
        element=replace(panel('Test').elements[0],label='A multiword label')
        root=replace(leaf('root'),panel=ComponentPanel('Root panel',(element,)))
        flow=document(root,180)
        self.assertTrue(all(w.token.text in ('Root','panel','A','multiword','label:','.25') for w in flow.words))
        self.assertTrue(all(w.token.bold for w in flow.words if w.token.role in (TextRole.LABEL,TextRole.TITLE)))
        self.assertTrue(all(not w.token.bold for w in flow.words if w.token.role is TextRole.VALUE))
        self.assertTrue(all(w.x+w.width<=180 for w in flow.words))
        bad=replace(root,panel=ComponentPanel('W'*100,(element,)))
        with self.assertRaisesRegex(ValueError,'Unbreakable word'): document(bad,180)

    def test_pipe_cannot_be_orphaned_at_start_of_soft_wrapped_line(self):
        flow=document(branch('root',leaf('first'),leaf('second')),200)
        first={}
        for word in flow.words: first.setdefault(word.y,word.token)
        self.assertTrue(all(token.role is not TextRole.SEPARATOR for token in first.values()))

    def test_real_guitar_preserves_fields_groups_links_and_parent_knobs(self):
        from test_equipment_performance import fixture
        from submediant.equipment_studio import EquipmentStudio
        song,studio,binding=fixture();session=EquipmentStudio(studio).session(song,binding)
        layout=session.plan.layout
        layout.validate_connections(studio,binding)
        self.assertEqual(len(layout.text_flows),1)
        self.assertEqual(set(layout.element_ids),set(session.plan.display_ids))
        textual={c.id for c in layout.connections if c.text_flow}
        routed={c.id for c in layout.connections if not c.text_flow}
        self.assertFalse(textual&routed)
        self.assertEqual(textual|routed,required_connection_ids(studio,binding))
        self.assertTrue(textual);self.assertTrue(routed)
        knobs=[p for p in layout.placements if p.id.path==('guitar',) and p.element.numeric]
        self.assertEqual(len(knobs),4);self.assertTrue(all(p.text_flow is None for p in knobs))
        flow=layout.text_flows[0]
        self.assertTrue(all(any(w.token.path==g.path and w.token.role is TextRole.TITLE for w in flow.words) for g in layout.groups if g.text_flow))
        # No Pillow is needed to compile conservative audio-only text geometry.
        self.assertFalse(any(c.source.path==('guitar','strings','string-1','slide') and c.target.path==('guitar','strings','string-2','slide') for c in layout.connections))

    def test_video_preflight_uses_selected_font_and_rejects_changed_text(self):
        from submediant.equipment_studio import EquipmentStudio,EquipmentStudioConfig
        from submediant.equipment_skins import GuitarSkin
        from submediant.performance_execution import compile_performance
        from test_equipment_performance import fixture
        class LargeFont(GuitarSkin):
            def flow_metrics(self,*,exact=False): return TextMetrics(replace(FlowFont.system(),size=13,cell=max(10,FlowFont.system().cell),line_height=22),exact=exact)
        class Config(EquipmentStudioConfig):
            def get_guitar_skin_class(self): return LargeFont
        song,studio,binding=fixture();session=EquipmentStudio(studio,Config).session(song,binding)
        plan=compile_performance(song,studio,binding,session.layout,video=True)
        flow=plan.layout.text_flows[0]
        self.assertEqual(flow.font.size,13)
        for word in flow.words:
            self.assertLessEqual(TextMetrics(flow.font,exact=True).width(word.token.text,word.token.bold),word.width)
        tokens=list(flow.tokens);tokens[0]=replace(tokens[0],text='Wrong')
        words=tuple(replace(w,token=tokens[0]) if w.token is flow.tokens[0] else w for w in flow.words)
        altered=replace(flow,tokens=tuple(tokens),words=words)
        layout=replace(plan.layout,text_flows=(altered,))
        with self.assertRaisesRegex(ValueError,'declared title'): layout.validate_connections(studio,binding)

    def test_dynamic_slots_are_fixed_across_digit_boundaries(self):
        from submediant.component_model import DisplayElement,DisplayKind,SignalRef
        from submediant.equipment_skins import compact_rms_text
        e=DisplayElement('out','Output',DisplayKind.METER,signal=SignalRef(('root',),'out'))
        root=replace(leaf('root'),panel=ComponentPanel('Root',(e,)))
        flow=document(root,400,TextMetrics(FlowFont.system(),exact=True))
        word=next(w for w in flow.words if w.token.role is TextRole.VALUE)
        metrics=TextMetrics(flow.font,exact=True)
        for rms in (0,.0999,.09991,.999,.99901,9.99,10):
            self.assertLessEqual(metrics.width(compact_rms_text(rms)),word.width)
        self.assertEqual(tuple(flow.words),document(root,400,TextMetrics(FlowFont.system(),exact=True)).words)

    def test_flow_boundary_expands_to_fit_all_declared_ports(self):
        from submediant.component_model import Port,PortKind,Direction
        from submediant.performance_layout import port_point
        child=leaf('child')
        compact=branch('compact',child)
        ports=tuple(Port(f'p{i}',PortKind.AUDIO,Direction.OUTPUT,required=False) for i in range(5))
        compact=replace(compact,ports=ports,children_presentation=Presentation.COMPACT)
        root=replace(branch('root',compact),children_presentation=Presentation.COMPACT)
        studio=SimpleNamespace(devices=(SimpleNamespace(component=root,skin=GUITAR),),connections=())
        layout=PerformanceLayout(skin_factory()).build(studio)
        layout.validate_connections(studio,SimpleNamespace(assignments=()))
        group=next(g for g in layout.groups if g.path==('root','compact'))
        self.assertTrue(all(group.box.y<=port_point(group,p.id)[1]<=group.box.bottom for p in ports))

    def test_titles_and_links_cannot_escape_group_or_canvas(self):
        from test_equipment_performance import fixture
        from submediant.equipment_studio import EquipmentStudio
        song,studio,binding=fixture();layout=EquipmentStudio(studio).session(song,binding).plan.layout
        flow=layout.text_flows[0]
        words=(replace(flow.words[0],x=0,y=0),*flow.words[1:])
        with self.assertRaisesRegex(ValueError,'escaped'):
            altered=replace(flow,words=words,x=0,y=0,width=flow.x+flow.width,height=flow.y+flow.height)
            replace(layout,text_flows=(altered,))
