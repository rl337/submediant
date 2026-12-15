"""Experimental event-triggered sound sources; no musical-note adapter.

Offline mono/stereo float synthesis at 24 kHz, with explicit periodic beds.
Definitions and resolved occurrences are independent of catalog selection and
file delivery. No block or realtime execution is claimed.
"""
from dataclasses import dataclass
import math

import numpy as np
from pyiv import Config
from scipy.signal import butter, sosfilt

from .component_model import RATE, integer, number, identifier, require

MAX_SOUND_FRAMES = 60 * RATE
MAX_MIX_FRAMES = 120 * RATE


@dataclass(frozen=True)
class Envelope:
    attack_frames: int
    release_frames: int
    decay_frames: int = 0

    def __post_init__(self):
        integer(self.attack_frames, 2, MAX_SOUND_FRAMES, 'effect attack')
        integer(self.release_frames, 2, MAX_SOUND_FRAMES, 'effect release')
        integer(self.decay_frames, 0, MAX_SOUND_FRAMES, 'effect decay')


def _layer(start, frames, gain, envelope):
    integer(start, 0, MAX_SOUND_FRAMES, 'layer start')
    integer(frames, 4, MAX_SOUND_FRAMES, 'layer duration')
    number(gain, 0, 1, 'layer gain')
    require(isinstance(envelope, Envelope), 'Expected typed envelope')
    require(envelope.attack_frames + envelope.release_frames <= frames,
            'Envelope exceeds layer duration')


@dataclass(frozen=True)
class ToneLayer:
    start: int
    frames: int
    gain: float
    start_hz: float
    end_hz: float
    envelope: Envelope
    detune_fraction: float = 0
    pan: float = 0

    def __post_init__(self):
        _layer(self.start, self.frames, self.gain, self.envelope)
        number(self.detune_fraction, 0, .02, 'variant detuning')
        number(self.pan, -1, 1, 'layer pan')
        for frequency in (self.start_hz, self.end_hz):
            number(frequency, 20, 10000, 'effect frequency')
        require(max(self.start_hz, self.end_hz)*(1+self.detune_fraction) < RATE/2,
                'Effect frequency exceeds source guard band')


@dataclass(frozen=True)
class NoiseLayer:
    start: int
    frames: int
    gain: float
    cutoff_hz: float
    envelope: Envelope
    seed_salt: int = 0
    pan: float = 0

    def __post_init__(self):
        _layer(self.start, self.frames, self.gain, self.envelope)
        number(self.cutoff_hz, 40, 9000, 'noise cutoff')
        integer(self.seed_salt, 0, 2**32-1, 'layer seed salt')
        number(self.pan, -1, 1, 'layer pan')


@dataclass(frozen=True)
class PeriodicBedLayer:
    """One exact period of spectrally shaped noise and optional coherent hum.

    Spectral amplitude weights: (1+(f/cutoff)^4)^(-1/2) times
    f/sqrt(f^2+highpass^2), with DC removed. This is circular spectral
    sound design, not a causal physical filter. Hum is rounded to an integer
    cycle count, and amplitude modulation completes an integer number of cycles.
    ``gain`` controls noise only; ``hum_gain`` independently controls the tone.
    """
    frames: int
    gain: float
    cutoff_hz: float
    hum_hz: float = 0
    hum_gain: float = 0
    highpass_hz: float = 30
    modulation_cycles: int = 1
    modulation_depth: float = .12
    seed_salt: int = 0
    pan: float = 0
    start: int = 0

    def __post_init__(self):
        integer(self.frames, RATE, MAX_SOUND_FRAMES, 'periodic bed duration')
        integer(self.start, 0, 0, 'periodic bed start')
        number(self.gain, 0, 1, 'bed noise gain')
        number(self.hum_gain, 0, 1, 'bed hum gain')
        number(self.hum_hz, 0, 5000, 'bed hum frequency')
        number(self.cutoff_hz, 40, 9000, 'bed cutoff')
        number(self.highpass_hz, 1, 1000, 'bed highpass')
        integer(self.modulation_cycles, 0, 200, 'bed modulation cycles')
        number(self.modulation_depth, 0, 1, 'bed modulation depth')
        integer(self.seed_salt, 0, 2**32-1, 'bed seed salt')
        number(self.pan, -1, 1, 'bed pan')


@dataclass(frozen=True)
class SoundEffectDefinition:
    id: str
    frames: int
    layers: tuple[ToneLayer | NoiseLayer | PeriodicBedLayer, ...]
    channels: int = 1
    loop: bool = False

    def __post_init__(self):
        identifier(self.id)
        integer(self.frames, 4, MAX_SOUND_FRAMES, 'sound duration')
        integer(self.channels, 1, 2, 'sound channel count')
        require(type(self.loop) is bool, 'Expected explicit loop flag')
        require(isinstance(self.layers, (list, tuple)) and (0 if self.loop else 1) <= len(self.layers) <= 128,
                'Expected bounded sound layers; only loops may be empty')
        object.__setattr__(self, 'layers', tuple(self.layers))
        for layer in self.layers:
            require(isinstance(layer, (ToneLayer, NoiseLayer, PeriodicBedLayer)), 'Unsupported effect layer')
            require(layer.start + layer.frames <= self.frames, 'Layer exceeds sound extent')
            require(self.channels == 2 or layer.pan == 0, 'Mono source cannot carry stereo pan')
            if isinstance(layer, PeriodicBedLayer):
                require(self.loop and layer.frames == self.frames, 'Periodic bed needs the complete authored loop')
        require(sum(layer.frames for layer in self.layers) <= 240*RATE,
                'Effect exceeds aggregate layer work budget')
        if self.loop:
            require(self.frames >= RATE, 'Loop needs at least one second')


@dataclass(frozen=True)
class SoundEffectTrigger:
    definition: SoundEffectDefinition
    start: int
    seed: int
    gain: float = 1

    def __post_init__(self):
        require(isinstance(self.definition, SoundEffectDefinition), 'Expected sound definition')
        integer(self.start, 0, MAX_MIX_FRAMES, 'trigger start')
        integer(self.seed, 0, 2**32-1, 'trigger seed')
        number(self.gain, 0, 64, 'trigger gain')


class SoundEffectRenderer:
    implementation_id = 'submediant.experimental-periodic-stereo-effects-float24k-v2'

    def render(self, definition: SoundEffectDefinition, seed: int):
        require(isinstance(definition, SoundEffectDefinition), 'Expected sound definition')
        integer(seed, 0, 2**32-1, 'render seed')
        output = np.zeros(definition.frames if definition.channels == 1 else (definition.frames,2), dtype=np.float64)
        # A sound-wide detune draw does not depend on layer count or render history.
        detune = np.random.Generator(np.random.PCG64(seed)).uniform(-1, 1)
        for layer in definition.layers:
            if isinstance(layer, PeriodicBedLayer):
                values = self._periodic_bed(layer, seed)
                self._add(output, values, layer.start, layer.pan)
                continue
            n = np.arange(layer.frames, dtype=np.float64)
            env = np.ones(layer.frames)
            if layer.envelope.decay_frames:
                env *= np.exp(-n / layer.envelope.decay_frames)
            a, r = layer.envelope.attack_frames, layer.envelope.release_frames
            env[:a] *= np.sin(np.linspace(0, math.pi/2, a))**2
            env[-r:] *= np.cos(np.linspace(0, math.pi/2, r))**2
            env[0] = env[-1] = 0
            if isinstance(layer, ToneLayer):
                f0 = layer.start_hz * (1 + detune * layer.detune_fraction)
                f1 = layer.end_hz * (1 + detune * layer.detune_fraction)
                # Analytic integral of a linear frequency ramp, not f(t)*t.
                t = n / RATE
                duration = (layer.frames-1) / RATE
                phase = 2 * math.pi * (f0*t + .5*(f1-f0)*t*t/duration)
                values = np.sin(phase)
            else:
                rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
                    [seed, layer.seed_salt])))
                values = rng.uniform(-1, 1, layer.frames)
                values = sosfilt(butter(2, layer.cutoff_hz, fs=RATE, output='sos'), values)
            self._add(output, values * env * layer.gain, layer.start, layer.pan)
        require(np.isfinite(output).all(), 'Nonfinite effect output')
        return output

    @staticmethod
    def _add(output, values, start, pan):
        if output.ndim == 1:
            output[start:start+len(values)] += values
        else:
            # Equal-power digital panning. Centre mono promotion is -3 dB per side.
            angle = (pan+1)*math.pi/4
            gains = np.array([math.cos(angle), math.sin(angle)])
            gains[np.abs(gains) < 1e-15] = 0
            output[start:start+len(values)] += values[:,None]*gains

    @staticmethod
    def _periodic_bed(layer, seed):
        rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, layer.seed_salt])))
        spectrum = np.fft.rfft(rng.standard_normal(layer.frames))
        hz = np.fft.rfftfreq(layer.frames, 1/RATE)
        spectrum *= (1+(hz/layer.cutoff_hz)**4)**-.5 * hz/np.sqrt(hz*hz+layer.highpass_hz**2)
        spectrum[0] = 0
        values = np.fft.irfft(spectrum, n=layer.frames)*layer.gain
        phase = 2*math.pi*np.arange(layer.frames)/layer.frames
        if layer.hum_gain:
            cycles = round(layer.hum_hz*layer.frames/RATE)
            values += layer.hum_gain*np.sin(cycles*phase)
        modulation = 1-layer.modulation_depth*.5*(1-np.cos(layer.modulation_cycles*phase))
        return values*modulation

    def mix(self, triggers: tuple[SoundEffectTrigger, ...], frames: int):
        integer(frames, 1, MAX_MIX_FRAMES, 'audition duration')
        require(isinstance(triggers, (list, tuple)) and len(triggers) <= 1024,
                'Expected bounded effect triggers')
        for trigger in triggers:
            require(isinstance(trigger, SoundEffectTrigger), 'Expected effect trigger')
            require(trigger.start+trigger.definition.frames <= frames,
                    'Audition would truncate an effect')
        require(sum(t.definition.frames*t.definition.channels for t in triggers) <= 600*RATE,
                'Audition exceeds aggregate work budget')
        channels = max((t.definition.channels for t in triggers), default=1)
        output = np.zeros(frames if channels == 1 else (frames,2), dtype=np.float64)
        for trigger in triggers:
            values = self.render(trigger.definition, trigger.seed) * trigger.gain
            if channels == 2 and values.ndim == 1:
                values = np.repeat(values[:,None]/math.sqrt(2), 2, axis=1)
            output[trigger.start:trigger.start+trigger.definition.frames] += values
        return output


class SoundEffectConfig(Config):
    def get_renderer_class(self): return SoundEffectRenderer

    def configure(self):
        super().configure()
        self.register(SoundEffectRenderer, self.get_renderer_class(), singleton=True)
