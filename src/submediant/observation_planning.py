"""V2a: logical, story-driven acquisition and described-inventory capability checks.

No method executes audio/analysis, reads artifacts, or qualifies a release video.
DERIVABLE is eligibility under a declared rule, conditional on V2c verification
and qualification of that analysis implementation.
"""
from dataclasses import dataclass
from enum import Enum
from pyiv import Config
from .component_model import require,integer,identity
from .observation_plan_model import (
    ProductionView,ProductionObjective,ProductionObservationBrief,ProducerCatalogue,
    ObservationStageKind,RenderMode,AcquisitionIntent,ObservationObligation,
    ViewObligations,SnapshotRequirement,SnapshotKind,SampleRequirement,
    MetricRequirement,MetricKind,SignalUnit,AcquisitionSpec,EvidenceDescriptor,
)


@dataclass(frozen=True)
class ObservationPlanningOptions:
    max_obligations: int=4096
    max_offers: int=8192
    max_subjects: int=4096
    max_stages: int=64
    max_participants: int=256
    max_retained_bytes: int=8*1024**3
    max_temporary_bytes: int=32*1024**3
    max_working_bytes: int=64*1024**2
    max_records: int=10_000_000
    max_analysis_sample_visits: int=1_000_000_000
    max_acquisition_sample_visits: int=1_000_000_000
    block_frames: int=4096
    artifact_overhead_bytes: int=4096
    snapshot_decode_factor: int=8
    snapshot_record_working_bytes: int=512
    def __post_init__(self):
        for name in self.__dataclass_fields__:integer(getattr(self,name),1,2**50,name)


class ObservationPolicy:
    """Purpose selects diagnostic emphasis, never DSP or output resolution."""
    def applicable(self,brief,catalogue):
        kinds={s.stage.kind for s in catalogue.stages};result=[];excluded=[]
        for view in ProductionView:
            reason=('declared digital/nonphysical environment' if view is ProductionView.ENVIRONMENT and not brief.physical_environment else
                    'no mixing stage is used' if view is ProductionView.MIXING and ObservationStageKind.MIX not in kinds else
                    'no mastering stage is used' if view is ProductionView.MASTERING and ObservationStageKind.MASTER not in kinds else None)
            (excluded if reason else result).append((view,reason) if reason else view)
        return tuple(result),tuple(excluded)
    def scratch(self,brief):
        o=brief.objective
        if o is ProductionObjective.INSTRUMENT:return (ProductionView.INTERNALS,ProductionView.LISTENING)
        if o is ProductionObjective.ENVIRONMENT:return (ProductionView.ENVIRONMENT,ProductionView.CAPTURE,ProductionView.LISTENING)
        if o is ProductionObjective.MASTERING:return (ProductionView.MASTERING,ProductionView.LISTENING)
        return (ProductionView.PERFORMANCE,ProductionView.CAPTURE,ProductionView.MIXING,ProductionView.LISTENING)


class DerivationRule(Enum):
    SAMPLE_LEVELS='declared-sample-levels-v1'
    SAMPLE_SPECTRUM='declared-hann-spectrum-v1'
    SAMPLE_CORRELATION='declared-paired-correlation-v1'
    WHOLE_BINS='declared-whole-bin-query-v1'


@dataclass(frozen=True)
class DataFulfillment:
    acquisitions: tuple[str,...]
    rule: DerivationRule|None=None


def sample_contains(offered,needed):
    return isinstance(offered,SampleRequirement) and offered.subject==needed.subject and offered.fidelity is needed.fidelity and offered.unit is needed.unit and offered.window.contains(needed.window)


def direct_matches(offered,needed):
    if isinstance(needed,SampleRequirement):return sample_contains(offered,needed)
    return offered==needed


class ObservationDerivations:
    """Metadata-only rules. Algorithms are not executed/qualified in this slice."""
    implementation_id='submediant.logical-observation-rules-v1'
    def choose(self,need,offers):
        ordered=sorted(offers,key=lambda o:(o.payload_bytes,o.id))
        direct=next((o for o in ordered if direct_matches(o.data,need)),None)
        if direct:return DataFulfillment((direct.id,))
        if not isinstance(need,MetricRequirement) or need.method_version!=1:return None
        if need.kind in (MetricKind.LEVELS,MetricKind.CORRELATION):
            for offer in ordered:
                d=offer.data
                if not isinstance(d,MetricRequirement) or (d.kind,d.method_version)!=(need.kind,need.method_version):continue
                if len(d.inputs)!=len(need.inputs) or any((a.subject,a.fidelity,a.unit)!=(b.subject,b.fidelity,b.unit) or not a.window.contains(b.window) for a,b in zip(d.inputs,need.inputs)):continue
                a,b=d.window,need.window;step=d.resolution
                if (b.start-a.start)%step==0 and ((b.stop-a.start)%step==0 or b.stop==a.stop) and need.resolution%step==0:
                    return DataFulfillment((offer.id,),DerivationRule.WHOLE_BINS)
        rules={MetricKind.LEVELS:DerivationRule.SAMPLE_LEVELS,MetricKind.SPECTRUM:DerivationRule.SAMPLE_SPECTRUM,MetricKind.CORRELATION:DerivationRule.SAMPLE_CORRELATION}
        if need.kind not in rules or any(i.unit is not SignalUnit.RELATIVE_AUDIO for i in need.inputs):return None
        selected=[]
        for sample in need.inputs:
            offer=next((o for o in ordered if sample_contains(o.data,sample)),None)
            if offer is None:return None
            selected.append(offer)
        if len({o.timeline.alignment for o in selected})!=1:return None
        return DataFulfillment(tuple(dict.fromkeys(o.id for o in selected)),rules[need.kind])


@dataclass(frozen=True)
class PlannedObligation:
    obligation: ObservationObligation
    view: ProductionView|None
    fulfillment: DataFulfillment|None
    pending_reason: str|None=None


@dataclass(frozen=True)
class ObservationCosts:
    known_retained_bytes: int
    known_temporary_bytes: int
    known_working_bytes_bound: int
    known_records: int
    known_analysis_sample_visits: int
    known_analysis_output_bytes: int
    known_acquisition_sample_visits: int
    unknown_stage_ids: tuple[str,...]
    @property
    def complete_bound(self):return not self.unknown_stage_ids


@dataclass(frozen=True)
class ObservationAcquisitionPlan:
    brief: ProductionObservationBrief
    catalogue: ProducerCatalogue
    render_mode: RenderMode
    acquisition_intent: AcquisitionIntent
    render_views: tuple[ProductionView,...]
    acquisition_views: tuple[ProductionView,...]
    inapplicable: tuple[tuple[ProductionView,str],...]
    obligations: tuple[PlannedObligation,...]
    acquisitions: tuple[AcquisitionSpec,...]
    costs: ObservationCosts
    @property
    def acquisition_id(self):
        return identity((self.brief,self.catalogue,self.acquisition_intent,self.acquisition_views,self.obligations,self.acquisitions,self.costs))
    def stage_acquisition_planned(self,id):
        stage=next((s for s in self.catalogue.stages if s.stage.id==id),None)
        require(stage is not None,'Unknown stage')
        return stage.stage.revision is not None and id not in self.costs.unknown_stage_ids


class ObservationCompiler:
    def __init__(self,options: ObservationPlanningOptions,policy: ObservationPolicy,derivations: ObservationDerivations):
        self.options,self.policy,self.derivations=options,policy,derivations
    def compile(self,brief,catalogue,baseline,views,*,render_mode=RenderMode.SCRATCH,acquisition_intent=AcquisitionIntent.RELEASE_READY):
        require(isinstance(brief,ProductionObservationBrief) and isinstance(catalogue,ProducerCatalogue),'Expected typed brief/catalogue')
        require(isinstance(render_mode,RenderMode) and isinstance(acquisition_intent,AcquisitionIntent),'Expected render/acquisition modes')
        require(acquisition_intent is not AcquisitionIntent.SCRATCH_ONLY or render_mode is RenderMode.SCRATCH,'Scratch-only acquisition cannot promise release-mode coverage')
        options=self.options
        require(len(catalogue.stages)<=options.max_stages and len(catalogue.subjects)<=options.max_subjects and len(catalogue.offers)<=options.max_offers,'Observation catalogue limit exceeded')
        require(len(brief.participants)<=options.max_participants,'Participant limit exceeded')
        require(any(s.stage.kind is ObservationStageKind.CAPTURE for s in catalogue.stages),'Capture mechanism stage must be declared')
        for p in brief.participants:
            require(any(s.stage.kind is ObservationStageKind.SOURCE and s.path==p.instrument_path for s in catalogue.subjects),'Unknown participant instrument subject')
        require(isinstance(baseline,(tuple,list)) and all(isinstance(o,ObservationObligation) for o in baseline),'Expected baseline obligations')
        require(isinstance(views,(tuple,list)) and all(isinstance(v,ViewObligations) for v in views),'Expected view obligations')
        require(len({v.view for v in views})==len(views),'Duplicate view obligation group')
        applicable,excluded=self.policy.applicable(brief,catalogue)
        require(all(isinstance(v,ProductionView) for v in applicable) and all(isinstance(v,ProductionView) and isinstance(reason,str) and reason.strip() for v,reason in excluded),'Invalid applicability policy result')
        require(len(set(applicable))==len(applicable) and len({v for v,_ in excluded})==len(excluded) and not set(applicable)&{v for v,_ in excluded} and set(applicable)|{v for v,_ in excluded}==set(ProductionView),'Incomplete/duplicate mode applicability policy')
        mapping={v.view:v.obligations for v in views}
        require(not any(v not in applicable for v in mapping),'Obligations supplied for genuinely inapplicable view')
        scratch=tuple(v for v in self.policy.scratch(brief) if v in applicable)
        rendered=applicable if render_mode is RenderMode.RELEASE else scratch
        collected=applicable if acquisition_intent is AcquisitionIntent.RELEASE_READY else scratch
        require(all(v in mapping for v in collected),'Missing applicable view obligations')
        all_obligations=tuple(baseline)+tuple(o for v in views for o in v.obligations)
        require(len(all_obligations)<=options.max_obligations,'Observation obligation limit exceeded')
        require(len({o.id for o in all_obligations})==len(all_obligations),'Duplicate obligation ID')
        self._validate_needs(catalogue,all_obligations)
        require(any(s.stage.id==brief.output_stage for s in catalogue.stages),'Unknown selected output stage')
        for stage in catalogue.stages:
            if stage.stage.kind is ObservationStageKind.SOURCE:
                kinds={o.data.kind for o in baseline if isinstance(o.data,SnapshotRequirement) and o.data.subject.stage==stage.stage}
                require({SnapshotKind.GRAPH,SnapshotKind.PARAMETERS,SnapshotKind.EVENTS,SnapshotKind.CONTROL_STATE}<=kinds,'Source baseline graph/settings/events/state obligations are required')
        self._validate_views(brief,mapping,collected)
        selected_obligations=tuple(baseline)+tuple(o for v in collected for o in mapping[v])
        extras=self._context_obligations(brief,catalogue,selected_obligations)
        pairs=[(o,None) for o in (*baseline,*extras)]+[(o,v) for v in collected for o in mapping[v]]
        require(len(pairs)<=options.max_obligations and len({o.id for o,_ in pairs})==len(pairs),'Observation obligation limit or duplicate context ID')
        plans=[];selected={};unknown=set()
        for obligation,view in pairs:
            match=self.derivations.choose(obligation.data,catalogue.offers)
            pending=None
            if match is None:
                producer=next(s for s in catalogue.stages if s.stage==obligation.data.subject.stage)
                require(producer.pending,'Unsupported observation requirement: '+obligation.id)
                unknown.add(producer.stage.id);pending='future stage has no bounded supported acquisition for this obligation'
            else:
                for id in match.acquisitions:selected[id]=next(o for o in catalogue.offers if o.id==id)
            plans.append(PlannedObligation(obligation,view,match,pending))
        plans=tuple(sorted(plans,key=lambda p:p.obligation.id));acquisitions=tuple(selected[k] for k in sorted(selected))
        costs=self._costs(plans,acquisitions,tuple(sorted(unknown)))
        return ObservationAcquisitionPlan(brief,catalogue,render_mode,acquisition_intent,rendered,collected,excluded,plans,acquisitions,costs)

    def _validate_views(self,brief,mapping,selected):
        snapshots={ProductionView.INTERNALS:(SnapshotKind.GRAPH,ObservationStageKind.SOURCE),
                   ProductionView.PERFORMANCE:(SnapshotKind.EVENTS,ObservationStageKind.SOURCE),
                   ProductionView.ENVIRONMENT:(SnapshotKind.GEOMETRY,ObservationStageKind.CAPTURE),
                   ProductionView.CAPTURE:(SnapshotKind.ROUTING,ObservationStageKind.CAPTURE),
                   ProductionView.MIXING:(SnapshotKind.ROUTING,ObservationStageKind.MIX),
                   ProductionView.MASTERING:(SnapshotKind.RECIPE,ObservationStageKind.MASTER),
                   ProductionView.EDITORIAL:(SnapshotKind.EDITORIAL,ObservationStageKind.EDITORIAL)}
        for view in selected:
            if view is ProductionView.LISTENING:
                require(any(isinstance(o.data,(SampleRequirement,MetricRequirement)) and o.data.subject.stage.id==brief.output_stage for o in mapping[view]),'Listening view needs selected output branch samples/metrics')
            else:
                kind,stage_kind=snapshots[view]
                require(any(isinstance(o.data,SnapshotRequirement) and o.data.kind is kind and o.data.subject.stage.kind is stage_kind for o in mapping[view]),'View lacks meaningful typed data obligation: '+view.value)

    def _validate_needs(self,catalogue,obligations):
        for o in obligations:
            data=o.data;subjects=tuple(i.subject for i in data.inputs) if isinstance(data,MetricRequirement) else (data.subject,)
            require(all(s in catalogue.subjects for s in subjects),'Unknown/stale observation subject: '+o.id)

    def _context_obligations(self,brief,catalogue,obligations):
        extra=[];story=brief.preset.story if brief.preset else 'visual_retained_observations'
        def snapshot(id,subject,kind):
            require(subject in catalogue.subjects,'Unknown comparison/provenance subject')
            extra.append(ObservationObligation(id,SnapshotRequirement(subject,kind),(story,)))
        def has_stream(stage=None,subject=None):
            return any(not isinstance(o.data,SnapshotRequirement) and (o.data.subject.stage.id==stage if stage is not None else
                       any(i.subject==subject for i in o.data.inputs) if isinstance(o.data,MetricRequirement) else o.data.subject==subject) for o in obligations)
        if brief.reference:
            require(brief.reference.reference.port is not None and has_stream(subject=brief.reference.reference),'Reference needs an explicit sample/analysis obligation')
            snapshot('reference-context',brief.reference.context,SnapshotKind.COMPARISON)
            snapshot('reference-identity',brief.reference.reference,SnapshotKind.REFERENCE)
        if brief.objective in (ProductionObjective.ENVIRONMENT,ProductionObjective.MASTERING):
            require(brief.comparison is not None,'Experiment requires controlled comparison declaration')
            c=brief.comparison;stages={s.stage.id:s for s in catalogue.stages}
            require(c.held_stage in stages,'Unknown held comparison input')
            wanted=ObservationStageKind.CAPTURE if brief.objective is ProductionObjective.ENVIRONMENT else ObservationStageKind.MASTER
            require(stages[c.held_stage].stage.kind is ObservationStageKind.SOURCE if wanted is ObservationStageKind.CAPTURE else stages[c.held_stage].stage.kind in (ObservationStageKind.SOURCE,ObservationStageKind.CAPTURE,ObservationStageKind.MIX),'Wrong held comparison input kind')
            def ancestors(id):
                found=set();pending=[p.id for p in stages[id].parents]
                while pending:
                    current=pending.pop()
                    if current in found:continue
                    found.add(current);pending.extend(p.id for p in stages[current].parents)
                return found
            for variant in c.variants:
                require(variant in stages and stages[variant].stage.kind is wanted and c.held_stage in ancestors(variant),'Comparison variant has wrong input lineage')
                require(has_stream(stage=variant),'Comparison branch needs explicit sample/analysis obligation')
            snapshot('controlled-comparison',c.context,SnapshotKind.COMPARISON)
        if brief.mix_contribution:
            candidates=[o for o in catalogue.offers if isinstance(o.data,SnapshotRequirement) and o.data.kind is SnapshotKind.PROVENANCE]
            require(candidates,'Mix contribution needs explicit dry/wet/processed provenance')
            for i,c in enumerate(candidates):snapshot('contribution-'+str(i),c.subject,SnapshotKind.PROVENANCE)
        return tuple(extra)

    def _costs(self,plans,acquisitions,unknown):
        o=self.options;retained=sum(a.payload_bytes+o.artifact_overhead_bytes for a in acquisitions)
        records=sum(a.records for a in acquisitions);working=0;work=0;analysis_output=0;acquisition_work=0;seen=set()
        for a in acquisitions:
            d=a.data
            bound=(a.payload_bytes*o.snapshot_decode_factor+a.snapshot_records*o.snapshot_record_working_bytes if isinstance(d,SnapshotRequirement) else min(a.payload_bytes,o.block_frames*len(d.window.channels)*8))
            working=max(working,bound+o.artifact_overhead_bytes)
            if isinstance(d,SampleRequirement):acquisition_work+=d.window.frames*len(d.window.channels)
            if isinstance(d,MetricRequirement):
                visits=sum(i.window.frames*len(i.window.channels) for i in d.inputs);acquisition_work+=visits
                working=max(working,visits*8*8 if d.kind is MetricKind.SPECTRUM else o.block_frames*sum(len(i.window.channels) for i in d.inputs)*8*4)
        for p in plans:
            f=p.fulfillment;d=p.obligation.data
            if f and f.rule:
                key=(d,f)
                if key in seen:continue
                seen.add(key)
                input_spec=next(a for a in acquisitions if a.id==f.acquisitions[0])
                analysis_output+=AcquisitionSpec('analysis-cost',d,input_spec.timeline).payload_bytes+o.artifact_overhead_bytes
                visits=sum(i.window.frames*len(i.window.channels) for i in d.inputs);work+=visits
                working=max(working,visits*8*8 if f.rule is DerivationRule.SAMPLE_SPECTRUM else o.block_frames*sum(len(i.window.channels) for i in d.inputs)*8*4)
        temporary=retained*2+working+analysis_output
        for value,limit,label in ((retained,o.max_retained_bytes,'retained bytes'),(temporary,o.max_temporary_bytes,'temporary bytes'),(working,o.max_working_bytes,'observation working set'),(records,o.max_records,'observation records'),(work,o.max_analysis_sample_visits,'analysis sample visits'),(acquisition_work,o.max_acquisition_sample_visits,'acquisition sample visits')):
            require(value<=limit,'Observation budget exceeded: '+label)
        return ObservationCosts(retained,temporary,working,records,work,analysis_output,acquisition_work,unknown)


class CapabilityState(Enum):
    RETAINED='described-retained'
    DERIVABLE='described-derivable'
    UNAVAILABLE='unavailable'
    INAPPLICABLE='inapplicable'


@dataclass(frozen=True)
class ObligationCapability:
    id: str
    state: CapabilityState
    artifact_hashes: tuple[str,...]=()
    rule: DerivationRule|None=None
    reason: str=''


@dataclass(frozen=True)
class ObservationCapabilityReport:
    capabilities: tuple[ObligationCapability,...]
    inapplicable: tuple[tuple[ProductionView,str],...]
    stage_coverage: tuple[tuple[str,bool],...]
    release_obligation_set: bool
    pending_stage_ids: tuple[str,...]
    @property
    def described_obligations_covered(self):return all(c.state in (CapabilityState.RETAINED,CapabilityState.DERIVABLE) for c in self.capabilities)
    @property
    def described_production_covered(self):return self.release_obligation_set and self.described_obligations_covered
    bytes_verified: bool=False
    analysis_executed: bool=False
    video_qualified: bool=False


class ObservationCapabilityChecker:
    def __init__(self,options: ObservationPlanningOptions,derivations: ObservationDerivations):self.options,self.derivations=options,derivations
    def check(self,plan,inventory):
        require(isinstance(plan,ObservationAcquisitionPlan),'Expected observation acquisition plan')
        require(isinstance(inventory,(tuple,list)) and len(inventory)<=self.options.max_offers and all(isinstance(e,EvidenceDescriptor) for e in inventory),'Invalid described inventory')
        require(len({e.acquisition.id for e in inventory})==len(inventory),'Duplicate inventory acquisition')
        offered={o.id:o for o in plan.catalogue.offers};stages={s.stage.id:s for s in plan.catalogue.stages};lineages=dict(plan.catalogue.lineage_ids);valid=[];reasons=[];hashes={}
        for e in inventory:
            a=e.acquisition;expected=offered.get(a.id);stage=stages.get(a.subject.stage.id)
            if expected!=a or stage is None or e.lineage_id!=lineages.get(a.subject.stage.id) or e.producer.lineage!=stage.lineage or e.producer.stage!=a.subject.stage or e.producer.pending or e.producer.stage.revision is None:
                reasons.append('stale/unknown stage, branch, timeline or acquisition descriptor');continue
            lower=1 if isinstance(a.data,SnapshotRequirement) else a.payload_bytes
            if not lower<=e.encoded_bytes<=a.payload_bytes+self.options.artifact_overhead_bytes or not 0<e.records<=a.records:
                reasons.append('invalid described artifact size/record bound');continue
            if not isinstance(a.data,SnapshotRequirement) and e.records!=a.records:
                reasons.append('incomplete described sample/aggregate records');continue
            valid.append(a);hashes[a.id]=e.content_hash
        capabilities=[]
        for p in plan.obligations:
            match=self.derivations.choose(p.obligation.data,valid)
            if match:
                state=CapabilityState.DERIVABLE if match.rule else CapabilityState.RETAINED
                capabilities.append(ObligationCapability(p.obligation.id,state,tuple(hashes[id] for id in match.acquisitions),match.rule,'conditional on artifact verification and analysis qualification'))
            else:capabilities.append(ObligationCapability(p.obligation.id,CapabilityState.UNAVAILABLE,reason='; '.join(dict.fromkeys(reasons)) or p.pending_reason or 'no retained descriptor; producer capability is not evidence'))
        by_id={c.id:c for c in capabilities};coverage=[];pending=[]
        for s in plan.catalogue.stages:
            relevant=[p for p in plan.obligations if p.obligation.data.subject.stage==s.stage]
            ready=bool(relevant) and all(by_id[p.obligation.id].state in (CapabilityState.RETAINED,CapabilityState.DERIVABLE) for p in relevant)
            coverage.append((s.stage.id,ready))
            if relevant and s.pending and not ready:pending.append(s.stage.id)
        return ObservationCapabilityReport(tuple(capabilities),plan.inapplicable,tuple(coverage),plan.acquisition_intent is AcquisitionIntent.RELEASE_READY,tuple(pending))


class ObservationPlanningConfig(Config):
    def get_options(self):return ObservationPlanningOptions()
    def get_policy_class(self):return ObservationPolicy
    def get_derivations_class(self):return ObservationDerivations
    def get_compiler_class(self):return ObservationCompiler
    def get_checker_class(self):return ObservationCapabilityChecker
    def configure(self):
        super().configure();self.register_instance(ObservationPlanningOptions,self.get_options())
        for contract,implementation in ((ObservationPolicy,self.get_policy_class()),(ObservationDerivations,self.get_derivations_class()),(ObservationCompiler,self.get_compiler_class()),(ObservationCapabilityChecker,self.get_checker_class())):
            self.register(contract,implementation,singleton=True)
