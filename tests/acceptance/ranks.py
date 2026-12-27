"""External organ summaries and independent wind targets."""
import json
from hashlib import sha256
from math import cos, exp, pi, sin, sqrt, tan, tau
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.integrate import solve_ivp

from submediant.air_supply import FreeReed, TonguePair, WindChest, WindSupply
from submediant.pipe_ranks import ChimneyModes, FlowKinematics, ManualRouting, PipeAttack
from submediant.tonewheel import TonewheelBank, WheelContact, WheelLayout
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder, SidePort


def crossing(ramp, lag, level):
    def pressure(t):
        driven = min(t, ramp)
        return (driven - lag*(1-exp(-driven/lag))*exp(-(t-driven)/lag))/ramp
    return brentq(lambda t: pressure(t)-level, 0, .2)


def modes(fraction):
    def determinant(length, hz):
        a, b = tau*hz/344*length, tau*hz/344*.065
        return cos(a)*sin(b)+fraction*sin(a)*cos(b)
    length = brentq(determinant, .49, .99, args=(172,))
    return [brentq(lambda hz: determinant(length, hz), lo, hi)
            for lo, hi in zip(np.arange(.5, 920), np.arange(1.5, 921))
            if determinant(length, lo)*determinant(length, hi) < 0][:3]


def controls(opened, swept, tract, clearance, shared, jitter):
    k = tau*200/344
    # Parallel open or blind chimney and open outlet at the observation plane.
    hole = (.003/.01)**2*(1/tan(.02*k) if opened else -tan(.02*k))
    def regulator(t, state):
        r, p = state
        return [-20*r+10*p, 10*(r-p)-1000*sqrt(1+p/800)]
    pressure = solve_ivp(regulator, (0, .01), [0., 0.], atol=1e-12, rtol=1e-12)
    return np.array([1/(1/tan(.2*k)+hole), .001+(.0002 if swept else 0),
                     tan(k*tract), (.002+2*.01)*clearance,
                     pressure.y[1,-1] if shared else 0.,
                     jitter/.005])


OBSERVATIONS = {
    'rank_attack': ('driven_frames', 'calibration_frames', 'flue_ms', 'reed_ms'),
    'chimney_match': ('frequency_error', 'upper_change', 'closed_error'),
    'isolate_wind': ('intended', 'unintended', 'error'),
    'manual_hold': ('routing', 'level', 'pitch', 'unfolded'),
}


class RanksActions:
    def __init__(self, attack: PipeAttack, modes: ChimneyModes, flow: FlowKinematics,
                 manual: ManualRouting, wheels: TonewheelBank, bore: BoreSolver,
                 reed: FreeReed, supply: WindSupply):
        self.attack, self.modes, self.flow, self.manual = attack, modes, flow, manual
        self.wheels, self.bore, self.reed, self.supply = wheels, bore, reed, supply

    def rank_attack(self):
        clock = 24000
        time = np.arange(2880)/clock
        noise = np.random.default_rng(551).normal(size=len(time))
        errors, calibration, missed = [], [], []
        for lag, start, deficit in ((.003, .1, .12), (.006, .2, .20)):
            holds = []
            anchor = crossing(.04, lag, start)
            added = noise*(time >= anchor)*np.exp(-np.maximum(time-anchor, 0)/.008)
            fixed = np.flatnonzero(added)[0]
            for ramp in (.04, .015, .085):
                hiss, hz = self.attack.response(np.minimum(1., time/ramp), noise, clock,
                                                lag, start, 220., deficit)
                stable = np.flatnonzero(abs(hz-220) > 2.2)[-1]+1
                onset = np.flatnonzero(hiss)[0]
                expected = clock*(crossing(ramp, lag, 1-.01/deficit)-crossing(ramp, lag, start))
                errors.append(abs(stable-onset-expected))
                if ramp == .04:
                    calibration.append(abs(fixed-onset))
                else:
                    holds.append(abs(stable-fixed-expected)*1000/clock)
            missed.append(min(holds))
        return dict(driven_frames=max(errors), calibration_frames=max(calibration),
                    flue_ms=missed[0], reed_ms=missed[1])

    def chimney_match(self):
        shifts, errors = [], []
        for fraction in (0., .02, .08, .2):
            length, hz = self.modes.matched(344., 172., .065, fraction, 3)
            errors.append(max(abs(hz-modes(fraction))))
            if fraction:
                shifts.extend(abs(hz[1:]-[516., 860.]))
            else:
                closed = max(abs(hz-[172., 516., 860.]))
        return dict(frequency_error=max(errors), upper_change=min(shifts), closed_error=closed)

    def wind_ports(self, opened, swept, tract, clearance, shared, jitter):
        def load(length, branch=None):
            tube = Cylinder(length, .01)
            section = BoreSection(tube, branch)
            return self.bore.impedance([section], 200., 0.).imag/self.bore.characteristic(tube)
        chest = WindChest(800., 1e-6, 1e-6, 1e-5, 1e-5, 0.)
        pressure, _ = self.supply.trace(chest, [.001], .01, 16, shared=shared)
        pair = TonguePair(clearance, .01, .002, 0., 200., 220., 1e-5, 30., 12., 500.)
        volume = np.linspace(0., 2e-6 if swept else 0., 11)
        epochs = np.cumsum([0.]+[.005+jitter, .005-jitter]*6)
        return np.array([load(.2, SidePort(Cylinder(.02, .003), opened)),
                         self.flow.lip_flow(np.full(10, .001), volume, 1000).mean(),
                         load(tract), self.reed.opening(pair, 0.)[0], pressure[-1],
                         self.flow.period_spread(epochs)])

    def isolate_wind(self):
        base = [False, False, .13, .00005, False, 0.]
        scale = np.array([1., .001, 1., 1.1e-6, 10., 1.])
        initial = self.wind_ports(*base)
        errors = [max(abs(initial-controls(*base))/scale)]
        desired, other = [], []
        for i, value in enumerate([True, True, .16, .0001, True, .00015]):
            variant = base.copy()
            variant[i] = value
            observed = self.wind_ports(*variant)
            errors.append(max(abs(observed-controls(*variant))/scale))
            changes = abs(observed-initial)/scale
            desired.append(changes[i])
            other.append(max(np.delete(changes, i)))
        return dict(intended=min(desired), unintended=max(other), error=max(errors))

    def manual_hold(self):
        raw = (Path(__file__).parents[1]/'fixtures/ranks/upper_manual.json').read_bytes()
        if sha256(raw).hexdigest() != '7260d8a194f5a49a7b1440a6c48dff71b5c78c0d4f5fc2b8a13924dfba058bfe':
            raise ValueError('Changed manual reference')
        layout = WheelLayout(13, tuple(32.70319566*2**(n/12) for n in range(12, 24)),
                             tuple(range(13, 25)))
        route, pitches, levels = [], [], []
        for case, (terminal, gain, peak, rms, digest) in enumerate(json.loads(raw)):
            request, setting = self.manual.request(12 if case < 2 else 0, -12, 5 if case%2 else 8)
            route.extend([abs(self.wheels.route(layout, request)[0]-terminal), abs(setting-gain)])
            key = WheelContact(request, 0, 96000, setting)
            signal = self.wheels.mix(layout, (key,), 96000, 48000, leakage=0.)[48000:, 0].imag
            pitches.append(abs(abs(np.fft.rfft(signal)).argmax()/peak-1))
            measured = np.sqrt(np.mean(signal**2))
            if case%2:
                levels.append(abs(measured/full-rms/reference))
            else:
                full, reference = measured, rms
        return dict(routing=max(route), level=max(levels), pitch=max(pitches),
                    unfolded=abs(32.70319566/peak-1))
