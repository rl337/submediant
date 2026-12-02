"""Encode retained routing/room/listening plates with all audio execution trapped.

A new output directory is required. By default the complete performance plays
first, then two five-second picture-only context plates. No silent PCM is appended.
The local Sharp rasterizer is explicitly configured, not a core runtime dependency.
"""
import argparse,json,shutil,subprocess
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
from pyiv import get_injector
from submediant import EquipmentStudio
from submediant.observation_bundle import ObservationBundle
from submediant.observation_views import RetainedEquipmentView
from submediant.production_audio import file_hash
from submediant.component_model import SignalRef
from submediant.observation_plan_model import ProductionView as V
from submediant.equipment_representation import ViewTypographyOptions
from submediant.equipment_representation_model import EquipmentViewRequest as Request,RepresentationFamily as F,ViewSize,RouteOccurrence
from submediant.static_plate_model import *
from submediant.static_plate_export import StaticPlateConfig,StaticPlateExporter,_wave_info
from submediant.static_plate_tools import PlateEncoderOptions,PlateRasterizerOptions

ROOT=Path(__file__).resolve().parents[1]


def sharp_options(node,library):
    version=json.loads((library/'package.json').read_text())['version']
    code="const s=require(process.argv[1]);s(process.argv[2]).flatten({background:'white'}).removeAlpha().png().toFile(process.argv[3]).catch(e=>{console.error(e);process.exit(1)})"
    return PlateRasterizerOptions((node,'-e',code,str(library.resolve())),'node-sharp-'+version)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--bundle',type=Path,required=True);parser.add_argument('--audio',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--connected-ports-only',action='store_true');parser.add_argument('--max-records',type=int,default=10_000_000);parser.add_argument('--stage',default='mix');mode=parser.add_mutually_exclusive_group();mode.add_argument('--silent-intro',action='store_true');mode.add_argument('--during-audio',action='store_true');parser.add_argument('--fps',type=int,default=12)
    parser.add_argument('--ffmpeg',default=str(ROOT/'build/recording-tools/ffmpeg'));parser.add_argument('--node',default=shutil.which('node'))
    parser.add_argument('--sharp',type=Path,default=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');args=parser.parse_args()
    class Config(StaticPlateConfig):
        def get_typography_options(self):return ViewTypographyOptions('/System/Library/Fonts/Menlo.ttc')
        def get_plate_rasterizer_options(self):return sharp_options(args.node,args.sharp)
        def get_plate_encoder_options(self):return PlateEncoderOptions(args.ffmpeg)
    from submediant.observation_bundle import ObservationBundleConfig
    from submediant.observation_planning import ObservationPlanningOptions
    from dataclasses import replace
    class ReaderConfig(ObservationBundleConfig):
        def get_options(self):return replace(ObservationPlanningOptions(),max_records=args.max_records)
    from submediant.equipment_dsp import EquipmentFactories
    from submediant.performance_execution import PerformanceRenderer
    from submediant.performance_spool import SpoolingExecutor
    from submediant.source_capture import RecordedSignalCapture
    from submediant.mastering_dsp import MasteringEngine
    from submediant.room_capture import RoomCaptureCompiler
    before={str(p.relative_to(args.bundle)):file_hash(p) for p in args.bundle.rglob('*') if p.is_file()};audio_before=file_hash(args.audio)
    with ExitStack() as traps:
        for owner,name in ((EquipmentStudio,'session'),(EquipmentFactories,'factory_for'),(PerformanceRenderer,'render'),(SpoolingExecutor,'render'),(RecordedSignalCapture,'render'),(MasteringEngine,'render'),(RoomCaptureCompiler,'compile')):
            traps.enter_context(patch.object(owner,name,side_effect=AssertionError('Forbidden audio/session/compile execution: '+name)))
        with ObservationBundle(args.bundle,ReaderConfig).open() as reader:
            view=RetainedEquipmentView.from_reader(reader,rate=24000,output_stage=args.stage)
            rig=tuple(Request(d.id,(d.id,),F.SCHEMATIC,ViewSize(1900,1060)) for d in view.studio.devices if not d.id.startswith('master-'))
            routes=tuple(RouteOccurrence(c.source.device,c.source.port,c.target.device,c.target.port) for c in view.studio.routing if not c.target.device.startswith('master-'))
            if args.connected_ports_only:
                selected={}
                for r in routes:
                    selected.setdefault(r.source,set()).add(r.source_port);selected.setdefault(r.target,set()).add(r.target_port)
                # A terminal selected recording bus is meaningful even without
                # an outgoing cable; retain its actual ordered output ports.
                from submediant.observation_plan_model import SnapshotRequirement,SnapshotKind,ObservationStageKind
                for acquisition in reader.plan.acquisitions:
                    if isinstance(acquisition.data,SnapshotRequirement) and acquisition.data.kind is SnapshotKind.ROUTING and acquisition.subject.stage.kind is ObservationStageKind.MIX:
                        graph=reader.snapshot(acquisition.id)['graph'];terminal=graph['master']
                        if terminal in selected:selected[terminal].update(graph['ports'])
                if not all(r.id in selected for r in rig):raise ValueError('Connected-port overview requires each displayed device to participate in a displayed route')
                rig=tuple(replace(r,ports=tuple(p.id for p in next(d for d in view.studio.devices if d.id==r.path[0]).component.ports if p.id in selected[r.id])) for r in rig)
            routing=EquipmentPlate('routing','Signal path / connected recording ports' if args.connected_ports_only else 'Signal path / instruments to stereo output',V.MIXING,rig,24000,0,1000,routes)
            room=RoomPlate('room','Room / sources and microphone placement','capture-geometry','capture-routing')
            listening=EquipmentPlate('listening','Listening / booth equipment overview',V.LISTENING,(Request('guitar',('guitar',),F.FACE,ViewSize(1800,900)),),24000,0,1000)
            info=_wave_info(args.audio);fps=args.fps;offset=fps*10 if args.silent_intro else 0;output=FlatPlateOutput(1920,1080,fps)
            performance=((info['frames']+offset*info['rate']//fps)*fps+info['rate']-1)//info['rate']
            context=(PlateHold.seconds('routing',5,fps),PlateHold.seconds('room',5,fps))
            if not args.silent_intro and not args.during_audio:
                holds=(PlateHold('listening',performance),*context);policy=PlateAudioMode.SILENT_OUTRO;outro=fps*10
            else:
                remaining=performance-fps*10
                if remaining<=0:raise ValueError('Recording too short for two five-second during-audio plates; use the default trailing plates or --silent-intro')
                holds=(*context,PlateHold('listening',remaining));policy=PlateAudioMode.SILENT_INTRO if args.silent_intro else PlateAudioMode.DURING_AUDIO;outro=0
            plan=StaticPlatePlan('Booth / paused presentation views',args.stage,(routing,room,listening),holds,policy,offset,outro)
            manifest=get_injector(Config()).inject(StaticPlateExporter).export(reader,plan,output,args.audio,args.output)
    assert before=={str(p.relative_to(args.bundle)):file_hash(p) for p in args.bundle.rglob('*') if p.is_file()};assert file_hash(args.audio)==audio_before
    report=dict(status='passed',zeroAudioExecutions=True,parentHashesUnchanged=True,uniquePlateRenders=manifest['costs']['uniquePlateRenders'],encodedFrames=manifest['costs']['encodedFrames'],verification=manifest['verification'])
    (args.output/'proof.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))


if __name__=='__main__':main()
