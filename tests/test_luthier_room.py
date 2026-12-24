"""Room selection A01. Authoring is separate from the dry source graph."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from pyiv import get_injector

from submediant.component_model import RATE
from submediant.luthier_cli import main
from submediant.luthier_comparison import LuthierConfig
from submediant.luthier_equipment import PerformanceRoom, PerformanceRoomConfig
from submediant.luthier_room_study import fixture
from submediant.luthier_room_trial import GroupedRoom, RoomTrial
from submediant.performance_model import Note
from test_recording_stereo import recording_definition, recording_session
from test_room_capture import scene


class GroupedConfig(PerformanceRoomConfig):
    def get_performance_room_class(self): return GroupedRoom


def events(gap, same=False):
    return tuple(Note(f'probe-{i}-{j}',i*RATE+offset,120,55,.5,'string-1' if same else f'string-{j+1}')
                 for i in range(3) for j,offset in enumerate((0,gap)))


class RoomTests(unittest.TestCase):
    def test_replay(self):
        class Control(LuthierConfig):
            def get_grouped_room_class(self): return PerformanceRoom

        with TemporaryDirectory() as tmp:
            baseline = Path(tmp)/'before.json'
            main(['room-study','--output',str(baseline)])
            for config,expected in ((Control(),'refuted'),(None,'verified')):
                output = Path(tmp)/(expected+'.json')
                main(['room-study','--baseline',str(baseline),'--output',str(output)],config=config)
                result = json.loads(output.read_bytes())
                self.assertEqual(result['verdict'],expected)
                self.assertEqual(len(result['cases']),12)
                for row in result['cases']:
                    front,rear = row['after']['paths']
                    self.assertEqual(front['angles'][0],0)
                    self.assertEqual(rear['angles'][0],180)
                    self.assertAlmostEqual(front['delays'][0],RATE/343)
                    self.assertAlmostEqual(rear['delays'][1],5*RATE/343)
            changed = json.loads(baseline.read_bytes())
            changed['cases'].pop()
            with self.assertRaisesRegex(ValueError,'replay mismatch'):
                get_injector(LuthierConfig()).inject(RoomTrial).compare(json.dumps(changed).encode())

    def test_group_boundary(self):
        selector = get_injector(GroupedConfig()).inject(PerformanceRoom)
        original = get_injector(PerformanceRoomConfig()).inject(PerformanceRoom)
        room,_,live = fixture()
        threshold = round(.03*RATE)
        self.assertEqual(selector.resolve(room,reversed(events(threshold)),live).acoustics,live)
        for notes in (events(threshold+1),events(threshold,True),events(threshold)[:2]):
            self.assertEqual(selector.resolve(room,notes,live),original.resolve(room,notes,live))

    def test_dry_isolation(self):
        room,_,live = fixture()
        source = replace(scene(),acoustics=room.acoustics)
        captures = []
        for config in (PerformanceRoomConfig(),GroupedConfig()):
            selector = get_injector(config).inject(PerformanceRoom)
            compiled = selector.compile(recording_definition(),source,events(240),live)
            captures.append(recording_session(compiled).render())
        initial,changed = captures
        self.assertFalse(np.array_equal(initial.pcm,changed.pcm))
        dry = [ref for ref in initial.signals if ref.path[0] in ('a','b')]
        self.assertTrue(dry)
        for ref in dry:
            np.testing.assert_array_equal(initial.signals[ref],changed.signals[ref])
