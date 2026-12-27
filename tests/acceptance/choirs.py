"""Isolated voice checks and grouped FM engine measurements."""
from hashlib import sha256
import json
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from submediant.choir_source import CarrierEnvelope, FlowCycles, JawAdjustment, SplitTract
from submediant.component_model import require
from submediant.feedback import OperatorState, PhaseVoice


def projection(signal):
    blocks = signal.reshape(8, 64)
    basis = np.exp(-2j*pi*np.outer(np.arange(64), [1, 3, 5])/128)
    means = blocks @ basis/64
    return np.column_stack((np.sqrt(np.mean(blocks**2, axis=1)), means.real, means.imag))


def bursts(seed, variable_period, variable_gain, noisy):
    rng = np.random.default_rng(seed)
    sign = (-1)**np.arange(6)
    widths = 120+4*sign*variable_period
    gains = 1+.08*sign*variable_gain
    breath = .04*noisy
    half = np.sin(pi*(np.arange(30)+.5)/60)**2
    signal = []
    for duration, level in zip(widths, gains):
        delta = breath*rng.choice([-1, 1], 30)
        signal.extend(np.r_[level*half*(1+delta), (level*half*(1-delta))[::-1],
                            np.zeros(duration-60)])
    return signal, np.column_stack((widths, gains, np.full(6, breath)))


def resonance(length, area):
    # Unit upstream area, unit source pressure, rigid source and zero lip pressure.
    def lip_pressure(hz):
        phase = pi*hz*length/343
        return cos(phase)**2-sin(phase)**2/area
    return brentq(lip_pressure, 0, 343/(2*length))


def reference(length, area, fundamental, lower):
    target = fundamental*(2 if lower else 1.03)
    first = resonance(length, area)
    low, high = ((.8, 1.2) if lower else (1., 1.5))
    bounds = [resonance(length, area*x) for x in (low, high)]
    moved = target if bounds[0] <= target <= bounds[1] else (
        first if lower else np.clip(target, *bounds))
    return first, moved, target


SECTIONS = ((.178, (150, 190)), (.168, (165, 200)), (.155, (370, 440)), (.145, (410, 500)))


OBSERVATIONS = {
    'recover_pulses': ('period', 'gain', 'noise'),
    'adjust_sections': ('pole_hz', 'minimum_best_hz', 'regression_hz', 'fixed'),
    'operator_feedback': ('baseline', 'held', 'reset', 'partition'),
    'operator_attack': ('baseline', 'held', 'reset', 'partition'),
}


class ChoirsActions:
    def __init__(self, observer: FlowCycles, jaw: JawAdjustment, carrier: CarrierEnvelope):
        self.observer, self.jaw, self.carrier = observer, jaw, carrier

    def recover_pulses(self):
        errors = []
        for seed in (11, 17):
            for flags in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)):
                flow, control = bursts(seed, *flags)
                rows = self.observer.measure(flow)
                require(len(rows) == len(control), 'Unexpected cycle count')
                observed = [(r.period_frames, r.gain, r.residual_fraction) for r in rows]
                errors.append(np.max(abs(control-observed), axis=0))
        period, gain, noise = np.max(errors, axis=0)
        return dict(period=period, gain=gain, noise=noise)

    def adjust_sections(self):
        errors, gains = [], []
        for n, (length, pitches) in enumerate(SECTIONS):
            gains.append([])
            for area in (.3, .5):
                tract = SplitTract(length, area)
                for f in pitches:
                    moved = self.jaw.move(tract, f, second=n < 2)
                    a, b, target = reference(length, area, f, n < 2)
                    errors.extend((abs(a-tract.first_hz), abs(b-moved.first_hz)))
                    gains[-1].append(abs(tract.first_hz-target)-abs(moved.first_hz-target))
        return dict(pole_hz=max(errors), minimum_best_hz=min(map(max, gains)),
                    regression_hz=max(0., -np.min(gains)), fixed=int(np.sum(np.abs(gains) < 1e-8)))

    def _compare(self, engine, shift, attack):
        raw = (Path(__file__).parents[1]/'fixtures/choirs/operator_windows.json').read_bytes()
        require(sha256(raw).hexdigest() ==
                '2a2ee145e711b9e0502036a4b1e5777a3fced07601e0171ccb0d3258b47a1e28',
                'Operator evidence changed')
        targets = np.array(json.loads(raw)[engine])
        errors, splits, observed = [], [], []
        for settings, target in zip(((4, 128), (shift, attack)), targets, strict=True):
            fb, frames = settings
            voice = PhaseVoice(1/128, 1/64, 2**-fb, 3/16, 3/16, 64)
            state = OperatorState()
            full = self.carrier.render(voice, OperatorState(), 512, frames, .5)
            split = np.concatenate([self.carrier.render(voice, state, n, frames, .5)
                                    for n in (37, 90, 385)])
            splits.append(np.max(abs(full-split)))
            observed.append(projection(full))
            errors.append(max(np.linalg.norm(observed[-1]-target, axis=1)
                              /np.linalg.norm(target, axis=1)))
        wrong = np.linalg.norm(observed[0]-targets[1], axis=1)/np.linalg.norm(targets[1], axis=1)
        return dict(baseline=errors[0], held=errors[1], reset=max(wrong), partition=max(splits))

    def operator_feedback(self):
        return self._compare('dex', 2, 128)

    def operator_attack(self):
        return self._compare('and', 4, 256)
