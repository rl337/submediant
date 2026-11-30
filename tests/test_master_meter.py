"""Analytic R128 smoke references; summary tolerances reflect 0.1-unit logging.

A 1 kHz mono sine of 0.1 peak is approximately -23.0 LUFS; equal stereo
channels add 3.01 LU. These basic checks do not claim full EBU/ITU certification.
"""
from pathlib import Path
import tempfile
import shutil
import unittest
import numpy as np
from submediant.master_meter import MasterInputMeter,MeterOptions
from submediant.production_model import BusLayout
from submediant.component_model import RATE

ROOT=Path(__file__).resolve().parents[1]
FFMPEG=shutil.which('ffmpeg') or (str(ROOT/'build/recording-tools/ffmpeg') if (ROOT/'build/recording-tools/ffmpeg').is_file() else None)


@unittest.skipUnless(FFMPEG,'FFmpeg ebur128 is optional and unavailable')
class MasterMeterTests(unittest.TestCase):
    def measure(self,samples,layout,rate=RATE):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'signal.npy';np.save(path,samples.astype('<f8'))
            return MasterInputMeter(MeterOptions(str(FFMPEG))).measure(path,len(samples),layout,rate)

    def test_reference_tones_gain_shortterm_and_correlation(self):
        t=np.arange(RATE*4)/RATE;tone=.1*np.sin(2*np.pi*1000*t)
        cases=((BusLayout.MONO,tone[:,None],-23.),(BusLayout.STEREO,np.column_stack((tone,tone)),-20.),
            (BusLayout.STEREO,np.column_stack((tone/2,-tone/2)),-26.))
        for layout,samples,lufs in cases:
            with self.subTest(layout=layout,lufs=lufs):
                r=self.measure(samples,layout)
                self.assertAlmostEqual(r['integratedLufs'],lufs,delta=.2)
                self.assertAlmostEqual(r['maximumShortTermLufs'],lufs,delta=.2)
                self.assertAlmostEqual(r['loudnessRangeLu'],0,delta=.2)
                np.testing.assert_allclose(r['rms'],np.sqrt(np.mean(samples**2,axis=0)),rtol=0,atol=1e-14)
                self.assertAlmostEqual(r['truePeakDbtp'],20*np.log10(np.max(np.abs(samples))),delta=.2)
                if layout is BusLayout.STEREO:self.assertAlmostEqual(r['correlation'][0]['value'],1 if lufs==-20 else -1,places=12)

    def test_silence_and_short_clips_have_explicit_unavailable_values(self):
        for frames in (200,RATE*4):
            with self.subTest(frames=frames):
                r=self.measure(np.zeros((frames,2)),BusLayout.STEREO)
                self.assertIsNone(r['integratedLufs']);self.assertIsNone(r['maximumShortTermLufs'])
                self.assertIsNone(r['loudnessRangeLu']);self.assertIsNone(r['truePeakDbtp'])
                self.assertIsNone(r['correlation'][0]['value'])
        t=np.arange(200)/RATE
        r=self.measure(np.column_stack((.1*np.sin(2*np.pi*1000*t),np.zeros(200))),BusLayout.STEREO)
        self.assertIsNone(r['integratedLufs']);self.assertIsNone(r['maximumShortTermLufs'])

    def test_lfe_exclusion_and_explicit_six_channel_mapping(self):
        t=np.arange(RATE*4)/RATE;tone=.1*np.sin(2*np.pi*1000*t)
        source=np.zeros((len(t),6));source[:,0]=tone
        base=self.measure(source,BusLayout.SURROUND)
        source[:,3]=tone*3
        with_lfe=self.measure(source,BusLayout.SURROUND)
        self.assertEqual(base['integratedLufs'],with_lfe['integratedLufs'])
        self.assertEqual(with_lfe['channels'],['FL','FR','FC','LFE','SL','SR'])
        self.assertAlmostEqual(with_lfe['samplePeak'][3],.3,places=12)
        source[:,0]=0
        self.assertIsNone(self.measure(source,BusLayout.SURROUND)['integratedLufs'])

    def test_nonzero_loudness_range_and_maximum_over_changing_levels(self):
        # Three long plateaus: quiet/loud/quiet. After the three-second
        # transitions, the 10th/95th short-term percentiles lie on the plateaus.
        # Their independent amplitude ratio gives 20*log10(4)=12.041 dB.
        t=np.arange(RATE*60)/RATE
        level=np.where((t>=20)&(t<40),.1,.025)
        tone=level*np.sin(2*np.pi*1000*t)
        r=self.measure(np.column_stack((tone,tone)),BusLayout.STEREO)
        self.assertAlmostEqual(r['loudnessRangeLu'],20*np.log10(4),delta=.3)
        self.assertAlmostEqual(r['maximumShortTermLufs'],-20,delta=.2)
        self.assertGreater(r['maximumShortTermLufs'],-30)  # final window is quiet

    def test_known_intersample_peak_exceeds_sample_peak(self):
        t=np.arange(RATE*4);tone=.5*np.sin(np.pi/2*t+np.pi/4)
        fade=np.minimum(1,np.minimum(t/(RATE*.1),(len(t)-1-t)/(RATE*.1)))
        r=self.measure((tone*fade)[:,None],BusLayout.MONO)
        sample_db=20*np.log10(r['samplePeak'][0])
        self.assertGreater(r['truePeakDbtp'],sample_db+1)
        self.assertLess(r['truePeakDbtp'],sample_db+4)

    def test_48k_delivery_clock_reference(self):
        rate=48000;t=np.arange(rate*4)/rate;tone=.1*np.sin(2*np.pi*1000*t)
        r=self.measure(np.column_stack((tone,tone)),BusLayout.STEREO,rate)
        self.assertEqual(r['sampleRate'],rate)
        self.assertAlmostEqual(r['integratedLufs'],-20,delta=.2)
        self.assertAlmostEqual(r['truePeakDbtp'],-20,delta=.2)
        self.assertAlmostEqual(r['maximumShortTermLufs'],-20,delta=.2)

    def test_missing_backend_fails_preflight(self):
        with self.assertRaisesRegex(ValueError,'unavailable'):MasterInputMeter(MeterOptions('submediant-missing-ffmpeg')).preflight()


if __name__=='__main__':unittest.main()
