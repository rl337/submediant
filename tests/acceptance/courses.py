"""Analytic flight, shared partial, energy and paired bridge observations."""
from hashlib import sha256
from itertools import combinations
from math import acos, pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.linalg import expm

from submediant.component_model import RATE, require
from submediant.course_motion import (BridgeBank, BridgeMove, DiscContact, PairedPartial,
                                     SegmentMotion, SplitLength)
from submediant.harp_motion import HarpCourse
from submediant.pluck_transfer import MovingString
from .transfers import relative


def contact_target(peak, engaged):
    """Join the two exact half-arcs at the clearance crossing, repeat by symmetry."""
    gap, mass, spring = .0005, .002, 2000.
    omega = tau*200*2**(1/12)
    stiffness = mass*omega**2
    work = (stiffness-mass*(tau*200)**2)*peak**2/2
    if peak <= gap or not engaged:
        return work, np.zeros(480)
    contact = sqrt((stiffness+spring)/mass)
    center = spring*gap/(stiffness+spring)
    leave = acos((gap-center)/(peak-center))/contact
    free_peak = sqrt(peak**2+spring*(peak-gap)**2/stiffness)
    half = leave+acos(-gap/free_peak)/omega
    distance = abs((np.arange(480)/RATE+half) % (2*half)-half)
    position = center+(peak-center)*np.cos(contact*distance)
    return work, np.where(distance < leave, spring*(position-gap), 0.)


def beat_metrics(trace):
    power = abs(trace)**2
    spectrum = abs(np.fft.rfft(power-power.mean()))
    return abs(trace[0]), float(np.ptp(power)), int(np.argmax(spectrum))


def segment_target(semitones, method):
    """Hold force on a first-order linear system, switch to its homogeneous flow."""
    ratio = 2**(semitones/12)
    length = .6 if method == 'press' else .6/ratio
    other = .8-length if method == 'move' else .2
    tension = 72*ratio**2 if method == 'press' else 72.
    if method == 'press':
        other += (tension-72)/4000
    lengths = np.array([length, other])
    mass = lengths*.001
    stiffness = pi**2*tension/(2*lengths)
    generator = np.zeros((5, 5))
    generator[:2, 2:4] = np.eye(2)
    generator[2:4, :2] = -(np.diag(stiffness)+60*np.array([[1, -1], [-1, 1]]))/mass[:, None]
    generator[2, 4] = 1/mass[0]
    step = expm(generator/RATE)
    state = np.zeros(5)
    energies = []
    for tick in range(480):
        state[-1] = float(tick < 12)
        state = step@state
        energies.append((mass*state[2:4]**2+stiffness*state[:2]**2)/2)
    return np.asarray(energies).T


def separation(traces):
    return min(relative(a, b) for a, b in combinations(traces, 2))


def host():
    data = (Path(__file__).resolve().parents[1]/'fixtures/courses/bridges.f32').read_bytes()
    require(sha256(data).hexdigest() ==
            '70e61b08ce3532a88c703aaee981159de2a700f35f128e351804ffe5681e226e',
            'Changed two-string comparison')
    return np.frombuffer(data, '<f4').astype(float).reshape(2, 6144, 2).transpose(0, 2, 1)


OBSERVATIONS = {
    'touch_disc': ('cases', 'reaction', 'drift', 'work', 'silent', 'contacts'),
    'pair_releases': ('cases', 'onset', 'quiet', 'beat', 'span', 'spread'),
    'press_segments': ('cases', 'pitch', 'balance', 'energy', 'separation', 'isolated'),
    'shift_bridges': ('cases', 'prefix', 'suffix', 'contrast', 'permutation'),
}


class CoursesActions:
    def __init__(self, disc: DiscContact, pair: PairedPartial, segments: SegmentMotion,
                 bridges: BridgeBank, loop: MovingString):
        self.disc, self.pair = disc, pair
        self.segments, self.bridges, self.loop = segments, bridges, loop

    def touch_disc(self, *, peaks_mm: list):
        errors, drift, work, silent, contacts = [], [], [], [], []
        course = HarpCourse(7, 200., .002, True)
        for peak in np.asarray(peaks_mm)/1000:
            for engaged in (False, True):
                expected, force = contact_target(peak, engaged)
                change, reaction, energy = self.disc.release(
                    course, 200*2**(1/12), peak, .0005, 2000., engaged, 480)
                errors.append(max(abs(force-reaction)))
                drift.append(max(abs(energy/energy[0]-1)))
                work.append(abs(expected-change))
                if force.max() == 0:
                    silent.append(max(abs(reaction)))
                else:
                    contacts.append(np.count_nonzero(np.diff((reaction > 0).astype(int)) == 1))
        return dict(cases=len(errors), reaction=max(errors), drift=max(drift), work=max(work),
                    silent=max(silent), contacts=min(contacts))

    def pair_releases(self, *, partners_hz: list):
        onset, quiet, rates, spans = [], [], [], []
        for partner in partners_hz:
            for offset in (0, 30):
                trace = self.pair.sum_at_release(400., partner*(2 if partner < 300 else 1), offset, RATE)
                magnitude, span, rate = beat_metrics(trace)
                onset.append(abs(magnitude-(0 if offset else 2)))
                if partner in (200, 400):
                    quiet.append(span)
                else:
                    rates.append(abs(rate-2))
                    spans.append(span)
        return dict(cases=len(onset), onset=max(onset), quiet=max(quiet), beat=max(rates),
                    span=min(spans), spread=np.ptp(spans))

    def press_segments(self, *, semitones: list):
        line = SplitLength(.6, .2, .002, 72.)
        force = np.zeros(480)
        force[:12] = 1.
        pitch, balance, energy, distances, isolated = [], [], [], [], []
        for shift in semitones:
            ratio = 2**(shift/12)
            extension = 72*(ratio**2-1)/4000
            depth = sqrt(extension*(.4+extension))/2
            travel = .6*(1-1/ratio)
            press = line.pressed(depth, 4000.)
            balance.append(abs(press.tension_n-72-4000*extension))
            traces = []
            for method, state in (('press', press), ('move', line.shortened(travel, move_bridge=True)),
                                  ('stop', line.shortened(travel, move_bridge=False))):
                pitch.append(abs(1200*np.log2(state.pitch_hz/(line.pitch_hz*ratio))))
                target = segment_target(shift, method)
                candidate = self.segments.energy(state, force, 60.)
                energy.extend(relative(a, b) for a, b in zip(candidate, target, strict=True))
                traces.append(candidate[1])
                isolated.append(max(abs(self.segments.energy(state, force, 0.)[1])))
            distances.append(separation(traces))
        return dict(cases=len(pitch), pitch=max(pitch), balance=max(balance), energy=max(energy),
                    separation=min(distances), isolated=max(isolated))

    def shift_bridges(self):
        moves = (BridgeMove(.6, .55, 132., 1024), BridgeMove(.75, .82, 165., 2048))
        controls = host()
        excitation = np.maximum(0., .5-abs(np.arange(6144)/128-.5))
        before, after, contrast, order = [], [], [], []

        def render(settings, slew):
            curves = self.bridges.delays(settings, len(excitation), 44100)
            return np.array([self.loop.render(excitation, curve, slew, 1/3, .999, .9995)
                             for curve in curves])

        for slew, target in zip((1., .001), controls, strict=True):
            actual = render(moves, slew)
            order.append(abs(actual-render(moves[::-1], slew)[::-1]).max())
            for i, move in enumerate(moves):
                t = move.start_frame
                before.append(relative(actual[i, :t], target[i, :t]))
                after.append(relative(actual[i, t:], target[i, t:]))
        for i, move in enumerate(moves):
            contrast.append(relative(*controls[:, i, move.start_frame:]))
        return dict(cases=len(after), prefix=max(before), suffix=max(after),
                    contrast=min(contrast), permutation=max(order))
