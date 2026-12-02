"""Exact plate clocks, required policies and invalid-plan matrix."""
from dataclasses import replace
import unittest
from submediant.static_plate_model import *


def plan(frames,*,mode=PlateAudioMode.DURING_AUDIO,offset=0):
    return StaticPlatePlan('Static proof','mix',(RoomPlate('room','Room','geometry','capture'),),(PlateHold('room',frames),),mode,offset)


class StaticPlateScheduleTests(unittest.TestCase):
    def test_exact_timeline_matrix(self):
        cases=[(24000,24000,12,0,12,0),(24000,24001,12,0,13,23988),(48000,96001,24,0,49,47976),
               (24000,24001,12,120,133,23988),(48000,48000,30,150,180,0)]
        for rate,samples,fps,offset,frames,extra in cases:
            with self.subTest(rate=rate,samples=samples,fps=fps,offset=offset):
                p=plan(frames,mode=PlateAudioMode.SILENT_INTRO if offset else PlateAudioMode.DURING_AUDIO,offset=offset)
                schedule=compile_plate_schedule(p,FlatPlateOutput(854,480,fps),audio_rate=rate,audio_frames=samples)
                self.assertEqual(schedule.video_frames,frames);self.assertEqual(schedule.audio_offset_samples,offset*rate//fps)
                self.assertEqual(schedule.final_frame_extra_samples,extra)
                self.assertEqual(schedule.intervals[0].start_frame,0);self.assertEqual(schedule.intervals[-1].stop_frame,frames)
    def test_repeated_plate_and_complete_contiguous_holds(self):
        p=replace(plan(12),holds=(PlateHold('room',3),PlateHold('room',4),PlateHold('room',5)))
        schedule=compile_plate_schedule(p,FlatPlateOutput(854,480,12),audio_rate=24000,audio_frames=24000)
        self.assertEqual([(h.start_frame,h.stop_frame) for h in schedule.intervals],[(0,3),(3,7),(7,12)])
        self.assertEqual(PlateHold.seconds('room',5,12).frames,60)
    def test_trailing_context_waits_for_full_audio_and_keeps_rounding_separate(self):
        for rate,samples,fps in ((24000,24000,12),(24000,24001,12),(48000,96001,24)):
            with self.subTest(rate=rate,samples=samples,fps=fps):
                base=(samples*fps+rate-1)//rate;outro=10*fps
                p=replace(plan(base+outro),audio_mode=PlateAudioMode.SILENT_OUTRO,outro_frames=outro,
                          holds=(PlateHold('room',base),PlateHold('room',outro)))
                schedule=compile_plate_schedule(p,FlatPlateOutput(854,480,fps),audio_rate=rate,audio_frames=samples)
                self.assertEqual(schedule.performance_video_frames,base);self.assertEqual(schedule.video_frames,base+outro)
                self.assertEqual(schedule.soundtrack_frames,samples);self.assertEqual(schedule.audio_offset_samples,0)
                self.assertEqual(schedule.intervals[1].start_frame,base)
                self.assertLess(schedule.final_frame_extra_samples,rate)
                bad=replace(p,holds=(PlateHold('room',base+1),PlateHold('room',outro-1)))
                with self.assertRaisesRegex(ValueError,'context outro'):compile_plate_schedule(bad,FlatPlateOutput(854,480,fps),audio_rate=rate,audio_frames=samples)

    def test_invalid_matrix(self):
        cases=[lambda:plan(0),lambda:plan(12,mode=PlateAudioMode.SILENT_OUTRO),lambda:replace(plan(12),outro_frames=12),lambda:plan(12,offset=1),lambda:plan(12,mode=PlateAudioMode.SILENT_INTRO),
               lambda:replace(plan(12),holds=(PlateHold('missing',12),)),lambda:replace(plan(12),plates=()),
               lambda:FlatPlateOutput(1280,720,12),lambda:FlatPlateOutput(854.0,480,12),lambda:FlatPlateOutput(854,480,0),
               lambda:compile_plate_schedule(plan(11),FlatPlateOutput(854,480,12),audio_rate=24000,audio_frames=24000),
               lambda:compile_plate_schedule(plan(13),FlatPlateOutput(854,480,12),audio_rate=24000,audio_frames=24000),
               lambda:compile_plate_schedule(plan(31,mode=PlateAudioMode.SILENT_INTRO,offset=1),FlatPlateOutput(854,480,29),audio_rate=24000,audio_frames=24000)]
        for i,case in enumerate(cases):
            with self.subTest(case=i),self.assertRaises((ValueError,TypeError)):case()
