"""Descriptive component snapshots: reconstruct display data, never DSP factories."""
from dataclasses import dataclass
import json
from .component_model import (ComponentDefinition,ComponentPanel,Port,PortKind,Direction,InternalConnection,InternalEndpoint,
    DisplayElement,StereoLevelDisplay,DisplayKind,DisplayOrientation,NumericDisplay,NumericControlKind,SignalRef,
    Presentation,ChildLayout,DescendantVisibility,require,record,identifier,typed_tuple)
from .production_model import digest
from .equipment_model import Endpoint
from .equipment_parameters import ROUTE_GAIN
from .ranged_values import IntegerRange,FixedRange
from .microphone_model import MicrophonePattern
from .observation_codec import bounded_json


def numeric_dict(n):
    if n is None:return None
    s=n.value.spec
    return dict(kind='integer' if isinstance(s,IntegerRange) else 'fixed',minimum=str(s.minimum),maximum=str(s.maximum),places=0 if isinstance(s,IntegerRange) else s.decimal_places,
                digits=s.digits,unit=s.unit,scale=s.base_scale,value=n.text,control=n.control.value)
def numeric_from(d):
    if d is None:return None
    record(d,('kind','minimum','maximum','places','digits','unit','scale','value','control'))
    require(d['kind'] in ('integer','fixed'),'Unknown numeric snapshot variant')
    require(d['kind']!='integer' or d['places']==0,'Integer snapshot has fractional places')
    spec=IntegerRange(int(d['minimum']),int(d['maximum']),d['digits'],d['unit'],d['scale']) if d['kind']=='integer' else FixedRange(d['minimum'],d['maximum'],d['places'],d['digits'],d['unit'],d['scale'])
    value=spec.bind(int(d['value']) if d['kind']=='integer' else d['value'])
    return NumericDisplay(value,NumericControlKind(d['control']))
def ref_dict(r):return None if r is None else dict(path=list(r.path),port=r.port)
def ref_from(d):
    if d is None:return None
    record(d,('path','port'));return SignalRef(d['path'],d['port'])
def component_dict(c):
    elements=[]
    if c.panel:
        for e in c.panel.elements:
            elements.append(dict(id=e.id,label=e.label,kind=e.kind.value,signal=ref_dict(e.signal),value=e.value,numeric=numeric_dict(e.numeric),orientation=e.orientation.value,
                                 right=ref_dict(e.right_signal) if isinstance(e,StereoLevelDisplay) else None))
    return dict(id=c.id,label=c.label,ports=[dict(id=p.id,kind=p.kind.value,direction=p.direction.value,summing=p.summing,required=p.required) for p in c.ports],
                children=[component_dict(child) for child in c.children],connections=[dict(source=[l.source.child,l.source.port],target=[l.target.child,l.target.port]) for l in c.connections],
                panel=None if c.panel is None else dict(title=c.panel.title,elements=elements),generator=c.generator,
                presentation=c.children_presentation.value,layout=c.child_layout.value,columns=c.child_columns,
                tinyFrom=c.descendant_visibility.mute_tiny_from_depth,interfaceOnly=c.exposed_interface_only)
def component_from(d,depth=0):
    require(depth<8,'Observation graph exceeds depth bound')
    record(d,('id','label','ports','children','connections','panel','generator','presentation','layout','columns','tinyFrom','interfaceOnly'))
    ports=[];connections=[];panel=None
    require(isinstance(d['children'],list) and len(d['children'])<=32 and isinstance(d['connections'],list) and len(d['connections'])<=128,'Observation graph exceeds component bound')
    for p in d['ports']:
        record(p,('id','kind','direction','summing','required'));ports.append(Port(p['id'],PortKind(p['kind']),Direction(p['direction']),p['summing'],p['required']))
    for l in d['connections']:
        record(l,('source','target'));require(all(isinstance(l[k],list) and len(l[k])==2 for k in ('source','target')),'Invalid graph endpoint')
        connections.append(InternalConnection(InternalEndpoint(*l['source']),InternalEndpoint(*l['target'])))
    if d['panel'] is not None:
        p=d['panel'];record(p,('title','elements'));elements=[]
        for e in p['elements']:
            record(e,('id','label','kind','signal','value','numeric','orientation','right'))
            if e['kind']==DisplayKind.STEREO_LEVEL.value:
                require(e['value'] is None and e['numeric'] is None,'Invalid stereo snapshot')
                value=StereoLevelDisplay(e['id'],e['label'],signal=ref_from(e['signal']),right_signal=ref_from(e['right']),orientation=DisplayOrientation(e['orientation']))
            else:
                require(e['right'] is None,'Unexpected right-channel reference')
                value=DisplayElement(e['id'],e['label'],DisplayKind(e['kind']),ref_from(e['signal']),e['value'],numeric_from(e['numeric']),DisplayOrientation(e['orientation']))
            elements.append(value)
        panel=ComponentPanel(p['title'],tuple(elements))
    return ComponentDefinition(d['id'],d['label'],tuple(ports),tuple(component_from(c,depth+1) for c in d['children']),tuple(connections),panel,d['generator'],
                               Presentation(d['presentation']),ChildLayout(d['layout']),d['columns'],DescendantVisibility(d['tinyFrom']),d['interfaceOnly'])


@dataclass(frozen=True)
class ObservationEquipment:
    component: ComponentDefinition
    symbol_id: str|None=None
    pattern: MicrophonePattern|None=None
    def __post_init__(self):
        require(isinstance(self.component,ComponentDefinition),'Expected descriptive component')
        if self.symbol_id is not None:
            from .schematic_symbols import SchematicSymbols
            SchematicSymbols().resolve(self.symbol_id)
        require(self.pattern is None or isinstance(self.pattern,MicrophonePattern),'Invalid descriptive microphone pattern')
    @property
    def id(self):return self.component.id
    @property
    def label(self):return self.component.label
    def to_dict(self):return dict(component=component_dict(self.component),symbol=self.symbol_id,pattern=self.pattern.value if self.pattern else None)
    @classmethod
    def from_dict(cls,d):
        record(d,('component','symbol','pattern'));return cls(component_from(d['component']),d['symbol'],MicrophonePattern(d['pattern']) if d['pattern'] is not None else None)


def graph_document(devices,connections=(),master=None,ports=(),configuration_id=None,external_ports=()):
    return dict(format='submediant.descriptive-equipment',version=1,devices=[d.to_dict() for d in devices],connections=list(connections),
                master=master,ports=list(ports),configurationId=configuration_id,externalPorts=list(external_ports))
def graph_from(document):
    record(document,('format','version','devices','connections','master','ports','configurationId','externalPorts'))
    require(document['format']=='submediant.descriptive-equipment' and type(document['version']) is int and document['version']==1,'Unsupported descriptive graph schema')
    require(isinstance(document['devices'],list) and len(document['devices'])<=64,'Graph root inventory exceeded')
    devices=tuple(ObservationEquipment.from_dict(d) for d in document['devices'])
    require(len({d.id for d in devices})==len(devices),'Duplicate descriptive graph root')
    require(isinstance(document['connections'],list) and len(document['connections'])<=4096,'Invalid graph routing inventory')
    require(isinstance(document['externalPorts'],list) and len(document['externalPorts'])<=4096,'Invalid external graph ports')
    roots={d.id:d.component for d in devices};external={}
    for p in document['externalPorts']:
        record(p,('device','port','kind','direction'));key=(identifier(p['device']),identifier(p['port']))
        require(key[0] not in roots and key not in external,'Duplicate/ambiguous external graph endpoint')
        external[key]=(PortKind(p['kind']),Direction(p['direction']))
    def port(ref,wanted):
        require(isinstance(ref,list) and len(ref)==2,'Invalid graph route endpoint');endpoint=Endpoint(*ref)
        if endpoint.device in roots:
            p=roots[endpoint.device].port(endpoint.port);kind,direction=p.kind,p.direction
        else:
            require((endpoint.device,endpoint.port) in external,'Unknown external graph endpoint')
            kind,direction=external[(endpoint.device,endpoint.port)]
        require(direction is wanted,'Graph route direction mismatch');return kind
    seen=set()
    for link in document['connections']:
        record(link,('source','target','gain','acoustic'));require(type(link['acoustic']) is bool,'Invalid acoustic relationship flag')
        ROUTE_GAIN.from_dsp(link['gain']);a=port(link['source'],Direction.OUTPUT);b=port(link['target'],Direction.INPUT)
        require(a is b,'Graph route signal-kind mismatch')
        pair=(tuple(link['source']),tuple(link['target']));require(pair not in seen,'Duplicate graph route');seen.add(pair)
    require(isinstance(document['ports'],list) and len(set(document['ports']))==len(document['ports']),'Invalid graph master ports')
    if document['master'] is None:require(not document['ports'],'Master ports without a selected master')
    else:
        identifier(document['master']);require(document['master'] in roots and 0<len(document['ports'])<=64,'Unknown graph master')
        for p in document['ports']:require(port([document['master'],p],Direction.OUTPUT) is PortKind.AUDIO,'Invalid graph master kind')
    if document['configurationId'] is not None:digest(document['configurationId'])
    return devices
