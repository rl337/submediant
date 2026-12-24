"""MOVE02 frozen controls and whole-frame travel boundaries."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_reach_trial import StraightReach


class ReachTests(unittest.TestCase):
    def test_whole_frame_ceiling(self):
        policy = StraightReach()
        for offset, expected in (((0,0,0),480), ((-300,0,0),2880),
                                 ((360,0,270),4080), ((100,100,100),1866)):
            self.assertEqual(policy.duration(offset,24000,3000,480),expected)
        with self.assertRaises(ValueError):
            policy.duration((1,0,0),24000,0,480)

    def test_cli_and_fixed_control(self):
        class Fixed(StraightReach):
            implementation_id = 'test.fixed'
            def duration(self, *args): return 2880

        class Control(LuthierConfig):
            def get_reach_policy_class(self): return Fixed

        with TemporaryDirectory() as tmp:
            source = Path(tmp)/'baseline.json'
            self.assertEqual(main(['reach-study','--output',str(source)]),0)
            for config, verdict in ((None,'verified'),(Control(),'refuted')):
                out = Path(tmp)/(verdict+'.json')
                self.assertEqual(main(['reach-study','--baseline',str(source),
                                       '--output',str(out)],config=config),0)
                report = json.loads(out.read_bytes())
                self.assertEqual(report['verdict'],verdict)
                self.assertEqual(report['baseline_false_acceptances'],4)
                self.assertEqual(report['baseline_false_refusals'],6)
                self.assertEqual(len(report['cases']),48)
                if config is None:
                    for row in report['cases']:
                        self.assertTrue(row['passed'])
                        if row['name']=='control':
                            self.assertEqual(bool(row['runs'][0]['assignments']),
                                             row['alternate_allowed'] or row['gap_frames']>=2880)
