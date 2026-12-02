"""Publish corrected mastering timeline metadata without executing any audio.

Original bundles remain immutable. Array and snapshot payload hashes, original
execution provenance, native sampling clocks and audio hashes must remain exact.
"""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import json
from submediant.component_model import require
from submediant.equipment_observations import master_stage_timeline
from submediant.observation_plan_model import SampleRequirement,SnapshotRequirement,ObservationStageKind as SK
from submediant.observation_bundle import BorrowedObservationSamples,snapshot_text


def corrected_inputs(reader):
    reader.check();require(reader.qualified_producers and reader.observation_data_ready,'Correction requires complete qualified observations')
    offers=reader.inputs.catalogue.offers
    sources=[a for a in offers if isinstance(a.data,SampleRequirement) and a.subject.stage.kind is SK.SOURCE]
    captures=[a for a in offers if isinstance(a.data,SampleRequirement) and a.subject.stage.kind is SK.CAPTURE]
    require(sources and captures,'Correction requires retained source and capture clocks')
    require(all(a.data.window.start==0 and a.timeline.production_rate==a.data.window.rate for a in sources+captures),'Unsupported historical source/capture clock mapping')
    durations={Fraction(a.data.window.frames-a.timeline.tail_frames,a.data.window.rate) for a in sources}
    latencies={Fraction(a.timeline.algorithmic_latency,a.timeline.production_rate) for a in captures}
    require(len(durations)==len(latencies)==1,'Ambiguous historical duration or capture latency')
    report=reader.snapshot('master-summary')['measurements'];rate=report['outputRate']
    require(report['addedSchedulingLatencyFrames']==0 and report['originFrame']==0,'Uncompensated master timing cannot be corrected by this profile')
    if not report['limiter'].get('bypassed'):require(report['limiter'].get('lookaheadCompensated') is True,'Limiter timing was not compensated')
    updated=[];changes=[]
    for a in offers:
        if isinstance(a.data,SampleRequirement) and a.subject.stage.kind is SK.MASTER:
            w=a.data.window;t=a.timeline
            require(w.start==0 and t.origin_frame==t.placement_frame==t.trim_start==0 and t.trim_stop is None,'Unsupported historical master placement')
            timeline=master_stage_timeline(rate,w.frames,w.rate,next(iter(durations)),next(iter(latencies)),t.physical_timing_id)
            if t!=timeline:changes.append(dict(acquisition=a.id,nativeRate=w.rate,before=dict(productionRate=t.production_rate,latency=t.algorithmic_latency,tail=t.tail_frames),after=dict(productionRate=timeline.production_rate,latency=timeline.algorithmic_latency,tail=timeline.tail_frames)))
            a=replace(a,timeline=timeline)
        updated.append(a)
    return replace(reader.inputs,catalogue=replace(reader.inputs.catalogue,offers=tuple(updated))),changes


def correct_bundle(store,source,destination):
    source,destination=Path(source),Path(destination)
    with store.open(source) as old:
        inputs,changes=corrected_inputs(old)
        if not changes:return dict(selectedBundle=source.name,changed=False)
        original=old.fragments['master'];expected=store.compile(inputs)
        if not destination.exists():
            plan=store.create(destination,inputs,protected=(source,))
            for stage in ('source','capture','mix','editorial'):store.import_stage(destination,source,stage)
            snapshots=[];signals=[]
            for a in plan.acquisitions:
                if a.subject.stage.id!='master':continue
                if isinstance(a.data,SnapshotRequirement):snapshots.append((a.id,snapshot_text(a.data.kind,old.snapshot(a.id))))
                else:signals.append((a.id,BorrowedObservationSamples(a.data.window,a.timeline,lambda start,stop,id=a.id:old.read(id,start,stop))))
            store.append(destination,'master',snapshots=snapshots,signals=signals,execution_id=original.execution_id,audio_hash=original.audio_hash,provenance=original.provenance)
        with store.open(destination) as corrected:
            require(corrected.plan.acquisition_id==expected.acquisition_id,'Correction destination belongs to another plan')
            require(corrected.fragments['master'].audio_hash==original.audio_hash and corrected.fragments['master'].execution_id==original.execution_id,'Correction changed original audio or execution provenance')
            before={d.acquisition.id:d.content_hash for d in old.descriptors};after={d.acquisition.id:d.content_hash for d in corrected.descriptors}
            require(before==after,'Clock correction changed observation payloads')
            require(all(corrected.fragments[s].identity==old.fragments[s].identity for s in ('source','capture','mix','editorial')),'Clock correction changed parent lineage')
            proof=dict(format='submediant.master-clock-correction',version=1,selectedBundle=destination.name,changed=True,originalBundle=source.name,
                originalPlan=old.plan.acquisition_id,correctedPlan=corrected.plan.acquisition_id,originalMasterFragment=original.identity,correctedMasterFragment=corrected.fragments['master'].identity,
                originalExecution=original.execution_id,audioSha256=original.audio_hash,allPayloadHashesUnchanged=True,noAudioExecution=True,changes=changes)
        provenance=destination.with_name(destination.name+'-correction.json')
        provenance.write_text(json.dumps(proof,indent=2)+'\n')
        from submediant.production_audio import file_hash
        proof['provenance']=provenance.name;proof['provenanceSha256']=file_hash(provenance)
        return proof
