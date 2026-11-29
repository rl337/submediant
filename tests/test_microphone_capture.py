"""Analytic microphone pressure patterns and causal capture, independent of music."""
from dataclasses import replace
import math
import unittest
import numpy as np
from submediant.component_model import RATE, SignalRef
from submediant.equipment_model import Endpoint
from submediant.microphone_model import MicrophonePattern, MicrophoneArrival, MicrophoneDefinition
from submediant.microphone_dsp import MicrophoneFactory


class MicrophoneCaptureTests(unittest.TestCase):
    def test_signed_first_order_patterns(self):
        cases = (
            (MicrophonePattern.OMNI, (1, 1, 1)),
            (MicrophonePattern.SUBCARDIOID, (1, .7, .4)),
            (MicrophonePattern.CARDIOID, (1, .5, 0)),
            (MicrophonePattern.SUPERCARDIOID, (1, .37, -.26)),
            (MicrophonePattern.HYPERCARDIOID, (1, .25, -.5)),
            (MicrophonePattern.FIGURE_EIGHT, (1, 0, -1)),
        )
        for pattern, expected in cases:
            with self.subTest(pattern=pattern):
                np.testing.assert_allclose([pattern.response(a) for a in (0,90,180)], expected, atol=2e-16, rtol=0)
        for pattern, a in ((MicrophonePattern.SUPERCARDIOID,.37),(MicrophonePattern.HYPERCARDIOID,.25)):
            self.assertAlmostEqual(pattern.response(math.degrees(math.acos(-a/(1-a)))),0,places=14)

    def test_distance_delay_polarity_and_sum(self):
        arrivals=(MicrophoneArrival('near',Endpoint('a','out'),1,0),
                  MicrophoneArrival('far',Endpoint('b','out'),2,180))
        d=MicrophoneDefinition('mic','Microphone',arrivals=arrivals,pattern=MicrophonePattern.FIGURE_EIGHT,low_cut_hz=0,high_cut_hz=0)
        values=np.zeros(512);values[3]=.1
        result=MicrophoneFactory().create(d).process((),{'near':values,'far':values},512)
        expected=np.zeros(512)
        for arrival, gain in zip(arrivals,(1,-.5)):
            delay=arrival.delay_frames;whole=math.floor(delay);fraction=delay-whole
            expected[3+whole]+=.1*gain*(1-fraction)
            expected[4+whole]+=.1*gain*fraction
        np.testing.assert_allclose(result.outputs['out'],expected,atol=1e-17,rtol=0)
        self.assertIn(SignalRef(('mic','capsule'),'out'),result.internal)

    def test_invalid_capture_data(self):
        arrival=MicrophoneArrival('a',Endpoint('g','out'),1,0)
        for field,value in (('distance_m',0),('distance_m',float('nan')),('angle_degrees',181),('angle_degrees',True)):
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):replace(arrival,**{field:value})
        for settings in ({'arrivals':(arrival,arrival)},{'pattern':'cardioid'}, {'low_cut_hz':1000,'high_cut_hz':100}, {'high_cut_hz':RATE//2}):
            arguments={'arrivals':(arrival,),**settings}
            with self.subTest(settings=settings),self.assertRaises(ValueError):
                MicrophoneDefinition('m','Mic',**arguments)

    def test_response_rejects_dc_and_reduces_high_frequencies(self):
        d=MicrophoneDefinition('m','Mic',arrivals=(MicrophoneArrival('a',Endpoint('g','out'),1,0),),low_cut_hz=80,high_cut_hz=5000)
        runtime=MicrophoneFactory().create(d)
        t=np.arange(RATE)/RATE
        def rms(hz):
            result=runtime.process((),{'a':np.sin(2*np.pi*hz*t)},RATE).outputs['out']
            return np.sqrt(np.mean(result[2000:]**2))
        self.assertLess(rms(10),rms(1000)*.3)
        self.assertLess(rms(10000),rms(1000)*.7)


if __name__=='__main__':unittest.main()
