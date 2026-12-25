"""Observe wind attack ingredients under controlled pressure and velocity inputs."""
import numpy as np

from submediant.component_model import require
from submediant.wind_acoustics import JetAperture, JetQuadrature, ReedSolver


OBSERVATIONS = {
    "reed_increment": ("growth_per_s", "slope_error", "flow_error"),
    "edge_return": ("incident_ppm", "through_ppm", "bypass_ppm"),
    "velocity_windows": ("rms_error", "shifted_min_error", "blind_advantage", "frames"),
    "velocity_phase": ("amplitude_error", "direction_error", "rms_error", "frames", "naive_error"),
    "velocity_mix": ("dry_units", "separate_units", "combined_units", "cross_units", "power_error"),
}


class AttackActions:
    def __init__(self, reed: ReedSolver, quadrature: JetQuadrature):
        self.reed = reed
        self.quadrature = quadrature

    def reed_increment(self, *, pressure_pa: float, closure_pa: float, area_m2: float,
                       step_pa: float, loss_per_s: float):
        # Normalize volume flow against an unobstructed jet at the closure pressure.
        scale = area_m2 * np.sqrt(2 * closure_pa / 1.2)

        def flow(drop):
            return self.reed.flow(area_m2 * (1 - drop / closure_pa), drop) / scale

        b = pressure_pa / closure_pa
        slope = (flow(pressure_pa + step_pa) - flow(pressure_pa - step_pa)) / (2 * step_pa / closure_pa)
        return dict(growth_per_s=(-120 * slope - loss_per_s) / 2,
                    slope_error=abs(slope - (1 - 3*b) / (2*np.sqrt(b))),
                    flow_error=abs(flow(pressure_pa) - (1 - b)*np.sqrt(b)))

    def edge_return(self, *, scale: float, breath: float, reflection: float):
        aperture = JetAperture(scale)
        incident = aperture.transfer(breath)
        reflected = reflection * incident
        return dict(incident_ppm=round(1e6 * incident),
                    through_ppm=round(1e6 * aperture.transfer(reflected)/incident),
                    bypass_ppm=round(1e6 * reflected/incident))

    def _measure(self, velocity, rate_hz, frequency_hz, block_frames):
        blocks = (velocity[i:i+block_frames] for i in range(0, len(velocity), block_frames))
        moments = self.quadrature.measure(blocks, rate_hz, frequency_hz)
        require(moments.frames == len(velocity) and moments.rms_m_s >= 0. and
                np.isfinite([moments.rms_m_s, moments.cosine_m_s, moments.sine_m_s]).all(),
                "Invalid velocity window")
        return moments

    def velocity_windows(self, *, seeds: list, rate_hz: int, frequency_hz: float,
                         window_frames: int, count: int, block_frames: int):
        require(len(set(seeds)) == len(seeds) >= 3, "Expected distinct excitations")
        traces = np.array([np.random.default_rng(seed).standard_normal((count, window_frames))
                           for seed in seeds])
        target = np.sqrt(np.mean(traces**2, axis=2))
        observed = np.array([[self._measure(v, rate_hz, frequency_hz, block_frames).rms_m_s
                              for v in trace] for trace in traces])
        error = np.max(abs(observed-target), axis=1)
        blind = np.max(abs(observed.mean(axis=0)-target), axis=1)
        shifted = np.max(abs(np.roll(observed, 1, axis=0)-target), axis=1)
        return dict(rms_error=max(error), shifted_min_error=min(shifted),
                    blind_advantage=sum(blind-error), frames=count*window_frames)

    def velocity_phase(self, *, seed: int, rate_hz: int, frequency_hz: float,
                       frames: int, block_frames: int, polarity: int):
        velocity = polarity * np.random.default_rng(seed).standard_normal(frames)
        angle = 2*np.pi*frequency_hz*np.arange(frames)/rate_hz
        basis = np.column_stack((np.cos(angle), np.sin(angle)))
        expected = np.linalg.lstsq(basis, velocity, rcond=None)[0]
        rms = np.linalg.norm(velocity) / np.sqrt(frames)
        fitted = self._measure(velocity, rate_hz, frequency_hz, block_frames)
        coeff = np.array([fitted.cosine_m_s, fitted.sine_m_s])
        naive = 2 * basis.T @ velocity / frames
        return dict(amplitude_error=abs(np.linalg.norm(coeff)-np.linalg.norm(expected)),
                    direction_error=max(abs(coeff/fitted.rms_m_s-expected/rms)),
                    rms_error=abs(fitted.rms_m_s-rms), frames=fitted.frames,
                    naive_error=max(abs(naive-expected)))

    def velocity_mix(self, *, seed: int, rate_hz: int, frequency_hz: float,
                     frames: int, dry_rms: float, noise_rms: float, correlation: float):
        # Generate a prescribed interference angle between unit-RMS velocity vectors.
        a, b = np.random.default_rng(seed).standard_normal((2, frames))
        b -= a * (a @ b) / (a @ a)
        a, b = (x / np.sqrt(np.mean(x*x)) for x in (a, b))
        dry = dry_rms * a
        noise = noise_rms * (correlation * a + np.sqrt(1-correlation**2) * b)

        def power(x):
            return self._measure(x, rate_hz, frequency_hz, frames).rms_m_s**2

        base = power(dry)
        separate = base + power(noise)
        wet = power(dry + noise)
        cross = 2 * np.mean(dry*noise)
        return dict(dry_units=round(1e6*base), separate_units=round(1e6*separate),
                    combined_units=round(1e6*wet), cross_units=round(1e6*(wet-separate)),
                    power_error=abs(wet-separate-cross))
