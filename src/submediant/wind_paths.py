"""Sustained modal motion, directional reed banks and delayed pressure returns.

Reduced models motivated by PMS and Pajupilli. See the wind paths study.
"""
from math import isfinite, pi

import numpy as np

from .air_supply import FreeReed, SupplyConfig, TonguePair, WindChest, WindSupply
from .component_model import integer, require


class SustainedMode:
    """One rotating mode with a first-order amplitude response to steady drive."""

    def follow(self, initial: complex, frequency_hz, target, relaxation_s: float,
               rate_hz: int, *, reset: bool = False):
        """Return right-edge states. A reset starts at zero amplitude and phase."""
        integer(rate_hz, 1, 768000, 'modal rate')
        f, levels = np.asarray(frequency_hz, float), np.asarray(target, float)
        require(f.ndim == 1 and f.size and levels.shape == f.shape
                and ((0 < f) & (f < rate_hz/2)).all() and np.isfinite(initial)
                and ((0 <= levels) & np.isfinite(levels)).all()
                and 0 < relaxation_s < np.inf, 'Invalid sustained motion')
        start = 0j if reset else initial
        amplitude = abs(start)
        envelope = np.empty_like(levels)
        fraction = -np.expm1(-1/(rate_hz*relaxation_s))
        for i, level in enumerate(levels):
            amplitude += fraction*(level-amplitude)
            envelope[i] = amplitude
        return envelope*np.exp(1j*(np.angle(start)+2*pi*np.cumsum(f)/rate_hz))


class ReedBank:
    """Quasistatic modes under signed differential pressure, one row per tick."""

    def __init__(self, reed: FreeReed, wind: WindSupply):
        self.reed, self.wind = reed, wind

    def sweep(self, ranks: tuple[TonguePair, ...], pressure_pa):
        p = np.asarray(pressure_pa, float)
        require(ranks and p.ndim == 1 and p.size and np.isfinite(p).all(), 'Invalid rank sweep')
        # At equilibrium each dry tongue decays. Keep direction discontinuity
        # explicit with a zero-motion marker instead of solving at zero flow.
        return np.array([[self.reed.mode(pair, value, 1.) if value else (0., 0.)
                          for pair in ranks] for value in p])

    def loaded(self, ranks: tuple[TonguePair, ...], chest: WindChest, direction: int,
               demand_m3_s, interval_s: float, *, shared: bool):
        require(direction in (-1, 1), 'Expected push or pull')
        deviation, _ = self.wind.trace(chest, demand_m3_s, interval_s, 2, shared=shared)
        pressure = direction*(chest.nominal_pa+deviation)
        return pressure, self.sweep(ranks, pressure)


class PressureReturn:
    """Linear pressure echoes with distinct drive and observation controls."""

    def propagate(self, paths: tuple[tuple[int, float], ...], drive, expression):
        force, gain = np.asarray(drive, float), np.asarray(expression, float)
        require(force.ndim == 1 and force.size and gain.shape == force.shape
                and np.isfinite(force).all() and np.isfinite(gain).all(),
                'Invalid pressure or expression')
        require(all(type(delay) is int and delay > 0 and isfinite(weight)
                    for delay, weight in paths) and sum(abs(w) for _, w in paths) < 1,
                'Expected strictly contractive delayed pressure paths')
        pressure = force.copy()
        for frame in range(len(force)):
            for delay, weight in paths:
                if frame >= delay:
                    pressure[frame] += weight*pressure[frame-delay]
        return pressure, pressure*gain


class WindPathConfig(SupplyConfig):
    def get_sustained_mode_class(self): return SustainedMode
    def get_reed_bank_class(self): return ReedBank
    def get_pressure_return_class(self): return PressureReturn

    def configure(self):
        super().configure()
        self.register(SustainedMode, self.get_sustained_mode_class(), singleton=True)
        self.register(ReedBank, self.get_reed_bank_class(), singleton=True)
        self.register(PressureReturn, self.get_pressure_return_class(), singleton=True)
