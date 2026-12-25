"""Sample-clock piano pedals and bounded one-way string-to-string radiation."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.signal import fftconvolve, lfilter

from .audio_component import DeviceAudio
from .component_model import MAX_FRAMES, RATE, integer, require
from .instrument_description import fields
from .piano_hammer import forced_mode
from .piano_physical_observation import string_bridge_force
from .piano_string_scale import bridge_decay
from .struck_string_keyboard import CoupledStruckStringKeyboard, KeyboardState


@dataclass(frozen=True)
class PianoPedal:
    frame: int
    pedal: str
    down: bool

    def __post_init__(self):
        integer(self.frame, 0, MAX_FRAMES, 'pedal frame')
        require(self.pedal in ('sustain', 'sostenuto', 'una-corda'), 'Unknown piano pedal')
        require(type(self.down) is bool, 'Expected binary piano pedal state')

    @classmethod
    def parse(cls, data):
        fields(data, ('frame', 'pedal', 'down'), 'piano pedal')
        return cls(**data)


def union(intervals):
    result = []
    for a, b in sorted(intervals):
        if result and a <= result[-1][1]:
            result[-1] = result[-1][0], max(b, result[-1][1])
        else:
            result.append((a, b))
    return result


def segments(intervals, start, stop):
    """Consecutive closed and open slices with absolute sample positions."""
    position = start
    for left, right in intervals:
        a, b = max(left, start), min(right, stop)
        if a >= b:
            continue
        if position < a:
            yield position, a, False
        yield a, b, True
        position = b
    if position < stop:
        yield position, stop, False


def damper_contact(samples, ramp_frames):
    """Gradually engage the damper, starting at zero contact."""
    if not ramp_frames:
        return np.ones(samples)
    age = np.minimum(np.arange(samples)/ramp_frames,1.)
    return .5-.5*np.cos(math.pi*age)


class PedalStruckStringKeyboard(CoupledStruckStringKeyboard):
    implementation_id = 'submediant.struck-string-keyboard-action-v1'
    receiver_limit = 12

    def __init__(self, profile, options, pedals=()):
        super().__init__(profile, options)
        require(isinstance(pedals, (tuple, list)) and len(pedals) <= 512
                and all(type(pedal) is PianoPedal for pedal in pedals), 'Invalid piano pedal score')
        require(len({(p.frame, p.pedal) for p in pedals}) == len(pedals),
                'Ambiguous simultaneous piano pedal events')
        self.pedals = tuple(sorted(pedals, key=lambda p: (p.frame, p.pedal)))

    @property
    def board_frames(self):
        radiation = self.profile.action.radiation
        return radiation.frames if radiation is not None else super().board_frames

    def _board_kernel(self):
        radiation = self.profile.action.radiation
        return radiation.kernel() if radiation is not None else super()._board_kernel()

    def _radiate(self, dry, kernel):
        if self.profile.action.radiation is not None:
            return fftconvolve(dry, kernel)
        return super()._radiate(dry, kernel)

    def _contact_force(self, hammer, hz, velocity, shifted, **parameters):
        return hammer.contact_force_newtons(hz, velocity, shifted, **parameters)

    def _wire_bridge(self, note, frames, shifted, hz, strike, t60):
        p = self.profile
        scale = p.action.string_scale
        hammer = p.action.hammer
        length,tension,stiffness,density = scale.properties(note.pitch,hz)
        count = scale.count(note.pitch)
        knots = p.mechanics.registers
        spread = float(np.interp(note.pitch,[r.pitch for r in knots],[r.unison_cents for r in knots]))
        cents = np.linspace(-spread,spread,count) if count>1 else (0.,)
        if shifted and count>1:
            cents = cents[1:]
        wires = []
        for offset in cents:
            ratio = 2**(offset/1200)
            wire_tension = tension*((1+stiffness)*ratio**2-stiffness)
            wires.append((hz*ratio,wire_tension,stiffness*tension/wire_tension,
                          math.sqrt(wire_tension*density)))
        impedance = sum(wire[-1] for wire in wires)
        force = self._contact_force(hammer,hz,note.velocity,shifted,impedance=impedance,
                                            reflected_strike=strike if scale.reflected_contact else None,
                                            reflection_t60=t60,pitch=note.pitch)
        dry = np.zeros(frames)
        for frequency,wire_tension,b,z in wires:
            losses = None
            if scale.load_bridge:
                n = np.arange(1,p.partials+1)
                frequencies = frequency*n*np.sqrt((1+b*n*n)/(1+b))
                losses = bridge_decay(frequency,z,p.action.radiation.local_mobility(frequencies))
            dry += string_bridge_force(hammer,force*(z/impedance),frequency,b,strike,t60,p.partial_damping,
                                       frames,p.partials,length=length,tension=wire_tension,bridge_losses=losses,
                                       bending_shear=scale.bending_shear)
        return dry

    def _physical_bridge(self, note, age, damper, shifted):
        p = self.profile
        m = p.mechanics
        hammer = p.action.hammer
        frac = (note.pitch-p.low_pitch)/(p.high_pitch-p.low_pitch)
        knots = m.registers
        tuning,strike = (
            float(np.interp(note.pitch,[r.pitch for r in knots],[getattr(r,key) for r in knots]))
            for key in ('tuning_cents','strike_fraction')
        )
        hz = 440*2**((note.pitch-69+tuning/100)/12)
        stiffness = p.bass_inharmonicity+frac**2*(p.treble_inharmonicity-p.bass_inharmonicity)
        t60 = p.bass_t60_seconds*(p.treble_t60_seconds/p.bass_t60_seconds)**frac
        scale = p.action.string_scale
        if scale is None:
            force = self._contact_force(hammer,hz,note.velocity,shifted)
            dry = string_bridge_force(hammer,force,hz,stiffness,strike,t60,p.partial_damping,len(age),p.partials)
        else:
            dry = self._wire_bridge(note,len(age),shifted,hz,strike,t60)
        if damper is not None:
            dry *= np.exp(-math.log(1000)*damper/m.damper_t60_seconds)
        fade = min(p.release_frames,RATE//50)
        dry[-fade:] *= .5+.5*np.cos(np.linspace(0,math.pi,fade))
        # Retain the authored global playback coefficients. No per-key gains.
        return dry * (p.gain*hammer.impact_gain)

    @property
    def sympathy_frames(self):
        return math.ceil(self.profile.action.ring_seconds * RATE) if self.profile.action.sympathy else 0

    def tail_frames(self, pitch):
        return super().tail_frames(pitch) + self.sympathy_frames

    def _pedal_intervals(self, frames):
        active = {}
        intervals = {name: [] for name in ('sustain', 'sostenuto', 'una-corda')}
        for pedal in self.pedals:
            require(pedal.frame < frames and (pedal.pedal in active) != pedal.down,
                    'Out-of-range or redundant piano pedal event')
            if pedal.down:
                active[pedal.pedal] = pedal.frame
            else:
                start = active.pop(pedal.pedal)
                require(start < pedal.frame, 'Ambiguous simultaneous piano pedal events')
                intervals[pedal.pedal].append((start, pedal.frame))
        for name, start in active.items():
            intervals[name].append((start, frames))
        return intervals

    def _availability(self, notes, pedals, frames):
        p = self.profile
        by_key = {pitch: [] for pitch in range(p.low_pitch, p.high_pitch + 1)}
        for note in notes:
            by_key[note.pitch].append((note.start_frame, note.end_frame))
        for pitch, keys in by_key.items():
            if pitch >= p.mechanics.undamped_from_pitch:
                by_key[pitch] = [(0, frames)]
                continue
            held = [(a, b) for a, b in pedals['sostenuto']
                    if any(left < a <= right for left, right in keys)]
            by_key[pitch] = union([*keys, *pedals['sustain'], *held])
        return by_key

    def _source_end(self, note, availability, frames):
        for a, b in availability[note.pitch]:
            if a <= note.end_frame < b:
                if b == frames:
                    # Recording windows may end while an undamped or held key rings.
                    return frames - max(0, self.board_frames - 1) - self.sympathy_frames
                return b + self.profile.release_frames
        return note.end_frame + self.profile.release_frames

    def _routes(self, source_pitch, modes, receivers):
        tolerance = self.profile.action.coupling_cents
        matches = []
        for pitch, candidates in receivers.items():
            if pitch == source_pitch:
                continue
            best = (0., 0., 0.)
            for hz, decay in candidates:
                weight = max((abs(w) * max(0., 1 - abs(1200 * math.log2(f / hz)) / tolerance)
                              for f, _, w in modes), default=0.)
                best = max(best, (weight, hz, decay))
            if best[0]:
                matches.append((*best, pitch))
        ranked = sorted(matches, reverse=True)[:self.receiver_limit]
        maximum = max((abs(w) for _, _, w in modes), default=0.)
        if not ranked or not maximum:
            return []
        return [(pitch, hz, decay, weight / (self.receiver_limit * maximum))
                for weight, hz, decay, pitch in ranked]

    def _receiver(self, drive, start, end, available, hz, decay):
        """Drive an open resonator and carry its state through damper changes."""
        out = np.zeros(end - start)
        state = 0j
        damping = math.log(1000) / self.profile.mechanics.damper_t60_seconds
        angle = 2 * math.pi * hz / RATE
        padded = np.pad(drive, (0, len(out) - len(drive)))
        for left, right, opened in segments(available, start, end):
            a, b = left - start, right - start
            ramp = self.profile.action.damper_close_frames if not opened else 0
            limit = min(b-a,ramp)
            # Keep the last physical state when the pole changes. Piecewise
            # constant contact over short slices avoids a per-sample Python loop.
            step = max(1,ramp//24)
            contact = damper_contact(limit,ramp)
            boundaries = [(i,min(i+step,limit),float(contact[min(i+step//2,limit-1)]))
                          for i in range(0,limit,step)]
            if a+limit < b:
                boundaries.append((limit,b-a,0. if opened else 1.))
            for first,last,amount in boundaries:
                radius = math.exp(-(decay+amount*damping)/RATE)
                pole = radius * np.exp(1j*angle)
                x = padded[a+first:a+last] if opened else np.zeros(last-first)
                ring, _ = lfilter([1-radius],[1,-pole],x,zi=[pole*state])
                state = ring[-1]
                out[a+first:a+last] = ring.imag
        taper = min(self.profile.release_frames, RATE // 50, len(out))
        out[-taper:] *= .5 + .5 * np.cos(np.linspace(0, math.pi, taper))
        return out

    @staticmethod
    def _hammer_support(frames, decay):
        # End negligible modal tails at -66 dB with a brief cosine fade.
        return min(frames, math.ceil(RATE * (.015 + math.log(2000)/decay)))

    def _strike_bridge(self, note, age, onset, modes, damper, shifted):
        hammer = self.profile.action.hammer
        if self.profile.action.radiation is not None:
            return self._physical_bridge(note,age,damper,shifted)
        if hammer is None:
            return self._bridge(note, age, onset, modes, damper)
        nominal = 440 * 2**((note.pitch - 69)/12)
        force = hammer.force(nominal, note.velocity, shifted)
        m = self.profile.mechanics
        dry = np.zeros(len(age))
        for hz, decay, weight in modes:
            for ratio, mix in ((1.,1-m.late_decay_mix),(m.late_decay_ratio,m.late_decay_mix)):
                if not mix:
                    continue
                size = self._hammer_support(len(age), decay/ratio)
                signal = forced_mode(force,hz,decay/ratio,age[:size])
                if size < len(age):
                    length = min(size,RATE//200)
                    signal[-length:] *= .5+.5*np.cos(np.linspace(0,math.pi,length))
                dry[:size] += weight*mix*signal
        if damper is not None:
            dry *= np.exp(-math.log(1000) * damper / m.damper_t60_seconds)
        fade = min(self.profile.release_frames,RATE//50)
        dry[-fade:] *= .5 + .5 * np.cos(np.linspace(0,math.pi,fade))
        return dry * hammer.impact_gain

    def block_state(self, notes, frames):
        # Base keyboard validation, including silent key gates and event budget.
        notes = self._validated_notes(notes, frames)
        require(all(note.end_frame <= frames for note in notes), 'Piano key gate exceeds output')
        strikes = [note for note in notes if note.velocity > 0]
        p = self.profile
        intervals = self._pedal_intervals(frames)
        availability = self._availability(notes, intervals, frames)
        kernel = self._board_kernel()
        board_tail = max(0, self.board_frames - 1)
        receivers = {}
        if p.action.sympathy and strikes:
            for pitch in availability:
                modes = self._modes(pitch, 1.)[1]
                receivers[pitch] = [(hz, decay) for hz, decay, _ in modes
                                    if hz <= 3.1 * modes[0][0]] if modes else []
        planned = []
        for note in strikes:
            start = note.start_frame
            shifted = any(a <= start < b for a, b in intervals['una-corda'])
            onset, modes = self._modes(note.pitch, note.velocity, shifted, p.action.hammer)
            # Negligible modes are below both recording precision and the
            # accuracy of the authored contact model.
            weight_floor = .0001 * max((abs(weight) for _,_,weight in modes), default=0.)
            modes = [(hz,decay,weight) for hz,decay,weight in modes if abs(weight) > weight_floor]
            end = self._source_end(note, availability, frames)
            receiver_end = end + self.sympathy_frames
            require(end >= note.end_frame + p.release_frames and receiver_end + board_tail <= frames,
                    'Piano render truncates release, pedal or sympathetic tail')
            routes = [(pitch,hz,decay,weight) for pitch,hz,decay,weight
                      in self._routes(note.pitch, modes, receivers)
                      if any(a < end and b > start for a,b in availability[pitch])]
            planned.append((note, end, receiver_end, onset, modes, routes))
        def struck_work(note, frames, modes):
            if p.action.radiation is not None:
                scale = p.action.string_scale
                return p.partials*frames*(scale.count(note.pitch) if scale else 1)
            if p.action.hammer is None:
                return len(modes)*frames
            mechanics = p.mechanics
            ratios = (1., mechanics.late_decay_ratio) if mechanics.late_decay_mix else (1.,)
            return sum(self._hammer_support(frames, decay/ratio)
                       for _,decay,_ in modes for ratio in ratios)

        work = sum(struck_work(note,end-note.start_frame,modes) + len(routes)*(r_end-note.start_frame)
                   for note,end,r_end,_,modes,routes in planned)
        require(work <= self.options.max_strike_work, f'Piano pedal and sympathetic work limit ({work} sample-modes)')
        longest = max((r_end+board_tail-note.start_frame for note,_,r_end,*_ in planned), default=0)
        require(2*frames + longest <= self.options.max_kernel_frames,
                'Piano action preparation frame limit')
        direct, sympathetic = np.zeros(frames), np.zeros(frames)
        for note, end, receiver_end, onset, modes, routes in planned:
            start = note.start_frame
            age = np.arange(end-start) / RATE
            # Integrate time spent damped after key-up. Reopening a damper
            # preserves the remaining vibration but cannot restore lost energy.
            damper = None
            if note.pitch < p.mechanics.undamped_from_pitch:
                closed = np.zeros(end-start)
                for a, b, opened in segments(availability[note.pitch], note.end_frame, end):
                    if not opened:
                        i, j = a-start+1, min(b-start+1,len(closed))
                        closed[i:j] = damper_contact(j-i,p.action.damper_close_frames)
                damper = np.cumsum(closed) / RATE
            dry = self._strike_bridge(note, age, onset, modes, damper, shifted)
            if routes:
                received = np.zeros(receiver_end-start)
                for pitch,hz,decay,weight in routes:
                    received += weight * self._receiver(dry, start, receiver_end, availability[pitch], hz, decay)
                sympathetic[start:receiver_end+board_tail] += self._radiate(p.action.sympathy*received,kernel)
            self._key_up(dry, note)
            direct[start:end+board_tail] += self._radiate(dry,kernel)
        return KeyboardState((direct, sympathetic))

    def _window(self, state, first, last):
        direct, sympathy = (signal[first:last] for signal in state)
        output = direct + sympathy
        require(np.isfinite(output).all() and np.max(abs(output), initial=0) < 1, 'Piano action exceeds headroom')
        return DeviceAudio({'out': output}, {'sympathetic': sympathy})
