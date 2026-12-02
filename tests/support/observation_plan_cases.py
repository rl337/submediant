"""Authored logical catalogues: tests do not claim artifacts have been produced."""
from dataclasses import replace
from submediant.observation_plan_model import *
from submediant.component_model import identity


def case_input(case,*,reference=False,contribution=False):
    source=StageIdentity('source',ObservationStageKind.SOURCE,identity('source'))
    capture=StageIdentity('capture',ObservationStageKind.CAPTURE,identity('capture'))
    mix=StageIdentity('mix',ObservationStageKind.MIX,identity('mix'))
    master=StageIdentity('master',ObservationStageKind.MASTER,identity('master'))
    editorial=StageIdentity('editorial',ObservationStageKind.EDITORIAL,identity('editorial'))
    stages=[StageSelection(source),StageSelection(capture,(source,)),StageSelection(mix,(capture,)),StageSelection(master,(mix,)),StageSelection(editorial)]
    subjects=[];offers=[];baseline=[];views=[];serial=0;timeline=ObservationTimeline(24000)
    def subject(stage,path=('production',),port=None):
        value=ObservationSubject(stage,path,port)
        if value not in subjects:subjects.append(value)
        return value
    def offer(data):
        nonlocal serial
        id='offer-'+str(serial);serial+=1
        spec=AcquisitionSpec(id,data,timeline if not isinstance(data,SnapshotRequirement) or data.kind in (SnapshotKind.EVENTS,SnapshotKind.CONTROL_STATE) else None,
                             4096 if isinstance(data,SnapshotRequirement) else 0,100 if isinstance(data,SnapshotRequirement) else 0)
        offers.append(spec);return data
    def snap(stage,kind):return offer(SnapshotRequirement(subject(stage),kind))
    def obligation(id,data):return ObservationObligation(id,data,(case['story'],))
    common={kind:snap(source,kind) for kind in (SnapshotKind.GRAPH,SnapshotKind.PARAMETERS,SnapshotKind.EVENTS,SnapshotKind.CONTROL_STATE)}
    baseline=[obligation('base-'+k.value,d) for k,d in common.items()]
    participants=tuple(MusicalParticipant('part-'+str(i),('instrument-'+str(i),)) for i in range(case['participants']))
    for p in participants:subject(source,p.instrument_path)
    rows={ProductionView.INTERNALS:[obligation('internals',common[SnapshotKind.GRAPH])],
          ProductionView.PERFORMANCE:[obligation('performance',common[SnapshotKind.EVENTS])],
          ProductionView.ENVIRONMENT:[obligation('environment',snap(capture,SnapshotKind.GEOMETRY))],
          ProductionView.CAPTURE:[obligation('capture',snap(capture,SnapshotKind.ROUTING))],
          ProductionView.MIXING:[obligation('mixing',snap(mix,SnapshotKind.ROUTING))],
          ProductionView.MASTERING:[obligation('mastering',snap(master,SnapshotKind.RECIPE))],
          ProductionView.EDITORIAL:[obligation('editorial',snap(editorial,SnapshotKind.EDITORIAL))]}
    output=offer(SampleRequirement(subject(master,('delivery',),'out'),ObservationWindow(0,4096,24000,('FL','FR'))))
    rows[ProductionView.LISTENING]=[obligation('output-levels',MetricRequirement(MetricKind.LEVELS,(output,),256)),
                                  obligation('output-spectrum',MetricRequirement(MetricKind.SPECTRUM,(output,),4096))]
    comparison=None
    if case['objective'] in ('environment-evaluation','mastering-evaluation'):
        a=capture if case['objective']=='environment-evaluation' else master
        b=replace(a,id=a.id+'-b',revision=identity(a.id+'-b'),branch='b')
        held=source if a is capture else mix
        stages.append(StageSelection(b,(held,)))
        for stage in (a,b):
            data=offer(SampleRequirement(subject(stage,('comparison-output',),'out'),ObservationWindow(0,4096,24000,('FL','FR'))))
            rows[ProductionView.LISTENING].append(obligation('compare-'+stage.id,data))
        context=subject(editorial,('comparison',));offer(SnapshotRequirement(context,SnapshotKind.COMPARISON))
        comparison=ControlledComparison(held.id,(a.id,b.id),context,('room/materials' if a is capture else 'compression recipe',))
    ref=None
    if reference:
        stream=subject(editorial,('reference',),'audio');raw=offer(SampleRequirement(stream,ObservationWindow(0,4096,24000,('FC',))))
        offer(SnapshotRequirement(stream,SnapshotKind.REFERENCE))
        context=subject(editorial,('reference-comparison',));offer(SnapshotRequirement(context,SnapshotKind.COMPARISON))
        rows[ProductionView.LISTENING].append(obligation('reference-audio',raw));ref=ReferenceComparison(stream,context)
    if contribution:snap(capture,SnapshotKind.PROVENANCE)
    brief=ProductionObservationBrief(ProductionObjective(case['objective']),participants,True,'master',ProductionPreset(case['preset']),ref,comparison,contribution)
    return brief,ProducerCatalogue(tuple(stages),tuple(subjects),tuple(offers)),tuple(baseline),tuple(ViewObligations(v,tuple(rows[v])) for v in ProductionView)


def descriptors(catalogue):
    stages={s.stage.id:s for s in catalogue.stages}
    return tuple(EvidenceDescriptor(a,replace(stages[a.subject.stage.id],pending=False),identity(('artifact',a.id)),a.payload_bytes,a.records,dict(catalogue.lineage_ids)[a.subject.stage.id]) for a in catalogue.offers if a.subject.stage.revision is not None)
