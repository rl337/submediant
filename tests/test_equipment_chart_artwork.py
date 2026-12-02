"""Default retained equipment views use shared vector drawing without DSP."""
import unittest
import xml.etree.ElementTree as ET
from pyiv import get_injector
from submediant.equipment_representation import EquipmentViewConfig, EquipmentViewRenderer
from submediant.equipment_chart_artwork import EquipmentChartArtwork, SharedSchematicSymbols
from submediant.schematic_symbols import SchematicSymbols


class EquipmentChartArtworkTests(unittest.TestCase):
    def test_default_symbols_preserve_metadata_and_use_shared_vectors(self):
        injector = get_injector(EquipmentViewConfig())
        symbols = injector.inject(SchematicSymbols)
        legacy = SchematicSymbols()
        self.assertIsInstance(symbols, SharedSchematicSymbols)
        self.assertEqual(symbols.symbols, legacy.symbols)
        self.assertEqual(symbols.resolve('cello'), legacy.resolve('cello'))
        self.assertNotEqual(symbols.identity, legacy.identity)
        root = ET.fromstring(symbols.definitions())
        self.assertEqual(len([n for n in root if n.tag.rsplit('}',1)[-1]=='symbol']),53)
        self.assertTrue(any(n.attrib.get('aria-label')=='LUFS' for n in root.iter()))
        self.assertFalse(any(n.tag.rsplit('}',1)[-1]=='text' for n in root.iter()))
        self.assertEqual(symbols.identity,get_injector(EquipmentViewConfig()).inject(SchematicSymbols).identity)

    def test_signal_extrema_and_meter_fraction_survive_serialization(self):
        artwork = get_injector(EquipmentViewConfig()).inject(EquipmentChartArtwork)
        cases = (
            (artwork.signal((10,20,100,140),(((15,20),(15,160)),)), 'polyline', 'points', '15,20 15,160'),
            (artwork.meter((10,20,100,20),.25), 'rect', 'width', '25.0'),
        )
        for fragment,kind,attribute,expected in cases:
            with self.subTest(kind=kind):
                root=ET.fromstring('<g>'+fragment+'</g>')
                node=next(n for n in root.iter() if n.tag.rsplit('}',1)[-1]==kind)
                self.assertEqual(node.attrib[attribute],expected)

    def test_chart_config_override_reaches_default_equipment_renderer(self):
        from unchartable import ChartConfig
        from unchartable.renderers.svg_renderer import SVGRenderer
        class CustomSVG(SVGRenderer):
            pass
        class CustomCharts(ChartConfig):
            def get_renderer_class(self):return CustomSVG
        class CustomEquipment(EquipmentViewConfig):
            def get_chart_config_class(self):return CustomCharts
        renderer=get_injector(CustomEquipment()).inject(EquipmentViewRenderer)
        self.assertIsInstance(renderer.artwork.renderer,CustomSVG)

    def test_non_vector_backend_is_rejected(self):
        from unchartable import PillowChartConfig
        class InvalidConfig(EquipmentViewConfig):
            def get_chart_config_class(self):return PillowChartConfig
        from pyiv.errors import CreationError
        with self.assertRaisesRegex(CreationError,'requires an SVG renderer'):
            get_injector(InvalidConfig()).inject(EquipmentViewRenderer)
