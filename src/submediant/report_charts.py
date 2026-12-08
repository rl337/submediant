"""Report composition over Unchartable; measurement and DSP stay with callers.

Install the charts extra on Python 3.11+. Existing audio-only imports do not load
this module. Config subclasses own fonts, palettes, skin packs and output backends.
Window/Button chrome uses SVG Skin Pack v1 via ChartConfig.get_skin_pack() — not
legacy WidgetSkin chrome methods.
"""
from pyiv import get_injector
from unchartable import (
    ChartConfig, PillowChartConfig, FigureService, Figure, ChartView, Grid,
    MeasuredColumn, Sized, TextBlock, SkinPack,
)


class ReportCharts:
    """Render measured report panels without normalizing or recomputing data."""
    def __init__(self, figures: FigureService):
        self.figures = figures

    def render(self, charts, *, title='', caption='', columns=1, panel_width=944):
        charts = tuple(charts)
        if not charts or type(columns) is not int or not 1 <= columns <= len(charts):
            raise ValueError('Reports need charts and a valid column count')
        if type(panel_width) is not int or not 320 <= panel_width <= 4064:
            raise ValueError('Report panel width must be between 320 and 4064')
        # Native chart footprints: allocate space before rendering, never resize.
        rows = (len(charts) + columns - 1) // columns
        grid_height = rows * 520 + (rows - 1) * 16
        content = []
        if title:
            content.append(Sized(TextBlock(title, font_size=22), 40))
        if caption:
            content.append(Sized(TextBlock(caption, font_size=14), 30))
        content.append(Sized(Grid(tuple(ChartView(c) for c in charts), columns), grid_height))
        height = grid_height + (40 if title else 0) + (30 if caption else 0) + 12*(len(content)-1) + 32
        return self.figures.render(Figure(MeasuredColumn(tuple(content)),
                                         columns*panel_width+(columns-1)*16+32, height,
                                         background='#ffffff', padding=16))


class ReportChartConfig(ChartConfig):
    """SVG reports; chrome packs come from ChartConfig.get_skin_pack()."""

    def get_report_charts_class(self):
        return ReportCharts

    def configure(self):
        super().configure()
        # Resolve explicitly: upstream FigureService currently defaults a failed
        # optional SkinPack injection to None. Invalid configured packs must fail.
        self.register_instance(SkinPack, self.get_skin_pack())
        self.register(ReportCharts, self.get_report_charts_class())


class PNGReportChartConfig(ReportChartConfig, PillowChartConfig):
    """PNG output through the shared Pillow backend and packaged fonts."""


def save_report(destination, charts, *, config=PNGReportChartConfig, **options):
    """Compose and save one report using an explicitly selected renderer."""
    from pathlib import Path
    result = get_injector(config).inject(ReportCharts).render(charts, **options)
    Path(destination).write_bytes(result.data)
    return result
