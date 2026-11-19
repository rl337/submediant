"""Unit coverage for exact sample timing and distinct trace-derived patchboard frames."""
from types import SimpleNamespace
import unittest

import numpy as np
from submediant.visual import Board, SKINS, canonical_skin, frame_intervals
from submediant.physical import atomcore_pedal_zones, atomcore_room_layout, room_wiring

try:
    from PIL import Image
except ImportError:
    Image = None


class VisualTest(unittest.TestCase):
    def test_atomcore_canonical_and_historical_alias(self):
        self.assertIn("atomcore",SKINS)
        self.assertNotIn("vacuum-tube-core",SKINS)
        self.assertEqual(canonical_skin("vacuum-tube-core"),"atomcore")
        with self.assertRaises(ValueError):
            canonical_skin("unknown")

    def test_atomcore_controls_and_meter_do_not_overlap(self):
        for h in (78,95,120,140):
            knobs,meter=atomcore_pedal_zones((20,55,120,h),True)
            self.assertTrue(knobs)
            self.assertGreaterEqual(knobs[3],30)
            self.assertLessEqual(knobs[1]+knobs[3],55+h)
            if meter is not None:
                self.assertLessEqual(meter[1]+meter[3]+5,knobs[1])
        self.assertEqual(atomcore_pedal_zones((20,55,26,60),True),(None,None))

    def test_bulkier_atomcore_cases_fit_the_stage_without_collision(self):
        from submediant.rig_geometry import _overlaps
        layout=atomcore_room_layout()
        self.assertEqual(layout,atomcore_room_layout())
        boxes=list(layout.values())
        for i,(x,y,w,h) in enumerate(boxes):
            self.assertTrue(0<=x<x+w<1280 and 0<=y<y+h<720)
            self.assertFalse(any(_overlaps(boxes[i],box,7) for box in boxes[i+1:]))

    def test_sample_intervals(self):
        actual=list(frame_intervals(5, 1005, 24000, 30))
        self.assertEqual(actual,[(5,805),(805,1005)])
        with self.assertRaises(ValueError):
            list(frame_intervals(5,5,24000,30))

    def test_delay_enclosure_has_distinct_real_in_and_out_ports(self):
        nodes={'roomTone': {'op':'mix','inputs':{}},
               'roomReturn': {'op':'mix','inputs':{f'tap{i}':f'reflect{i}' for i in range(8)}}}
        nodes.update({f'reflect{i}': {'op':'delay','inputs':{'in':'roomTone'}} for i in range(8)})
        delays,wiring=room_wiring(nodes)
        self.assertEqual(len(delays),8)
        self.assertEqual(len(wiring),16)
        self.assertEqual(len({b for _,dst,_,_,b,_ in wiring if dst in delays}),8)
        self.assertEqual(len({a for src,_,_,a,_,_ in wiring if src in delays}),8)

    @unittest.skipUnless(Image,'optional Pillow extra')
    def test_skins_react_to_trace(self):
        wave=(28000*np.sin(np.arange(800)*.16)).astype(np.int32)
        bus=np.concatenate([np.zeros(800,dtype=np.int32),wave])
        trace=SimpleNamespace(start_frame=0, signals={k:bus for k in ('music','drums','room','output')},
                              nodes=[SimpleNamespace(occurrence=0,bundle='example',asset='osc',scope=(),
                                      node={'id':'osc','op':'sine','params':{'frequencyMilliHz':440000},'inputs':{}},
                                      samples=bus,start_frame=0)])
        crossed=[]
        for skin in SKINS:
            board=Board(trace,skin,'Fixture')
            silent=board.image(0,800); live=board.image(800,1600)
            self.assertEqual(live.size,(1280,720))
            self.assertNotEqual(silent.crop((450,605,1090,660)).tobytes(),live.crop((450,605,1090,660)).tobytes())
            crossed.append(live.tobytes())
        self.assertNotEqual(*crossed)
