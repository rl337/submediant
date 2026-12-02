"""Typed descriptive adapter for V1 equipment views; never rebuilds a live session."""
from dataclasses import dataclass
from collections.abc import Mapping
from .component_model import SignalRef,require
from .equipment_model import Endpoint,Connection
from .recording_model import AcousticConnection
from .observation_plan_model import SampleRequirement,SnapshotRequirement,SnapshotKind
from .observation_snapshots import ObservationEquipment,graph_from


@dataclass(frozen=True)
class ObservationViewStudio:
    devices: tuple[ObservationEquipment,...]
    routing: tuple[Connection,...]


class _RetainedSignal:
    def __init__(self,reader,offer):self.reader,self.offer=reader,offer
    def __len__(self):self.reader.check();return self.offer.data.window.stop
    def __getitem__(self,key):
        self.reader.check();require(isinstance(key,slice) and key.step is None,'Read a bounded retained signal slice')
        w=self.offer.data.window;start=w.start if key.start is None else key.start;stop=w.stop if key.stop is None else key.stop
        require(w.start<=start<=stop<=w.stop,'Requested signal window was not retained')
        return self.reader.read(self.offer.id,start-w.start,stop-w.start)[:,0]


class _RetainedSignals(Mapping):
    def __init__(self,reader,offers):self.reader,self.offers=reader,offers
    def __len__(self):self.reader.check();return len(self.offers)
    def __iter__(self):self.reader.check();return iter(self.offers)
    def __getitem__(self,key):self.reader.check();return _RetainedSignal(self.reader,self.offers[key])


@dataclass(frozen=True)
class RetainedEquipmentView:
    studio: ObservationViewStudio
    signals: Mapping
    rate: int
    render_id: str
    wav_sha256: str
    configuration_id: str
    provenance: tuple
    @classmethod
    def from_reader(cls,reader,*,rate,stage_ids=None,output_stage=None):
        reader.check();selected=set(stage_ids or reader.fragments)
        require(selected<=set(reader.fragments),'Selected observation stage has no retained fragment')
        roots={};links=[];external=[];configurations=[]
        for a in reader.plan.catalogue.offers:
            if a.id not in reader._snapshots or a.subject.stage.id not in selected:continue
            body=reader.snapshot(a.id)
            if 'graph' not in body:continue
            graph=body['graph'];devices=graph_from(graph)
            if graph['configurationId']:configurations.append(graph['configurationId'])
            for d in devices:
                require(d.id not in roots,'Ambiguous retained equipment paths; select a single comparison branch')
                roots[d.id]=d
            links.extend(graph['connections']);external.extend(graph['externalPorts'])
        require(roots,'No retained descriptive equipment graph')
        for p in external:
            require(p['device'] in roots,'View is missing a required parent equipment graph')
            port=roots[p['device']].component.port(p['port'])
            require((port.kind.value,port.direction.value)==(p['kind'],p['direction']),'External retained endpoint contradicts parent graph')
        routing=[]
        for link in links:
            source,target=Endpoint(*link['source']),Endpoint(*link['target'])
            require(source.device in roots and target.device in roots,'Retained view route has missing equipment')
            constructor=AcousticConnection if link['acoustic'] else Connection
            routing.append(constructor(source,target,link['gain']))
        available={};provenance=[]
        for descriptor in reader.descriptors:
            a=descriptor.acquisition;d=a.data
            if not isinstance(d,SampleRequirement) or d.subject.stage.id not in selected or d.window.rate!=rate:continue
            require(len(d.window.channels)==1,'This equipment adapter requires mono port observations')
            ref=SignalRef(d.subject.path,d.subject.port)
            require(ref not in available,'Ambiguous observed port; select one branch/clock')
            available[ref]=a;provenance.append((ref.path,ref.port,d.subject.stage.id,descriptor.content_hash,a.timeline))
        output_id=reader.plan.brief.output_stage if output_stage is None else output_stage
        require(output_id in selected,'View output must belong to the selected stages')
        output=reader.fragments.get(output_id)
        require(output is not None,'Selected delivered branch has no completed observation fragment')
        require(len(set(configurations))<=1,'Equipment snapshots belong to different source configurations')
        return cls(ObservationViewStudio(tuple(roots.values()),tuple(routing)),_RetainedSignals(reader,available),rate,output.execution_id,output.audio_hash,
                   configurations[0] if configurations else reader.plan.acquisition_id,tuple(provenance))
