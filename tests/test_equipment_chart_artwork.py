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

    def test_native_observations_keep_bins_gaps_and_bounds(self):
        from unchartable import CompactWaveform, CompactSpectrum
        from unittest.mock import patch
        artwork = get_injector(EquipmentViewConfig()).inject(EquipmentChartArtwork)
        with patch.object(artwork, 'observation', wraps=artwork.observation) as draw:
            fragment=artwork.waveform((10,20,100,140),(0,1,4,6),((-1,.5),(None,None),(-.5,1)),(-1,1))
            model=draw.call_args.args[1]
            self.assertIsInstance(model,CompactWaveform)
            self.assertEqual(model.edges,(0,1,4,6))
            self.assertEqual(model.minima,(-1,None,-.5))
            root=ET.fromstring('<g>'+fragment+'</g>')
            bins=[n for n in root.iter() if n.tag.rsplit('}',1)[-1]=='rect']
            # The two visible bins retain their unequal supplied widths.
            widths=[float(n.attrib['width']) for n in bins if float(n.attrib['width'])<100]
            self.assertAlmostEqual(widths[-1]/widths[-2],2)
            spectrum=artwork.spectrum((10,200,200,140),(20,100,1000),(-90,None,-10),(0,12000),(-120,0))
            combined=ET.fromstring('<g>'+fragment+spectrum+'</g>')
            ids=[n.attrib['id'] for n in combined.iter() if 'id' in n.attrib]
            self.assertEqual(len(ids),len(set(ids)), 'Composed plots must not reuse SVG IDs')
            model=draw.call_args.args[1]
            self.assertIsInstance(model,CompactSpectrum)
            self.assertEqual(model.positions,(20,100,1000))
            self.assertEqual(model.values,(-90,None,-10))
            self.assertEqual(model.domain,(-120,0))
        root=ET.fromstring('<g>'+artwork.meter((10,20,100,20),.25)+'</g>')
        bar=next(n for n in root.iter() if n.tag.rsplit('}',1)[-1]=='rect')
        self.assertEqual(float(bar.attrib['width']),25)

    def test_native_catalogue_does_not_load_legacy_assets(self):
        from unittest.mock import patch
        from unchartable import SchematicSymbols as NativeSymbols
        with patch('submediant.schematic_symbols.files',side_effect=AssertionError('legacy catalogue read')):
            symbols=get_injector(EquipmentViewConfig()).inject(SchematicSymbols)
        native=NativeSymbols()
        for record in symbols.symbols:
            metadata=native.metadata(record.id)
            self.assertEqual(record.anchors,tuple((int(x*64),int(y*64)) for _,x,y in metadata.anchors))
            for alias in metadata.aliases:self.assertEqual(symbols.resolve(alias),record)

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
