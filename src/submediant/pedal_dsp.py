"""Deterministic, bounded-block effects for the mono equipment graph."""
import math

import numpy as np

from .audio_component import AudioComponent, BlockOptions, DeviceAudio, InputHistory
from .component_model import RATE
from .equipment_blocks import convolve
from .pedal_model import MODULATED_DELAY, PHASER_TAIL, PedalDefinition, PedalEffect


class Pedal(AudioComponent):
    def __init__(self, definition: PedalDefinition):
        self.definition = definition
        self.controls = {name: value.as_dsp_float() for name, value in definition.settings}
        self.effect = definition.effect

    def input_history(self):
        if self.effect in (*MODULATED_DELAY, PedalEffect.DELAY, PedalEffect.REVERB):
            return (InputHistory('in', self.definition.tail_frames),)
        return ()

    def block_state(self, notes, frames):
        if self.definition.bypass or self.controls.get('mix') == 0:
            return {}
        if self.effect is PedalEffect.REVERB:
            tail = self.definition.tail_frames
            rng = np.random.default_rng(8591)
            impulse = np.convolve(rng.standard_normal(tail + 1), [.25, .5, .25], mode='same')
            impulse *= np.exp(np.linspace(0, -math.log(1000), tail + 1))
            impulse[:RATE * 12 // 1000] = 0
            impulse /= np.linalg.norm(impulse)
            return {'impulse': impulse}
        if self.effect is PedalEffect.PHASER:
            return {'dry': [0.] * 4, 'wet': [0.] * 4, 'silence': PHASER_TAIL}
        if self.effect is PedalEffect.COMPRESSOR:
            attack = math.exp(-1000 / (RATE * self.controls['attack_ms']))
            release = math.exp(-1000 / (RATE * self.controls['release_ms']))
            return {'gain': 1., 'attack': attack, 'release': release}
        return {}

    def process(self, notes, inputs, frames):
        output = np.empty(frames)
        start = 0
        for block in self.audio_blocks(notes, inputs, frames, BlockOptions()):
            samples = block.outputs['out']
            output[start:start + len(samples)] = samples
            start += len(samples)
        return DeviceAudio({'out': output}, {})

    def process_block(self, notes, inputs, block, state):
        window = inputs['in']
        dry = window.current()
        controls = self.controls
        mix = controls.get('mix', 1)
        if self.definition.bypass or mix == 0:
            return DeviceAudio({'out': dry}, {})

        effect = self.effect
        if effect is PedalEffect.OVERDRIVE:
            wet = np.tanh(dry * controls['drive']) * controls['level']
        elif effect is PedalEffect.DISTORTION:
            wet = np.clip(dry * controls['drive'], -1, 1) * controls['level']
        elif effect is PedalEffect.FUZZ:
            driven = dry * controls['drive']
            # Asymmetric saturation adds even harmonics alongside the clipped odd harmonics.
            limit = np.where(driven < 0, .55, 1.)
            wet = np.sign(driven) * limit * -np.expm1(-np.abs(driven) / limit) * controls['level']
        elif effect is PedalEffect.COMPRESSOR:
            wet = self._compress(dry, state)
        elif effect is PedalEffect.DELAY:
            wet = self._echo(window, block)
        elif effect is PedalEffect.REVERB:
            wet = convolve(window, state['impulse'], block)
        else:
            frames = np.arange(block.start, block.end, dtype=np.float64)
            lfo = np.sin(frames * (2 * np.pi * controls['rate_hz'] / RATE))
            depth = controls['depth']
            if effect is PedalEffect.TREMOLO:
                wet = dry * (1 - depth * (.5 + .5 * lfo))
            elif effect is PedalEffect.PHASER:
                wet = self._phase(dry, lfo * depth, state)
            else:
                center, excursion = MODULATED_DELAY[effect]
                wet = self._modulated_tap(window, frames, center + excursion * depth * lfo)
                if effect is PedalEffect.FLANGER:
                    wet = -wet
        return DeviceAudio({'out': (1 - mix) * dry + mix * wet}, {})

    def _compress(self, dry, state):
        threshold = 10 ** (self.controls['threshold_db'] / 20)
        slope = 1 - 1 / self.controls['ratio']
        target = (threshold / np.maximum(np.abs(dry), threshold)) ** slope
        output = np.empty_like(dry)
        gain = state['gain']
        for i, (sample, desired) in enumerate(zip(dry, target)):
            coefficient = state['attack'] if desired < gain else state['release']
            gain = desired + coefficient * (gain - desired)
            output[i] = gain * sample
        state['gain'] = gain
        return output

    def _echo(self, window, block):
        spacing = int(self.controls['time_ms']) * (RATE // 1000)
        feedback = self.controls['feedback']
        result = np.zeros(block.frames)
        # The impulse response stops at the authored repeat count, keeping the graph tail finite.
        total_weight = 0.
        for repeat in range(self.definition.tail_frames // spacing):
            delay = (repeat + 1) * spacing
            weight = feedback ** repeat
            result += weight * window.read(block.start - delay, block.end - delay)
            total_weight += weight
        # Keep the wet path at unity gain even when all repeats overlap.
        return result / total_weight

    @staticmethod
    def _modulated_tap(window, frames, delay):
        whole = np.ceil(delay).astype(np.int64)
        first = frames.astype(np.int64) - whole
        fraction = whole - delay
        lower, upper = int(first.min()), int(first.max()) + 2
        samples = np.concatenate(tuple(window.iter_chunks(lower, upper)))
        indices = first - lower
        return samples[indices] + fraction * (samples[indices + 1] - samples[indices])

    @staticmethod
    def _phase(dry, modulation, state):
        # Four first-order all-pass stages sweep together. The dry mix creates moving notches.
        tangent = np.tan(np.pi * 770 * 3.1 ** modulation / RATE)
        coefficients = (tangent - 1) / (tangent + 1)
        previous_in, previous_out = state['dry'], state['wet']
        silence = state['silence']
        out = np.zeros_like(dry)
        for i, (sample, coefficient) in enumerate(zip(dry, coefficients)):
            silence = silence + 1 if sample == 0 else 0
            if silence > PHASER_TAIL:
                continue
            for stage in range(4):
                response = coefficient * (sample - previous_out[stage]) + previous_in[stage]
                previous_in[stage], previous_out[stage] = sample, response
                sample = response
            out[i] = sample
            if silence == PHASER_TAIL:
                previous_in[:] = [0.] * 4
                previous_out[:] = [0.] * 4
        state['silence'] = silence
        return out


class PedalFactory:
    implementation_id = 'submediant.pedal-effects-v2'

    def create(self, definition: PedalDefinition) -> Pedal:
        return Pedal(definition)
