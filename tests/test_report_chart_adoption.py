"""Exercise migrated report entrypoints with synthetic frozen observations."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
try:
    import unchartable
except ImportError:
    raise unittest.SkipTest('Install the charts extra to test report rendering')
from PIL import Image
from submediant.report_charts import save_report


class ReportChartAdoptionTests(unittest.TestCase):
    def test_report_entrypoints_preserve_measurements(self):
        from scripts.matched_bowed_reference_study import plot as matched
        from scripts.bowed_matched_analysis_report import plot as factorial
        from scripts.bowed_resonance_study import plot as resonance
        from scripts.luthier_buzz_study import plot as buzz
        from scripts.luthier_broad_report import plot as broad
        families = ('violin', 'viola', 'cello')
        summaries = [dict(family=f, resolvedStratum='all', pairs=12,
                          **{m: dict(referenceReference=10, modelIowa=20, modelTinysol=30)
                             for m in ('medianHarmonicDistance','medianAbsoluteDistance')}) for f in families]
        scores = [dict(family=f, source='tinysol', role='nontraining', processed=False,
                       quality='all', arm=a, condition=c, score=10+i)
                  for f in families for i, (a,c) in enumerate((('old-layer-independent','flat'),
                      ('old-layer-independent','matched'), ('new-layer-independent','flat'),
                      ('new-layer-independent','matched')))]
        sustained = [dict(family=f, source=s, recordings=20,
                          bands=[dict(lowHz=40*2**i, highHz=80*2**i, medianDeltaDb=i-2,
                                      recordings=5 if i==3 else 20) for i in range(8)],
                          harmonics=[dict(medianDeltaDb=i/3-2, recordings=5 if i==3 else 20) for i in range(16)])
                     for f in families for s in ('iowa','tinysol')]
        isolation = {n: dict(percentileError=20+i, shapeError=10+i,
                             interior=dict(predicted=dict(offFraction=.1,highHarmonicFraction=.3),
                                           reference=dict(offFraction=.2,highHarmonicFraction=.4)))
                     for i,n in enumerate(('pitched-only','baseline-tonal','baseline-full',
                                           'coupled-tonal','coupled-full','coupled-rebalanced'))}
        names = ('baseline','excitation-iowa','body-iowa','cross-iowa','excitation-tinysol','body-tinysol','cross-tinysol','excitation-pooled','body-pooled','cross-pooled')
        broad_summary = dict(nontraining={name: dict(iowa=i, tinysol=i+2) for i,name in enumerate(names)})
        cases = ((matched, (summaries,), 'matched-variability.png', (10,10,10)),
                 (factorial, (scores,[]), 'performance-factorial.png', (10,11,12,13)),
                 (resonance, (sustained,[]), 'persistent-shape.png', (-2,-1,0,None,2,3,4,5)),
                 (buzz, (isolation,), 'buzz-isolation.png', (20,21,22,23,24,25)),
                 (broad, (broad_summary,5), 'broad-results.png', tuple(range(10))))
        with tempfile.TemporaryDirectory() as directory:
            for function,args,filename,expected in cases:
                with self.subTest(report=filename), patch('submediant.report_charts.save_report', wraps=save_report) as render:
                    function(Path(directory), *args)
                    charts = render.call_args.args[1]
                    self.assertEqual(charts[0].series[0].values, expected)
                    image = Image.open(io.BytesIO((Path(directory)/filename).read_bytes()))
                    self.assertEqual(image.format, 'PNG')
                    self.assertGreater(image.width, 1000)
                    if function is resonance:
                        self.assertEqual(charts[0].x_axis.scale.kind, 'log')
                    if function is buzz:
                        self.assertEqual(charts[2].series[1].values, (20,)*6)
