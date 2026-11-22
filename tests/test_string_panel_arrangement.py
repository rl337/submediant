"""String-family interfaces share compact grouping without changing execution."""
from dataclasses import replace
import unittest
from unittest.mock import patch
import numpy as np

from submediant import EquipmentStudio
from submediant.component_model import DisplayKind,SignalRef
from submediant.equipment_model import EquipmentLayoutStyle
from submediant.bowed_equipment import BowedInstrumentDefinition,CelloDefinition
from test_guitar_families import MODELS,session_for
from test_bowed_equipment import short_song,ROOT
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.performance_model import PerformanceBinding


def cello_session(definition=None,style=EquipmentLayoutStyle.COMPOUND):
    studio=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json')
    if definition is not None:studio=replace(studio,devices=(definition,*studio.devices[1:]))
    studio=replace(studio,layout_style=style)
    return EquipmentStudio(studio).session(short_song(),PerformanceBinding.load(ROOT/'examples/performance/grain-and-ember.binding.json'))


class StringPanelArrangementTests(unittest.TestCase):
    def test_all_guitar_and_bass_families_share_ordered_readouts_and_pickup_columns(self):
        for cls in MODELS:
            d=cls('g',cls.__name__,string_leds=True,show_components=False)
            for style in EquipmentLayoutStyle:
                with self.subTest(model=cls.__name__,style=style):
                    session=session_for(d)
                    session=EquipmentStudio(replace(session.studio,layout_style=style)).session(session.song,session.binding)
                    boxes={p.id.element:p.box for p in session.plan.layout.placements if p.id.path==('g',)}
                    strips=[boxes[f'string_{i+1}'] for i in range(d.string_count)]
                    self.assertEqual(len({b.x for b in strips}),1)
                    self.assertTrue(all(a.bottom<b.y for a,b in zip(strips,strips[1:])))
                    self.assertEqual(boxes['neck_volume'].x,boxes['neck_tone'].x)
                    self.assertGreater(boxes['neck_volume'].x,strips[0].right)
                    self.assertGreater(boxes['out'].y,boxes['neck_tone'].bottom)
                    if d.pickup_count==2:
                        self.assertEqual(boxes['bridge_volume'].x,boxes['bridge_tone'].x)
                        self.assertGreater(boxes['bridge_volume'].x,boxes['neck_volume'].right)
                    else:self.assertFalse(any(k.startswith('bridge') for k in boxes))
                    session.plan.layout.validate_connections(session.plan.effective_studio,session.binding)

    def test_bowed_readouts_and_related_controls_in_full_and_hidden_views(self):
        from scripts.check_string_trio import TrioCelloDefinition
        for cls in (CelloDefinition,TrioCelloDefinition):
            for style in EquipmentLayoutStyle:
                with self.subTest(model=cls.__name__,style=style):
                    session=cello_session(cls('cello','Cello'),style)
                    placements=[p for p in session.plan.layout.placements if p.id.path==('cello',)]
                    boxes={p.id.element:p.box for p in placements}
                    strips=[p for p in placements if p.element.kind is DisplayKind.LED_STRIP]
                    self.assertEqual(len(strips),4)
                    self.assertEqual({p.element.signal for p in strips},{SignalRef(('cello','strings'),s.id) for s in session.studio.devices[0].strings})
                    self.assertEqual(len({p.box.x for p in strips}),1)
                    self.assertEqual(boxes['level'].x,boxes['color'].x)
                    self.assertEqual(boxes['body_gain'].x,boxes['bite'].x)
                    self.assertGreater(boxes['level'].x,strips[0].box.right)
                    self.assertGreater(boxes['body_gain'].x,boxes['level'].right)
                    self.assertGreater(boxes['out-signal'].y,max(boxes['color'].bottom,boxes['bite'].bottom))
                    session.plan.layout.validate_coverage(session.plan.display_ids)
                    session.plan.layout.validate_connections(session.plan.effective_studio,session.binding)

    def test_bowed_projection_can_select_some_or_no_string_readouts(self):
        from submediant.component_model import DisplayElement
        for count in (0,2):
            selected=tuple(DisplayElement(f'string_{i+1}',f'String {i+1}',DisplayKind.LED_STRIP,
                signal=SignalRef(('cello','strings'),f'string-{i+1}')) for i in range(count))
            session=cello_session(CelloDefinition('cello','Cello',power_displays=selected))
            root=[p for p in session.plan.layout.placements if p.id.path==('cello',)]
            self.assertEqual(sum(p.element.kind is DisplayKind.LED_STRIP for p in root),count)
            self.assertEqual({p.id.element for p in root if p.element.signal is None},{'level','color','body_gain','bite'})

    def test_bowed_layout_and_new_meters_preserve_every_audio_signal_and_identity(self):
        original=BowedInstrumentDefinition.component
        actual=cello_session().render()
        def legacy(self):
            component=original.fget(self)
            panel=replace(component.panel,elements=tuple(e for e in component.panel.elements if e.kind is not DisplayKind.LED_STRIP))
            return replace(component,panel=panel,arrangement=None)
        with patch.object(BowedInstrumentDefinition,'component',property(legacy)):
            before=cello_session().render()
        self.assertEqual(actual.wav,before.wav)
        self.assertEqual(actual.render_id,before.render_id)
        self.assertEqual(set(actual.signals),set(before.signals))
        for ref in actual.signals:np.testing.assert_array_equal(actual.signals[ref],before.signals[ref])
        self.assertNotEqual(actual.layout.diagram_identity,before.layout.diagram_identity)

    def test_output_grouping_rejects_invalid_counts_even_without_readouts(self):
        from submediant.panel_arrangement import with_readout_bank,RowContainer
        component=CelloDefinition('cello','Cello').component
        for value in (0,-1,True,False,2.0,257):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'output column'):
                with_readout_bank(component,(),RowContainer,output_columns=value)
