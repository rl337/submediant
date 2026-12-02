"""Shared report rendering preserves observations and supports both backends."""
import io
import unittest
import xml.etree.ElementTree as ET

from pyiv import get_injector
try:
    from unchartable import Chart, Series, Axis, Scale
except ImportError:
    raise unittest.SkipTest('Install the charts extra to test report rendering')
from submediant.report_charts import ReportCharts, ReportChartConfig, PNGReportChartConfig


class ReportChartTests(unittest.TestCase):
    def test_report_backends_and_missing_observations(self):
        from PIL import Image
        chart = Chart(('a', 'b', 'c'), (Series('Measured', (1, None, 3)),),
                      kind='line', x_values=(10, 100, 1000),
                      x_axis=Axis(Scale('log')), title='Missing stays missing')
        for config, media in ((ReportChartConfig, 'image/svg+xml'),
                              (PNGReportChartConfig, 'image/png')):
            with self.subTest(config=config):
                service = get_injector(config).inject(ReportCharts)
                result = service.render((chart, chart), title='Frozen observations',
                                        caption='No fitting or audio execution.', columns=2)
                self.assertEqual(result.media_type, media)
                if media == 'image/png':
                    image = Image.open(io.BytesIO(result.data))
                    self.assertEqual(image.size, (1936, 646))
                    self.assertGreater(len(image.getcolors(image.width*image.height)), 100)
                else:
                    root = ET.fromstring(result.data)
                    self.assertTrue(root.tag.endswith('svg'))
                    self.assertGreater(len(list(root.iter())), 20)
                self.assertEqual(chart.series[0].values, (1, None, 3))

    def test_config_override_is_used(self):
        from unchartable import FigureService
        class RecordingFigures:
            def render(self, figure):
                return figure
        class Custom(ReportChartConfig):
            def configure(self):
                super().configure()
                self.register_instance(FigureService, RecordingFigures())
        service = get_injector(Custom).inject(ReportCharts)
        figure = service.render((Chart(('A',), (Series('Value', (2,)),)),))
        self.assertEqual(figure.width, 976)

    def test_invalid_layout_fails(self):
        service = get_injector(ReportChartConfig).inject(ReportCharts)
        for charts, columns in (((), 1), ((Chart(('A',), (Series('V', (1,)),)),), 0)):
            with self.subTest(columns=columns), self.assertRaises(ValueError):
                service.render(charts, columns=columns)

    def test_reference_band_report_native_layout(self):
        from PIL import Image
        labels = tuple(f'{a}–{b}' for a,b in zip(
            (0,35,70,140,280,560,1120,2240,4480,8000,10000),
            (35,70,140,280,560,1120,2240,4480,8000,10000,12000)))
        share = Chart(labels, tuple(Series(name, (100/11,)*11)
                                   for name in ('reference','original','selected')),
                      title='violin: 11/11 resolved bands (Hz)',
                      y_label='Share of each recording energy (%)')
        removal = Chart(tuple(str(i) for i in range(12)),
                        (Series('original', tuple(range(12))), Series('selected', (None,)*11+(0,))),
                        kind='line', x_values=tuple(range(12)),
                        title='violin: full-domain score at zero; same removal order',
                        x_label='Bands removed in selected-model match order',
                        y_label='Remaining framewise magnitude NRMSE (%)')
        result = get_injector(PNGReportChartConfig).inject(ReportCharts).render(
            (share,removal)*3, columns=2, panel_width=1500)
        image = Image.open(io.BytesIO(result.data))
        self.assertEqual(image.size, (3048,1624))
