"""Fixed-fingering, noise-free reed voice and rearticulation.

Aulos synthesis engine, Cody Geary / CV funk, MIT. See the pipe re-entry
study for the pinned reference, effective parameters and license notice.
"""
# MIT License
# Copyright (c) 2024 Cody Geary / CV funk
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from dataclasses import dataclass
from math import exp, floor, sqrt, tau
from typing import Sequence

import numpy as np
from pyiv import Config

from .component_model import integer, require


@dataclass(frozen=True)
class ReedVoice:
    rate_hz: int
    frequency_hz: float
    breath: float
    attack_frames: int
    release_frames: int
    drive: float
    decay: float
    feedback: float

    def __post_init__(self):
        integer(self.rate_hz, 16000, 192000, 'reed rate')
        integer(self.attack_frames, 1, 1000000, 'attack')
        integer(self.release_frames, 1, 1000000, 'release')
        require(20 <= self.frequency_hz <= self.rate_hz/8 and 0 < self.breath <= 1
                and 0 <= self.drive <= 1 and 0 <= self.decay < 1 and 0 <= self.feedback < 1,
                'Invalid reed voice')


class Rearticulation:
    def startup(self, breath: float, motion: float, gain: float) -> float:
        """Gate-edge behavior of a non-legato voice in native control units."""
        return 0. if breath < .5 and motion < .05 else gain


def _read(delay):
    """Four-point interpolator relative to the next write position."""
    offset = floor(-delay)
    f = -delay-offset
    basis = (-1, 0, 1, 2)
    taps = []
    for i in basis:
        weight = 1.
        for j in basis:
            if j != i:
                weight *= (f-j)/(i-j)
        taps.append((offset+i, weight))
    return lambda rail, n: sum(rail[n+k]*w for k, w in taps)


def _saturation(x, previous):
    # Integrate the seventh-order tanh series over a linearly varying input.
    def primitive(u):
        a = u*u
        return a*(.5+a*(-1/12+a*(1/45-17*a/2520)))

    if abs(x-previous) <= 1e-6:
        return x*(1-x*x*(1/3-x*x*(2/15-17*x*x/315)))
    return (primitive(x)-primitive(previous))/(x-previous)


@dataclass(frozen=True)
class PipeObservation:
    sound: np.ndarray
    bell: np.ndarray
    breath: np.ndarray
    motion: np.ndarray
    gain: np.ndarray


class ReedRail:
    """Follow one sub-overblow voice, preserving acoustic state on idle ticks."""

    def __init__(self, edge: Rearticulation):
        self.edge = edge

    def render(self, voice: ReedVoice, gates: Sequence[bool]) -> PipeObservation:
        keys = np.asarray(gates)
        require(keys.dtype == bool and keys.ndim == 1 and keys.size, 'Expected gate sequence')
        sound, bell, pressure, motion, gain = np.zeros((5, len(keys)))
        distance = voice.rate_hz/(2*voice.frequency_hz)
        outbound = _read(distance)
        inbound = _read(distance-1/19)
        n = int(distance)+4
        forward = [0.]*(n+len(keys))
        backward = forward.copy()
        decay = 1-tau*20/voice.rate_hz
        cap = 1-exp(-tau*.225)
        loss = .35*min(1., max(.25, 261.63/voice.frequency_hz))
        level = activity = reflection = prev = offset = 0.
        dc1 = dc2 = low = 0.
        startup = 1.
        edge_level = 0.
        elapsed = 0
        peak = 10*voice.breath
        for i, high in enumerate(keys):
            if high and (not i or not keys[i-1]):
                startup = self.edge.startup(level, activity, startup)
            # Apply the previous segment through the transition sample.
            if i and keys[i-1]:
                level = edge_level+(peak-edge_level)*min(1., elapsed/voice.attack_frames)
            elif edge_level:
                level = max(0., edge_level-10*elapsed/voice.release_frames) if level > .001 else 0.
            if not i or high != keys[i-1]:
                edge_level, elapsed = level, 0
            elapsed += 1
            pressure[i] = level
            if not high and level < .0005:
                activity = 0.
                gain[i], bell[i] = startup, reflection
                continue

            arriving, returning = outbound(forward, n), inbound(backward, n)
            flow = level*voice.breath/10
            delta = 2*flow-returning
            reed = (1.6*delta/(1+(1.6*delta)**2) if delta >= 0
                    else delta/(1-.5*delta))
            x = reed*min(1., 1.6*flow)*voice.drive*(2.4*2.35*.6/10)
            excitation = 6.9*_saturation(float(x), prev)
            prev = float(x)
            offset += .0026*(excitation-offset)
            blend = min(1., .15*level)
            coupling = sqrt(min(.999, blend*voice.feedback+(1-blend)*.8*voice.decay))
            outgoing = excitation-offset+coupling*returning/(1+.3*abs(returning))
            reflection += .95*(arriving-reflection)
            incident = -coupling*reflection/(1+.3*abs(arriving))
            forward[n] = loss*forward[n-1]+(1-loss)*outgoing
            backward[n] = loss*backward[n-1]+(1-loss)*incident
            n += 1
            rms = sqrt(.5*(arriving**2+returning**2))
            activity += (.1 if rms > activity else .002)*(rms-activity)
            require(activity < 1.2, 'Overdrive outside the single-register model')

            raw = 1.25*arriving-.4*reflection
            filtered = raw-dc1
            dc1 += (1-decay)*filtered
            low += cap*(filtered-low)
            output = low-dc2
            dc2 += (1-decay)*output
            startup += .004*(1-startup)
            sound[i] = startup*min(3., max(.25, sqrt(440/voice.frequency_hz)))*output
            motion[i], gain[i], bell[i] = activity, startup, reflection
        return PipeObservation(sound, bell, pressure, motion, gain)


class PipeReentryConfig(Config):
    def get_rearticulation_class(self): return Rearticulation
    def get_reed_rail_class(self): return ReedRail

    def configure(self):
        super().configure()
        self.register(Rearticulation, self.get_rearticulation_class(), singleton=True)
        self.register(ReedRail, self.get_reed_rail_class(), singleton=True)
