"""Pipe wind, stepped resonators and manual contacts. See the pipe ranks study."""
from math import atan2, cos, isfinite, pi, sin, tau

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import integer, require


class PipeAttack:
    """One-pole wind lag, linear pitch sensitivity and a turbulent pressure band."""

    def response(self, feed, noise, rate: int, lag_s: float, start: float,
                 pitch_hz: float, deficit: float):
        integer(rate, 1, 768000, 'wind sample rate')
        supply, source = np.asarray(feed, float), np.asarray(noise, float)
        require(supply.ndim == 1 and len(supply) > 1 and source.shape == supply.shape
                and np.isfinite(source).all() and ((0 <= supply) & (supply <= 1)).all()
                and 0 < lag_s < np.inf and 0 < start < 1 and 0 < pitch_hz < rate/2
                and 0 < deficit < 1, 'Invalid normalized pipe attack')
        # Exact first-order hold from rest. Ramp bends may lie between samples.
        step = 1/(lag_s*rate)
        mix = -np.expm1(-step)
        p = np.zeros_like(supply)
        for i, slope in enumerate(np.diff(supply)):
            p[i+1] = p[i]+mix*(supply[i]-p[i])+(1-mix/step)*slope
        hiss = source*np.sqrt(np.maximum(p-start, 0))*np.maximum(1-p, 0)
        return hiss, pitch_hz*(1-deficit*(1-p))


class ChimneyModes:
    """Lossless modes below the open chimney's first half-wave."""

    def matched(self, speed: float, target: float, chimney_m: float, area_ratio: float,
                count: int):
        integer(count, 1, 256, 'mode count')
        require(all(isfinite(x) and x > 0 for x in (speed, target, chimney_m))
                and 0 <= area_ratio <= 1 and target < speed/(4*chimney_m),
                'Invalid pipe tuning')

        def correction(k):
            return atan2(area_ratio*cos(k*chimney_m), sin(k*chimney_m))

        k0 = tau*target/speed
        length = (pi/2+correction(k0))/k0
        limit = pi/chimney_m
        require((count-.5)*pi < length*limit-correction(limit),
                'Requested modes above chimney limit')
        roots = [brentq(lambda k: k*length-correction(k)-(n+.5)*pi, 0., limit)
                 for n in range(count)]
        return length, np.array(roots)*speed/tau


class FlowKinematics:
    def lip_flow(self, through, swept_m3, rate: int):
        """Signed volume flow, with displacement sampled at interval boundaries."""
        integer(rate, 1, 768000, 'flow clock')
        flow, swept = np.asarray(through, float), np.asarray(swept_m3, float)
        require(flow.ndim == 1 and flow.size and swept.shape == (flow.size+1,)
                and np.isfinite(flow).all() and np.isfinite(swept).all(),
                'Misaligned lip motion')
        return flow+rate*np.diff(swept)

    def period_spread(self, epochs_s):
        periods = np.diff(np.asarray(epochs_s, float))
        require(periods.ndim == 1 and periods.size >= 2 and np.isfinite(periods).all()
                and min(periods) > 0, 'Expected increasing cycle boundaries')
        return float(periods.std()/periods.mean())


class ManualRouting:
    """Ideal manual using a linear nine-position bus, before taper or crosstalk."""

    def request(self, key: int, offset: int, position: int):
        integer(key, 0, 60, 'manual key')
        integer(offset, -12, 36, 'manual offset')
        integer(position, 0, 8, 'drawbar')
        return 13+key+offset, position/8


class PipeRankConfig(Config):
    def get_pipe_attack_class(self): return PipeAttack
    def get_chimney_modes_class(self): return ChimneyModes
    def get_flow_kinematics_class(self): return FlowKinematics
    def get_manual_routing_class(self): return ManualRouting

    def configure(self):
        super().configure()
        self.register(PipeAttack, self.get_pipe_attack_class(), singleton=True)
        self.register(ChimneyModes, self.get_chimney_modes_class(), singleton=True)
        self.register(FlowKinematics, self.get_flow_kinematics_class(), singleton=True)
        self.register(ManualRouting, self.get_manual_routing_class(), singleton=True)
