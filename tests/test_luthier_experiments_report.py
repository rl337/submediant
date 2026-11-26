import unittest
from scripts.luthier_experiments_report import texture_shapes

class LuthierReportTests(unittest.TestCase):
    def result(self,r,q,error):
        return {'diagnostics':[{'stratum':'interior-texture','diagnostics':{'staticEnergy':{'status':'ok','reference':{'totalPower':r},'predicted':{'totalPower':q},'bands':[{'squaredDiscrepancy':error}]}}}]}
    def test_gain_does_not_change_normalized_shape(self):
        self.assertEqual(texture_shapes(self.result(1,4,1))['equalStratumHellinger'],0)
    def test_equal_band_totals_do_not_hide_disjoint_frequencies(self):
        self.assertEqual(texture_shapes(self.result(1,1,2))['equalStratumHellinger'],100)
