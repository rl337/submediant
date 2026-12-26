"""Scalar pipe returns and jet response on an integral sample clock."""
from dataclasses import dataclass
from math import isfinite, sqrt
from random import Random

import numpy as np
from pyiv import Config

from .component_model import require
from .wind_acoustics import JetAperture


@dataclass(frozen=True)
class JetPath:
    aperture: JetAperture
    allpass: float | None = None

    def __post_init__(self):
        require(isinstance(self.aperture, JetAperture) and
                (self.allpass is None or abs(self.allpass) < 1), "Invalid jet path")


class PressureLine:
    """A returning wave with signed reflection and optional phase dispersion."""
    def noise(self, seed: int, amplitude: float, frames: int, width: int):
        require(type(seed) is int and isfinite(amplitude) and amplitude >= 0 and
                type(frames) is int and frames > 0 and type(width) is int and width > 0,
                "Invalid noise stream")
        rng = Random(seed)
        for start in range(0, frames, width):
            yield tuple(amplitude*(2*rng.random()-1) for _ in range(min(width, frames-start)))

    def restore(self, *, aperture: dict, allpass: float | None) -> JetPath:
        return JetPath(JetAperture(**aperture), allpass)

    def jet_response(self, drive, jet_frames: int, bore_frames: int, reflection: float,
                     path: JetPath, *, through: bool):
        """Delay the excitation and either pass the reflection through the jet or bypass it."""
        require(type(jet_frames) is int and jet_frames > 0 and type(bore_frames) is int
                and bore_frames > 0 and len(drive) > jet_frames, "Invalid transit times")
        delayed = [0.]*jet_frames + list(drive[:-jet_frames])
        if through:
            yield from self.response([delayed], bore_frames+jet_frames, reflection, path=path)
        else:
            launch = map(path.aperture.transfer, delayed)
            yield from self.response([launch], bore_frames, reflection)

    def membrane(self, drive, delay: int, reflection: float, stiffness: float, damping: float,
                 radiation: float, coupling: float):
        """Load a delay line with a unit-mass mode in normalized time steps.

        Return pairs of internal pressure and radiated output. Only coupling
        returns the previous velocity to the pressure update.
        """
        require(type(delay) is int and delay > 0 and all(isfinite(x) for x in
                (reflection, stiffness, damping, radiation, coupling)) and stiffness >= 0
                and damping >= 0, "Invalid membrane")
        position = velocity = 0.
        line = [0.]*delay
        for i, force in enumerate(drive):
            pressure = force+reflection*line[i % delay]-coupling*velocity
            line[i % delay] = pressure
            velocity += pressure-stiffness*position-damping*velocity
            position += velocity
            output = pressure+radiation*velocity
            require(isfinite(output), "Nonfinite membrane response")
            yield pressure, output

    def response(self, blocks, delay: int, reflection: float, *, path: JetPath | None = None,
                 ramp_frames: int = 0):
        """Process a continuous input in blocks. Only the return traverses the allpass."""
        require(type(delay) is int and delay > 0 and isfinite(reflection)
                and type(ramp_frames) is int and ramp_frames >= 0, "Invalid pressure line")
        history = [0.]*delay
        prior = filtered = 0.
        coefficient = path.allpass if path else None
        frame = 0
        for block in blocks:
            for sample in block:
                index = frame % delay
                wave = reflection*history[index]
                if coefficient is not None:
                    prior, filtered = wave, prior+coefficient*(wave-filtered)
                    wave = filtered
                drive = float(sample)+wave
                if frame < ramp_frames:
                    drive *= frame/ramp_frames
                out = path.aperture.transfer(drive) if path else drive
                require(isfinite(out), "Nonfinite pipe pressure")
                history[index] = out
                frame += 1
                yield out


class WindMode:
    """Linearized pressure and quadrature coupled to an inward reed or an outward lip."""
    def traces(self, fractions, seed_pa: float, rate: int, frames: int, bore_hz: float,
               loss_per_s: float, coupling: float, *, lip_hz: float = 0., damping: float = 0.):
        b = np.asarray(fractions, dtype=float)
        require(b.ndim == 1 and b.size and np.all((0 < b) & (b < 1)) and
                type(rate) is int and type(frames) is int and frames > 0 and
                all(isfinite(x) for x in (seed_pa, bore_hz, loss_per_s, coupling, lip_hz, damping))
                and 0 < bore_hz < rate/2 and 0 <= lip_hz < rate/2 and min(loss_per_s, damping) >= 0,
                "Invalid operating points")
        dim = 4 if lip_hz else 2
        system = np.zeros((len(b), dim, dim))
        system[:, 0, 0] = -loss_per_s
        system[:, 0, 1] = 2*np.pi*bore_hz
        system[:, 1, 0] = -2*np.pi*bore_hz
        if lip_hz:
            omega = 2*np.pi*lip_hz
            system[:, 0, 2] = coupling*b
            system[:, 2, 3] = 1.
            system[:, 3, 0] = system[:, 3, 2] = -omega**2
            system[:, 3, 3] = -2*damping*omega
        else:
            system[:, 0, 0] += coupling*(np.sqrt(b)-(1-b)/(2*np.sqrt(b)))
        # Evaluate the fourth-order update once per constant operating point.
        identity = np.eye(dim)
        step = identity
        for k in range(4, 0, -1):
            step = identity + (system @ step)/(k*rate)
        state = np.zeros((len(b), dim, 1))
        state[:, 0, 0] = seed_pa
        pressure = np.empty((frames, len(b)))
        for row in pressure:
            row[:] = state[:, 0, 0]
            state = step @ state
        require(np.isfinite(pressure).all(), "Unbounded pressure")
        return pressure


class WindRegister:
    """Classify one stationary window at a known fundamental period."""
    def classify(self, samples, period: int, floor: float, threshold: float) -> str:
        signal = np.asarray(samples, dtype=float)
        require(signal.ndim == 1 and np.isfinite(signal).all() and type(period) is int
                and 3 <= period < len(signal) and isfinite(floor) and floor > 0
                and 0 < threshold <= 1, "Invalid register window")
        if np.mean(signal**2) < floor**2:
            return "quiet"

        def periodic(lag):
            a, b = signal[:-lag], signal[lag:]
            norm = sqrt(float((a @ a)*(b @ b)))
            return norm > 0 and float(a @ b)/norm >= threshold

        if not periodic(period):
            return "unstable"
        for factor, name in ((3, "twelfth"), (2, "octave")):
            if periodic(period//factor):
                return name
        return "intended"


class WindExcitationConfig(Config):
    def get_wind_mode_class(self): return WindMode
    def get_pressure_line_class(self): return PressureLine
    def get_wind_register_class(self): return WindRegister

    def configure(self):
        super().configure()
        self.register(WindMode, self.get_wind_mode_class(), singleton=True)
        self.register(PressureLine, self.get_pressure_line_class(), singleton=True)
        self.register(WindRegister, self.get_wind_register_class(), singleton=True)
