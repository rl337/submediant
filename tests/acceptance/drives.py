"""Independent controls for drum response, actuator work and apparent glide."""
import json
from itertools import product
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import RATE, require
from submediant.bridge_loading import ModalLoad, ResonantMode, ElasticLink
from submediant.drum_drive import HeadChamber, PedalImpact, PulseResonator, PortWork
from submediant.percussion_transfer import DrumMode, WireCoupling, WireLink


def targets():
    root = Path(__file__).resolve().parents[1]/'fixtures/drives'
    raw = (root/'targets.json').read_bytes()
    audio = (root/'kick.f32').read_bytes()
    require(sha256(raw).hexdigest() ==
            'e3dba06b909d3b9008bf11c8fe25a72225ce7c28795dbd35bed0d15f636e6261'
            and sha256(audio).hexdigest() ==
            '6142fabb6370a6b3cc06f86e6893c328d233e9ca7bb60d12e630825694f0cebb',
            'Changed drum controls')
    table = {k: np.array(v) for k, v in json.loads(raw).items()}
    table['host'] = np.frombuffer(audio, '<f4').astype(float).reshape(3, 2, 2400)
    return table


def pulse(width, triangle):
    result = np.zeros(2400)
    u = (np.arange(width)+.5)/width
    result[:width] = 2*(1-abs(2*u-1))/width if triangle else 1/width
    return result


def timings(data):
    result = []
    for width, pair in zip((24, 72, 48), data, strict=True):
        for signal in pair:
            early = 113+np.argmax(signal[113:263])-np.argmax(signal[:width])
            peaks = np.flatnonzero((signal[480:2280] > signal[479:2279])
                                   & (signal[480:2280] >= signal[481:2281]))
            require(len(peaks) >= 10, 'Missing late peaks')
            result.append((early, RATE/early, RATE/np.diff(peaks).mean()))
    return np.asarray(result)


def decay(speed, offset, count):
    return 20*np.log10(np.linalg.norm(speed[-count:])/np.linalg.norm(speed[offset:offset+count]))


OBSERVATIONS = {
    'pulse_duration': ('traces', 'full', 'tail', 'wrong'),
    'pulse_glide': ('timing', 'late', 'early_gap', 'late_gap'),
    'bury_beater': ('counts', 'duty', 'levels', 'repeat', 'held', 'vent', 'pillow'),
    'wire_strokes': ('duty', 'levels', 'minimum', 'tension', 'decay', 'off', 'change'),
    'rim_energy': ('error', 'undriven', 'other', 'brush_rim', 'reference_rim', 'contrast'),
}


class DrivesActions:
    def __init__(self, resonator: PulseResonator, pedal: PedalImpact, wires: WireCoupling,
                 load: ModalLoad, work: PortWork):
        self.resonator, self.pedal, self.wires = resonator, pedal, wires
        self.load, self.work = load, work

    def _bank(self):
        return np.array([[self.resonator.render(pulse(width, triangle), 160., .5, .02, RATE)
                          for triangle in (False, True)] for width in (24, 72, 48)])

    def pulse_duration(self):
        bank, host = self._bank(), targets()['host']

        def relative(actual, target):
            return np.linalg.norm(actual-target, axis=-1)/np.linalg.norm(target, axis=-1)

        return dict(traces=len(bank)*2, full=relative(bank, host).max(),
                    tail=relative(bank[:, :, 240:], host[:, :, 240:]).max(),
                    wrong=relative(bank[0], host[-1]).min())

    def pulse_glide(self):
        measured = timings(self._bank())
        reference = timings(targets()['host'])
        delta = abs(measured-reference)
        gap = abs(measured[-1]-measured[-2])
        return dict(timing=max(delta[:, 0]), late=max(delta[:, 2]), early_gap=gap[1], late_gap=gap[2])

    def bury_beater(self):
        pair = HeadChamber(DrumMode(.04, 65.), DrumMode(.04, 89.), .05, 1000., 30000.,
                           3000., .06, 6.)
        rows = []
        for rest, vent, pillow in product((-.005, .005), (0., .01), (0., 20.)):
            trace = self.pedal.strike(pair, 1., rest, vent, pillow, RATE, 1920)
            contact = trace.pad_force_n > 0
            rows.append([np.count_nonzero(np.diff(contact.astype(int)) > 0), contact.mean(),
                         decay(trace.batter_m_s, 120, 480), decay(trace.front_m_s, 120, 480)])
        errors = abs(np.asarray(rows)-targets()['kick'])
        states = np.reshape(rows, (2, 2, 2, 4))
        effects = states[1]-states[0]
        return dict(counts=errors[:, 0].max(), duty=errors[:, 1].max(), levels=errors[:, 2:].max(),
                    repeat=effects[:, :, 0].min(), held=effects[:, :, 1].min(),
                    vent=abs(np.diff(states[..., 2:], axis=1)).max(),
                    pillow=abs(np.diff(states[..., 2:], axis=2)).max())

    def wire_strokes(self):
        rows = []
        for speed, tension in product((.15, .9), (0, 230, 350)):
            # The first mode is disconnected. Frequency represents wire tension
            # at fixed length and density. Disable the contact spring for mute.
            link = WireLink(DrumMode(.04, 140), DrumMode(.03, 180), DrumMode(.002, tension or 230),
                            24., 25e-6, 4000. if tension else 0., 0.)
            h, w, _ = self.wires.solve(link, 0., speed, RATE*8, 960*8+1)
            tick = np.arange(8, 960*8, 8)
            speed_trace = np.r_[speed, (h[tick+1]-h[tick-1])*RATE*4]
            force = link.contact_n_m*np.maximum(h[:-1:8]-w[:-1:8]-link.gap_m, 0)
            rows.append([(force > 0).mean(), decay(speed_trace, 0, 240)])
        errors = abs(np.asarray(rows)-targets()['snare'])
        trials = np.reshape(rows, (2, 3, 2))
        changes = abs(trials[:, 2]-trials[:, 1])
        return dict(duty=max(errors[:, 0]), levels=max(errors[:, 1]), minimum=trials[:, 1:, 0].min(),
                    tension=max(changes[:, 0]), decay=max(changes[:, 1]), off=max(trials[:, 0, 0]),
                    change=abs(trials[:, 1:, 1]-trials[:, :1, 1]).max())

    def rim_energy(self):
        system = self.load.assemble((ResonantMode(420., .02, 12.), ResonantMode(210., .06, 12.)),
                                    (ElasticLink(0, 1, 6000.),))
        rows = np.array([self.work.strike(system, impulse, duration, round(duration*RATE*8))
                         for duration, impulse in product((.001, .008), ((.01, 0.), (0., .01)))])
        reference = targets()['work']
        return dict(error=abs(rows-reference).max(), undriven=abs(rows[[0, 1, 2, 3], [1, 0, 1, 0]]).max(),
                    other=min(rows[0, 0], rows[1, 1], rows[3, 1]), brush_rim=rows[2, 0],
                    reference_rim=reference[2, 0], contrast=abs(rows[2, 0]/rows[0, 0]-1))
