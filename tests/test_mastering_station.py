"""Saved post-console mastering, linked dynamics and delivery qualification."""
from dataclasses import replace
from pathlib import Path
import shutil
import tempfile
import unittest
import numpy as np
from submediant.mastering_model import MasteringSettings,TonalEQ,LinkedCompressor,PeakLimiter
from submediant.mastering_dsp import MasteringEngine,MasteringOptions,write_pcm24,independent_true_peak
from submediant.master_meter import MasterInputMeter,MeterOptions
from submediant.production_model import BusLayout

ROOT=Path(__file__).resolve().parents[1]
FFMPEG=shutil.which('ffmpeg') or (str(ROOT/'build/recording-tools/ffmpeg') if (ROOT/'build/recording-tools/ffmpeg').exists() else None)


@unittest.skipUnless(FFMPEG,'FFmpeg mastering backend unavailable')
class MasteringStationTests(unittest.TestCase):
    def engine(self):return MasteringEngine(MasterInputMeter(MeterOptions(FFMPEG)),MasteringOptions())
    def run_stage(self,samples,settings,rate=24000):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        root=Path(temporary.name);source=root/'source.npy';np.save(source,samples.astype('<f8'))
        result=self.engine().render(source,len(samples),rate,BusLayout.STEREO,settings,root)
        return root,result
    def test_same_clock_bypass_is_sample_transparent(self):
        x=np.random.default_rng(4).normal(0,.02,(24000,2))
        settings=MasteringSettings(compressor=LinkedCompressor(enabled=False),limiter=PeakLimiter(enabled=False),target_lufs=None,output_rate=24000,tail_seconds=0)
        root,result=self.run_stage(x,settings)
        np.testing.assert_array_equal(np.load(root/'master.npy'),x)
        self.assertEqual(result['outputFrames'],len(x))

    def test_observations_preserve_audio_and_native_clock_impulse_alignment(self):
        from submediant.mastering_view import MasteringObservations
        from submediant.mastering_model import CompressionRatio
        x=np.zeros((24000,2));x[12000]=(.4,.1)
        settings=MasteringSettings(compressor=LinkedCompressor(ratio=CompressionRatio.HEAVY),target_lufs=None)
        root,plain=self.run_stage(x,settings)
        with tempfile.TemporaryDirectory() as temporary:
            observed=Path(temporary);source=observed/'source.npy';np.save(source,x)
            observations=MasteringObservations()
            report=self.engine().render(source,len(x),24000,BusLayout.STEREO,settings,observed,observations=observations)
            self.assertEqual((root/'master-24bit.wav').read_bytes(),(observed/'master-24bit.wav').read_bytes())
            self.assertEqual(plain,report)
            self.assertEqual(set(observations.stages),{'input','eq','compression','gain','limiter','delivery'})
            for name in ('input','eq','compression','gain','limiter','delivery'):
                signal=observations.stages[name]
                self.assertGreater(signal.window(.5,.51).peak[0],.1)
                self.assertEqual(signal.window(1.5,1.6).peak[0],0)
                # Delivery observes the decoded final dither, including its
                # real +/-1 LSB floor; upstream float silence remains silent.
                tolerance=2**-23 if name=='delivery' else 1e-9
                self.assertLessEqual(signal.window(.48,.49).peak[0],tolerance)
            self.assertEqual(observations.stages['limiter'].rate,192000)
            self.assertEqual(observations.stages['delivery'].rate,48000)
        # Qualify the documented maximum finite backend ratio as well.
        settings=replace(settings,compressor=LinkedCompressor(ratio=20))
        self.run_stage(x,settings)
    def test_linked_compression_static_ratio_and_asymmetric_stereo(self):
        x=np.full((24000*2,2),.5);x[:,1]*=.3
        settings=MasteringSettings(compressor=LinkedCompressor(threshold_db=-20,ratio=2,knee=1,attack_ms=10,release_ms=100),limiter=PeakLimiter(enabled=False),target_lufs=None,output_rate=24000,tail_seconds=0)
        root,result=self.run_stage(x,settings)
        y=np.load(root/'master.npy')
        np.testing.assert_allclose(y[:,1],y[:,0]*.3,atol=1e-14,rtol=0)
        self.assertAlmostEqual(float(y[-1000:,0].mean()),.1*np.sqrt(5),delta=1e-5)
        self.assertGreater(result['compression']['maximumReductionDb'],6)
    def test_inter_sample_limiter_ceiling_and_end_timing(self):
        rate=48000;t=np.arange(rate)/rate
        x=1.2*np.sin(2*np.pi*(rate/4)*t+np.pi/4)
        fade=np.minimum(1,np.minimum(t/.02,(1-t)/.02));x*=fade
        samples=np.column_stack((x,x*.3))
        self.assertLess(np.max(np.abs(samples)),10**(-1/20))
        self.assertGreater(independent_true_peak(samples),1.1)
        settings=MasteringSettings(compressor=LinkedCompressor(enabled=False),target_lufs=None,tail_seconds=.5)
        root,result=self.run_stage(samples,settings,rate)
        y=np.load(root/'master.npy')
        self.assertLessEqual(independent_true_peak(y),10**(-1/20))
        self.assertEqual(len(y),rate+rate//2)
        self.assertGreater(result['limiter']['maximumReductionDb'],1)
        np.testing.assert_allclose(y[:,1],y[:,0]*.3,atol=1e-12,rtol=0)


    def test_tonal_eq_and_compressor_attack_release(self):
        rate=24000;t=np.arange(rate*2)/rate
        x=.02*np.sin(2*np.pi*50*t);samples=np.column_stack((x,x*.5))
        settings=MasteringSettings(eq=TonalEQ(low_db=3),compressor=LinkedCompressor(enabled=False),limiter=PeakLimiter(enabled=False),target_lufs=None,output_rate=rate)
        root,result=self.run_stage(samples,settings)
        y=np.load(root/'master.npy')
        gain=20*np.log10(np.sqrt(np.mean(y[rate:rate*2,0]**2))/np.sqrt(np.mean(x[rate:]**2)))
        self.assertGreater(gain,2.5);self.assertLess(gain,3.2)
        np.testing.assert_allclose(y[:,1],y[:,0]*.5,atol=1e-13,rtol=0)
        signal=np.concatenate((np.full(rate,.02),np.full(rate,.5),np.full(rate,.05)))
        settings=MasteringSettings(compressor=LinkedCompressor(threshold_db=-20,ratio=2,knee=1,attack_ms=50,release_ms=200),limiter=PeakLimiter(enabled=False),target_lufs=None,output_rate=rate,tail_seconds=0)
        root,result=self.run_stage(np.column_stack((signal,signal*.3)),settings)
        y=np.load(root/'master.npy')[:,0];ratio=y/signal
        self.assertGreater(ratio[rate],ratio[rate+rate//2])
        self.assertLess(ratio[2*rate],ratio[-1])
        self.assertAlmostEqual(ratio[-1],1,delta=.01)

    def test_resampling_impulse_timing_and_terminal_flush(self):
        x=np.zeros((24001,2));x[1000]=(.3,.1);x[-1]=(.2,.05)
        settings=MasteringSettings(compressor=LinkedCompressor(enabled=False),target_lufs=None)
        root,result=self.run_stage(x,settings)
        y=np.load(root/'master.npy')
        self.assertEqual(len(y),(24001+12000)*2)
        self.assertEqual(int(np.argmax(y[:4000,0])),2000)
        self.assertGreater(y[(len(x)-1)*2,0],.15)
        self.assertLess(np.max(np.abs(y[-1000:])),1e-12)
        self.assertEqual(result['addedSchedulingLatencyFrames'],0)

    def test_seeded_pcm24_roundtrip_and_full_scale_clamping(self):
        import wave
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);samples=np.array([[-1.,1.],[.5,-.5],[0.,0.]]*1000)
            a=root/'a.wav';b=root/'b.wav';c=root/'c.wav'
            first=write_pcm24(a,samples,48000,BusLayout.STEREO,17)
            write_pcm24(b,samples,48000,BusLayout.STEREO,17);write_pcm24(c,samples,48000,BusLayout.STEREO,18)
            self.assertEqual(a.read_bytes(),b.read_bytes());self.assertNotEqual(a.read_bytes(),c.read_bytes())
            self.assertGreater(first['clippedSamples'],0)
            with wave.open(str(a)) as stream:
                self.assertEqual((stream.getframerate(),stream.getsampwidth(),stream.getnchannels()),(48000,3,2))
                data=np.frombuffer(stream.readframes(stream.getnframes()),dtype=np.uint8).reshape(-1,2,3).astype(np.int32)
            integer=data[...,0]|(data[...,1]<<8)|(data[...,2]<<16)
            integer=np.where(integer&0x800000,integer-0x1000000,integer)
            self.assertIn(int(integer[0,0]),(-8388608,-8388607));self.assertEqual(integer[0,1],8388607)
            self.assertGreaterEqual(integer.min(),-8388608);self.assertLessEqual(integer.max(),8388607)
            import subprocess
            decoded=subprocess.run([FFMPEG,'-v','error','-i',str(a),'-f','f64le','pipe:1'],capture_output=True,check=True).stdout
            np.testing.assert_array_equal(np.frombuffer(decoded,dtype='<f8').reshape(-1,2),integer/(2**23))
            self.assertLessEqual(np.max(np.abs(integer[2::3])),1)

    def test_high_crest_listening_pair_uses_one_verified_loudness_target(self):
        rate=24000;t=np.arange(rate*4)/rate
        signal=.001*np.sin(2*np.pi*440*t);signal[rate]+=.8
        settings=MasteringSettings(compressor=LinkedCompressor(enabled=False))
        root,result=self.run_stage(np.column_stack((signal,signal*.5)),settings)
        self.assertEqual(result['comparison']['status'],'loudness-matched')
        self.assertIsInstance(result['loudnessGoal']['achievedLufs'],float)
        self.assertEqual(result['loudnessGoal']['achievedLufs'],result['measurements']['delivered_pcm24']['integratedLufs'])
        levels=[result['listening'][label]['achievedLufs'] for label in ('reference','master')]
        self.assertLessEqual(abs(levels[0]-levels[1]),.2)
        self.assertLess(result['comparison']['commonTarget'],-24)
        self.assertTrue(all(max(result['listening'][label]['measurements']['samplePeak'])<.96 for label in ('reference','master')))

    def test_mono_delivery_preserves_explicit_center_channel(self):
        import wave
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rate=24000;t=np.arange(rate)/rate
            source=root/'source.npy';np.save(source,(.02*np.sin(2*np.pi*1000*t))[:,None])
            report=self.engine().render(source,len(t),rate,BusLayout.MONO,MasteringSettings(target_lufs=None),root)
            self.assertEqual(report['channels'],['FC'])
            self.assertEqual(report['measurements']['delivered_pcm24']['correlation'],[])
            with wave.open(str(root/'master-24bit.wav')) as stream:
                self.assertEqual((stream.getnchannels(),stream.getframerate(),stream.getsampwidth()),(1,48000,3))
            self.assertEqual(report['comparison']['status'],'loudness-matched')

    def test_unqualified_layout_and_input_output_alias_fail_early(self):
        from unittest.mock import patch
        engine=self.engine()
        with patch.object(engine.meter,'preflight',side_effect=AssertionError('tool ran')):
            with self.assertRaisesRegex(ValueError,'5.1'):engine.preflight(BusLayout.SURROUND)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'master.npy';np.save(source,np.zeros((32,2)));before=source.read_bytes()
            with self.assertRaisesRegex(ValueError,'different files'):engine.render(source,32,24000,BusLayout.STEREO,MasteringSettings(),root)
            self.assertEqual(before,source.read_bytes())


@unittest.skipUnless(FFMPEG,'FFmpeg mastering backend unavailable')
class MasteringPackageTests(unittest.TestCase):
    def setup_package(self,root):
        from test_production_packages import inputs,Config
        from submediant.production import ProductionPackage
        from submediant.mastering import MasteringPackage,MasteringConfig
        source=ProductionPackage(root/'production',Config);source.initialize('source',**inputs(root));source.build()
        class Config(MasteringConfig):
            def get_meter_options(self):return MeterOptions(FFMPEG)
        package=MasteringPackage(root/'mastering',Config)
        settings=MasteringSettings(compressor=LinkedCompressor(enabled=False),limiter=PeakLimiter(enabled=False),target_lufs=None,output_rate=24000,tail_seconds=0)
        return source,package,settings
    def test_import_old_runtime_mix_no_capture_and_exact_rebuild(self):
        from unittest.mock import patch
        from submediant.production_storage import read_package,write_json,read_json
        from submediant.production_audio import ProductionCapture,file_hash
        from submediant.mastering_model import MasteringRecipe
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,master,settings=self.setup_package(root)
            recipe,manifest=read_package(source.path);recipe=replace(recipe,runtime_id='0'*64);manifest=replace(manifest,capture_recipe_id=recipe.capture_recipe_id)
            write_json(source.path/'production.json',recipe.to_dict());write_json(source.path/'manifest.json',manifest.to_dict())
            with patch.object(ProductionCapture,'render',side_effect=AssertionError('capture ran')):
                master.initialize('gentle',source_package=source.path,settings=settings)
                shutil.rmtree(source.path)
                first=master.build()
            self.assertTrue(master.verify()['complete']);self.assertEqual(len(first.artifacts),5)
            before={a.role:a.sha256 for a in first.artifacts};master.clean();self.assertFalse(master.verify()['complete'])
            second=master.build();self.assertEqual(before,{a.role:a.sha256 for a in second.artifacts})
            recipe=MasteringRecipe.from_dict(read_json(master.path/'mastering.json'))
            self.assertEqual(file_hash(master.path/recipe.source.pcm_path),recipe.source.pcm_sha256)
            with self.assertRaisesRegex(ValueError,'changed'):
                write_json(master.path/'mastering.json',replace(recipe,settings=replace(settings,target_lufs=-20)).to_dict());master.verify()
    def test_publication_failure_and_after_commit_recovery(self):
        from unittest.mock import patch
        from submediant.production_storage import Publication
        for boundary in ('before','after'):
            with self.subTest(boundary=boundary),tempfile.TemporaryDirectory() as tmp:
                source,master,settings=self.setup_package(Path(tmp));master.initialize('master',source_package=source.path,settings=settings)
                before=(master.path/'manifest.json').read_bytes();original=Publication.commit
                def failing(self,manifest):
                    if boundary=='after':original(self,manifest)
                    raise RuntimeError('publication failure')
                with patch.object(Publication,'commit',failing):
                    with self.assertRaises(RuntimeError):master.build()
                self.assertFalse((master.path/'.pending.json').exists())
                if boundary=='before':self.assertEqual(before,(master.path/'manifest.json').read_bytes())
                else:self.assertTrue(master.verify()['complete'])
                master.build();self.assertTrue(master.verify()['complete'])


if __name__=='__main__':unittest.main()
