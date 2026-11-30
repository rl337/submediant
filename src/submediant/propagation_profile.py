"""Versioned acoustic propagation support, shared by models and execution."""
import math
from .component_model import require,number,RATE

BANDLIMITED_TAPS=65
BANDLIMITED_LATENCY=32
BANDLIMITED_BETA=8.6


def propagation_latency(version):
    require(version in ('1','2'),'Unsupported propagation profile')
    return 0 if version=='1' else BANDLIMITED_LATENCY


def propagation_tail(delay,version):
    number(delay,0,RATE,'acoustic travel delay')
    propagation_latency(version)
    return math.ceil(delay) if version=='1' else math.floor(delay)+BANDLIMITED_TAPS-1
