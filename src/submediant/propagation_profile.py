"""Versioned acoustic propagation support, shared by models and execution."""
import math
from .component_model import require,number,RATE

SOUND_SPEED_M_S=343.
BANDLIMITED_TAPS=65
BANDLIMITED_LATENCY=32
BANDLIMITED_BETA=8.6
ROOM_BAND_TAPS=257
ROOM_FIELD_LATENCY=BANDLIMITED_LATENCY+(ROOM_BAND_TAPS-1)//2


def propagation_latency(version):
    require(version in ('1','2','3'),'Unsupported propagation profile')
    return {'1':0,'2':BANDLIMITED_LATENCY,'3':ROOM_FIELD_LATENCY}[version]


def propagation_tail(delay,version):
    number(delay,0,RATE,'acoustic travel delay')
    propagation_latency(version)
    return math.ceil(delay) if version=='1' else math.floor(delay)+BANDLIMITED_TAPS-1+(ROOM_BAND_TAPS-1 if version=='3' else 0)
