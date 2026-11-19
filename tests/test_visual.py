"""Unit coverage for exact sample timing and distinct trace-derived patchboard frames."""
from types import SimpleNamespace
import unittest

import numpy as np
from submediant.visual import Board, SKINS, frame_intervals

try:
    from PIL import Image
except ImportError:
    Image = None


class VisualTest(unittest.TestCase):
    def test_sample_intervals(self):
        actual=list(frame_intervals(5, 1005, 24000, 30))
        self.assertEqual(actual,[(5,805),(805,1005)])
        with self.assertRaises(ValueError):
            list(frame_intervals(5,5,24000,30))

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
            self.assertNotEqual(silent.crop((50,608,420,665)).tobytes(),live.crop((50,608,420,665)).tobytes())
            crossed.append(live.tobytes())
        self.assertNotEqual(*crossed)
