"""Qualify external pack configuration without confusing chrome with audio skins."""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

# Only the absent optional package is skippable. An installed old/broken API
# must fail collection, otherwise CI can pass without testing pack adoption.
try:
    import unchartable
except ModuleNotFoundError as exc:
    if exc.name != 'unchartable':
        raise
    raise unittest.SkipTest('Install the charts/skins extra') from exc

from unchartable import (
    Button, Chart, ChartConfig, Figure, FigureService, Series, SkinPackConfig, SkinPackError, Window,
    bake_svg_skin_pack, load_skin_pack,
)
from PIL import Image
from pyiv import get_injector
from pyiv.errors import CreationError
from submediant.equipment_chart_artwork import EquipmentChartArtwork
from submediant.equipment_representation import EquipmentViewConfig
from submediant.report_charts import PNGReportChartConfig, ReportChartConfig, ReportCharts


class UnchartableSkinPackAdoptionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'external'
        bake_svg_skin_pack(SkinPackConfig(
            id='submediant-test', surface='#123456', ink='#abcdef', accent='#b23456',
            title_height=52, padding=20,
        ), self.root)

    def config(self, base, source=None):
        source = self.root if source is None else source
        owner = self

        class External(base):
            def get_skin_pack(self):
                pack = load_skin_pack(source)
                if source.is_file():
                    owner.addCleanup(shutil.rmtree, pack.root)
                return pack
        return External

    def equipment(self, charts):
        class ExternalEquipment(EquipmentViewConfig):
            def get_chart_config_class(self):
                return charts
        return get_injector(ExternalEquipment()).inject(EquipmentChartArtwork)

    def test_external_directory_and_archive_match_in_both_backends(self):
        archive = self.root.parent / 'external.skinpack'
        with ZipFile(archive, 'w') as bundle:
            for path in self.root.iterdir():
                bundle.write(path, path.name)
        figure = Figure(Window('Studio', Button('Export')), width=360, height=200, padding=0)
        for base in (ReportChartConfig, PNGReportChartConfig):
            with self.subTest(backend=base.__name__):
                results = []
                for source in (self.root, archive):
                    service = get_injector(self.config(base, source)).inject(FigureService)
                    self.assertEqual(service.skin_pack.manifest.id, 'submediant-test')
                    results.append(service.render(figure))
                self.assertEqual(results[0].data, results[1].data)
                if base is ReportChartConfig:
                    svg = ET.fromstring(results[0].data)
                    fills = {node.get('fill') for node in svg.iter()}
                    self.assertTrue({'#123456', '#b23456'} <= fills)
                else:
                    image = Image.open(io.BytesIO(results[0].data)).convert('RGB')
                    self.assertEqual(image.size, (360, 200))
                    # Custom insets place the child at x=20,y=72, with padding below.
                    self.assertEqual(image.getpixel((30, 85)), (178, 52, 86))
                    self.assertEqual(image.getpixel((30, 190)), (18, 52, 86))

    def test_equipment_context_uses_external_pack_and_custom_insets(self):
        artwork = self.equipment(self.config(ReportChartConfig))
        fragment = artwork.observation((10, 20, 360, 200), Window('Studio', Button('Export')))
        root = ET.fromstring('<svg>' + fragment + '</svg>')
        self.assertTrue(any(n.get('fill') == '#b23456' for n in root.iter()))
        self.assertTrue(any(n.get('transform') == 'translate(20 72)' for n in root.iter()))

    def test_pack_swap_is_isolated_and_does_not_restyle_measurements(self):
        custom = self.config(ReportChartConfig)
        default = get_injector(ReportChartConfig).inject(FigureService)
        before = default.render(Figure(Button('Export'), width=160, height=64, padding=0)).data
        external = get_injector(custom).inject(FigureService)
        changed = external.render(Figure(Button('Export'), width=160, height=64, padding=0)).data
        self.assertNotEqual(before, changed)
        self.assertEqual(before, get_injector(ReportChartConfig).inject(FigureService).render(
            Figure(Button('Export'), width=160, height=64, padding=0)).data)
        chart = Chart(('a', 'b', 'c'), (Series('retained', (1, None, 3)),), kind='line')
        for base in (ReportChartConfig, PNGReportChartConfig):
            normal = get_injector(base).inject(ReportCharts).render((chart,))
            packed = get_injector(self.config(base)).inject(ReportCharts).render((chart,))
            self.assertEqual(normal.data, packed.data)
        self.assertEqual(chart.series[0].values, (1, None, 3))
        normal, packed = self.equipment(ReportChartConfig), self.equipment(custom)
        for method, args in (
            ('waveform', ((10, 20, 100, 140), (0, 1, 4, 6), ((-1, .5), (None, None), (-.5, 1)), (-1, 1))),
            ('spectrum', ((10, 20, 100, 140), (20, 100, 1000), (-90, None, -10), (0, 12000), (-120, 0))),
            ('meter', ((10, 20, 100, 20), .25)),
        ):
            with self.subTest(component=method):
                self.assertEqual(getattr(normal, method)(*args), getattr(packed, method)(*args))

    def test_invalid_external_pack_fails_in_config_without_default_fallback(self):
        manifest_path = self.root / 'manifest.json'
        manifest = json.loads(manifest_path.read_text())
        for damage in ('schema', 'missing-defs', 'missing-symbol'):
            with self.subTest(damage=damage):
                broken = json.loads(json.dumps(manifest))
                if damage == 'schema':
                    broken['schema'] = 'unsupported/v99'
                elif damage == 'missing-defs':
                    broken['defs_href'] = 'absent.svg'
                else:
                    broken['families']['chrome']['button']['symbol'] = 'absent-symbol'
                manifest_path.write_text(json.dumps(broken))
                for base in (ReportChartConfig, PNGReportChartConfig):
                    with self.assertRaises((SkinPackError, CreationError)) as caught:
                        get_injector(self.config(base)).inject(FigureService)
                with self.assertRaises((SkinPackError, CreationError)) as caught:
                    self.equipment(self.config(ChartConfig))
                self.assertIn({'schema': 'schema', 'missing-defs': 'absent.svg',
                               'missing-symbol': 'absent-symbol'}[damage], str(caught.exception))

    def test_audio_only_imports_do_not_load_chart_or_pillow_dependencies(self):
        code = '''
import importlib.abc
import sys
class BlockVisuals(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'unchartable', 'PIL'}:
            raise AssertionError('Audio import requested ' + fullname)
sys.meta_path.insert(0, BlockVisuals())
import submediant
from submediant.skin_model import SkinDefinition
from submediant.studio import StudioConfig
'''
        result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
