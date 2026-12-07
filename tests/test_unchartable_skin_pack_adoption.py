"""Prove Submediant Configs consume Unchartable SVG Skin Pack v1 via loaders."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import unchartable
    from unchartable import (
        Button,
        Figure,
        FigureService,
        SkinPack,
        SkinPackError,
        TextBlock,
        Window,
        load_skin_pack,
        validate_skin_pack,
    )
    from unchartable.components import LayoutContext
    from unchartable.skin_pack.builtin import load_packaged_skin_pack, packaged_skin_pack_root
except ImportError:
    raise unittest.SkipTest('Install the charts/skins extra to test SVG Skin Pack adoption')

from pyiv import get_injector
from submediant.equipment_chart_artwork import EquipmentChartArtwork
from submediant.equipment_representation import EquipmentViewConfig
from submediant.report_charts import PNGReportChartConfig, ReportChartConfig, UNCHARTABLE_PIN


class UnchartableSkinPackAdoptionTests(unittest.TestCase):
    def test_report_config_injects_validated_skin_pack(self):
        for config in (ReportChartConfig, PNGReportChartConfig):
            with self.subTest(config=config.__name__):
                figures = get_injector(config).inject(FigureService)
                pack = figures.skin_pack
                self.assertIsInstance(pack, SkinPack)
                self.assertEqual(pack.manifest.schema, 'svg-skin-pack/v1')
                self.assertIn(pack.manifest.id, ('neutral', 'aqua'))

    def test_equipment_view_config_passes_skin_pack_to_artwork_context(self):
        injector = get_injector(EquipmentViewConfig())
        figures = injector.inject(FigureService)
        artwork = injector.inject(EquipmentChartArtwork)
        self.assertIsInstance(figures.skin_pack, SkinPack)
        captured = []

        def capture(*args, **kwargs):
            context = LayoutContext(*args, **kwargs)
            captured.append(context)
            return context

        with patch('submediant.equipment_chart_artwork.LayoutContext', side_effect=capture):
            artwork.waveform((10, 20, 100, 140), (0, 1), ((-1, 0.5),), (-1, 1))
        self.assertEqual(len(captured), 1)
        self.assertIs(captured[0].skin_pack, figures.skin_pack)

    def test_window_and_button_render_through_pack_loader(self):
        from unchartable import render

        figures = get_injector(ReportChartConfig).inject(FigureService)
        window = figures.render(Figure(Window('Studio', TextBlock('Ready')), width=640, height=360))
        self.assertEqual(window.media_type, 'image/svg+xml')
        self.assertIn(b'<svg', window.data)
        button = render(Button('Export'), config=ReportChartConfig)
        self.assertEqual(button.media_type, 'image/svg+xml')

    def test_packaged_packs_validate_and_refuse_nonconformant(self):
        for pack_id in ('neutral', 'aqua'):
            with self.subTest(pack_id=pack_id):
                root = packaged_skin_pack_root(pack_id)
                validate_skin_pack(root)
                pack = load_packaged_skin_pack(pack_id)
                self.assertEqual(pack.manifest.schema, 'svg-skin-pack/v1')
                self.assertEqual(pack.manifest.id, pack_id)

        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory)
            (bad / 'manifest.json').write_text('{"schema":"not-a-skin-pack"}', encoding='utf-8')
            with self.assertRaises(SkinPackError):
                validate_skin_pack(bad)
            with self.assertRaises(SkinPackError):
                load_skin_pack(bad)

    def test_pin_constant_matches_post_pr_13_merge(self):
        self.assertEqual(UNCHARTABLE_PIN, 'd082e81fa2fd755748da880b11d6d2398ca08892')
        self.assertTrue(hasattr(unchartable, 'load_skin_pack'))
        self.assertTrue(hasattr(unchartable, 'validate_skin_pack'))
