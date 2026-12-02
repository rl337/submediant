"""V2b-d: one real booth execution, master, then independent retained-only replay.

Run with PYTHONPATH=src .venv/bin/python scripts/check_observation_replay.py.
Generated proof is release-data qualification; full release video belongs to V3.
"""
from submediant.equipment_representation_model import GraphLayout,ComponentPlot
import argparse,json,subprocess,sys,time
from dataclasses import asdict
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.observation_bundle import ObservationBundleService
from submediant.observation_analysis import ObservationAnalysisOptions
from submediant.observation_plan_model import AcquisitionIntent,MetricRequirement
from submediant.mastering_model import MasteringSettings
from submediant.master_meter import MeterOptions
from submediant.production_audio import file_hash
from submediant.observation_views import RetainedEquipmentView
from submediant.equipment_representation import EquipmentViewConfig,EquipmentViewRenderer,ViewTypographyOptions
from submediant.equipment_representation_model import RepresentationFamily as F,EquipmentViewRequest as Request,EquipmentViewOptions as Options,ViewSize
from submediant.component_model import SignalRef

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'build/observation-replay-v2');parser.add_argument('--replay',action='store_true');parser.add_argument('--cached',action='store_true');args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    class Config(EquipmentObservationConfig):
        def get_meter_options(self):return MeterOptions(str(ROOT/'build/recording-tools/ffmpeg'))
        def get_analysis_options(self):return ObservationAnalysisOptions(out/'analysis-cache')
    store=get_injector(Config()).inject(ObservationBundleService)
    if args.replay:
        from submediant.performance_execution import PerformanceRenderer
        from submediant.performance_spool import SpoolingExecutor
        from submediant.source_capture import RecordedSignalCapture
        from submediant.mastering_dsp import MasteringEngine
        from submediant.equipment_dsp import EquipmentFactories,GuitarFactory,AmplifierFactory,MixerFactory
        from submediant.room_capture_dsp import RoomMicrophoneFactory,BandlimitedRoomMicrophoneFactory
        import numpy as np
        class ViewConfig(EquipmentViewConfig):
            def get_typography_options(self):return ViewTypographyOptions('/System/Library/Fonts/Menlo.ttc')
        renderer=get_injector(ViewConfig()).inject(EquipmentViewRenderer)
        with ExitStack() as traps:
            for owner,name in ((EquipmentFactories,'factory_for'),(GuitarFactory,'create'),(AmplifierFactory,'create'),(MixerFactory,'create'),(RoomMicrophoneFactory,'create'),(BandlimitedRoomMicrophoneFactory,'create'),(EquipmentStudio,'session'),(PerformanceRenderer,'render'),(SpoolingExecutor,'render'),(RecordedSignalCapture,'render'),(MasteringEngine,'render')):
                traps.enter_context(patch.object(owner,name,side_effect=AssertionError('Forbidden audio execution: '+name)))
            traps.enter_context(patch('submediant.source_takes.runtime_identity',side_effect=AssertionError('legacy runtime guard')))
            if args.cached:traps.enter_context(patch.object(np.fft,'rfft',side_effect=AssertionError('FFT cache miss')))
            with store.open(out/'release-ready') as reader:
                assert reader.observation_data_ready
                metrics=[reader.analyse(p.obligation.data) for p in reader.plan.obligations if isinstance(p.obligation.data,MetricRequirement)]
                if args.cached:assert all(m.cache_hit for m in metrics)
                view=RetainedEquipmentView.from_reader(reader,rate=24000)
                cases=(('numeric',('amp',),F.NUMERIC,'gain',None),('meter',('mix',),F.METER,None,SignalRef(('mix',),'left')),('polar',('booth-mic',),F.PLOT,None,None),('internals',('booth-mic',),F.GRAPH,None,None))
                for name,path,family,setting,signal in cases:
                    drawing=renderer.render(view,(Request(name,path,family,ViewSize(3000,3000),setting,signal,plot=ComponentPlot.POLAR if family is F.PLOT else None,graph_layout=GraphLayout(F.MINIMAL,F.MINIMAL) if family is F.GRAPH else None),),Options(854,1400 if family is F.GRAPH else 800 if family is F.PLOT else 600,start_frame=1000,stop_frame=2000))
                    (out/(name+'.svg')).write_text(drawing.svg)
                data=dict(verified=True,releaseDataReady=True,videoQualified=False,zeroAudioExecutions=True,metricCount=len(metrics),persistentCacheHits=all(m.cache_hit for m in metrics),stages=list(reader.fragments))
            with store.open(out/'scratch-only') as reader:
                assert not reader.observation_data_ready
                data['scratchOnlyPromotionBlocked']=True
        (out/('replay-cached.json' if args.cached else 'replay.json')).write_text(json.dumps(data,indent=2));print(json.dumps(data));return
    studio=EquipmentStudioDefinition.load(ROOT/'studios/padded-booth-guitar.equipment.json');scene=RoomScene.load(ROOT/'studios/rooms/padded-booth.room.json');studio=RoomCaptureConfig().compile(studio,scene)
    session=EquipmentStudio(studio).session(MusicalSong.load(ROOT/'examples/performance/padded-booth-guitar.song.json'),PerformanceBinding.load(ROOT/'examples/performance/padded-booth-guitar.binding.json'))
    recorder=get_injector(Config()).inject(EquipmentObservationRecorder)
    prepared=recorder.prepare(session,scene,master_settings=MasteringSettings(),extra_signals=(SignalRef(('amp','circuit'),'out'),))
    scratch=recorder.prepare(session,scene,acquisition_intent=AcquisitionIntent.SCRATCH_ONLY)
    start=time.perf_counter()
    plan=recorder.record(session,prepared,out/'release-ready',out/'source.wav',additional=((scratch,out/'scratch-only'),))
    acquisition_seconds=time.perf_counter()-start;start=time.perf_counter()
    recorder.master(prepared,out/'release-ready',out/'master.wav');master_seconds=time.perf_counter()-start;del session
    paths=[out/'source.wav',out/'master.wav',*sorted((out/'release-ready').rglob('*')),*sorted((out/'scratch-only').rglob('*'))];before={str(p.relative_to(out)):file_hash(p) for p in paths if p.is_file()}
    replay_seconds=[]
    for cached in (False,True):
        start=time.perf_counter();subprocess.run([sys.executable,__file__,'--output',str(out),'--replay',*(['--cached'] if cached else [])],check=True);replay_seconds.append(time.perf_counter()-start)
    assert before=={str(p.relative_to(out)):file_hash(p) for p in paths if p.is_file()}
    report=dict(status='passed',audioExecutions=1,masterExecutions=1,freshProcesses=2,artifactHashesUnchanged=True,videoQualified=False,plannedCosts=asdict(plan.costs),actualRetainedBytes=sum(p.stat().st_size for p in (out/'release-ready').rglob('*') if p.is_file()),acquisitionSeconds=acquisition_seconds,masterSeconds=master_seconds,replaySeconds=replay_seconds)
    (out/'proof.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))


if __name__=='__main__':main()
