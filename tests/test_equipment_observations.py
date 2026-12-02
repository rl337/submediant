"""Record requested hidden signals once; inspect durable data without the old runtime."""
from submediant.equipment_representation_model import GraphLayout,ComponentPlot
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.observation_bundle import ObservationBundleService
from submediant.component_model import SignalRef

ROOT=Path(__file__).resolve().parents[1]


def session_fixture():
    studio=EquipmentStudioDefinition.load(ROOT/'studios/padded-booth-guitar.equipment.json')
    scene=RoomScene.load(ROOT/'studios/rooms/padded-booth.room.json');studio=RoomCaptureConfig().compile(studio,scene)
    song=MusicalSong.load(ROOT/'examples/performance/padded-booth-guitar.song.json');binding=PerformanceBinding.load(ROOT/'examples/performance/padded-booth-guitar.binding.json')
    return EquipmentStudio(studio).session(song,binding),scene


class EquipmentObservationTests(unittest.TestCase):
    def test_same_execution_retains_hidden_signals_and_safe_graphs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session,scene=session_fixture();injector=get_injector(EquipmentObservationConfig())
            recorder=injector.inject(EquipmentObservationRecorder);store=injector.inject(ObservationBundleService)
            extra=SignalRef(('amp','circuit'),'out')
            prepared=recorder.prepare(session,scene,extra_signals=(extra,))
            plan=recorder.record(session,prepared,root/'bundle',root/'audio.wav')
            from submediant.performance_spool import SpoolingExecutor
            with patch.object(SpoolingExecutor,'render',side_effect=AssertionError('audio reran')):
                with store.open(root/'bundle') as reader:
                    self.assertTrue(reader.observation_data_ready)
                    a=next(a for a in plan.acquisitions if getattr(a.data,'subject',None) and a.data.subject.path==extra.path and a.data.subject.port==extra.port)
                    self.assertGreater(len(reader.read(a.id,0,100)),0)
                    self.assertIn('graph',reader.snapshot('source-graph'))
                    result=reader.analyse(next(p.obligation.data for p in plan.obligations if p.obligation.id=='output-correlation'))
                    self.assertTrue(all(r is None or abs(r)<=1 for r in result.correlations()))

    def test_one_execution_profiles_master_and_retained_views(self):
        from submediant.mastering_model import MasteringSettings
        from submediant.master_meter import MeterOptions
        from submediant.mastering_dsp import MasteringEngine
        from submediant.observation_plan_model import AcquisitionIntent
        from submediant.observation_views import RetainedEquipmentView
        from submediant.equipment_representation import EquipmentViewConfig,EquipmentViewRenderer
        from submediant.equipment_representation_model import RepresentationFamily as F,EquipmentViewRequest as Request,EquipmentViewOptions as Options,ViewSize
        from submediant.production_audio import file_hash
        ffmpeg=ROOT/'build/recording-tools/ffmpeg'
        if not ffmpeg.is_file():self.skipTest('Qualified local FFmpeg executable unavailable; run fresh-process proof with configured tool')
        class Config(EquipmentObservationConfig):
            def get_meter_options(self):return MeterOptions(str(ffmpeg))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);session,scene=session_fixture();injector=get_injector(Config());recorder=injector.inject(EquipmentObservationRecorder);store=injector.inject(ObservationBundleService)
            prepared=recorder.prepare(session,scene,master_settings=MasteringSettings())
            scratch=recorder.prepare(session,scene,acquisition_intent=AcquisitionIntent.SCRATCH_ONLY)
            from submediant.performance_spool import SpoolingExecutor
            original=SpoolingExecutor.render
            with patch.object(SpoolingExecutor,'render',autospec=True,side_effect=original) as calls:
                recorder.record(session,prepared,root/'data',root/'source.wav',additional=((scratch,root/'scratch'),));self.assertEqual(calls.call_count,1)
            # Completed earlier stages remain inspectable while a selected master
            # is pending, with explicit mix provenance rather than final claims.
            with store.open(root/'data') as pending:
                self.assertFalse(pending.observation_data_ready)
                RetainedEquipmentView.from_reader(pending,rate=24000,output_stage='mix')
            with self.assertRaisesRegex(ValueError,'overlaps'):recorder.master(prepared,root/'data',root/'data'/'manifest.json')
            before=file_hash(root/'source.wav');recorder.master(prepared,root/'data',root/'master.wav');self.assertEqual(file_hash(root/'source.wav'),before)
            from dataclasses import replace
            parent_hashes={str(p.relative_to(root/'data')):file_hash(p) for p in (root/'data').rglob('*') if p.is_file()}
            alternate=recorder.prepare(session,scene,master_settings=replace(prepared.master_settings,output_rate=24000))
            store.create(root/'alternate',alternate.inputs)
            for stage in ('source','capture','mix','editorial'):store.import_stage(root/'alternate',root/'data',stage)
            recorder.master(alternate,root/'alternate',root/'alternate.wav')
            self.assertEqual(parent_hashes,{str(p.relative_to(root/'data')):file_hash(p) for p in (root/'data').rglob('*') if p.is_file()})
            with patch.object(SpoolingExecutor,'render',side_effect=AssertionError('DSP')),patch.object(MasteringEngine,'render',side_effect=AssertionError('remaster')):
                with store.open(root/'scratch') as reader:self.assertFalse(reader.observation_data_ready)
                with store.open(root/'data') as reader:
                    self.assertTrue(reader.observation_data_ready);self.assertIn('master',reader.fragments)
                    self.assertIn('measurements',reader.snapshot('master-summary'))
                    view=RetainedEquipmentView.from_reader(reader,rate=24000)
                    renderer=get_injector(EquipmentViewConfig()).inject(EquipmentViewRenderer)
                    for name,path,family,setting,signal in (('numeric',('amp',),F.NUMERIC,'gain',None),('meter',('mix',),F.METER,None,SignalRef(('mix',),'left')),('graph',('booth-mic',),F.GRAPH,None,None)):
                        drawing=renderer.render(view,(Request(name,path,family,ViewSize(3000,3000),setting,signal,plot=ComponentPlot.POLAR if family is F.PLOT else None,graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL) if family is F.GRAPH else None),),Options(3840,3840,start_frame=100,stop_frame=200))
                        self.assertIn('retained',drawing.svg)

    def test_source_lineage_binds_notes_and_rejects_cross_performance_import(self):
        from dataclasses import replace
        from submediant.observation_plan_model import SnapshotRequirement
        from submediant.observation_bundle import BorrowedObservationSamples
        from submediant.observation_bundle_model import ObservationProvenance
        from submediant.component_model import identity
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);first,scene=session_fixture();song=first.song;part=song.parts[0]
            changed=replace(song,parts=(replace(part,notes=(replace(part.notes[0],pitch=53),*part.notes[1:])),*song.parts[1:]))
            other=EquipmentStudio(first.plan.effective_studio).session(changed,first.binding)
            injector=get_injector(EquipmentObservationConfig());recorder=injector.inject(EquipmentObservationRecorder);store=injector.inject(ObservationBundleService)
            a=recorder.prepare(first,scene);b=recorder.prepare(other,scene)
            plan=store.create(root/'a',a.inputs);store.create(root/'b',b.inputs)
            self.assertNotEqual(a.inputs.catalogue.stages[0].stage,b.inputs.catalogue.stages[0].stage)
            from submediant.equipment_dsp import AmplifierFactory
            with patch.object(AmplifierFactory,'implementation_id','test-other-amp-v1'):
                different_backend=recorder.prepare(first,scene)
            self.assertNotEqual(a.inputs.catalogue.stages[0].stage,different_backend.inputs.catalogue.stages[0].stage)
            wanted=[o for o in plan.acquisitions if o.subject.stage.id=='source'];snapshots=dict(a.snapshots);signals=[]
            for o in wanted:
                if not isinstance(o.data,SnapshotRequirement):signals.append((o.id,BorrowedObservationSamples(o.data.window,o.timeline,lambda start,stop:np.zeros((stop-start,1)))))
            store.append(root/'a','source',snapshots=[(o.id,snapshots[o.id]) for o in wanted if isinstance(o.data,SnapshotRequirement)],signals=signals,execution_id=identity('fixture'),audio_hash=identity('fixture'),provenance=ObservationProvenance.DECLARED)
            with self.assertRaisesRegex(ValueError,'lineage'):store.import_stage(root/'b',root/'a','source')
