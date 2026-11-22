"""Full-length admission limits remain separate from bounded DSP allocations."""
from dataclasses import replace
import unittest
from submediant.component_model import RATE,InstrumentFamily,MAX_FRAMES
from submediant.performance_model import Note,MusicalPart,MusicalSong
from submediant.audio_component import AudioBlock,SampleHistory
from submediant.phase_accumulator import PhaseSum

class FullLengthPerformanceTests(unittest.TestCase):
    def test_late_note_and_tail_block_at_exact_song_bound(self):
        note=Note('late',240*RATE-100,100,60,.5,'voice')
        song=MusicalSong('Full length',240*RATE,(MusicalPart('part',InstrumentFamily.STRING,(note,)),))
        self.assertEqual(song.duration_frames,MAX_FRAMES)
        block=AudioBlock(240*RATE+4*RATE-17,17,240*RATE+4*RATE)
        self.assertEqual(block.frames,17)
        with self.assertRaises(ValueError):replace(song,duration_frames=240*RATE+1)
        with self.assertRaises(ValueError):Note('past',240*RATE,1,60,.5,'v')
    def test_total_events_8192_but_per_part_stays_4096(self):
        notes=tuple(Note(f'n{i}',i,1,60,.5,'v') for i in range(4096))
        a=MusicalPart('a',InstrumentFamily.STRING,notes);b=replace(a,id='b')
        self.assertEqual(sum(len(p.notes) for p in MusicalSong('Dense',4800,(a,b)).parts),8192)
        extra=MusicalPart('c',InstrumentFamily.STRING,(Note('one',0,1,60,.5,'v'),))
        with self.assertRaises(ValueError):MusicalSong('Too dense',4800,(a,b,extra))
        with self.assertRaises(ValueError):replace(a,notes=(*notes,Note('extra',4096,1,60,.5,'v')))
    def test_late_block_history_and_phase_keep_small_scratch(self):
        import numpy as np
        class Source:
            def __len__(self):return MAX_FRAMES
            def __getitem__(self,key):return np.arange(key.start,key.stop,dtype=float)
        block=AudioBlock(MAX_FRAMES-17,17,MAX_FRAMES)
        lease=SampleHistory(Source(),3);lease.end=block.start;history=lease.open_block(block)
        np.testing.assert_array_equal(history.current(),np.arange(MAX_FRAMES-17,MAX_FRAMES))
        lease.close()
        phase=PhaseSum(MAX_FRAMES);self.assertEqual(phase.pending.size,128)

if __name__=='__main__':unittest.main()
