"""Authoring parameters and resolved profiles for broadband room capture."""
from dataclasses import dataclass
from decimal import Decimal
from itertools import product
import math

from .component_model import number, record, require
from .propagation_profile import SOUND_SPEED_M_S


def scalar(value):
    require(type(value) in (int, float, Decimal), 'Expected a numeric room parameter')
    return float(value)


def bands(values, low=0., high=1.):
    require(isinstance(values, (list, tuple)) and len(values) == 3, 'Expected low, mid and high bands')
    result = tuple(scalar(x) for x in values)
    for x in result:
        number(x, low, high, 'room band')
    return result


@dataclass(frozen=True)
class CoupledSpace:
    delay_seconds: float
    decay_seconds: tuple
    gain: float

    def __post_init__(self):
        number(self.delay_seconds, .025, .35, 'coupled-space delay')
        number(self.gain, 0, .4, 'coupled-space gain')
        object.__setattr__(self, 'decay_seconds', bands(self.decay_seconds, .15, 3.4))

    def payload(self):
        return dict(delaySeconds=self.delay_seconds, decaySeconds=self.decay_seconds, gain=self.gain)

    @classmethod
    def decode(cls, value):
        record(value, ('delaySeconds', 'decaySeconds', 'gain'))
        return cls(scalar(value['delaySeconds']), value['decaySeconds'], scalar(value['gain']))


@dataclass(frozen=True)
class RoomAcoustics:
    surface_bands: tuple
    scattering: tuple
    occupancy: float
    audience_absorption_m2: tuple
    late_gain: float
    mode_gain: float
    coupled_space: CoupledSpace | None = None

    def __post_init__(self):
        require(all(isinstance(v,(list,tuple)) and len(v)==6 for v in (self.surface_bands,self.scattering)),
                'Expected six room boundaries')
        object.__setattr__(self, 'surface_bands', tuple(bands(v) for v in self.surface_bands))
        object.__setattr__(self, 'scattering', tuple(scalar(x) for x in self.scattering))
        for x in self.scattering:
            number(x, 0, 1, 'surface scattering')
        number(self.occupancy, 0, 1, 'room occupancy')
        object.__setattr__(self, 'audience_absorption_m2', bands(self.audience_absorption_m2, 0, 2500))
        number(self.late_gain, 0, .8, 'late-field gain')
        number(self.mode_gain, 0, .25, 'room-mode gain')
        require(self.coupled_space is None or isinstance(self.coupled_space, CoupledSpace),
                'Expected a coupled space')

    @classmethod
    def decode(cls, value):
        record(value, ('surfaceBands', 'scattering', 'occupancy', 'audienceAbsorptionM2',
                       'lateGain', 'modeGain'), ('coupledSpace',))
        return cls(value['surfaceBands'], value['scattering'], scalar(value['occupancy']),
                   value['audienceAbsorptionM2'], scalar(value['lateGain']), scalar(value['modeGain']),
                   CoupledSpace.decode(value['coupledSpace']) if 'coupledSpace' in value else None)

    def payload(self):
        result = dict(surfaceBands=self.surface_bands, scattering=self.scattering,
                      occupancy=self.occupancy, audienceAbsorptionM2=self.audience_absorption_m2,
                      lateGain=self.late_gain, modeGain=self.mode_gain)
        if self.coupled_space:
            result['coupledSpace'] = self.coupled_space.payload()
        return result

    def decay(self, dimensions):
        x, y, z = dimensions
        areas = (y*z, y*z, x*z, x*z, x*y, x*y)
        area = sum(areas)
        decay = []
        for band, audience in enumerate(self.audience_absorption_m2):
            surface_absorption = sum(a*b[band] for a, b in zip(areas, self.surface_bands))
            # Eyring surface loss plus equivalent absorption area of the audience.
            effective = min(.98, surface_absorption/area)
            loss_area = -area*math.log1p(-effective) + self.occupancy*audience
            decay.append(min(3.4, max(.15, .161*x*y*z/max(1e-9, loss_area))))
        return tuple(decay)


@dataclass(frozen=True)
class RoomField:
    """Fully resolved per-path gains and per-pair late/mode parameters."""
    path_bands: tuple
    decay_seconds: tuple
    mix_seconds: float
    gain: float
    common_seed: int
    receiver_seed: int
    modes: tuple
    coupled_space: CoupledSpace | None = None

    def __post_init__(self):
        from .component_model import integer
        require(isinstance(self.path_bands,(list,tuple)) and 0<len(self.path_bands)<=63, 'Invalid room field path inventory')
        object.__setattr__(self, 'path_bands', tuple(bands(a) for a in self.path_bands))
        object.__setattr__(self, 'decay_seconds', bands(self.decay_seconds, .15, 3.4))
        number(self.mix_seconds, .035, .25, 'late-field delay')
        number(self.gain, 0, 2, 'resolved late-field gain')
        integer(self.common_seed, 0, 2**32-1, 'common room seed')
        integer(self.receiver_seed, 0, 2**32-1, 'receiver room seed')
        require(isinstance(self.modes,(list,tuple)) and len(self.modes)<=16, 'Room mode budget exceeded')
        result = []
        for mode in self.modes:
            require(isinstance(mode,(list,tuple)) and len(mode)==3,'Expected a room frequency, decay and gain')
            f,decay,gain=map(scalar,mode)
            number(f, 20, 180, 'room mode frequency')
            number(decay, .15, 3.4, 'room mode decay')
            number(gain, -.25, .25, 'room mode coupling')
            result.append((float(f), float(decay), float(gain)))
        object.__setattr__(self, 'modes', tuple(result))
        require(self.coupled_space is None or isinstance(self.coupled_space, CoupledSpace),
                'Expected a coupled space')

    def payload(self):
        result = dict(pathBands=self.path_bands, decaySeconds=self.decay_seconds,
                      mixSeconds=self.mix_seconds, gain=self.gain, commonSeed=self.common_seed,
                      receiverSeed=self.receiver_seed, modes=self.modes)
        if self.coupled_space:
            result['coupledSpace'] = self.coupled_space.payload()
        return result

    @classmethod
    def decode(cls, value):
        record(value, ('pathBands', 'decaySeconds', 'mixSeconds', 'gain', 'commonSeed',
                       'receiverSeed', 'modes'), ('coupledSpace',))
        return cls(value['pathBands'], value['decaySeconds'], scalar(value['mixSeconds']),
                   scalar(value['gain']), value['commonSeed'], value['receiverSeed'], value['modes'],
                   CoupledSpace.decode(value['coupledSpace']) if 'coupledSpace' in value else None)


def room_modes(size, source, receiver, decay, gain):
    if not gain:
        return ()
    # Retain the first bounded low-frequency rectangular modes. Pressure
    # coupling is signed and depends on both positions.
    candidates = []
    for index in product(range(6), repeat=3):
        frequency = SOUND_SPEED_M_S/2*math.sqrt(sum((i/l)**2 for i, l in zip(index, size)))
        if 20 <= frequency <= 180:
            coupling = math.prod(math.cos(math.pi*i*s/l)*math.cos(math.pi*i*r/l)
                                 for i, s, r, l in zip(index, source, receiver, size))
            candidates.append((frequency, decay, gain*coupling))
    selected = sorted(candidates)[:16]
    return tuple((f,d,g/math.sqrt(len(selected))) for f,d,g in selected)
