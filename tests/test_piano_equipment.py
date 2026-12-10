"""Native piano playback and one-display contract."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

import numpy as np

from submediant import EquipmentStudio, EquipmentStudioDefinition, MusicalPart, MusicalSong, Note, PerformanceBinding
from submediant.component_model import InstrumentFamily, SignalRef
from submediant.equipment_model import EquipmentLayoutStyle
from submediant.performance_model import PartAssignment
from submediant.piano_lcd import key_rows

ROOT = Path(__file__).resolve().parents[1]


def note(name,start,pitch,velocity=.6):
    return Note(name,start,1200,pitch,velocity,f'key-{pitch}')


class PianoEquipmentTests(unittest.TestCase):
    def test_lcd_uses_chords_and_has_exactly_88_columns(self):
        notes = (note('low',0,21),note('high',0,108),note('next',1200,64),
                 note('later',6000,67),note('silent',0,55,0.))
        for rows in (1,2,3):
            cells = key_rows(notes,0,800,rows)
            self.assertEqual([len(row) for row in cells],[88]*rows)
            self.assertEqual([key for key,value in enumerate(cells[-1],21) if value],[21,108])
        self.assertEqual(key_rows(notes,0,800,3)[1][64-21],.6)
        self.assertEqual(key_rows(notes,0,800,3)[0][67-21],.6)
        self.assertEqual(sum(key_rows(notes,1200,1600,1)[0]),.6)

    def test_native_playback_and_both_layouts(self):
        studio = EquipmentStudioDefinition.load(ROOT/'studios/grand-piano.equipment.json')
        notes = (note('down',0,48),note('ahead',1800,64))
        song = MusicalSong('Piano',7200,(MusicalPart('part',InstrumentFamily.STRING,notes),))
        binding = PerformanceBinding((PartAssignment('part','piano'),))
        expected = None
        for layout in (EquipmentLayoutStyle.TABLETOP,EquipmentLayoutStyle.COMPOUND):
            current = replace(studio,layout_style=layout)
            session = EquipmentStudio(current).session(song,binding)
            with session.render() as result:
                self.assertTrue(np.any(result.pcm))
                self.assertEqual(set(result.signals),{SignalRef(('piano',),'out')})
                self.assertEqual(len(result.layout.placements),1)
                if expected is None:
                    expected = result.wav
                else:
                    self.assertEqual(result.wav,expected)
                board = session.video.boards.create(result,song.title,result.plan.effective_studio,None,current.skin)
                pixels_early = np.asarray(board.frame(0,30))
                pixels_late = np.asarray(board.frame(3,30))
                p = result.layout.placements[0].box
                self.assertTrue(np.any(pixels_early[p.y:p.bottom,p.x:p.right]!=pixels_late[p.y:p.bottom,p.x:p.right]))
        with tempfile.TemporaryDirectory() as tmp:
            with EquipmentStudio(studio).session(song,binding).export(Path(tmp)/'piano.wav') as result:
                self.assertEqual(result.wav,expected)

    def test_rejects_bad_rows_and_conflicting_key_gates(self):
        studio = EquipmentStudioDefinition.load(ROOT/'studios/grand-piano.equipment.json')
        piano = studio.devices[0]
        with self.assertRaises(ValueError):
            replace(piano,lcd_rows=4)
        with self.assertRaisesRegex(ValueError,'Overlapping gates'):
            piano.validate_events((note('first',0,64),note('repeat',600,64)))
