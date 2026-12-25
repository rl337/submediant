"""MOVE13 and MOVE14. Freeze G01 hand controls and independent pick resets."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from .component_model import RATE, require
from .guitar_candidate import GuitarPhysicsModel, TUNING
from .guitar_scale import GuitarScale
from .luthier_hand_study import HandMeasurement, triangle
from .performance_model import StrumDirection, StringPitch, StrummedChord


PROTOCOL = dict(
    id='MOVE13-14-v1', rate_hz=RATE, work_j=.0001, nulls=[8, 6, 5, 4],
    max_displacement_error_m=1e-10, max_work_error_j=1e-12,
    speed_m_s=1., contact_frames=24, spread_frames=360, pick_n_m=300., drag_ns_m=.9,
    first_tension_factor=1.5, position=.2, max_impulse_error_ns=1e-10,
    min_next_change_ns=1e-8,
    hypothesis='Sampled hand travel recovers moving nulls at equal modal work better '
               'than either fixed policy. An unrecovered pick transmits first-course '
               'tension changes to the next impulse at fixed score onsets.',
    rule='Reduce summed absolute displacement error against both controls. Meet work, '
         'signed amplitude and null bounds on every attack. Match all reference impulses, '
         'preserve first impulse and resolve the second impulse change in every pair.',
    reference='Local STR01 quadrature and adaptive unilateral Kelvin-Voigt pick. '
              'Synthetic hand samples, no measured player or acoustic data.')


@dataclass(frozen=True)
class Sweep:
    direction: str
    skip: bool
    reentrant: bool

    def attacks(self, scale: GuitarScale):
        pitches = list(TUNING)
        if self.reentrant:
            pitches[1] += 12
        strings = tuple(StringPitch(f'string-{i}', pitch) for i, pitch in enumerate(pitches, 1)
                        if not self.skip or i not in (2, 5))
        chord = StrummedChord('sweep', 0, 2400, .5, StrumDirection(self.direction),
                              PROTOCOL['spread_frames'], strings)
        result = []
        for note in chord.expand():
            course = scale.courses[int(note.voice[-1])-1]
            tension = course.tension_n(440*2**((note.pitch-69)/12))
            result.append(dict(voice=note.voice, pitch=note.pitch, frame=note.start_frame,
                               tension_n=tension, length_m=course.length_m))
        return result


def reference(attacks, reset):
    """Adaptive time integration during each contact and analytical free recovery."""
    p = PROTOCOL
    window = p['contact_frames']/RATE
    q, end = 0., 0.
    impulses = []
    for row in attacks:
        start = row['frame']/RATE
        q = 0. if reset else q*np.exp(-(start-end)*p['pick_n_m']/p['drag_ns_m'])
        left = row['length_m']*p['position']
        stiffness = row['tension_n']*(1/left+1/(row['length_m']-left))

        def derivative(t, state):
            force = stiffness*max(0., p['speed_m_s']*t-state[0])
            return (force-p['pick_n_m']*state[0])/p['drag_ns_m'], force

        solution = solve_ivp(derivative, (0., window), (q, 0.), method='DOP853',
                             max_step=window/12, rtol=1e-11, atol=1e-15)
        require(solution.success, 'Inconclusive. Pick integration')
        q, impulse = solution.y[:, -1]
        impulses.append(float(impulse))
        end = start+window
    return impulses


def equal_work(shape, stiffness):
    stiffness = np.asarray(stiffness)
    height = np.sqrt(2*PROTOCOL['work_j']/np.dot(stiffness, np.square(shape)))
    amplitudes = np.multiply(height, shape)
    return dict(displacement_m=amplitudes.tolist(),
                work_j=float(np.dot(stiffness, amplitudes**2)/2))


class StrumMeasurement:
    def __init__(self, hand: HandMeasurement, scale: GuitarScale):
        self.hand, self.scale = hand, scale

    def sample(self, fraction, anchor=None):
        model = GuitarPhysicsModel(scale=self.scale, pluck_fraction=fraction, pluck_anchor=anchor)
        return self.hand.measure(model)['cases'][:4]

    def baseline(self):
        p = PROTOCOL
        course = self.scale.courses[0]
        hands = []
        for old, fixed, null in zip(self.sample(.125), self.sample(.125, 'saddle'),
                                    p['nulls'], strict=True):
            length = old['length_m']
            mass = course.linear_density_kg_m*length/2
            stiffness = (mass*((2*np.pi*np.array(old['hz']))**2+np.square(old['gamma_s']))).tolist()
            target = triangle(1/null, 64)
            require(max(abs(target-triangle(1/null, 32))) < 1e-12, 'Unresolved null')
            hands.append(dict(fret=old['fret'], length_m=length, distance_m=length/null,
                              stiffness_n_m=stiffness, null=null, target=equal_work(target, stiffness),
                              saddle=equal_work(fixed['observed'], stiffness),
                              following=equal_work(old['observed'], stiffness)))
        cases = []
        for args in product(('down', 'up'), (False, True), (False, True)):
            sweep = Sweep(*args)
            pair = []
            for factor in (1., p['first_tension_factor']):
                attacks = sweep.attacks(self.scale)
                attacks[0]['tension_n'] *= factor
                pair.append(dict(attacks=attacks, first_factor=factor,
                                 target_ns=reference(attacks, False), reset_ns=reference(attacks, True)))
            cases.append(dict(sweep=asdict(sweep), pair=pair))
        return dict(protocol=p, hands=hands, cases=cases,
                    compiler=self.hand.compiler.implementation_id,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class StrumStudyConfig:
    def get_strum_measurement_class(self): return StrumMeasurement

    def get_strum_solver_class(self):
        from .luthier_strum_trial import StrumSolver
        return StrumSolver

    def get_strum_trial_class(self):
        from .luthier_strum_trial import StrumTrial
        return StrumTrial

    def configure_strum(self):
        from .luthier_strum_trial import StrumSolver, StrumTrial
        self.register(StrumMeasurement, self.get_strum_measurement_class(), singleton=True)
        self.register(StrumSolver, self.get_strum_solver_class(), singleton=True)
        self.register(StrumTrial, self.get_strum_trial_class(), singleton=True)
