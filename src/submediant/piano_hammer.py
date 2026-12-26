"""Reduced felt hammer contact against the impedance of a tensioned string."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.signal import lfilter

from .component_model import RATE, integer, number, require
from .instrument_description import fields


@dataclass(frozen=True)
class HammerRegister:
    pitch: int
    mass_scale: float
    felt_scale: float

    def __post_init__(self):
        integer(self.pitch,0,125,'hammer register key')
        number(self.mass_scale,.55,1.6,'hammer mass multiplier')
        number(self.felt_scale,.4,3.,'felt stiffness multiplier')

    @classmethod
    def parse(cls,data):
        fields(data,tuple(cls.__dataclass_fields__),'hammer register')
        return cls(**data)


@dataclass(frozen=True)
class PianoHammer:
    tension_n: float = 700.
    felt_stiffness: float = 2.0e9
    felt_exponent: float = 2.3
    bridge_order: float = .65
    impact_gain: float = .6
    registers: tuple[HammerRegister, ...] = ()

    def __post_init__(self):
        number(self.tension_n, 400, 1100, 'string tension in newtons')
        number(self.felt_stiffness, 1e8, 2e10, 'effective felt stiffness')
        number(self.felt_exponent, 1.8, 2.8, 'felt exponent')
        number(self.bridge_order, 0, 1, 'bridge partial weighting exponent')
        number(self.impact_gain, .05, 1.5, 'hammer observation gain')
        require(type(self.registers) is tuple and len(self.registers) <= 16
                and all(type(row) is HammerRegister for row in self.registers)
                and all(a.pitch < b.pitch for a,b in zip(self.registers,self.registers[1:])),
                'Expected ordered hammer register knots')

    @classmethod
    def parse(cls, data):
        keys = tuple(cls.__dataclass_fields__)
        if isinstance(data,dict) and 'registers' in data:
            fields(data,keys,'physical piano hammer')
            rows = data['registers']
            require(type(rows) is list and 1<=len(rows)<=16,'Invalid hammer register inventory')
            return cls(**dict(data,registers=tuple(HammerRegister.parse(row) for row in rows)))
        fields(data,keys[:-1],'physical piano hammer')
        return cls(**data)

    def effective_parameters(self, fundamental, pitch=None):
        register = min(1., max(0., math.log2(fundamental/27.5)/7.25))
        mass = .014-.010*register
        felt = self.felt_stiffness
        if self.registers:
            require(type(pitch) is int,'Pitch required for hammer register response')
            keys = [k.pitch for k in self.registers]
            mass *= float(np.interp(pitch,keys,[k.mass_scale for k in self.registers]))
            felt *= float(np.interp(pitch,keys,[k.felt_scale for k in self.registers]))
        return mass,felt

    def force(self, fundamental, velocity, shifted):
        """Return the historical unit-area excitation for the audition renderer."""
        force = self.contact_force_newtons(fundamental, velocity, shifted)
        return force / force.sum()

    @staticmethod
    def speaking_length(fundamental):
        return min(1.55, .4 * (440 / fundamental)**.92)

    def contact_force_newtons(self, fundamental, velocity, shifted, *, impedance=None, reflected_strike=None, reflection_t60=1., pitch=None):
        """Integrate compression at 96 kHz; return sample-average force in N."""
        force, _ = self.sample_contact(fundamental, velocity, shifted, substeps=4, impedance=impedance,
                                       reflected_strike=reflected_strike, reflection_t60=reflection_t60,
                                       pitch=pitch)
        return force

    def sample_contact(self, fundamental, velocity, shifted, *, substeps: int, impedance=None,
                       reflected_strike=None, reflection_t60=1., pitch=None) -> tuple[np.ndarray, bool]:
        """Return mean force per output frame and whether the hammer separated in time."""
        integer(substeps, 1, 128, 'hammer substeps')
        if impedance is None:
            length = self.speaking_length(fundamental)
            impedance = self.tension_n / (2 * length * fundamental)
        number(impedance, .01, 150., 'string contact impedance')
        mass, stiffness = self.effective_parameters(fundamental,pitch)
        speed = .25 + 3.7 * velocity if not shifted else .19 + 2.8 * velocity
        stiffness *= .72 if shifted else 1.
        dt = 1 / (substeps * RATE)
        compression = 0.
        pressure = []
        budget = substeps*RATE//70
        released = False
        if reflected_strike is not None:
            number(reflected_strike,.01,.49,'reflected strike fraction')
            number(reflection_t60,.1,16.,'string reflection decay')
            period = 1/(fundamental*dt)
            echoes = np.zeros(budget)
            # The fixed-end image paths return with inverted sign. Full
            # round trips return with the original sign from both directions.
            for cycle in range(math.ceil(budget/period)+1):
                for offset, sign in ((cycle+reflected_strike,-1.),
                                     (cycle+1-reflected_strike,-1.),(cycle+1,2.)):
                    delay = offset*period
                    first = int(delay)
                    if 1 <= first < budget:
                        amount = sign*math.exp(-math.log(1000)*delay*dt/reflection_t60)
                        step = delay-first
                        echoes[first] += amount*(1-step)
                        if first+1 < budget:
                            echoes[first+1] += amount*step
            delays = np.flatnonzero(echoes)
            coeffs = echoes[delays]
            history = np.zeros(budget)
        for index in range(budget):
            force = stiffness * max(compression, 0.)**self.felt_exponent
            pressure.append(force)
            speed -= force / mass * dt
            outgoing = force
            if reflected_strike is not None:
                history[index] = force
                count = np.searchsorted(delays,index,side='right')
                outgoing += float(coeffs[:count]@history[index-delays[:count]])
            compression += (speed - outgoing / (2 * impedance)) * dt
            if compression <= 0 and speed < 0:
                released = True
                break
        require(len(pressure) > 4 and max(pressure) > 0, 'Piano hammer produced no contact impulse')
        pressure = np.asarray(pressure)
        # Mean force per model sample preserves impulse and causal onset.
        bins = np.pad(pressure, (0, (-len(pressure)) % substeps)).reshape(-1, substeps)
        return bins.sum(axis=1) / substeps, released


def forced_mode(force, hz, decay, age):
    """Convolve finite force with a unit-velocity damped modal impulse."""
    exponent = -decay + 2j * math.pi * hz
    result = np.empty(len(age))
    phase = np.exp(exponent / RATE)
    prefix = lfilter([1.], [1., -phase], force[:len(age)])
    result[:len(prefix)] = prefix.imag
    if len(prefix) < len(age):
        result[len(prefix):] = (prefix[-1] * np.exp(exponent * (age[len(prefix):] - age[len(prefix)-1]))).imag
    return result
