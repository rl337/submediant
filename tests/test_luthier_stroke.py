"""MOVE04/06/07. Keep commanded taps distinct from realized contacts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pyiv import get_injector

from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_stroke_trial import StickMotion, StrokeTrial


class StrokeTests(unittest.TestCase):
    def test_contact_and_flight_identity(self):
        with TemporaryDirectory() as root:
            a,b = Path(root)/'before',Path(root)/'after'
            self.assertEqual(main(['stroke-study','--output',str(a)]),0)
            self.assertEqual(main(['stroke-study','--baseline',str(a),'--output',str(b)]),0)
            report = json.loads(b.read_bytes())
            self.assertEqual(report['verdict'],'verified')
            self.assertEqual([s['delta'] for s in report['scores'].values()],[-3,-9,-3])
            crossed = [r['after'] for r in report['postures'] if r['crossed']]
            self.assertEqual([r['collision'] for r in crossed],[True,False,False,False])
            self.assertAlmostEqual(crossed[-1]['clearance_m'],.026)
            hits = [r['after'] for r in report['hits']]
            self.assertEqual([h['rim_frame'] for h in hits[::2]],[-65,151,367,-65,43,151,-65,-32,0])
            self.assertEqual([h['sticks'] for h in hits[-2:]],[1,2])
            self.assertEqual(hits[-1]['signed'],hits[-2]['signed'])
            self.assertNotEqual(hits[-1]['signed'],hits[0]['signed'])
            bursts = {r['name']:r['after'] for r in report['bursts']}
            self.assertEqual(bursts['independent']['frames'],bursts['double']['frames'])
            self.assertNotEqual(bursts['independent']['sources'],bursts['double']['sources'])
            self.assertEqual(bursts['buzz']['gaps'],[1200,720,432])
            self.assertEqual(bursts['buzz']['overlaps'],[0,0,48])
            self.assertAlmostEqual(bursts['buzz']['impulses_ns'][-1],.013824)
            self.assertEqual(len(bursts['alternating']['frames']),8)

    def test_lost_rebounds_and_replay_guard(self):
        class Damped(StickMotion):
            def burst(self, commands, block):
                return super().burst([type(c)(c.hand,c.frame,c.speed_m_s,1) for c in commands],block)

        class Control(LuthierConfig):
            def get_stroke_motion_class(self): return Damped

        trial = get_injector(Control()).inject(StrokeTrial)
        before = trial.measurement.baseline()
        result = trial.compare(json.dumps(before).encode())
        self.assertEqual(result['verdicts'],dict(MOVE04='verified',MOVE06='verified',MOVE07='refuted'))
        self.assertEqual(result['verdict'],'refuted')
        before['bursts'][0]['commands'][0]['frame'] += 1
        with self.assertRaisesRegex(ValueError,'baseline mismatch'):
            trial.compare(json.dumps(before).encode())
