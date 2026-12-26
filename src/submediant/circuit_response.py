"""Series capacitor waves, measured linear circuits and reversible tap sweeps."""
from dataclasses import dataclass
from math import floor, fsum, isfinite
from typing import Sequence

import numpy as np
from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class SeriesLoad:
    resistors_ohm: tuple[float, ...]
    capacitance_f: float

    def __post_init__(self):
        require(isinstance(self.resistors_ohm, tuple) and self.resistors_ohm and
                all(isfinite(x) and x > 0 for x in (*self.resistors_ohm, self.capacitance_f)),
                'Expected positive series components')


@dataclass(frozen=True)
class CapacitorReading:
    resistance_ohm: float
    impedance_ohm: float
    incident_v: float
    reflected_v: float
    energy_j: float


class SeriesCircuit:
    """One capacitor in series with resistors. Carry the incident wave across edits."""

    def update(self, load: SeriesLoad, edits: Sequence[tuple[int | None, float]]) -> SeriesLoad:
        """Atomically change resistor slots in ohms or the capacitor (None) in farads."""
        resistors, capacitance = list(load.resistors_ohm), load.capacitance_f
        seen = set()
        for slot, value in edits:
            require(slot not in seen, 'Repeated component edit')
            seen.add(slot)
            if slot is None:
                capacitance = value
            else:
                require(type(slot) is int and 0 <= slot < len(resistors), 'Invalid resistor slot')
                resistors[slot] = value
        return SeriesLoad(tuple(resistors), capacitance)

    def step(self, load: SeriesLoad, rate_hz: float, drive_v: float,
             previous_v: float) -> CapacitorReading:
        require(rate_hz > 0 and all(map(isfinite, (rate_hz, drive_v, previous_v))),
                'Invalid circuit drive')
        resistance = fsum(load.resistors_ohm)
        port = 1/(2*rate_hz*load.capacitance_f)
        current = (drive_v-previous_v)/(resistance+port)
        voltage = previous_v+port*current
        return CapacitorReading(resistance, resistance+port, 2*voltage-previous_v,
                                previous_v, .5*load.capacitance_f*voltage**2)


class TapScanner:
    """Linear tap weights for a reflected sweep with one tap of phase offset."""

    def weights(self, taps: int, turns: float) -> np.ndarray:
        require(type(taps) is int and taps >= 2 and isfinite(turns), 'Invalid tap sweep')
        span = taps-1
        weights = np.zeros((2, taps))
        for channel, phase in enumerate((turns, -turns)):
            distance = (phase % 1)*(2*span)-1
            position = span-abs(distance % (2*span)-span)
            lower = floor(position)
            weights[channel, lower] = 1-(position-lower)
            if lower < span:
                weights[channel, lower+1] = position-lower
        return weights


class CapacitorBank:
    """Run a linear circuit identified from one-step unit responses.

    Rows excite the input then each stored wave in turn. Columns observe the
    next waves and the same-frame output, all in volts. Start discharged.
    """

    def response(self, unit_responses: np.ndarray, drive_v: Sequence[float]) -> np.ndarray:
        basis = np.asarray(unit_responses, dtype=float)
        drive = np.asarray(drive_v, dtype=float)
        require(basis.ndim == 2 and basis.shape[0] == basis.shape[1] >= 2
                and np.isfinite(basis).all(), 'Expected finite square response table')
        require(drive.ndim == 1 and np.isfinite(drive).all(), 'Invalid drive voltages')
        readings = np.empty((len(drive), len(basis)))
        state = np.zeros(len(basis))
        for frame, voltage in enumerate(drive):
            state[0] = voltage
            readings[frame] = state @ basis
            state[1:] = readings[frame, :-1]
        require(np.isfinite(readings).all(), 'Unresolved circuit state')
        return readings


class CircuitConfig(Config):
    def get_series_circuit_class(self): return SeriesCircuit
    def get_tap_scanner_class(self): return TapScanner
    def get_capacitor_bank_class(self): return CapacitorBank

    def configure(self):
        super().configure()
        self.register(SeriesCircuit, self.get_series_circuit_class(), singleton=True)
        self.register(TapScanner, self.get_tap_scanner_class(), singleton=True)
        self.register(CapacitorBank, self.get_capacitor_bank_class(), singleton=True)
