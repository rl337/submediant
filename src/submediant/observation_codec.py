"""Closed v1 data codec. No class/module names are resolved from input documents."""
import json
from .component_model import require,record
from .observation_plan_model import (
    StageIdentity,ObservationStageKind,StageSelection,ObservationSubject,ObservationWindow,
    ObservationTimeline,SnapshotRequirement,SnapshotKind,SampleRequirement,SampleFidelity,
    SignalUnit,MetricRequirement,MetricKind,AcquisitionSpec,ObservationObligation,
    ViewObligations,ProductionView,MusicalParticipant,ProductionObservationBrief,
    ProductionObjective,ProductionPreset,ReferenceComparison,ControlledComparison,
    ProducerCatalogue,ObservationPlanInputs,RenderMode,AcquisitionIntent,
)


def bounded_json(text,*,max_bytes=4*1024**2,max_nodes=100000,max_depth=64):
    require(isinstance(text,str) and len(text.encode())<=max_bytes,'Observation metadata exceeds byte bound')
    def invalid(value):raise ValueError('Nonfinite observation JSON')
    try:value=json.loads(text,parse_constant=invalid)
    except (RecursionError,OverflowError) as error:raise ValueError('Observation JSON exceeds nesting bound') from error
    stack=[(value,0)];count=0
    while stack:
        node,depth=stack.pop();count+=1
        require(count<=max_nodes and depth<=max_depth,'Observation JSON exceeds node/depth bound')
        if isinstance(node,dict):stack.extend((v,depth+1) for v in node.values())
        elif isinstance(node,list):stack.extend((v,depth+1) for v in node)
    return value


def stage_dict(s):return dict(id=s.id,kind=s.kind.value,revision=s.revision,branch=s.branch)
def stage_from(d):
    record(d,('id','kind','revision','branch'));return StageIdentity(d['id'],ObservationStageKind(d['kind']),d['revision'],d['branch'])
def timeline_dict(t):
    if t is None:return None
    return dict(productionRate=t.production_rate,origin=t.origin_frame,placement=t.placement_frame,trimStart=t.trim_start,trimStop=t.trim_stop,
                algorithmicLatency=t.algorithmic_latency,tailFrames=t.tail_frames,physicalTiming=t.physical_timing_id)
def timeline_from(d):
    if d is None:return None
    record(d,('productionRate','origin','placement','trimStart','trimStop','algorithmicLatency','tailFrames','physicalTiming'))
    return ObservationTimeline(*(d[k] for k in ('productionRate','origin','placement','trimStart','trimStop','algorithmicLatency','tailFrames','physicalTiming')))
def subject_dict(s):return dict(stage=stage_dict(s.stage),path=list(s.path),port=s.port)
def subject_from(d):
    record(d,('stage','path','port'));return ObservationSubject(stage_from(d['stage']),d['path'],d['port'])
def selection_dict(s):return dict(stage=stage_dict(s.stage),parents=[stage_dict(p) for p in s.parents],pending=s.pending)
def selection_from(d):
    record(d,('stage','parents','pending'));return StageSelection(stage_from(d['stage']),tuple(stage_from(p) for p in d['parents']),d['pending'])
def window_dict(w):return dict(start=w.start,stop=w.stop,rate=w.rate,channels=list(w.channels))
def window_from(d):
    record(d,('start','stop','rate','channels'));return ObservationWindow(d['start'],d['stop'],d['rate'],d['channels'])
def requirement_dict(d):
    if isinstance(d,SnapshotRequirement):return dict(kind='snapshot',subject=subject_dict(d.subject),snapshot=d.kind.value,version=d.schema_version)
    if isinstance(d,SampleRequirement):return dict(kind='samples',subject=subject_dict(d.subject),window=window_dict(d.window),fidelity=d.fidelity.value,unit=d.unit.value)
    if isinstance(d,MetricRequirement):return dict(kind='metric',metric=d.kind.value,inputs=[requirement_dict(i) for i in d.inputs],resolution=d.resolution,version=d.method_version)
    raise ValueError('Unsupported observation requirement variant')
def requirement_from(d):
    require(isinstance(d,dict),'Invalid observation requirement')
    kind=d.get('kind')
    if kind=='snapshot':
        record(d,('kind','subject','snapshot','version'));return SnapshotRequirement(subject_from(d['subject']),SnapshotKind(d['snapshot']),d['version'])
    if kind=='samples':
        record(d,('kind','subject','window','fidelity','unit'));return SampleRequirement(subject_from(d['subject']),window_from(d['window']),SampleFidelity(d['fidelity']),SignalUnit(d['unit']))
    if kind=='metric':
        record(d,('kind','metric','inputs','resolution','version'));return MetricRequirement(MetricKind(d['metric']),tuple(requirement_from(i) for i in d['inputs']),d['resolution'],d['version'])
    raise ValueError('Unsupported observation requirement version/variant')
def acquisition_dict(a):return dict(id=a.id,data=requirement_dict(a.data),timeline=timeline_dict(a.timeline),snapshotBytes=a.snapshot_bytes,snapshotRecords=a.snapshot_records)
def acquisition_from(d):
    record(d,('id','data','timeline','snapshotBytes','snapshotRecords'))
    return AcquisitionSpec(d['id'],requirement_from(d['data']),timeline_from(d['timeline']),d['snapshotBytes'],d['snapshotRecords'])
def obligation_dict(o):return dict(id=o.id,data=requirement_dict(o.data),stories=list(o.stories))
def obligation_from(d):
    record(d,('id','data','stories'));return ObservationObligation(d['id'],requirement_from(d['data']),d['stories'])
def brief_dict(b):
    return dict(objective=b.objective.value,participants=[dict(id=p.id,path=list(p.instrument_path)) for p in b.participants],physical=b.physical_environment,
                output=b.output_stage,preset=b.preset.value if b.preset else None,
                reference=dict(reference=subject_dict(b.reference.reference),context=subject_dict(b.reference.context)) if b.reference else None,
                comparison=dict(held=b.comparison.held_stage,variants=list(b.comparison.variants),context=subject_dict(b.comparison.context),changed=list(b.comparison.changed_conditions)) if b.comparison else None,
                contribution=b.mix_contribution)
def brief_from(d):
    record(d,('objective','participants','physical','output','preset','reference','comparison','contribution'))
    participants=[]
    for p in d['participants']:record(p,('id','path'));participants.append(MusicalParticipant(p['id'],p['path']))
    ref=d['reference'];comp=d['comparison']
    if ref is not None:record(ref,('reference','context'));ref=ReferenceComparison(subject_from(ref['reference']),subject_from(ref['context']))
    if comp is not None:record(comp,('held','variants','context','changed'));comp=ControlledComparison(comp['held'],comp['variants'],subject_from(comp['context']),comp['changed'])
    return ProductionObservationBrief(ProductionObjective(d['objective']),tuple(participants),d['physical'],d['output'],ProductionPreset(d['preset']) if d['preset'] else None,ref,comp,d['contribution'])
def inputs_dict(v):
    return dict(format='submediant.observation-plan',version=1,brief=brief_dict(v.brief),
                catalogue=dict(stages=[selection_dict(s) for s in v.catalogue.stages],subjects=[subject_dict(s) for s in v.catalogue.subjects],offers=[acquisition_dict(a) for a in v.catalogue.offers]),
                baseline=[obligation_dict(o) for o in v.baseline],views=[dict(view=g.view.value,obligations=[obligation_dict(o) for o in g.obligations]) for g in v.views],
                mode=v.render_mode.value,intent=v.acquisition_intent.value)
def inputs_from(d):
    record(d,('format','version','brief','catalogue','baseline','views','mode','intent'))
    require(d['format']=='submediant.observation-plan' and type(d['version']) is int and d['version']==1,'Unsupported observation plan format/version')
    c=d['catalogue'];record(c,('stages','subjects','offers'))
    catalogue=ProducerCatalogue(tuple(selection_from(s) for s in c['stages']),tuple(subject_from(s) for s in c['subjects']),tuple(acquisition_from(a) for a in c['offers']))
    views=[]
    for v in d['views']:record(v,('view','obligations'));views.append(ViewObligations(ProductionView(v['view']),tuple(obligation_from(o) for o in v['obligations'])))
    return ObservationPlanInputs(brief_from(d['brief']),catalogue,tuple(obligation_from(o) for o in d['baseline']),tuple(views),RenderMode(d['mode']),AcquisitionIntent(d['intent']))
