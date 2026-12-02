"""Immutable V2a logical planning values; no audio, storage or byte verification.

Producer catalogues and inventory descriptors are declarations in this increment.
Their correspondence to executed productions/artifact bytes is a later V2b/c gate.
"""
from dataclasses import dataclass
from enum import Enum
from .component_model import SignalRef,identifier,integer,text,require,typed_tuple,identity
from .production_model import digest


class ProductionObjective(Enum):
    INSTRUMENT='instrument-evaluation'
    PERFORMANCE='performance'
    ENVIRONMENT='environment-evaluation'
    MASTERING='mastering-evaluation'


class ProductionPreset(Enum):
    INSTRUMENT='instrument-experiment'
    SOLO='solo-performance'
    SMALL='small-performance'
    COMPARISON='small-experiment'
    MEDIUM='medium-release'
    LARGE='large-release'
    @property
    def story(self):
        return {self.INSTRUMENT:'video_instrument_evaluation',self.SOLO:'video_solo_performance',
                self.SMALL:'video_small_ensemble',self.COMPARISON:'video_environment_mastering_comparison',
                self.MEDIUM:'video_medium_release',self.LARGE:'video_large_release'}[self]


class RenderMode(Enum):
    SCRATCH='scratch'
    RELEASE='release'


class AcquisitionIntent(Enum):
    SCRATCH_ONLY='scratch-only'
    RELEASE_READY='release-ready'


class ProductionView(Enum):
    INTERNALS='internals'
    PERFORMANCE='performance'
    ENVIRONMENT='environment'
    CAPTURE='capture'
    MIXING='mixing'
    MASTERING='mastering'
    LISTENING='listening'
    EDITORIAL='editorial'


class ObservationStageKind(Enum):
    SOURCE='source'
    CAPTURE='capture'
    MIX='mix'
    MASTER='master'
    EDITORIAL='editorial'


@dataclass(frozen=True)
class MusicalParticipant:
    id: str
    instrument_path: tuple[str,...]
    def __post_init__(self):
        identifier(self.id);object.__setattr__(self,'instrument_path',SignalRef(self.instrument_path,'out').path)


@dataclass(frozen=True)
class StageIdentity:
    id: str
    kind: ObservationStageKind
    revision: str|None
    branch: str='main'
    def __post_init__(self):
        identifier(self.id);identifier(self.branch)
        require(isinstance(self.kind,ObservationStageKind),'Expected stage kind')
        if self.revision is not None:digest(self.revision)


@dataclass(frozen=True)
class StageSelection:
    stage: StageIdentity
    parents: tuple[StageIdentity,...]=()
    pending: bool=False
    def __post_init__(self):
        require(isinstance(self.stage,StageIdentity),'Expected stage identity');typed_tuple(self,'parents',StageIdentity)
        require(type(self.pending) is bool and (self.stage.revision is not None or self.pending),'Unknown revision must remain pending')
        require(len({p.id for p in self.parents})==len(self.parents) and self.stage not in self.parents,'Invalid stage parents')
    @property
    def lineage(self):return (self.stage,self.parents)


@dataclass(frozen=True)
class ObservationSubject:
    stage: StageIdentity
    path: tuple[str,...]
    port: str|None=None
    def __post_init__(self):
        require(isinstance(self.stage,StageIdentity),'Expected subject stage')
        object.__setattr__(self,'path',SignalRef(self.path,self.port or 'out').path)
        if self.port is not None:identifier(self.port)


@dataclass(frozen=True)
class ObservationWindow:
    start: int
    stop: int
    rate: int
    channels: tuple[str,...]
    def __post_init__(self):
        integer(self.rate,1,192000,'observation rate');integer(self.start,0,2**40,'window start');integer(self.stop,self.start+1,2**40,'window stop')
        require(isinstance(self.channels,(tuple,list)) and 0<len(self.channels)<=64,'Invalid channel layout')
        object.__setattr__(self,'channels',tuple(identifier(c) for c in self.channels))
        require(len(set(self.channels))==len(self.channels),'Duplicate channel names')
    @property
    def frames(self):return self.stop-self.start
    def contains(self,other):
        return (self.rate,self.channels)==(other.rate,other.channels) and self.start<=other.start<other.stop<=self.stop


@dataclass(frozen=True)
class ObservationTimeline:
    """All integer positions, latency and tails use ``production_rate`` frames.

    An observation's native sampling clock belongs to its sample window and can
    differ from this placement clock. Conversion must preserve exact time.
    """
    production_rate: int
    origin_frame: int=0
    placement_frame: int=0
    trim_start: int=0
    trim_stop: int|None=None
    algorithmic_latency: int=0
    tail_frames: int=0
    physical_timing_id: str|None=None
    def __post_init__(self):
        integer(self.production_rate,1,192000,'production clock')
        for name in ('origin_frame','placement_frame','trim_start','algorithmic_latency','tail_frames'):
            integer(getattr(self,name),0,2**40,name)
        if self.trim_stop is not None:integer(self.trim_stop,self.trim_start+1,2**40,'trim stop')
        if self.physical_timing_id is not None:digest(self.physical_timing_id)
    @property
    def alignment(self):
        # Real propagation remains in samples/physical lineage; never align it out.
        return (self.production_rate,self.origin_frame,self.placement_frame,self.trim_start,self.trim_stop,self.algorithmic_latency)


class SnapshotKind(Enum):
    GRAPH='graph'
    PARAMETERS='parameters'
    EVENTS='events'
    CONTROL_STATE='control-state'
    GEOMETRY='geometry'
    ROUTING='routing'
    RECIPE='recipe'
    EDITORIAL='editorial'
    REFERENCE='reference'
    COMPARISON='comparison'
    PROVENANCE='provenance'
    MODEL_RESPONSE='model-response'
    SUMMARY='summary'


class SampleFidelity(Enum):
    FLOAT64='float64-exact'
    PCM16='pcm16-exact'
    PCM24='pcm24-exact'
    @property
    def bytes(self):return {self.FLOAT64:8,self.PCM16:2,self.PCM24:3}[self]


class SignalUnit(Enum):
    RELATIVE_AUDIO='uncalibrated-relative-audio'
    GAIN='linear-gain'
    REDUCTION_DB='gain-reduction-db'


@dataclass(frozen=True)
class SnapshotRequirement:
    subject: ObservationSubject
    kind: SnapshotKind
    schema_version: int=1
    def __post_init__(self):
        require(isinstance(self.subject,ObservationSubject) and isinstance(self.kind,SnapshotKind),'Expected typed snapshot requirement')
        integer(self.schema_version,1,255,'snapshot schema version')


@dataclass(frozen=True)
class SampleRequirement:
    subject: ObservationSubject
    window: ObservationWindow
    fidelity: SampleFidelity=SampleFidelity.FLOAT64
    unit: SignalUnit=SignalUnit.RELATIVE_AUDIO
    def __post_init__(self):
        require(isinstance(self.subject,ObservationSubject) and self.subject.port is not None,'Samples need a signal subject')
        require(isinstance(self.window,ObservationWindow) and isinstance(self.fidelity,SampleFidelity) and isinstance(self.unit,SignalUnit),'Expected typed sample requirement')


class MetricKind(Enum):
    LEVELS='levels'
    SPECTRUM='spectrum'
    CORRELATION='correlation'
    GAIN_REDUCTION='gain-reduction'
    TRUE_PEAK='true-peak'


@dataclass(frozen=True)
class MetricRequirement:
    kind: MetricKind
    inputs: tuple[SampleRequirement,...]
    resolution: int
    method_version: int=1
    def __post_init__(self):
        require(isinstance(self.kind,MetricKind),'Expected metric kind');typed_tuple(self,'inputs',SampleRequirement)
        require(0<len(self.inputs)<=2,'Invalid metric inputs')
        integer(self.resolution,1,131072,'metric resolution');integer(self.method_version,1,255,'metric method version')
        first=self.inputs[0]
        require(all((s.subject.stage,s.window.rate,s.window.start,s.window.stop)==(first.subject.stage,first.window.rate,first.window.start,first.window.stop) for s in self.inputs),'Metric inputs need one stage and common clock/window')
        if self.kind is MetricKind.CORRELATION:
            channels=[(s.subject,c) for s in self.inputs for c in s.window.channels]
            require(len(channels)==len(set(channels))==2,'Correlation needs two distinct paired channels')
        else:require(len(self.inputs)==1,'This metric requires one input stream')
        if self.kind is MetricKind.GAIN_REDUCTION:
            require(self.inputs[0].unit in (SignalUnit.GAIN,SignalUnit.REDUCTION_DB),'Gain observations require a declared gain/reduction stream, not audio')
        if self.kind is MetricKind.SPECTRUM:
            require(self.resolution==first.window.frames and self.resolution>=2 and self.resolution&(self.resolution-1)==0,'Spectrum requires one power-of-two analysis window')
    @property
    def subject(self):return self.inputs[0].subject
    @property
    def window(self):return self.inputs[0].window
    @property
    def method_id(self):return self.kind.value+'-v'+str(self.method_version)


DATA_REQUIREMENTS=(SnapshotRequirement,SampleRequirement,MetricRequirement)


@dataclass(frozen=True)
class ObservationObligation:
    id: str
    data: SnapshotRequirement|SampleRequirement|MetricRequirement
    stories: tuple[str,...]=('visual_retained_observations',)
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.data,DATA_REQUIREMENTS),'Expected data requirement')
        require(isinstance(self.stories,(tuple,list)) and len(self.stories)>0,'Missing story references')
        object.__setattr__(self,'stories',tuple(identifier(s) for s in self.stories))


@dataclass(frozen=True)
class ViewObligations:
    view: ProductionView
    obligations: tuple[ObservationObligation,...]
    def __post_init__(self):
        require(isinstance(self.view,ProductionView),'Expected production view');typed_tuple(self,'obligations',ObservationObligation)
        require(len(self.obligations)>0,'Applicable view needs actual data obligations')


@dataclass(frozen=True)
class AcquisitionSpec:
    """A producer offer; snapshot byte/record limits must be enforced by V2b.

    Sample/metric payload bounds are computed from dimensions. This is not a
    guarantee that a producer or writer has already been implemented/qualified.
    """
    id: str
    data: SnapshotRequirement|SampleRequirement|MetricRequirement
    timeline: ObservationTimeline|None=None
    snapshot_bytes: int=0
    snapshot_records: int=0
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.data,DATA_REQUIREMENTS),'Expected acquisition specification')
        if isinstance(self.data,SnapshotRequirement):
            integer(self.snapshot_bytes,1,2**40,'snapshot producer byte limit');integer(self.snapshot_records,1,2**32,'snapshot producer record limit')
            require(self.timeline is None or isinstance(self.timeline,ObservationTimeline),'Invalid snapshot timeline')
            if self.data.kind in (SnapshotKind.EVENTS,SnapshotKind.CONTROL_STATE):require(self.timeline is not None,'Timed snapshot needs timeline mapping')
        else:
            require(not isinstance(self.data,MetricRequirement) or self.data.kind is not MetricKind.TRUE_PEAK,'True-peak acquisition format not supported in V2a')
            require(self.snapshot_bytes==self.snapshot_records==0,'Sample/metric sizes must be computed, not supplied')
            require(isinstance(self.timeline,ObservationTimeline),'Timed acquisition needs timeline mapping')
    @property
    def subject(self):return self.data.subject
    @property
    def payload_bytes(self):
        d=self.data
        if isinstance(d,SnapshotRequirement):return self.snapshot_bytes
        if isinstance(d,SampleRequirement):return d.window.frames*len(d.window.channels)*d.fidelity.bytes
        bins=(d.window.frames+d.resolution-1)//d.resolution;channels=sum(len(i.window.channels) for i in d.inputs)
        if d.kind is MetricKind.SPECTRUM:return (d.resolution//2+1)*channels*8
        if d.kind is MetricKind.CORRELATION:return bins*6*8  # n,meanL,meanR,M2L,M2R,centered covariance sum
        return bins*(channels*3*8+8)  # n and min/max/mean-square per channel
    @property
    def records(self):
        d=self.data
        if isinstance(d,SnapshotRequirement):return self.snapshot_records
        if isinstance(d,SampleRequirement):return d.window.frames
        return 1 if d.kind is MetricKind.SPECTRUM else (d.window.frames+d.resolution-1)//d.resolution


@dataclass(frozen=True)
class ReferenceComparison:
    reference: ObservationSubject
    context: ObservationSubject
    def __post_init__(self):
        require(isinstance(self.reference,ObservationSubject) and isinstance(self.context,ObservationSubject),'Expected reference/comparison subjects')


@dataclass(frozen=True)
class ControlledComparison:
    held_stage: str
    variants: tuple[str,...]
    context: ObservationSubject
    changed_conditions: tuple[str,...]
    def __post_init__(self):
        identifier(self.held_stage)
        require(isinstance(self.variants,(tuple,list)) and len(self.variants)>=2,'Comparison needs at least two variants')
        object.__setattr__(self,'variants',tuple(identifier(v) for v in self.variants))
        require(len(set(self.variants))==len(self.variants),'Duplicate comparison variant')
        require(isinstance(self.context,ObservationSubject),'Expected comparison context')
        require(isinstance(self.changed_conditions,(tuple,list)) and len(self.changed_conditions)>0,'Changed conditions must be declared')
        for value in self.changed_conditions:text(value)
        object.__setattr__(self,'changed_conditions',tuple(self.changed_conditions))


@dataclass(frozen=True)
class ProductionObservationBrief:
    objective: ProductionObjective
    participants: tuple[MusicalParticipant,...]
    physical_environment: bool
    output_stage: str
    preset: ProductionPreset|None=None
    reference: ReferenceComparison|None=None
    comparison: ControlledComparison|None=None
    mix_contribution: bool=False
    def __post_init__(self):
        identifier(self.output_stage)
        require(isinstance(self.objective,ProductionObjective),'Expected objective');typed_tuple(self,'participants',MusicalParticipant)
        require(len(self.participants)>0 and len({p.id for p in self.participants})==len(self.participants),'Invalid musical participant inventory')
        require(type(self.physical_environment) is bool and type(self.mix_contribution) is bool,'Expected production semantics')
        require(self.preset is None or isinstance(self.preset,ProductionPreset),'Expected preset')
        require(self.reference is None or isinstance(self.reference,ReferenceComparison),'Invalid reference')
        require(self.comparison is None or isinstance(self.comparison,ControlledComparison),'Invalid controlled comparison')
        if self.preset is not None:
            bounds={ProductionPreset.INSTRUMENT:(1,1),ProductionPreset.SOLO:(1,1),ProductionPreset.SMALL:(2,3),ProductionPreset.COMPARISON:(2,3),ProductionPreset.MEDIUM:(4,5),ProductionPreset.LARGE:(6,256)}
            lo,hi=bounds[self.preset];require(lo<=len(self.participants)<=hi,'Participant count does not match preset')
            wanted=(ProductionObjective.INSTRUMENT,) if self.preset is ProductionPreset.INSTRUMENT else (ProductionObjective.ENVIRONMENT,ProductionObjective.MASTERING) if self.preset is ProductionPreset.COMPARISON else (ProductionObjective.PERFORMANCE,)
            require(self.objective in wanted,'Objective does not match preset')
        if self.reference is not None:require(self.objective is ProductionObjective.INSTRUMENT,'Reference comparison needs instrument evaluation')
        if self.comparison is not None:require(self.objective in (ProductionObjective.ENVIRONMENT,ProductionObjective.MASTERING),'Controlled comparison needs experiment objective')


@dataclass(frozen=True)
class ProducerCatalogue:
    stages: tuple[StageSelection,...]
    subjects: tuple[ObservationSubject,...]
    offers: tuple[AcquisitionSpec,...]
    def __post_init__(self):
        typed_tuple(self,'stages',StageSelection);typed_tuple(self,'subjects',ObservationSubject);typed_tuple(self,'offers',AcquisitionSpec)
        require(len({s.stage.id for s in self.stages})==len(self.stages),'Duplicate stage ID')
        stages={s.stage.id:s for s in self.stages}
        require(any(s.stage.kind is ObservationStageKind.SOURCE for s in self.stages),'Production needs a source stage')
        for stage in self.stages:
            require(all(p.id in stages and stages[p.id].stage==p for p in stage.parents),'Missing or stale selected parent stage')
        remaining={id:{p.id for p in s.parents} for id,s in stages.items()}
        while remaining:
            roots={id for id,parents in remaining.items() if not parents}
            require(roots,'Stage dependency cycle')
            remaining={id:parents-roots for id,parents in remaining.items() if id not in roots}
        require(len(set(self.subjects))==len(self.subjects),'Duplicate semantic subject')
        for subject in self.subjects:require(subject.stage.id in stages and stages[subject.stage.id].stage==subject.stage,'Subject has stale stage revision')
        require(len({o.id for o in self.offers})==len(self.offers),'Duplicate acquisition ID')
        require(len({(o.data,o.timeline) for o in self.offers})==len(self.offers),'Duplicate acquisition specification')
        timelines={}
        for offer in self.offers:
            if offer.timeline is not None:
                require(offer.subject not in timelines or timelines[offer.subject]==offer.timeline,'Conflicting timeline for semantic subject')
                timelines[offer.subject]=offer.timeline
            inputs=offer.data.inputs if isinstance(offer.data,MetricRequirement) else ()
            require(offer.subject in self.subjects and all(i.subject in self.subjects for i in inputs),'Acquisition has unknown subject')
        alignments={subject:timeline.alignment for subject,timeline in timelines.items()}
        for offer in self.offers:
            if isinstance(offer.data,MetricRequirement):
                for sample in offer.data.inputs:
                    require(sample.subject not in alignments or alignments[sample.subject]==offer.timeline.alignment,'Metric input has conflicting timeline alignment')
                    alignments[sample.subject]=offer.timeline.alignment

    @property
    def lineage_ids(self):
        remaining={s.stage.id:s for s in self.stages};resolved={}
        while remaining:
            ready=[s for s in remaining.values() if all(p.id in resolved for p in s.parents)]
            require(ready,'Stage dependency cycle')
            for s in ready:
                resolved[s.stage.id]=identity((s.stage,tuple(resolved[p.id] for p in s.parents)))
                del remaining[s.stage.id]
        return tuple(sorted(resolved.items()))


@dataclass(frozen=True)
class EvidenceDescriptor:
    """Claimed retained inventory metadata; V2a does not verify artifact bytes."""
    acquisition: AcquisitionSpec
    producer: StageSelection
    content_hash: str
    encoded_bytes: int
    records: int
    lineage_id: str
    def __post_init__(self):
        digest(self.lineage_id)
        require(isinstance(self.acquisition,AcquisitionSpec) and isinstance(self.producer,StageSelection),'Expected retained descriptor')
        digest(self.content_hash);integer(self.encoded_bytes,1,2**50,'descriptor bytes');integer(self.records,0,2**40,'descriptor records')


@dataclass(frozen=True)
class ObservationPlanInputs:
    """Authoritative versioned compiler inputs, never a serialized readiness report."""
    brief: ProductionObservationBrief
    catalogue: ProducerCatalogue
    baseline: tuple[ObservationObligation,...]
    views: tuple[ViewObligations,...]
    render_mode: RenderMode=RenderMode.SCRATCH
    acquisition_intent: AcquisitionIntent=AcquisitionIntent.RELEASE_READY
    def __post_init__(self):
        require(isinstance(self.brief,ProductionObservationBrief) and isinstance(self.catalogue,ProducerCatalogue),'Expected typed plan inputs')
        typed_tuple(self,'baseline',ObservationObligation);typed_tuple(self,'views',ViewObligations)
        require(isinstance(self.render_mode,RenderMode) and isinstance(self.acquisition_intent,AcquisitionIntent),'Invalid plan modes')
