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
