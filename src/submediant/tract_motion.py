"""Vocal motion and release observations. See the tract motion study for
PMS parallel formants and the Pink Trombone and Voc geometry conventions.
"""
from dataclasses import dataclass
from math import expm1

import numpy as np
from pyiv import Config
from scipy.signal import iirpeak, lfilter

from .component_model import integer, require


class TractPath:
    """Two routes through a variable length tube and a parallel vowel filter."""

    def render(self, drive, length_m, rate, branch_m, formants, blend, *, interpolate=True):
        integer(rate, 1, 768000, 'tract clock')
        x, length = np.asarray(drive, float), np.asarray(length_m, float)
        require(x.ndim == 1 and x.size and x.shape == length.shape and np.isfinite(x).all()
                and ((length > 0) & (length < 1)).all() and 0 <= branch_m < 1
                and 0 <= blend <= 1, 'Invalid voice route')
        clock = np.arange(x.size)
        taps = clock-rate*length/340

        def read(time):
            return np.interp(time if interpolate else np.rint(time), clock, x, left=0.)

        path = .5*(read(taps)+read(taps-rate*branch_m/340))
        vowel = x
        for hz, q in formants:
            require(0 < hz < rate/2 and 0 < q < np.inf, 'Invalid formant')
            vowel = lfilter(*iirpeak(hz, q, fs=rate), vowel)
        return (1-blend)*path+blend*vowel


@dataclass(frozen=True)
class MouthState:
    position: int
    diameter: float
    velum: float
    obstruction: int | None = None

    def __post_init__(self):
        for pos in (self.position, self.obstruction):
            if pos is not None:
                integer(pos, 1, 42, 'oral section')
        require(self.position is not None and 0 <= self.diameter <= 4 and 0 <= self.velum <= 4,
                'Invalid aperture')


class MouthMotion:
    """One moving constriction on a 44-section tract. State belongs to the voice."""

    def step(self, state: MouthState, goal: MouthState, seconds: float):
        require(0 < seconds < 1, 'Invalid control duration')
        delta = seconds*15
        obstruction = state.position if state.diameter < .001 else None
        release = state.obstruction if obstruction is None and state.velum**2 < .05 else None
        speed = .6+.4*max(0, min(1, (state.position-17)/15))
        diameter = min(state.diameter+speed*delta, max(goal.diameter, state.diameter-2*delta))
        vent = min(state.velum+.25*delta, max(goal.velum, state.velum-.1*delta))
        return MouthState(goal.position, diameter, vent, obstruction), release


class ClosurePressure:
    """Unit compliance, normalized supply pressure and conductance rates in /s."""

    def release(self, controls, feed_rate: float, leak_rate: float):
        require(0 < feed_rate < np.inf and 0 <= leak_rate < np.inf, 'Invalid conductance')
        pressure, releases = 0., []
        for closed, area, seconds in controls:
            require(isinstance(closed, bool) and 0 <= area <= 1 and 0 < seconds < np.inf,
                    'Invalid closure')
            if closed:
                rate = feed_rate+leak_rate*area
                pressure += (feed_rate/rate-pressure)*(-expm1(-rate*seconds))
            elif pressure:
                releases.append(pressure**2)
                pressure = 0.
        return releases


def reflections(diameter):
    area = diameter**2
    return (area[:-1]-area[1:])/(area[:-1]+area[1:])


class VocalBranch:
    """Silent closure followed by the first release block in a tube at rest."""

    def __init__(self, mouth: MouthMotion):
        self.mouth = mouth

    def response(self, position, vent, closed_blocks, rate):
        integer(rate, 8000, 192000, 'voice clock')
        integer(closed_blocks, 1, 1000, 'closure blocks')
        integer(position, 19, 42, 'distal closure')
        dt = 512/rate
        state = MouthState(position, 1.5, .01)
        for i in range(closed_blocks+2):
            previous = state
            goal = MouthState(position, 0. if i < closed_blocks else 1.5, vent)
            state, release = self.mouth.step(previous, goal, dt)
            if release is not None:
                burst = self._burst(previous, state, release, rate)
                return np.pad(burst, (i*512, 0))
        return np.zeros((closed_blocks+2)*512)

    def _burst(self, previous, state, release, rate):
        position = release
        # The nasal line keeps the initial .4 entrance for internal reflections.
        # The junction itself sees the moving entrance, as in Voc.
        oral = np.repeat([.6, 1.1, 1.5], [7, 5, 32])
        oral[position] = previous.diameter
        initial = reflections(oral)
        oral[position] = state.diameter
        change = reflections(oral)-initial
        u = np.arange(28)/14
        nasal = reflections(np.minimum(1.9, np.where(u < 1, .4+1.6*u, 3.5-1.5*u)))
        junction = np.array([[2.25, 2.25, d**2] for d in (state.velum, previous.velum)])
        weights = 2*junction/junction.sum(axis=1, keepdims=True)
        out = np.empty(1024)
        right, left = np.zeros((2, 44))
        forward, back = np.zeros((2, 28))
        for frame in range(len(out)):
            fraction = frame/len(out)
            pulse = .15*2**(-100*frame/rate)
            right[release] += pulse
            left[release] += pulse
            # Compute every junction from the incoming waves before advancing.
            incident = np.array([right[16], left[17], back[0]])
            gain = weights[0]+fraction*(weights[1]-weights[0])
            scattered = gain*incident.sum()-incident
            source, lip, nose = .75*left[0], -.85*right[-1], -.85*forward[-1]
            exchange = (right[:-1]+left[1:])*(initial+fraction*change)
            right[1:] = right[:-1]-exchange
            left[:-1] = left[1:]+exchange
            right[0], left[-1] = source, lip
            shift = (forward[:-1]+back[1:])*nasal
            forward[1:] = forward[:-1]-shift
            back[:-1] = back[1:]+shift
            back[-1] = nose
            left[16], right[17], forward[0] = scattered
            right *= .999
            left *= .999
            out[frame] = right[-1]+forward[-1]
        return out.reshape(-1, 2).sum(axis=1)/8


class TractMotionConfig(Config):
    def get_tract_path_class(self): return TractPath
    def get_mouth_motion_class(self): return MouthMotion
    def get_closure_pressure_class(self): return ClosurePressure
    def get_vocal_branch_class(self): return VocalBranch

    def configure(self):
        super().configure()
        self.register(TractPath, self.get_tract_path_class(), singleton=True)
        self.register(MouthMotion, self.get_mouth_motion_class(), singleton=True)
        self.register(ClosurePressure, self.get_closure_pressure_class(), singleton=True)
        self.register(VocalBranch, self.get_vocal_branch_class(), singleton=True)
