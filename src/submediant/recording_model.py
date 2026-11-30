"""Opt-in recording studio: acoustic room membership and an explicit stereo master.

Version 2 uses authored direct paths; version 3 also accepts compiled early paths.
Electrical routes remain separate from the acoustic edges derived from microphone arrivals.
"""
from dataclasses import dataclass
from .component_model import identifier, require, typed_tuple, PortKind, Direction, record
from .equipment_model import EquipmentStudioDefinition, Endpoint, Connection, decode_device, EquipmentLayoutStyle
from .microphone_model import MicrophoneDefinition
from .room_capture_model import RoomMicrophoneDefinition
from .skin_model import resolve_skin
from .layout_tension import decode_layout_tensions


@dataclass(frozen=True)
class AcousticEmitter:
    """Assign one exposed mono sound-source endpoint to an acoustic room."""
    source: Endpoint
    room: str='live-room'
    def __post_init__(self):
        require(isinstance(self.source,Endpoint),'Expected typed acoustic emitter')
        identifier(self.room)


@dataclass(frozen=True)
class AcousticConnection(Connection):
    """Derived unity routing; receiver owns distance, delay and polar response."""


@dataclass(frozen=True)
class RecordingStudioDefinition(EquipmentStudioDefinition):
    """Recording equipment profile with explicit acoustic emitters and an L/R master.

    ``connections`` contains electrical routes; ``routing`` additionally derives
    every microphone arrival. ``master`` selects left and ``master_right`` selects
    a distinct right output on the same device. The clock remains 24 kHz.
    """
    emitters: tuple[AcousticEmitter,...]=()
    master_right: Endpoint | None=None

    @property
    def routing(self):
        return self.connections+tuple(AcousticConnection(a.source,Endpoint(d.id,a.id))
            for d in self.devices if isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition)) for a in d.arrivals)

    @property
    def master_ports(self):return (self.master.port,self.master_right.port)

    def __post_init__(self):
        typed_tuple(self,'emitters',AcousticEmitter)
        require(0<len(self.emitters)<=24 and len({e.source for e in self.emitters})==len(self.emitters),'Duplicate or invalid acoustic emitters')
        require(isinstance(self.master_right,Endpoint) and self.master_right.device==self.master.device
                and self.master_right.port!=self.master.port,'Stereo master needs distinct ports on one device')
        microphones=tuple(d for d in self.devices if isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition)))
        require(microphones,'Recording studio needs microphones')
        latencies={m.processing_latency_frames for m in microphones}
        require(len(latencies)==1,'Mixed algorithmic capture latencies require explicit alignment')
        if next(iter(latencies)):
            mic_ids={m.id for m in microphones}
            require(all(c.source.device in mic_ids for c in self.connections if c.target.device==self.master.device),
                'Direct console inputs require algorithmic latency alignment with model-2 microphones')
        # Validate all effective endpoints, required inputs, cycles and ancestors.
        super().__post_init__()
        devices={d.id:d for d in self.devices}
        for emitter in self.emitters:
            d=devices.get(emitter.source.device)
            require(d is not None,'Unknown acoustic emitter device')
            require(not isinstance(d,(MicrophoneDefinition,RoomMicrophoneDefinition)) and d.KIND not in ('stereo-mixer','channel-mixer','mixer'),'Capture cannot emit from microphone or console')
            port=d.component.port(emitter.source.port)
            require(port.kind is PortKind.AUDIO and port.direction is Direction.OUTPUT,'Emitter requires mono audio output')
        for mic in microphones:
            expected={e.source for e in self.emitters if e.room==mic.room}
            require(expected and {a.source for a in mic.arrivals}==expected,'Microphone must capture every emitter in its room exactly once')
            require(not any(c.target.device==mic.id for c in self.connections),'Microphone inputs require acoustic arrivals, not electrical cables')
        port=devices[self.master.device].component.port(self.master_right.port)
        require(port.kind is PortKind.AUDIO and port.direction is Direction.OUTPUT,'Invalid right master output')

    @classmethod
    def from_dict(cls,data):
        record(data,('format','version','id','devices','connections','master','masterRight','emitters'),('skin','layoutStyle','layoutWidth','layoutTensions'))
        require(data['format']=='submediant.equipment-studio' and type(data['version']) is int and data['version'] in (2,3),'Unsupported recording studio format')
        require(isinstance(data['devices'],list) and len(data['devices'])<=24 and isinstance(data['connections'],list) and len(data['connections'])<=128,'Invalid recording graph')
        require(isinstance(data['emitters'],list) and len(data['emitters'])<=24,'Invalid recording emitters')
        require(data['version']==3 or not any(d.get('kind')=='room-microphone' for d in data['devices'] if isinstance(d,dict)),'Compiled room capture requires version 3')
        routes=[];emitters=[]
        for c in data['connections']:
            record(c,('source','target'),('gain',));routes.append(Connection(Endpoint.decode(c['source']),Endpoint.decode(c['target']),c.get('gain',1)))
        for e in data['emitters']:
            record(e,('source','room'));emitters.append(AcousticEmitter(Endpoint.decode(e['source']),e['room']))
        return cls(data['id'],tuple(decode_device(d) for d in data['devices']),tuple(routes),Endpoint.decode(data['master']),
            resolve_skin(data.get('skin','atomcore')),layout_style=EquipmentLayoutStyle(data.get('layoutStyle','compound')),
            tabletop_width=data.get('layoutWidth'),layout_tensions=decode_layout_tensions(data.get('layoutTensions',[])),emitters=tuple(emitters),master_right=Endpoint.decode(data['masterRight']))


def acoustic_label(studio,connection):
    """Capture labels come from the same arrival objects used by DSP."""
    if connection.kind is not PortKind.ACOUSTIC:return ''
    mic=next(d for d in studio.devices if d.id==connection.target.path[0])
    arrival=next(a for a in mic.arrivals if a.id==connection.target.port)
    if isinstance(mic,RoomMicrophoneDefinition):
        direct=arrival.paths[0]
        return f'{direct.distance_m:.2f} m / {direct.angle_degrees:.1f} deg / {len(arrival.paths)-1} reflections'
    return arrival.distance_m.text+' m / '+arrival.angle_degrees.text+' deg'
