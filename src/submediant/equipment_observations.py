"""Bounded normal-execution acquisition adapter for geometric equipment recordings.

Audio export publishes independently. Explicit observation failures raise and leave
only prior complete fragments; they never silently qualify an incomplete recording.
"""
from dataclasses import dataclass,replace
from fractions import Fraction
from contextlib import ExitStack
from pathlib import Path
import json,tempfile,shutil,os
import numpy as np
from .component_model import SignalRef,PortKind,Direction,DisplayKind,identity,canonical,require
from .equipment_model import AmplifierDefinition,PluckedInstrumentDefinition,MixerDefinition
from .microphone_model import MicrophonePattern
from .room_capture_model import RoomMicrophoneDefinition
from .observation_plan_model import (StageIdentity,StageSelection,ObservationStageKind as SK,ObservationSubject,ObservationWindow,ObservationTimeline,
    SnapshotKind as K,SnapshotRequirement,SampleRequirement,MetricRequirement,MetricKind,AcquisitionSpec,ObservationObligation,ViewObligations,ProductionView as V,
    ProducerCatalogue,MusicalParticipant,ProductionObservationBrief,ProductionObjective,ProductionPreset,ObservationPlanInputs,RenderMode,AcquisitionIntent)
from .observation_bundle import ObservationBundleService,BorrowedObservationSamples,snapshot_text
from .observation_bundle_model import ObservationProvenance
from .observation_snapshots import ObservationEquipment,graph_document,numeric_dict
from .mastering_model import MasteringSettings
from .mastering_dsp import MasteringEngine
from .mastering_view import MasteringProjection
from .production_model import BusLayout
from .production_audio import file_hash
from .output_paths import check_output_paths


@dataclass(frozen=True)
class EquipmentObservationPreparation:
    inputs: ObservationPlanInputs
    snapshots: tuple[tuple[str,str],...]
    expected_configuration: str
    master_settings: MasteringSettings|None
    callback_names: tuple[tuple[str,str],...]


def _symbol(d):
    if d.KIND=='ukulele':return 'instrument-plucked-strings'
    if d.KIND in ('marimba','xylophone'):return 'instrument-mallet'
    if d.KIND in ('pocket-drum-kit','rock-drum-kit'):return 'instrument-drum'
    return 'instrument-plucked-strings' if isinstance(d,PluckedInstrumentDefinition) else 'processor-amp' if isinstance(d,AmplifierDefinition) else 'processor-mixer' if isinstance(d,MixerDefinition) else 'recording-mic' if isinstance(d,RoomMicrophoneDefinition) else None

def _view_device(d):return ObservationEquipment(d.component,_symbol(d),d.pattern if isinstance(d,RoomMicrophoneDefinition) else None)


def master_stage_timeline(production_rate,stage_frames,stage_rate,authored_duration,capture_latency,physical_timing_id):
    """Express every timeline frame in its production clock, retaining stage extent.

    Native samples keep their own rate in SampleRequirement.window. Qualified
    mastering compensates lookahead/SRC scheduling and preserves capture latency.
    Fractional production frames cannot be represented by the integer schema.
    """
    def exact(value):
        value=Fraction(value)*production_rate
        require(value.denominator==1 and value>=0,'Master timeline is not exactly representable in the production clock')
        return value.numerator
    return ObservationTimeline(production_rate,algorithmic_latency=exact(capture_latency),
        tail_frames=exact(Fraction(stage_frames,stage_rate)-authored_duration),physical_timing_id=physical_timing_id)

def _scene_document(s):
    return dict(format='submediant.room-scene',version=1,id=s.id,sizeM=list(s.room.size.xyz),surfaces=[dict(label=b.label,absorption=b.absorption) for b in s.room.surfaces],
                sources=[dict(source=[p.source.device,p.source.port],positionM=list(p.position.xyz)) for p in s.sources],
                microphones=[dict(id=m.id,positionM=list(m.position.xyz),forward=list(m.forward.xyz)) for m in s.microphones],reflectionOrder=s.reflection_order,provenance=s.provenance)


class EquipmentObservationRecorder:
    implementation_id='submediant.equipment-observation-acquisition-v1'
    def __init__(self,bundles: ObservationBundleService,mastering: MasteringEngine):self.bundles,self.mastering=bundles,mastering
    def prepare(self,session,scene,*,preset=ProductionPreset.SOLO,title=None,credits=(),master_settings=None,acquisition_intent=AcquisitionIntent.RELEASE_READY,render_mode=RenderMode.SCRATCH,extra_signals=()):
        plan=session.plan;studio=plan.effective_studio
        require(tuple(plan.master_ports)==('left','right'),'Qualified observation adapter requires stereo equipment output')
        microphones=tuple(d for d in studio.devices if isinstance(d,RoomMicrophoneDefinition));mixers=tuple(d for d in studio.devices if isinstance(d,MixerDefinition))
        sources=tuple(d for d in studio.devices if d not in microphones and d not in mixers)
        require(microphones and all(m.scene_id==identity(scene) for m in microphones),'Capture geometry must be the executed compiled scene')
        require(all(d.KIND in ('simple-electric-guitar','cedar-electric-guitar','guitar-amp','bass-amp','amp','amplifier','cabinet','solid-wood-bass',
                              'ukulele','xylophone','marimba','pocket-drum-kit','rock-drum-kit') for d in sources),'Unqualified observation equipment profile')
        require(all(d.KIND!='rock-drum-kit' or d.model_version=='2' for d in sources),'Only the current rock-kit observation profile is qualified')
        require(master_settings is None or isinstance(master_settings,MasteringSettings),'Expected typed mastering settings')
        factories=session.renderer.factories
        source=StageIdentity('source',SK.SOURCE,identity((sources,session.song,session.binding,plan.interpretation_identity,tuple(p.notes for p in plan.devices if p.definition in sources),
            session.renderer.implementation_id,session.renderer.parameters.implementation_id,factories.implementation_ids(sources),np.__version__)))
        capture=StageIdentity('capture',SK.CAPTURE,identity((microphones,scene,factories.implementation_ids(microphones))))
        mix=StageIdentity('mix',SK.MIX,identity((mixers,factories.implementation_ids(mixers))))
        title=title or session.song.title;editorial=StageIdentity('editorial',SK.EDITORIAL,identity((title,tuple(credits))))
        stages=[StageSelection(source,pending=True),StageSelection(capture,(source,),True),StageSelection(mix,(capture,),True),StageSelection(editorial,pending=True)]
        rate=session.song.sample_rate;duration=session.song.duration_frames;root_frames={p.definition.id:p.output_frames for p in plan.devices};latency=microphones[0].processing_latency_frames
        require(all(m.processing_latency_frames==latency for m in microphones),'Capture algorithmic latencies require explicit alignment')
        if master_settings:
            master=StageIdentity('master',SK.MASTER,identity((mix,master_settings)));stages.append(StageSelection(master,(mix,),True))
        subjects=[];offers=[];snapshots=[];callback_names=[];view_rows={};baseline=[]
        def subject(stage,path=('production',),port=None):
            value=ObservationSubject(stage,path,port)
            if value not in subjects:subjects.append(value)
            return value
        story=preset.story if preset else 'visual_retained_observations'
        def obligation(id,data):return ObservationObligation(id,data,(story,))
        def snapshot(stage,kind,body):
            data=SnapshotRequirement(subject(stage),kind);text=snapshot_text(kind,body)
            from .observation_bundle import _snapshot
            _,records=_snapshot(text,kind,self.bundles.options)
            byte_limit=len(text.encode())+4096;record_limit=records+64
            if stage.kind is SK.MASTER and kind is K.SUMMARY:byte_limit=1024**2;record_limit=50000
            id=stage.id+'-'+kind.value;timeline=ObservationTimeline(rate) if kind in (K.EVENTS,K.CONTROL_STATE) else None
            offers.append(AcquisitionSpec(id,data,timeline,byte_limit,record_limit));snapshots.append((id,text));return data
        def graph_for(devices,stage,master_id=None,ports=()):
            ids={d.id for d in devices};links=[];external=[]
            for c in studio.routing:
                if c.target.device not in ids:continue
                from .recording_model import AcousticConnection
                links.append(dict(source=[c.source.device,c.source.port],target=[c.target.device,c.target.port],gain=c.gain.as_dsp_float(),acoustic=isinstance(c,AcousticConnection)))
                if c.source.device not in ids:
                    component=next(d.component for d in studio.devices if d.id==c.source.device);p=component.port(c.source.port)
                    item=dict(device=c.source.device,port=p.id,kind=p.kind.value,direction=p.direction.value)
                    if item not in external:external.append(item)
            return graph_document(tuple(_view_device(d) for d in devices),links,master_id,ports,plan.configuration_id,external)
        graph=graph_for(sources,source);graph_need=snapshot(source,K.GRAPH,dict(graph=graph))
        settings=[]
        for d in sources:
            for path,c in d.component.walk():
                if c.panel:
                    settings.extend(dict(path=list(path),id=e.id,value=e.value,numeric=numeric_dict(e.numeric)) for e in c.panel.elements if e.kind is DisplayKind.SETTING)
            if d.parameter_projection:
                settings.extend(dict(path=list(a.path),id=a.id,value=v.text,unit=v.spec.unit) for a,v in d.parameter_projection.resolved.values.items())
        parameters=snapshot(source,K.PARAMETERS,dict(parameters=settings))
        events=[dict(device=p.definition.id,event=canonical(n)) for p in plan.devices if p.definition in sources for n in p.notes]
        event_need=snapshot(source,K.EVENTS,dict(events=events,rate=rate))
        state=snapshot(source,K.CONTROL_STATE,dict(initial=settings,events=[],rate=rate))
        baseline.extend(obligation('baseline-'+name,data) for name,data in (('graph',graph_need),('parameters',parameters),('events',event_need),('state',state)))
        routing=snapshot(capture,K.ROUTING,dict(graph=graph_for(microphones,capture),capture=canonical(microphones)))
        geometry=snapshot(capture,K.GEOMETRY,dict(scene=_scene_document(scene)))
        mix_routing=snapshot(mix,K.ROUTING,dict(graph=graph_for(mixers,mix,studio.master.device,plan.master_ports)))
        editorial_need=snapshot(editorial,K.EDITORIAL,dict(title=title,credits=list(credits),notes='Captured from the authored equipment performance and compiled room arrangement.'))
        view_rows={V.INTERNALS:[obligation('instrument-internals',graph_need)],V.PERFORMANCE:[obligation('musical-performance',event_need)],V.ENVIRONMENT:[obligation('room-environment',geometry)],
                   V.CAPTURE:[obligation('recording-capture',routing)],V.MIXING:[obligation('mixing',mix_routing)],V.EDITORIAL:[obligation('editorial',editorial_need)]}
        for a in session.binding.assignments:subject(source,(a.device,))
        extras=set(extra_signals);require(all(isinstance(r,SignalRef) and r in plan.signals for r in extras),'Unresolved requested observation signal')
        selected=[]
        for ref in plan.signals:
            root=next(d for d in studio.devices if d.id==ref.path[0]);stage=capture if root in microphones else mix if root in mixers else source
            # Source/capture internals stay independent of visible placements.
            keep=len(ref.path)==1 or ref in extras or ref.path[-1] in ('circuit','capsule')
            if not keep:continue
            w=ObservationWindow(0,root_frames[root.id],rate,('FL' if ref.port=='left' else 'FR' if ref.port=='right' else 'FC',))
            data=SampleRequirement(subject(stage,ref.path,ref.port),w);tail=max(0,w.frames-duration)
            timeline=ObservationTimeline(rate,algorithmic_latency=latency if stage is not source else 0,tail_frames=tail,physical_timing_id=identity(scene) if stage is not source else None)
            id='signal-'+identity((stage,ref))[:32];offers.append(AcquisitionSpec(id,data,timeline));selected.append(data)
            baseline.append(obligation('retain-'+id,data))
        output=tuple(d for d in selected if d.subject.stage==mix and d.subject.path==(studio.master.device,) and d.subject.port in plan.master_ports)
        output=tuple(next(d for d in output if d.subject.port==p) for p in plan.master_ports)
        if master_settings:
            settings=master_settings;input_frames=plan.output_frames+round(settings.tail_seconds*rate);out_frames=(input_frames*settings.output_rate+rate-1)//rate
            projection=MasteringProjection.build(studio.master.device,plan.master_ports,settings)
            from .component_model import ComponentDefinition,ComponentPanel,DisplayElement,audio_in,audio_out
            from .mastering_view import MasteringStage
            input_component=ComponentDefinition('master-input','Master input + declared tail padding',
                tuple(audio_in('in-'+p) for p in plan.master_ports)+tuple(audio_out(p) for p in plan.master_ports),
                panel=ComponentPanel('Master input',(DisplayElement('padding','Tail padding',DisplayKind.SETTING,value=str(settings.tail_seconds)+' s'),)))
            projected=(MasteringStage(input_component,'input',True),*projection.stages)
            devices=tuple(ObservationEquipment(s.component,'processor-eq' if s.observation=='eq' else 'processor-compressor' if s.observation=='compression' else 'processor-limiter' if s.observation=='limiter' else 'output-master') for s in projected)
            links=[dict(source=['master-input',c.source.port] if c.source.path==(studio.master.device,) else [c.source.path[0],c.source.port],target=[c.target.path[0],c.target.port],gain=1.,acoustic=False) for c in projection.connections]
            links=([dict(source=[studio.master.device,p],target=['master-input','in-'+p],gain=1.,acoustic=False) for p in plan.master_ports]+links)
            external=[dict(device=studio.master.device,port=p,kind=PortKind.AUDIO.value,direction=Direction.OUTPUT.value) for p in plan.master_ports]
            graph=graph_document(devices,links,'master-output',plan.master_ports,plan.configuration_id,external)
            recipe=snapshot(master,K.RECIPE,dict(graph=graph,settings=settings.to_dict()))
            summary=snapshot(master,K.SUMMARY,dict(measurements={}))
            view_rows[V.MASTERING]=[obligation('mastering',recipe),obligation('mastering-observations',summary)]
            output=[]
            for stage in projected:
                clock=192000 if stage.observation=='limiter' and settings.limiter.enabled else settings.output_rate if stage.observation=='delivery' else rate
                frames=input_frames*clock//rate if stage.observation!='delivery' else out_frames
                for port,channel in zip(plan.master_ports,('FL','FR')):
                    data=SampleRequirement(subject(master,(stage.component.id,),port),ObservationWindow(0,frames,clock,(channel,)))
                    timeline=master_stage_timeline(settings.output_rate,frames,clock,Fraction(duration,rate),Fraction(latency,rate),identity(scene))
                    id='master-'+stage.component.id+'-'+port;offers.append(AcquisitionSpec(id,data,timeline));callback_names.append((id,stage.observation))
                    baseline.append(obligation('retain-'+id,data))
                    if stage.component.id=='master-output':output.append(data)
            output=tuple(output)
        view_rows[V.LISTENING]=[obligation('output-levels-'+str(i),MetricRequirement(MetricKind.LEVELS,(d,),max(1,d.window.rate//100))) for i,d in enumerate(output)]
        view_rows[V.LISTENING].append(obligation('output-correlation',MetricRequirement(MetricKind.CORRELATION,output,max(1,output[0].window.rate//100))))
        # One qualified short spectral window supports precise replay/analysis.
        n=min(4096,2**(min(d.window.frames for d in output).bit_length()-1))
        spectral=replace(output[0],window=replace(output[0].window,stop=n))
        view_rows[V.LISTENING].append(obligation('output-spectrum',MetricRequirement(MetricKind.SPECTRUM,(spectral,),n)))
        catalogue=ProducerCatalogue(tuple(stages),tuple(subjects),tuple(offers))
        brief=ProductionObservationBrief(ProductionObjective.INSTRUMENT if preset is ProductionPreset.INSTRUMENT else ProductionObjective.PERFORMANCE,tuple(MusicalParticipant(a.part,(a.device,)) for a in session.binding.assignments),True,'master' if master_settings else 'mix',preset)
        rows=tuple(ViewObligations(v,tuple(view_rows[v])) for v in V if v in view_rows)
        inputs=ObservationPlanInputs(brief,catalogue,tuple(baseline),rows,render_mode,acquisition_intent)
        self.bundles.compile(inputs)
        return EquipmentObservationPreparation(inputs,tuple(snapshots),plan.configuration_id,master_settings,tuple(callback_names))
    def record(self,session,prepared,root,audio,*,protected=(),additional=(),video=None,video_options=None):
        """Publish retention profiles from one execution; optional mix video stages last.

        Video is supported for unmastered plans only. The complete video remains
        temporary until all requested observation fragments publish successfully.
        Independently published audio survives an observation failure.
        """
        destinations=((prepared,Path(root)),*tuple((p,Path(r)) for p,r in additional))
        require(all(p.expected_configuration==session.plan.configuration_id for p,r in destinations),'Observation preparation belongs to another performance')
        roots=[r.resolve() for p,r in destinations]
        require(all(not a.is_relative_to(b) and not b.is_relative_to(a) for i,a in enumerate(roots) for b in roots[i+1:]),'Observation destinations overlap')
        require(video is not None or video_options is None,'Video options require a video output')
        require(video is None or all(p.master_settings is None and all(stage.stage.kind is not SK.MASTER for stage in p.inputs.catalogue.stages) for p,r in destinations),'Recording video currently requires an unmastered observation plan')
        from .studio_video import VideoOptions
        options=video_options or VideoOptions()
        require(isinstance(options,VideoOptions),'Expected typed video options')
        origin=options.sequence_path or session.song.source_path
        cover=options.cover
        if cover is None and origin is not None and Path(origin).with_name('cover.png').is_file():cover=Path(origin).with_name('cover.png')
        media_inputs=tuple(p for p in (*protected,getattr(session.song,'source_path',None),getattr(session.studio,'source_path',None),getattr(session.binding,'source_path',None),origin,cover) if p is not None)
        outputs=(audio,) if video is None else (audio,video)
        check_output_paths((*media_inputs,*roots),outputs)
        plans=[self.bundles.create(r,p.inputs,protected=(*media_inputs,*outputs,*[o for o in roots if o!=r.resolve()])) for p,r in destinations]
        with ExitStack() as staging:
            staged_video=None
            if video is not None:
                video=Path(video);video.parent.mkdir(parents=True,exist_ok=True)
                directory=staging.enter_context(tempfile.TemporaryDirectory(prefix='.observed-video-',dir=video.parent))
                staged_video=Path(directory)/'performance.mp4'
            result=staging.enter_context(session.export(audio,video=staged_video,options=options,inputs=media_inputs))
            for (p,r),plan in zip(destinations,plans):
                payloads=dict(p.snapshots)
                for stage in p.inputs.catalogue.stages:
                    if stage.stage.kind is SK.MASTER:continue
                    wanted=[a for a in plan.acquisitions if a.subject.stage==stage.stage];snaps=[];signals=[]
                    if not wanted:continue
                    for a in wanted:
                        if isinstance(a.data,SnapshotRequirement):snaps.append((a.id,payloads[a.id]))
                        else:
                            ref=SignalRef(a.data.subject.path,a.data.subject.port);require(ref in result.signals,'Runtime omitted requested declared observation')
                            signal=result.signals[ref]
                            signals.append((a.id,BorrowedObservationSamples(a.data.window,a.timeline,lambda start,stop,s=signal:s.read_slice(start,stop)[:,None])))
                    self.bundles.append(r,stage.stage.id,snapshots=snaps,signals=signals,execution_id=result.render_id,audio_hash=result.wav_sha256,
                                        provenance=ObservationProvenance.AUTHORED if stage.stage.kind is SK.EDITORIAL else ObservationProvenance.NORMAL_EXECUTION)
            if video is not None:
                check_output_paths(media_inputs,(video,))
                os.replace(staged_video,video)
        return plans[0]
    def master(self,prepared,root,audio):
        require(prepared.master_settings is not None,'No mastering recipe selected')
        root=Path(root);audio=Path(audio)
        require(not audio.resolve().is_relative_to(root.resolve()),'Master output overlaps durable observations')
        check_output_paths(tuple(p for p in root.rglob('*') if p.is_file()),(audio,))
        plan=self.bundles.compile(prepared.inputs);settings=prepared.master_settings
        with self.bundles.open(root) as parent:
            require(parent.qualified_producers,'Unqualified source provenance cannot become a qualified master')
            mix_device=parent.snapshot('mix-routing')['graph']['master']
            source=tuple(a for a in plan.acquisitions if isinstance(a.data,SampleRequirement) and a.subject.stage.id=='mix' and a.subject.path==(mix_device,) and a.subject.port in ('left','right'))
            source=tuple(next(a for a in source if a.subject.port==p) for p in ('left','right'));frames=source[0].data.window.frames;rate=source[0].data.window.rate
            # Observer failure leaves independently published audio intact, but no master fragment is committed.
            with tempfile.TemporaryDirectory(prefix='master-observations-',dir=Path(root).parent) as tmp:
                directory=Path(tmp);premaster=directory/'premaster.npy';values=np.lib.format.open_memmap(premaster,mode='w+',dtype='<f8',shape=(frames,2))
                try:
                    for start in range(0,frames,self.bundles.options.block_frames):
                        stop=min(frames,start+self.bundles.options.block_frames);values[start:stop]=np.column_stack([parent.read(a.id,start,stop)[:,0] for a in source])
                    values.flush()
                finally:values._mmap.close()
                sink=_MasterObservationSink(directory,prepared,plan,self.bundles.options.block_frames)
                report=self.mastering.render(premaster,frames,rate,BusLayout.STEREO,settings,directory,observations=sink)
                delivery=directory/'master-24bit.wav';check_output_paths((premaster,),(audio,));audio.parent.mkdir(parents=True,exist_ok=True)
                handle,staged=tempfile.mkstemp(prefix='.master-audio-',dir=audio.parent);os.close(handle)
                try:shutil.copyfile(delivery,staged);os.replace(staged,audio)
                finally:Path(staged).unlink(missing_ok=True)
                audio_hash=file_hash(delivery);signals=[];maps=[]
                try:
                    for a in plan.acquisitions:
                        if not isinstance(a.data,SampleRequirement) or a.subject.stage.id!='master':continue
                        name=dict(prepared.callback_names)[a.id];path=sink.paths[name];array=np.load(path,mmap_mode='r',allow_pickle=False);maps.append(array)
                        channel=('left','right').index(a.subject.port)
                        signals.append((a.id,BorrowedObservationSamples(a.data.window,a.timeline,lambda start,stop,v=array,c=channel:v[start:stop,c:c+1])))
                    wanted={a.id for a in plan.acquisitions if a.subject.stage.id=='master' and isinstance(a.data,SnapshotRequirement)}
                    snapshots=[(id,text) for id,text in prepared.snapshots if id in wanted and id!='master-summary']
                    if 'master-summary' in wanted:snapshots.append(('master-summary',snapshot_text(K.SUMMARY,dict(measurements=report))))
                    self.bundles.append(root,'master',snapshots=snapshots,signals=signals,execution_id=identity((settings,parent.fragments['mix'].identity,self.mastering.implementation_id,report['backend'])),audio_hash=audio_hash,provenance=ObservationProvenance.NORMAL_EXECUTION)
                finally:
                    for v in maps:v._mmap.close()
        return report


class _MasterObservationSink:
    """Borrowed arrays are copied synchronously and never retained or mutated."""
    def __init__(self,directory,prepared,plan,block):self.directory,self.prepared,self.plan,self.block=directory,prepared,plan,block;self.paths={}
    def capture(self,name,samples,rate):
        require(name not in self.paths and samples.ndim==2 and samples.shape[1]==2,'Duplicate/invalid master observation callback')
        wanted=[a for a in self.plan.acquisitions if a.id in dict(self.prepared.callback_names) and dict(self.prepared.callback_names)[a.id]==name]
        if not wanted:return
        require(all(a.data.window.rate==rate and a.data.window.frames==len(samples) for a in wanted),'Master callback clock/extent differs from preflight')
        path=self.directory/('observed-'+name+'.npy');target=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=samples.shape)
        try:
            for start in range(0,len(samples),self.block):
                values=samples[start:start+self.block];require(np.isfinite(values).all(),'Nonfinite master observation');target[start:start+len(values)]=values
            target.flush()
        finally:target._mmap.close()
        self.paths[name]=path


from .observation_bundle import ObservationBundleConfig
from .mastering import MasteringConfig


class EquipmentObservationConfig(ObservationBundleConfig,MasteringConfig):
    def get_equipment_recorder_class(self):return EquipmentObservationRecorder
    def configure(self):
        super().configure()
        self.register(EquipmentObservationRecorder,self.get_equipment_recorder_class(),singleton=True)
