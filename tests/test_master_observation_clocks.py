"""All timeline integers use the production clock; samples keep native clocks."""
from fractions import Fraction
from dataclasses import replace
from pathlib import Path
import sys,tempfile,unittest
from unittest.mock import patch
from pyiv import get_injector
from submediant.equipment_observations import master_stage_timeline,EquipmentObservationRecorder,EquipmentObservationConfig
from submediant.observation_plan_model import SampleRequirement,ObservationStageKind as SK
from submediant.observation_bundle import ObservationBundleService
from submediant.mastering_model import MasteringSettings
from submediant.master_meter import MeterOptions
from submediant.production_audio import file_hash
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from correct_observation_master_clocks import correct_bundle


class MasterObservationClockTests(unittest.TestCase):
    def test_native_clocks_share_exact_production_latency_but_keep_stage_tails(self):
        timelines=[]
        for stage_rate,frames,tail in ((24000,36000,24000),(192000,288000,24000),(48000,96000,48000)):
            with self.subTest(rate=stage_rate):
                t=master_stage_timeline(48000,frames,stage_rate,Fraction(1),Fraction(32,24000),None)
                self.assertEqual(t.algorithmic_latency,64);self.assertEqual(t.tail_frames,tail);timelines.append(t)
        self.assertEqual(timelines[0].alignment,timelines[1].alignment);self.assertEqual(timelines[0].alignment,timelines[2].alignment)
    def test_nonrepresentable_latency_or_extent_rejects_without_rounding(self):
        for frames,rate,latency in ((24000,24000,Fraction(1,44100)),(192001,192000,Fraction(32,24000))):
            with self.subTest(rate=rate,frames=frames),self.assertRaisesRegex(ValueError,'exactly representable'):
                master_stage_timeline(48000,frames,rate,Fraction(1),latency,None)
    def test_metadata_only_correction_preserves_payloads_audio_and_old_bundle(self):
        from test_purpose_gallery_profiles import profile_fixture
        from submediant.mastering_dsp import MasteringEngine
        from submediant.performance_spool import SpoolingExecutor
        ffmpeg=ROOT/'build/recording-tools/ffmpeg'
        if not ffmpeg.exists():self.skipTest('Qualified local mastering encoder unavailable')
        class Config(EquipmentObservationConfig):
            def get_meter_options(self):return MeterOptions(str(ffmpeg))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session,scene=profile_fixture('solo','uke');inj=get_injector(Config());rec=inj.inject(EquipmentObservationRecorder);store=inj.inject(ObservationBundleService)
            prepared=rec.prepare(session,scene,master_settings=MasteringSettings());offers=[]
            for a in prepared.inputs.catalogue.offers:
                if isinstance(a.data,SampleRequirement) and a.subject.stage.kind is SK.MASTER:
                    w=a.data.window
                    a=replace(a,timeline=replace(a.timeline,algorithmic_latency=32*w.rate//24000,tail_frames=w.frames-session.song.duration_frames*w.rate//24000))
                offers.append(a)
            historical=replace(prepared,inputs=replace(prepared.inputs,catalogue=replace(prepared.inputs.catalogue,offers=tuple(offers))))
            rec.record(session,historical,root/'old',root/'mix.wav');rec.master(historical,root/'old',root/'master.wav')
            before={str(p.relative_to(root/'old')):file_hash(p) for p in (root/'old').rglob('*') if p.is_file()};audio=file_hash(root/'master.wav')
            with patch.object(SpoolingExecutor,'render',side_effect=AssertionError('Source reran')),patch.object(MasteringEngine,'render',side_effect=AssertionError('Master reran')):
                proof=correct_bundle(store,root/'old',root/'corrected')
            self.assertTrue(proof['allPayloadHashesUnchanged']);self.assertTrue(proof['noAudioExecution']);self.assertNotEqual(proof['originalPlan'],proof['correctedPlan'])
            self.assertEqual(audio,file_hash(root/'master.wav'));self.assertEqual(before,{str(p.relative_to(root/'old')):file_hash(p) for p in (root/'old').rglob('*') if p.is_file()})
            with store.open(root/'corrected') as reader:
                self.assertEqual(reader.plan.acquisition_id,store.compile(prepared.inputs).acquisition_id)
                masters=[a for a in reader.plan.acquisitions if isinstance(a.data,SampleRequirement) and a.subject.stage.kind is SK.MASTER]
                self.assertEqual({a.data.window.rate for a in masters},{24000,48000,192000})
                self.assertEqual({a.timeline.algorithmic_latency for a in masters},{64})
                self.assertEqual(len({a.timeline.alignment for a in masters}),1)
