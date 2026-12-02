"""Compile a V2a logical observation plan from the real padded-booth definitions.

No audio, analysis, capture, storage or artifact verification is executed. The
resulting JSON files are planning reports, not V2b observation bundles.
Run: PYTHONPATH=src .venv/bin/python scripts/check_observation_plan.py
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch
from pyiv import get_injector
from submediant import EquipmentStudioDefinition,EquipmentStudio,MusicalSong,PerformanceBinding
from submediant.component_model import canonical,identity,Direction,PortKind
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.microphone_model import MicrophoneDefinition
from submediant.room_capture_model import RoomMicrophoneDefinition
from submediant.equipment_model import MixerDefinition
from submediant.observation_plan_model import (
    ProductionObjective,ProductionPreset,ProductionObservationBrief,MusicalParticipant,
    ObservationStageKind as SK,StageIdentity,StageSelection,ObservationSubject,
    ObservationWindow,ObservationTimeline,SnapshotKind as K,SnapshotRequirement,
    SampleRequirement,MetricRequirement,MetricKind,AcquisitionSpec,ObservationObligation,
    ProducerCatalogue,ProductionView as V,ViewObligations,RenderMode,AcquisitionIntent,
)
from submediant.observation_planning import ObservationPlanningConfig,ObservationCompiler,ObservationCapabilityChecker
from submediant.output_paths import check_output_paths


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('build/observation-v2a'))
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    inputs=(root/'studios/padded-booth-guitar.equipment.json',root/'examples/performance/padded-booth-guitar.song.json',
            root/'examples/performance/padded-booth-guitar.binding.json',root/'studios/rooms/padded-booth.room.json')
    from submediant.performance_execution import PerformanceRenderer
    from submediant.performance_spool import SpoolingExecutor
    from submediant.source_capture import RecordedSignalCapture
    from submediant.mastering import MasteringService
    with patch.object(PerformanceRenderer,'render',side_effect=AssertionError('source executed')),\
         patch.object(SpoolingExecutor,'render',side_effect=AssertionError('DSP executed')),\
         patch.object(RecordedSignalCapture,'render',side_effect=AssertionError('capture executed')),\
         patch.object(MasteringService,'build',side_effect=AssertionError('master executed')):
        template=EquipmentStudioDefinition.load(inputs[0]);song=MusicalSong.load(inputs[1]);binding=PerformanceBinding.load(inputs[2]);scene=RoomScene.load(inputs[3])
        compiled=RoomCaptureConfig().compile(template,scene)
        session=EquipmentStudio(compiled).session(song,binding);execution=session.plan
        devices=tuple(p.definition for p in execution.devices)
        microphones=tuple(d for d in devices if isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition)))
        mixers=tuple(d for d in devices if isinstance(d,MixerDefinition))
        sources=tuple(d for d in devices if d not in microphones and d not in mixers)
        source=StageIdentity('source',SK.SOURCE,identity(sources))
        capture=StageIdentity('capture',SK.CAPTURE,identity((microphones,scene)))
        mix=StageIdentity('mix',SK.MIX,identity(mixers))
        editorial=StageIdentity('editorial',SK.EDITORIAL,identity((song.title,'V2a logical planning example')))
        stages=(StageSelection(source,pending=True),StageSelection(capture,(source,),True),StageSelection(mix,(capture,),True),StageSelection(editorial,pending=True))
        subjects=[];offers=[];serial=0
        def subject(stage,path=('production',),port=None):
            value=ObservationSubject(stage,path,port)
            if value not in subjects:subjects.append(value)
            return value
        def snapshot(stage,kind,value,records):
            nonlocal serial
            need=SnapshotRequirement(subject(stage),kind)
            limit=len(json.dumps(canonical(value),sort_keys=True).encode())+4096
            timeline=ObservationTimeline(song.sample_rate) if kind in (K.EVENTS,K.CONTROL_STATE) else None
            offers.append(AcquisitionSpec('metadata-'+str(serial),need,timeline,limit,max(1,records)));serial+=1
            return need
        def obligation(id,data):return ObservationObligation(id,data,('video_solo_performance',))
        graph=tuple(d.component for d in sources);nodes=sum(1 for d in sources for _ in d.component.walk())
        common=(('graph',snapshot(source,K.GRAPH,graph,nodes)),
                ('parameters',snapshot(source,K.PARAMETERS,sources,nodes)),
                ('events',snapshot(source,K.EVENTS,tuple((p.definition.id,p.notes) for p in execution.devices if p.definition in sources),sum(len(p.notes) for p in execution.devices))),
                ('state',snapshot(source,K.CONTROL_STATE,dict(initialSettings=sources,controlProducers=()),nodes)))
        participants=tuple(MusicalParticipant(a.part,(a.device,)) for a in binding.assignments)
        for participant in participants:subject(source,participant.instrument_path)
        route=snapshot(capture,K.ROUTING,microphones,sum(len(m.arrivals) for m in microphones))
        geometry=snapshot(capture,K.GEOMETRY,scene,len(scene.sources)+len(scene.microphones)+6)
        mix_route=snapshot(mix,K.ROUTING,mixers,len(compiled.connections))
        notes=snapshot(editorial,K.EDITORIAL,dict(title=song.title,context='Planning proof, not a recorded observation inventory'),1)
        output=[];frames=execution.output_frames
        for port,channel in zip(compiled.master_ports,('FL','FR')):
            # These are real exposed SignalRefs, not invented stereo-output ports.
            component=next(d.component for d in mixers if d.id==compiled.master.device)
            require_port=component.port(port)
            assert require_port.kind is PortKind.AUDIO and require_port.direction is Direction.OUTPUT
            data=SampleRequirement(subject(mix,(compiled.master.device,),port),ObservationWindow(0,frames,song.sample_rate,(channel,)))
            latency=max(m.processing_latency_frames for m in microphones)
            timeline=ObservationTimeline(song.sample_rate,algorithmic_latency=latency,tail_frames=frames-song.duration_frames,physical_timing_id=identity(scene))
            offers.append(AcquisitionSpec('samples-'+port,data,timeline));output.append(data)
        rows=(ViewObligations(V.INTERNALS,(obligation('internals',common[0][1]),)),
              ViewObligations(V.PERFORMANCE,(obligation('musical-activity',common[2][1]),)),
              ViewObligations(V.ENVIRONMENT,(obligation('environment',geometry),)),
              ViewObligations(V.CAPTURE,(obligation('capture-routing',route),)),
              ViewObligations(V.MIXING,(obligation('mix-routing',mix_route),)),
              ViewObligations(V.LISTENING,(obligation('left-levels',MetricRequirement(MetricKind.LEVELS,(output[0],),240)),
                                          obligation('right-levels',MetricRequirement(MetricKind.LEVELS,(output[1],),240)),
                                          obligation('correlation',MetricRequirement(MetricKind.CORRELATION,tuple(output),240)))),
              ViewObligations(V.EDITORIAL,(obligation('editorial',notes),)))
        catalogue=ProducerCatalogue(stages,tuple(subjects),tuple(offers))
        brief=ProductionObservationBrief(ProductionObjective.PERFORMANCE,participants,True,'mix',ProductionPreset.SOLO)
        baseline=tuple(obligation('baseline-'+name,data) for name,data in common)
        injector=get_injector(ObservationPlanningConfig());compiler=injector.inject(ObservationCompiler);checker=injector.inject(ObservationCapabilityChecker)
        scratch=compiler.compile(brief,catalogue,baseline,rows)
        release=compiler.compile(brief,catalogue,baseline,rows,render_mode=RenderMode.RELEASE)
        assert scratch.acquisition_id==release.acquisition_id
        report=checker.check(release,())
        assert not report.described_production_covered and not report.bytes_verified
        cheaper=compiler.compile(brief,catalogue,baseline,rows,acquisition_intent=AcquisitionIntent.SCRATCH_ONLY)
    out=args.output.resolve();check_output_paths(inputs,(out/'acquisition-plan.json',out/'capability-report.json',out/'summary.json'));out.mkdir(parents=True,exist_ok=True)
    (out/'acquisition-plan.json').write_text(json.dumps(canonical(release),indent=2))
    (out/'capability-report.json').write_text(json.dumps(canonical(report),indent=2))
    summary=dict(kind='v2a-logical-dry-run',audioExecutions=0,artifactBytesVerified=False,
                 fixture='padded-booth-guitar',acquisitionId=release.acquisition_id,
                 actualOutputPorts=list(compiled.master_ports),releaseViews=[v.value for v in release.render_views],
                 inapplicable=[(v.value,r) for v,r in release.inapplicable],
                 scratchOnlyCost=canonical(cheaper.costs),releaseIntentCost=canonical(release.costs),
                 pendingStages=report.pending_stage_ids)
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
