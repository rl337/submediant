import unittest
import numpy as np
from pyiv import get_injector
from scripts.bowed_reference_movement import MovementConfig,ReferenceMovementTracker
from scripts.urmp_expression_study import PerformanceObserver
class ReferenceMovementTests(unittest.TestCase):
    def setUp(self):
        self.inj=get_injector(MovementConfig());self.tracker=self.inj.inject(ReferenceMovementTracker)
    def test_known_pitch_movement_and_constant_pitch(self):
        t=np.arange(24000)/24000
        for anchor in (65.4,110.,440.,1760.,3136.):
            cents=20*np.sin(2*np.pi*5*t);hz=anchor*2**(cents/1200);phase=2*np.pi*np.cumsum(hz)/24000
            x=(.6+.2*np.sin(2*np.pi*6*t))*(np.sin(phase)+.2*np.sin(2*phase));track,report=self.tracker.track(x,anchor);valid=track[:,1]>0
            truth=20*np.sin(2*np.pi*5*track[valid,0]);measured=1200*np.log2(track[valid,1]/anchor)
            self.assertGreater(valid.mean(),.8);self.assertLess(float(np.sqrt(np.mean((measured-truth)**2))),4)
            event=dict(index=0,start_frame=0,duration_frames=24000,hz=anchor,cents=0,pitch=69)
            observed=self.inj.inject(PerformanceObserver).analyze(x,[event],0,track)
            self.assertEqual(observed['notes'][0]['evidence']['pitch']['status'],'tracked')
            steady,_=self.tracker.track(np.sin(2*np.pi*anchor*t),anchor);v=steady[:,1]>0
            self.assertLess(float(np.ptp(1200*np.log2(steady[v,1]/anchor))),2)
    def test_silence_and_wrong_pitch_remain_unavailable(self):
        t=np.arange(24000)/24000
        for x in (np.zeros(24000),np.sin(2*np.pi*500*t)):
            track,_=self.tracker.track(x,440);self.assertEqual(np.count_nonzero(track[:,1]),0)
    def test_config_hook(self):
        class Alternate(ReferenceMovementTracker):pass
        class Config(MovementConfig):
            def get_movement_tracker_class(self):return Alternate
        self.assertIsInstance(get_injector(Config()).inject(ReferenceMovementTracker),Alternate)

    def test_offset_is_not_added_twice(self):
        anchor=440*2**(20/1200);t=np.arange(0,1,.01)
        event=dict(index=0,start_frame=0,duration_frames=24000,hz=anchor,cents=20,pitch=69)
        points,report=self.inj.inject(PerformanceObserver).pitch(event,np.column_stack((t,np.full(len(t),anchor))))
        self.assertEqual(report['status'],'tracked')
        self.assertTrue(all(abs(p['semitones']-.2)<1e-12 for p in points))
    def test_missing_fundamental_and_noise(self):
        t=np.arange(24000)/24000;phase=2*np.pi*220*t
        x=.6*np.sin(2*phase)+.4*np.sin(3*phase)+.01*np.random.default_rng(4).normal(size=len(t))
        track,_=self.tracker.track(x,220);valid=track[:,1]>0
        self.assertGreater(valid.mean(),.8)
        self.assertLess(float(np.max(abs(1200*np.log2(track[valid,1]/220)))),2)
        noise=np.random.default_rng(5).normal(size=len(t));track,_=self.tracker.track(noise,220)
        self.assertLess(np.count_nonzero(track[:,1]),5)
    def test_search_boundary_not_silently_widened(self):
        t=np.arange(24000)/24000;freq=440*2**(120*np.sin(2*np.pi*4*t)/1200)
        track,_=self.tracker.track(np.sin(2*np.pi*np.cumsum(freq)/24000),440);valid=track[:,1]>0
        self.assertLess(valid.mean(),.95)
        self.assertTrue(np.all(abs(1200*np.log2(track[valid,1]/440))<100))
