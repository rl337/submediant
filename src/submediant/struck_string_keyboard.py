"""Effective hammer-excited stiff strings on a chromatic keyboard."""
from dataclasses import asdict, dataclass
import math

import numpy as np

from .audio_component import AudioComponent, ComponentState, DeviceAudio
from .component_model import RATE, integer, number, require
from .instrument_description import fields
from .performance_model import Note
from .piano_hammer import PianoHammer
from .piano_panel_radiation import PianoRadiationProfile
from .piano_string_scale import PianoStringScale


@dataclass(frozen=True)
class KeyboardRegister:
    pitch: int
    tuning_cents: float
    unison_cents: float
    contact_scale: float
    strike_fraction: float

    def __post_init__(self):
        integer(self.pitch, 0, 125, 'register key')
        number(self.tuning_cents, -60, 60, 'tuning stretch in cents')
        number(self.unison_cents, 0, 15, 'unison spread in cents')
        number(self.contact_scale, .08, 3, 'register contact scale')
        number(self.strike_fraction, .01, .49, 'hammer position fraction')

    @classmethod
    def parse(cls, data):
        fields(data, tuple(cls.__dataclass_fields__), 'keyboard register')
        return cls(**data)


@dataclass(frozen=True)
class SoundboardMode:
    hz: float
    t60_seconds: float
    weight: float

    def __post_init__(self):
        number(self.hz, 25, .45 * RATE, 'soundboard mode frequency')
        number(self.t60_seconds, .02, .6, 'soundboard mode T60')
        number(self.weight, -1, 1, 'soundboard mode weight')

    @classmethod
    def parse(cls, data):
        fields(data, tuple(cls.__dataclass_fields__), 'soundboard mode')
        return cls(**data)


@dataclass(frozen=True)
class KeyboardMechanics:
    registers: tuple[KeyboardRegister, ...]
    onset_seconds: float
    late_decay_mix: float
    late_decay_ratio: float
    damper_t60_seconds: float
    undamped_from_pitch: int
    soundboard_modes: tuple[SoundboardMode, ...]
    soundboard_mix: float
    release_noise_gain: float
    release_noise_t60_seconds: float
    contact_law: str = 'gaussian'

    def __post_init__(self):
        require(type(self.registers) is tuple and 2 <= len(self.registers) <= 16
                and all(type(row) is KeyboardRegister for row in self.registers)
                and all(a.pitch < b.pitch for a, b in zip(self.registers, self.registers[1:])),
                'Expected ordered keyboard register knots')
        require(self.contact_law in ('gaussian', 'raised-cosine'), 'Unsupported hammer force spectrum')
        number(self.onset_seconds, .00005, .01, 'attack build-up time')
        number(self.late_decay_mix, 0, .95, 'slow string decay share')
        number(self.late_decay_ratio, 1, 8, 'slow string decay ratio')
        number(self.damper_t60_seconds, .003, .4, 'key damper T60')
        integer(self.undamped_from_pitch, 0, 128, 'first undamped key')
        require(type(self.soundboard_modes) is tuple and len(self.soundboard_modes) <= 12
                and all(type(row) is SoundboardMode for row in self.soundboard_modes),
                'Invalid soundboard modal inventory')
        number(self.soundboard_mix, 0, 1, 'soundboard mix')
        number(self.release_noise_gain, 0, .1, 'key release noise gain')
        number(self.release_noise_t60_seconds, .01, .3, 'key release noise T60')
        require(self.soundboard_mix == 0 or any(m.weight != 0 for m in self.soundboard_modes),
                'Active soundboard requires a nonzero mode')

    @classmethod
    def parse(cls, data):
        keys = tuple(cls.__dataclass_fields__)
        fields(data, keys if isinstance(data, dict) and 'contact_law' in data else keys[:-1],
               'keyboard mechanics')
        registers, modes = data['registers'], data['soundboard_modes']
        require(type(registers) is list and 2 <= len(registers) <= 16
                and type(modes) is list and len(modes) <= 12, 'Invalid keyboard mechanics inventory')
        return cls(**dict(data, registers=tuple(KeyboardRegister.parse(row) for row in registers),
                          soundboard_modes=tuple(SoundboardMode.parse(row) for row in modes)))


@dataclass(frozen=True)
class PianoAction:
    """Authored bounds for weak one-way sympathetic coupling and una corda."""

    sympathy: float = .16
    coupling_cents: float = 28.
    ring_seconds: float = 1.5
    una_corda_gain: float = .8
    una_corda_contact_scale: float = 1.3
    hammer: PianoHammer | None = None
    radiation: PianoRadiationProfile | None = None
    string_scale: PianoStringScale | None = None
    damper_close_frames: int = 0

    def __post_init__(self):
        integer(self.damper_close_frames,0,RATE//4,'damper contact ramp frames')
        number(self.sympathy, 0, 1, 'sympathetic send')
        number(self.coupling_cents, 3, 50, 'sympathetic frequency tolerance')
        number(self.ring_seconds, .2, 3, 'sympathetic tail')
        number(self.una_corda_gain, .1, 1, 'una corda gain')
        number(self.una_corda_contact_scale, 1, 3, 'una corda contact scale')
        require(self.hammer is None or type(self.hammer) is PianoHammer, 'Invalid piano hammer profile')
        require(self.radiation is None or (type(self.radiation) is PianoRadiationProfile
                                           and self.hammer is not None), 'Radiation requires a physical hammer')
        require(self.string_scale is None or (type(self.string_scale) is PianoStringScale
                                               and self.radiation is not None), 'String scale requires panel radiation')
        require(self.hammer is None or not self.hammer.registers or self.string_scale is not None,
                'Hammer register response requires a wire scale')


    @classmethod
    def parse(cls, data):
        optional = {'hammer': PianoHammer, 'radiation': PianoRadiationProfile, 'string_scale': PianoStringScale}
        keys = tuple(name for name in cls.__dataclass_fields__
                     if name not in (*optional, 'damper_close_frames')
                     or isinstance(data, dict) and name in data)
        fields(data, keys, 'piano action')
        payload = dict(data)
        for name, kind in optional.items():
            if name in payload:
                payload[name] = kind.parse(payload[name])
        return cls(**payload)


@dataclass(frozen=True)
class StruckStringKeyboardProfile:
    low_pitch: int
    high_pitch: int
    partials: int
    strike_fraction: float
    soft_contact_seconds: float
    hard_contact_seconds: float
    bass_inharmonicity: float
    treble_inharmonicity: float
    unison_cents: float
    bass_t60_seconds: float
    treble_t60_seconds: float
    partial_damping: float
    board_low_hz: float
    board_high_hz: float
    release_frames: int
    gain: float
    mechanics: KeyboardMechanics | None = None
    action: PianoAction | None = None

    def __post_init__(self):
        integer(self.low_pitch, 0, 124, 'lowest MIDI key')
        integer(self.high_pitch, self.low_pitch + 1, 125, 'highest MIDI key')
        integer(self.partials, 1, 32, 'string partial count')
        number(self.strike_fraction, .01, .49, 'hammer position fraction')
        number(self.soft_contact_seconds, .00005, .01, 'soft contact duration')
        number(self.hard_contact_seconds, .00005, self.soft_contact_seconds, 'hard contact duration')
        number(self.bass_inharmonicity, 0, .02, 'bass stiffness coefficient')
        number(self.treble_inharmonicity, 0, .02, 'treble stiffness coefficient')
        number(self.unison_cents, 0, 10, 'unison spread in cents')
        number(self.bass_t60_seconds, .1, 16, 'bass T60')
        number(self.treble_t60_seconds, .1, 16, 'treble T60')
        number(self.partial_damping, 0, 1, 'partial damping')
        number(self.board_low_hz, 20, 1000, 'soundboard low corner')
        number(self.board_high_hz, 1000, RATE / 2, 'soundboard high corner')
        integer(self.release_frames, 2, RATE, 'damper release frames')
        number(self.gain, .0001, .5, 'output gain')
        if self.action is not None:
            require(type(self.action) is PianoAction and self.mechanics is not None,
                    'Piano action requires detailed keyboard mechanics')
            scale = self.action.string_scale
            require(scale is None or (scale.wires[0].pitch == self.low_pitch and
                                      scale.wires[-1].pitch == self.high_pitch),
                    'Wire scale must cover the keyboard compass')
        if self.mechanics is not None:
            require(type(self.mechanics) is KeyboardMechanics, 'Expected typed keyboard mechanics')
            require(self.mechanics.registers[0].pitch == self.low_pitch
                    and self.mechanics.registers[-1].pitch == self.high_pitch,
                    'Keyboard register knots must span the keyboard')
            require(self.release_frames / RATE >= max(self.mechanics.damper_t60_seconds,
                    self.mechanics.release_noise_t60_seconds if self.mechanics.release_noise_gain else 0),
                    'Release support must reach the requested damper T60')

    def payload(self):
        data = asdict(self)
        if self.action is None:
            del data['action']
        else:
            if self.action.hammer is None:
                del data['action']['hammer']
            elif not self.action.hammer.registers:
                del data['action']['hammer']['registers']
            if self.action.radiation is None:
                del data['action']['radiation']
            if self.action.string_scale is None:
                del data['action']['string_scale']
            else:
                if not self.action.string_scale.unisons:
                    del data['action']['string_scale']['unisons']
                if not self.action.string_scale.bending_shear:
                    del data['action']['string_scale']['bending_shear']
                if not self.action.string_scale.reflected_contact:
                    del data['action']['string_scale']['reflected_contact']
            if not self.action.damper_close_frames:
                del data['action']['damper_close_frames']
        if self.mechanics is None:
            del data['mechanics']
        elif self.mechanics.contact_law == 'gaussian':
            del data['mechanics']['contact_law']
        return data

    @classmethod
    def parse(cls, data):
        keys = tuple(name for name in cls.__dataclass_fields__
                     if name not in ('mechanics', 'action') or isinstance(data, dict) and name in data)
        fields(data, keys, 'struck-string keyboard profile')
        payload = dict(data)
        if 'mechanics' in payload:
            payload['mechanics'] = KeyboardMechanics.parse(payload['mechanics'])
        if 'action' in payload:
            payload['action'] = PianoAction.parse(payload['action'])
        return cls(**payload)


def piano_profile():
    """Illustrative acoustic piano prior with the standard 88-key compass."""
    return StruckStringKeyboardProfile(
        low_pitch=21, high_pitch=108, partials=24, strike_fraction=.12,
        soft_contact_seconds=.0014, hard_contact_seconds=.00028,
        bass_inharmonicity=.00018, treble_inharmonicity=.0028, unison_cents=2.8,
        bass_t60_seconds=7.0, treble_t60_seconds=1.4, partial_damping=.035,
        board_low_hz=110., board_high_hz=3600., release_frames=2400, gain=.16,
    )


def validate_keyboard_notes(notes, low_pitch, high_pitch, max_events):
    from .family_expression import PerformedAttackNote
    require(isinstance(notes, (list, tuple)) and len(notes) <= max_events,
            'Candidate event limit')
    ids = set()
    for note in notes:
        require(type(note) in (Note,PerformedAttackNote) and low_pitch <= note.pitch <= high_pitch
                and note.voice == f'key-{note.pitch}', 'Unavailable keyboard key or voice')
        require(not note.bends and note.slide_from is None and note.finger_lift,
                'Unsupported keyboard articulation')
        require(note.id not in ids, 'Duplicate keyboard event ID')
        ids.add(note.id)
    ordered = sorted(notes, key=lambda n: (n.start_frame, n.pitch, n.id))
    key_ends = {}
    for note in ordered:
        require(note.start_frame >= key_ends.get(note.pitch, 0), 'Overlapping gates on one key')
        key_ends[note.pitch] = note.end_frame
    return ordered


class KeyboardState(list, ComponentState):
    """Per-render events or prepared channels owned by a portable keyboard."""

    def close(self):
        self.clear()


class StruckStringKeyboard(AudioComponent):
    """Polyphonic key gates with deterministic modal synthesis at absolute note age."""

    implementation_id = 'submediant.struck-string-keyboard-v1'

    def __init__(self, profile, options):
        self.profile = profile
        self.options = options

    def _modes(self, pitch, velocity):
        p = self.profile
        register = (pitch - p.low_pitch) / (p.high_pitch - p.low_pitch)
        fundamental = 440 * 2 ** ((pitch - 69) / 12)
        stiffness = p.bass_inharmonicity + register**2 * (p.treble_inharmonicity - p.bass_inharmonicity)
        t60 = p.bass_t60_seconds * (p.treble_t60_seconds / p.bass_t60_seconds)**register
        contact = p.soft_contact_seconds + velocity * (p.hard_contact_seconds - p.soft_contact_seconds)
        count = min(3, 1 + int(3 * register))
        offsets = np.linspace(-p.unison_cents, p.unison_cents, count) if count > 1 else (0.,)
        modes = []
        for partial in range(1, p.partials + 1):
            hz = fundamental * partial * math.sqrt((1 + stiffness * partial**2) / (1 + stiffness))
            decay = math.log(1000) * (1 + p.partial_damping * (partial**2 - 1)) / t60
            for cents in offsets:
                frequency = hz * 2 ** (cents / 1200)
                if frequency >= .48 * RATE:
                    continue
                hammer = math.sin(math.pi * partial * p.strike_fraction) * math.exp(-.5 * (2 * math.pi * frequency * contact / 3)**2)
                board = 1 / math.hypot(1, p.board_low_hz / frequency) / math.hypot(1, frequency / p.board_high_hz)
                weight = p.gain * velocity * hammer * board / (count * partial**.85)
                modes.append((frequency, decay, weight))
        return contact, modes

    def tail_frames(self, pitch):
        return self.profile.release_frames

    def _validated_notes(self, notes, frames):
        integer(frames, 1, self.options.max_frames, 'candidate output frames')
        return validate_keyboard_notes(notes, self.profile.low_pitch, self.profile.high_pitch,
                                       self.options.max_events)

    def block_state(self, notes, frames):
        events = KeyboardState()
        work = 0
        for note in self._validated_notes(notes, frames):
            end = note.end_frame + self.tail_frames(note.pitch)
            require(end <= frames, 'Candidate output truncates damper release')
            if note.velocity == 0:
                continue
            contact, modes = self._modes(note.pitch, note.velocity)
            work += len(modes) * (end - note.start_frame)
            require(work <= self.options.max_strike_work, 'Candidate modal work limit')
            events.append((note, end, contact, modes))
        return events

    def _window(self, events, first, last):
        output = np.zeros(last - first)
        for note, end, contact, modes in events:
            start, stop = max(first, note.start_frame), min(last, end)
            if start >= stop:
                continue
            age = np.arange(start - note.start_frame, stop - note.start_frame)
            seconds = age / RATE
            attack = -np.expm1(-seconds / contact)
            release = np.clip((age - note.duration_frames) / (self.profile.release_frames - 1), 0, 1)
            envelope = attack * (.5 + .5 * np.cos(math.pi * release))
            signal = np.zeros(len(age))
            for frequency, decay, weight in modes:
                signal += weight * np.exp(-decay * seconds) * np.sin((2 * math.pi * frequency) * seconds)
            output[start - first:stop - first] += envelope * signal
        require(np.isfinite(output).all() and np.max(abs(output), initial=0) < 1,
                'Candidate exceeds headroom')
        return DeviceAudio({'out': output}, {})

    def process(self, notes, inputs, frames):
        require(not inputs, 'Candidate keyboard has no audio inputs')
        return self._window(self.block_state(notes, frames), 0, frames)

    def process_block(self, notes, inputs, block, state):
        require(not inputs, 'Candidate keyboard has no audio inputs')
        return self._window(state, block.start, block.end)



class CoupledStruckStringKeyboard(StruckStringKeyboard):
    """Finite bridge-to-soundboard response with independent key and board tails."""

    implementation_id = 'submediant.struck-string-keyboard-v2'

    @property
    def board_frames(self):
        mechanics = self.profile.mechanics
        if mechanics.soundboard_mix == 0:
            return 0
        return math.ceil(max(mode.t60_seconds for mode in mechanics.soundboard_modes) * RATE)

    def tail_frames(self, pitch):
        return self.profile.release_frames + max(0, self.board_frames - 1)

    @staticmethod
    def force_weight(law, frequency, contact):
        cycles = frequency * contact
        if law == 'gaussian':
            return math.exp(-.5 * (2 * math.pi * cycles / 3)**2)
        # Magnitude of the Fourier transform of a unit-area finite
        # raised-cosine pressure pulse, with its limit at one cycle.
        if abs(cycles - 1) < 1e-7:
            return .5
        return abs(math.sin(math.pi * cycles) / (math.pi * cycles * (1 - cycles**2)))

    def _modes(self, pitch, velocity, shifted=False, hammer=None):
        p = self.profile
        m = p.mechanics
        knots = [row.pitch for row in m.registers]
        tuning, spread, contact_scale, position = [
            float(np.interp(pitch, knots, [getattr(row, name) for row in m.registers]))
            for name in ('tuning_cents', 'unison_cents', 'contact_scale', 'strike_fraction')
        ]
        register = (pitch - p.low_pitch) / (p.high_pitch - p.low_pitch)
        hz = 440 * 2 ** ((pitch - 69 + tuning / 100) / 12)
        stiffness = p.bass_inharmonicity + register**2 * (p.treble_inharmonicity - p.bass_inharmonicity)
        t60 = p.bass_t60_seconds * (p.treble_t60_seconds / p.bass_t60_seconds)**register
        contact = contact_scale * (p.soft_contact_seconds + velocity * (p.hard_contact_seconds - p.soft_contact_seconds))
        count = min(3, 1 + int(3 * register))
        offsets = np.linspace(-spread, spread, count) if count > 1 else (0.,)
        action = p.action
        if shifted:
            contact *= action.una_corda_contact_scale
            if count > 1:
                offsets = offsets[1:]
        modes = []
        for partial in range(1, p.partials + 1):
            center = hz * partial * math.sqrt((1 + stiffness * partial**2) / (1 + stiffness))
            decay = math.log(1000) * (1 + p.partial_damping * (partial**2 - 1)) / t60
            for cents in offsets:
                frequency = center * 2 ** (cents / 1200)
                if frequency >= .48 * RATE:
                    continue
                # Effective temporal force spectrum evaluated at each mode.
                force = self.force_weight(m.contact_law, frequency, contact) if hammer is None else partial**hammer.bridge_order
                bridge = 1 / math.hypot(1, p.board_low_hz / frequency) / math.hypot(1, frequency / p.board_high_hz)
                weight = p.gain * velocity * math.sin(math.pi * partial * position) * force * bridge / (count * partial**.85)
                if shifted:
                    weight *= action.una_corda_gain
                modes.append((frequency, decay, weight))
        return m.onset_seconds, modes

    def _board_kernel(self):
        m = self.profile.mechanics
        if not self.board_frames:
            return None
        t = np.arange(self.board_frames) / RATE
        kernel = np.zeros(len(t))
        for mode in m.soundboard_modes:
            kernel += mode.weight * np.exp(-math.log(1000) * t / mode.t60_seconds) * np.sin(2 * math.pi * mode.hz * t)
        fade = min(len(t), RATE // 100)
        kernel[-fade:] *= .5 + .5 * np.cos(np.linspace(0, math.pi, fade))
        norm = np.abs(kernel).sum()
        require(norm > 1e-12, 'Soundboard modes cancel')
        return m.soundboard_mix * kernel / norm

    def _bridge(self, note, age, onset, modes, damper):
        m = self.profile.mechanics
        envelope = -np.expm1(-age / onset)
        if damper is not None:
            envelope *= np.exp(-math.log(1000) * damper / m.damper_t60_seconds)
        fade = min(self.profile.release_frames, RATE // 50)
        envelope[-fade:] *= .5 + .5 * np.cos(np.linspace(0, math.pi, fade))
        dry = np.zeros(len(age))
        for hz, decay, weight in modes:
            ringing = (1 - m.late_decay_mix) * np.exp(-decay * age)
            ringing += m.late_decay_mix * np.exp(-decay * age / m.late_decay_ratio)
            dry += weight * ringing * np.sin(2 * math.pi * hz * age)
        return dry * envelope

    def _key_up(self, dry, note):
        m = self.profile.mechanics
        if m.release_noise_gain:
            tail = self.profile.release_frames
            fade = min(tail, RATE // 50)
            rng = np.random.Generator(np.random.PCG64(note.pitch))
            noise = np.diff(rng.uniform(-.5, .5, tail + 1))
            release_time = np.arange(tail) / RATE
            noise *= np.exp(-math.log(1000) * release_time / m.release_noise_t60_seconds)
            noise *= -np.expm1(-release_time / .001)
            noise[-fade:] *= .5 + .5 * np.cos(np.linspace(0, math.pi, fade))
            dry[note.duration_frames:note.duration_frames+tail] += m.release_noise_gain * note.velocity * noise

    def _radiate(self, dry, kernel):
        if kernel is None:
            return dry
        from scipy.signal import fftconvolve
        signal = fftconvolve(dry, kernel)
        signal[:len(dry)] += (1 - self.profile.mechanics.soundboard_mix) * dry
        return signal

    def block_state(self, notes, frames):
        events = super().block_state(notes, frames)
        require(sum(end - n.start_frame for n, end, _, _ in events) <= self.options.max_kernel_frames,
                'Candidate keyboard preparation frame limit')
        kernel = self._board_kernel()
        m = self.profile.mechanics
        tail = self.profile.release_frames
        prepared = KeyboardState()
        for note, end, onset, modes in events:
            age = np.arange(note.duration_frames + tail) / RATE
            after = np.maximum(0, age - note.duration_frames / RATE) if note.pitch < m.undamped_from_pitch else None
            dry = self._bridge(note, age, onset, modes, after)
            self._key_up(dry, note)
            prepared.append((note.start_frame, end, self._radiate(dry, kernel)))
        return prepared

    def _window(self, events, first, last):
        output = np.zeros(last - first)
        for start, end, signal in events:
            a, b = max(first, start), min(last, end)
            if a < b:
                output[a-first:b-first] += signal[a-start:b-start]
        require(np.isfinite(output).all() and np.max(abs(output), initial=0) < 1,
                'Candidate exceeds headroom')
        return DeviceAudio({'out': output}, {})
