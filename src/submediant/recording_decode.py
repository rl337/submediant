"""Strict JSON boundary for microphone and stereo-console definitions."""
from .component_model import record, require
from .equipment_model import Endpoint
from .microphone_model import MicrophoneDefinition, MicrophoneArrival, MicrophonePattern
from .stereo_console import StereoMixerDefinition, StereoMixerChannel
from .skin_model import resolve_skin


def decode_recording_device(data):
    common=('id','label','kind','modelVersion','skin')
    base=(data['id'],data['label'],data.get('modelVersion','1'))
    skin=resolve_skin(data['skin']) if 'skin' in data else None
    if data['kind']=='room-microphone':
        return decode_room_microphone(data,base,skin)
    if data['kind']=='microphone':
        record(data,('id','label','kind','room','arrivals'),('modelVersion','skin','pattern','sensitivity','lowCutHz','highCutHz','filterFrames'))
        require(isinstance(data['arrivals'],list) and 0<len(data['arrivals'])<=24,'Invalid microphone arrivals')
        arrivals=[]
        for a in data['arrivals']:
            record(a,('id','source','distanceM','angleDegrees'))
            arrivals.append(MicrophoneArrival(a['id'],Endpoint.decode(a['source']),a['distanceM'],a['angleDegrees']))
        return MicrophoneDefinition(*base,skin=skin,room=data['room'],arrivals=tuple(arrivals),
            pattern=MicrophonePattern(data.get('pattern','cardioid')),sensitivity=data.get('sensitivity',1),
            low_cut_hz=data.get('lowCutHz',40),high_cut_hz=data.get('highCutHz',10000),filter_frames=data.get('filterFrames',256))
    record(data,('id','label','kind','channels'),('modelVersion','skin','gain','left','right'))
    require(isinstance(data['channels'],list) and 0<len(data['channels'])<=12,'Invalid stereo channels')
    channels=[]
    for c in data['channels']:
        record(c,('id','label'),('gain','trim','inputDb','low','mid','high','left','right'))
        channels.append(StereoMixerChannel(**{('input_db' if k=='inputDb' else k):v for k,v in c.items()}))
    return StereoMixerDefinition(*base,skin=skin,channels=tuple(channels),gain=data.get('gain',.8),left=data.get('left',1),right=data.get('right',1))


def decode_room_microphone(data,base,skin):
    from decimal import Decimal
    from .room_capture_model import PropagationPath, RoomSourceCapture, RoomMicrophoneDefinition
    from .room_acoustics import RoomField
    record(data,('id','label','kind','room','arrivals','sceneId','compilerId'),
        ('modelVersion','skin','pattern','sensitivity','lowCutHz','highCutHz','filterFrames'))
    require(isinstance(data['arrivals'],list) and 0<len(data['arrivals'])<=24,'Invalid room arrivals')
    def scalar(value):
        require(type(value) in (int,float,Decimal),'Expected numeric path value')
        return float(value)
    arrivals=[]
    for a in data['arrivals']:
        record(a,('id','source','paths'),('field',))
        require(isinstance(a['paths'],list) and 0<len(a['paths'])<=63,'Invalid path budget')
        paths=[]
        for p in a['paths']:
            record(p,('distanceM','angleDegrees','reflectionGain','wallHits','imageIndex'))
            paths.append(PropagationPath(scalar(p['distanceM']),scalar(p['angleDegrees']),scalar(p['reflectionGain']),p['wallHits'],p['imageIndex']))
        arrivals.append(RoomSourceCapture(a['id'],Endpoint.decode(a['source']),tuple(paths),
                                          RoomField.decode(a['field']) if 'field' in a else None))
    return RoomMicrophoneDefinition(*base,skin=skin,room=data['room'],arrivals=tuple(arrivals),
        pattern=MicrophonePattern(data.get('pattern','cardioid')),sensitivity=data.get('sensitivity',1),
        low_cut_hz=data.get('lowCutHz',40),high_cut_hz=data.get('highCutHz',10000),filter_frames=data.get('filterFrames',256),
        scene_id=data['sceneId'],compiler_id=data['compilerId'])
