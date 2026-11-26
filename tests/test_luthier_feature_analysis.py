import unittest
import numpy as np
from pyiv import get_injector
from scripts.luthier_assembly_study import AssemblyStudyConfig
from submediant.luthier_feature_analysis import FeatureContributionAnalyzer
from submediant.reference_energy_bands import ReferenceBandAnalyzer


class FeatureAnalysisTests(unittest.TestCase):
    def setUp(self):
        inj=get_injector(AssemblyStudyConfig());self.analyzer=inj.inject(FeatureContributionAnalyzer)
        self.bands=inj.inject(ReferenceBandAnalyzer);t=np.arange(12000)/24000
        self.a=.1*np.sin(2*np.pi*440*t);self.b=.05*np.sin(2*np.pi*1800*t)

    def test_matching_features_shared_edges_and_tail_excess(self):
        reference=self.a+self.b
        schema=self.bands.fit(self.bands.energy.analyze_samples(reference,sample_rate=24000))
        report=self.analyzer.analyze(reference,dict(a=self.a,b=self.b),schema=schema)
        self.assertLess(report['fullErrorPercent'],1e-10)
        self.assertEqual(report['schemaId'],schema.identity)
        self.assertTrue(all(r['totalRemovalDeltaSquaredOverReference']>0 for r in report['features'].values()))
        extra=.02*np.sin(2*np.pi*9000*np.arange(len(reference))/24000)
        report=self.analyzer.analyze(reference,dict(a=self.a,b=self.b,extra=extra),schema=schema)
        self.assertLess(report['features']['extra']['totalRemovalDeltaSquaredOverReference'],0)
        self.assertGreater(sum(report['fullError']['excessOverReference']),0)
        self.assertLess(report['crossPowerConservationError'],1e-10)

    def test_cancellation_does_not_become_additive_error_ownership(self):
        report=self.analyzer.analyze(self.a,dict(a=self.a,cancelling=-self.a))
        self.assertAlmostEqual(report['fullErrorPercent'],100.)
        self.assertTrue(all(r['totalRemovalDeltaSquaredOverReference']<0 for r in report['features'].values()))
        self.assertAlmostEqual(sum(report['interactions'][0]['crossPowerOverReference']),-2.,places=10)
        self.assertLess(report['crossPowerConservationError'],1e-10)

    def test_invalid_support_and_silence(self):
        for ref,features in ((np.zeros(12000),{'a':self.a}),(self.a,{'a':self.a[:-1]}),(self.a,{})):
            with self.assertRaises(ValueError):self.analyzer.analyze(ref,features)


if __name__=='__main__':unittest.main()
