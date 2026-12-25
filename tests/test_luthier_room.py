"""Room authoring and dry source isolation."""
from dataclasses import replace
import unittest

import numpy as np
from pyiv import get_injector

from submediant.component_model import RATE
from submediant.luthier_equipment import PerformanceRoom, PerformanceRoomConfig
from submediant.luthier_room import GroupedRoom
from submediant.performance_model import Note
from test_recording_stereo import recording_definition, recording_session
from submediant.room_acoustics import RoomAcoustics
from test_room_capture import scene


class GroupedConfig(PerformanceRoomConfig):
    def get_performance_room_class(self): return GroupedRoom


def events(gap, same=False):
    return tuple(Note(f'probe-{i}-{j}',i*RATE+offset,120,55,.5,'string-1' if same else f'string-{j+1}')
                 for i in range(3) for j,offset in enumerate((0,gap)))


def treatments():
    dry = RoomAcoustics(((.65,.7,.8),)*6,(.1,)*6,0.,(0.,)*3,.1,0.)
    return replace(scene(),acoustics=dry), replace(dry,surface_bands=((.18,.14,.1),)*6)


class RoomTests(unittest.TestCase):
    def test_group_boundary(self):
        selector = get_injector(GroupedConfig()).inject(PerformanceRoom)
        original = get_injector(PerformanceRoomConfig()).inject(PerformanceRoom)
        room,live = treatments()
        threshold = round(.03*RATE)
        self.assertEqual(selector.resolve(room,reversed(events(threshold)),live).acoustics,live)
        for notes in (events(threshold+1),events(threshold,True),events(threshold)[:2]):
            self.assertEqual(selector.resolve(room,notes,live),original.resolve(room,notes,live))

    def test_dry_isolation(self):
        room,live = treatments()
        captures = []
        for config in (PerformanceRoomConfig(),GroupedConfig()):
            selector = get_injector(config).inject(PerformanceRoom)
            compiled = selector.compile(recording_definition(),room,events(240),live)
            captures.append(recording_session(compiled).render())
        initial,changed = captures
        self.assertFalse(np.array_equal(initial.pcm,changed.pcm))
        dry = [ref for ref in initial.signals if ref.path[0] in ('a','b')]
        self.assertTrue(dry)
        for ref in dry:
            np.testing.assert_array_equal(initial.signals[ref],changed.signals[ref])
