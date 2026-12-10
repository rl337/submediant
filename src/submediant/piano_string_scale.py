"""Register-specific piano wire geometry and approximate passive bridge loading."""
from dataclasses import dataclass, fields as dataclass_fields
import math

import numpy as np

from .component_model import integer, number, require
from .instrument_description import fields


@dataclass(frozen=True)
class PianoWire:
    pitch: int
    speaking_length_m: float
    tension_n: float
    core_diameter_m: float

    def __post_init__(self):
        integer(self.pitch, 0, 125, 'wire pitch')
        number(self.speaking_length_m, .025, 2.3, 'speaking length')
        number(self.tension_n, 400., 1100., 'wire tension')
        number(self.core_diameter_m, .0004, .002, 'steel core diameter')


@dataclass(frozen=True)
class PianoStringScale:
    wires: tuple[PianoWire, ...]
    load_bridge: bool
    unisons: bool = False
    bending_shear: bool = False
    reflected_contact: bool = False

    def __post_init__(self):
        require(type(self.wires) is tuple and 2 <= len(self.wires) <= 16
                and all(type(wire) is PianoWire for wire in self.wires)
                and all(a.pitch < b.pitch for a,b in zip(self.wires,self.wires[1:])),
                'Expected ordered piano wire knots')
        require(type(self.load_bridge) is bool and type(self.unisons) is bool and type(self.bending_shear) is bool and type(self.reflected_contact) is bool,
                'Expected binary bridge loading and unison options')

    @classmethod
    def parse(cls, data):
        optional = tuple(key for key in ('unisons','bending_shear','reflected_contact') if isinstance(data,dict) and key in data)
        fields(data, ('wires', 'load_bridge', *optional), 'piano string scale')
        require(type(data['wires']) is list and 2 <= len(data['wires']) <= 16, 'Invalid piano wire knots')
        wires=[]
        for wire in data['wires']:
            fields(wire,tuple(f.name for f in dataclass_fields(PianoWire)),'piano wire')
            wires.append(PianoWire(**wire))
        return cls(tuple(wires),data['load_bridge'],data.get('unisons',False),data.get('bending_shear',False),data.get('reflected_contact',False))

    def count(self, pitch, shifted=False):
        count = 1 if not self.unisons or pitch < 36 else 2 if pitch < 54 else 3
        return max(1,count-int(shifted))

    def properties(self, pitch, hz):
        keys=[wire.pitch for wire in self.wires]
        length,tension,diameter = (
            float(np.interp(pitch,keys,[getattr(wire,key) for wire in self.wires]))
            for key in ('speaking_length_m','tension_n','core_diameter_m')
        )
        rigidity = 200e9*math.pi*diameter**4/64
        k = math.pi/length
        stiffness = rigidity*k*k/tension
        density = tension*k*k*(1+stiffness)/(2*math.pi*hz)**2
        return length,tension,stiffness,density


def bridge_decay(fundamental, impedance, mobility):
    """Amplitude loss per round trip for a string terminated in a passive load."""
    load = impedance*mobility
    reflection = abs((1-load)/(1+load))
    return -fundamental*np.log(np.clip(reflection,1e-6,1.))
