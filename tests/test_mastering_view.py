"""Compression vocabulary and clock-aware observations of real stage signals."""
import json
import unittest
import numpy as np
from submediant.mastering_model import CompressionRatio,LinkedCompressor,MasteringSettings
from submediant.component_model import identity
from submediant.mastering_view import MasteringObservations,MasteringProjection


class MasteringViewTests(unittest.TestCase):
    def test_ratio_presets_preserve_numeric_recipe_and_custom_ratios(self):
        for preset in CompressionRatio:
            with self.subTest(preset=preset):
                self.assertTrue(preset.__doc__)
                if preset is CompressionRatio.LIMITING:
                    with self.assertRaisesRegex(ValueError,'PeakLimiter'):LinkedCompressor(ratio=preset)
                else:
                    a=LinkedCompressor(ratio=preset);b=LinkedCompressor(ratio=preset.value)
                    self.assertEqual(a,b);self.assertEqual(identity(a),identity(b))
                    self.assertEqual(json.loads(json.dumps(MasteringSettings(compressor=a).to_dict()))['compressor']['ratio'],preset.value)
        self.assertEqual(LinkedCompressor().ratio,1.5)
        self.assertEqual(LinkedCompressor(ratio=6.25).ratio,6.25)
        for value in (True,False,0,20.01,float('nan'),float('inf'),'2:1'):
            with self.subTest(invalid=value),self.assertRaises(ValueError):LinkedCompressor(ratio=value)

    def test_real_stereo_envelopes_map_each_clock_and_eof(self):
        observations=MasteringObservations()
        for name,rate in (('input',24000),('limiter',192000),('delivery',48000)):
            samples=np.zeros((rate,2));samples[rate//2]=(.8,-.2)
            observations.capture(name,samples,rate)
            signal=observations.stages[name]
            np.testing.assert_array_equal(signal.window(.5,.51).peak,[.8,.2])
            np.testing.assert_array_equal(signal.window(1,1.1).peak,[0,0])
            self.assertEqual(signal.rate,rate);self.assertEqual(signal.offset_seconds,0)
            self.assertLessEqual(len(signal.minimum),100)
        self.assertEqual(observations.stages['limiter'].window(.49,.5).peak[0],0)
        with self.assertRaises(ValueError):observations.capture('input',np.zeros((1,2)),24000)

    def test_projection_has_distinct_lr_edges_and_bottom_row_order(self):
        from submediant.component_model import SignalRef
        projection=MasteringProjection.build('mix',('left','right'),MasteringSettings())
        self.assertEqual([s.observation for s in projection.stages],['eq','compression','gain','limiter','delivery','delivery'])
        self.assertEqual(len(projection.connections),12)
        self.assertEqual(projection.connections[0].source,SignalRef(('mix',),'left'))
        self.assertEqual(projection.connections[1].source,SignalRef(('mix',),'right'))
        self.assertEqual(len({s.component.id for s in projection.stages}),6)
        self.assertFalse(projection.stages[-1].processes_audio)
        self.assertTrue(all(not e.signal_refs for s in projection.stages[:-1] for e in s.component.panel.elements))
        self.assertEqual(sum(bool(e.signal_refs) for e in projection.stages[-1].component.panel.elements),1)

    def test_reserved_row_cables_exit_the_whole_rotated_console(self):
        from pathlib import Path
        from types import SimpleNamespace
        from PIL import Image
        from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
        from submediant.mastering_view import MasteringBoard
        from submediant.performance_layout import Rect,crosses_interior
        import math
        root=Path(__file__).resolve().parents[1]
        session=EquipmentStudio(EquipmentStudioDefinition.load(root/'studios/session-ensemble.equipment.json')).session(
            MusicalSong.load(root/'examples/performance/session-ensemble.song.json'),PerformanceBinding.load(root/'examples/performance/session-ensemble.binding.json'))
        layout=session.plan.layout;mixer=session.plan.effective_studio.master.device
        projection=MasteringProjection.build(mixer,session.plan.master_ports,MasteringSettings())
        board=MasteringBoard(SimpleNamespace(base=Image.new('RGB',(layout.width,layout.height)),result=SimpleNamespace(layout=layout)),projection,MasteringObservations(),{})
        self.assertTrue(all(box[1]>=layout.height for box in board.boxes.values()))
        self.assertEqual(board.height,layout.height+MasteringBoard.ROW_HEIGHT)
        self.assertLessEqual(MasteringBoard.ROW_HEIGHT,300)
        for key,columns in board.columns.items():
            box=Rect(*board.boxes[key])
            self.assertTrue(all(box.contains(column) for column in columns))
            self.assertFalse(columns[0].overlaps(columns[1]))
        self.assertIs(session.plan.layout,layout)
        owner=next(p for p in layout.poses if p.key==mixer)
        x,y,w,h=owner.bounds
        bounds=Rect(math.floor(x),math.floor(y),math.ceil(x+w)-math.floor(x),math.ceil(y+h)-math.floor(y))
        for index in (0,6):
            points,_=board.cables[index]
            self.assertTrue(all(not crosses_interior(a,b,bounds) for a,b in zip(points[1:],points[2:])))
