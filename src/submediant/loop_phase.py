"""Isolated loop, pickup, grid and distributed spring models.

See the Luthier2 loop phase study for STK, GayageumSynth and Yaybahar.
"""
from math import acos, atan2, cos, isfinite, pi, sin, sqrt, tau

import numpy as np
from pyiv import Config
from scipy.optimize import brentq

from .component_model import integer, require


class LoopTuning:
    """Ideal propagation plus optional one-pole allpass and two-point loss."""

    def modes(self, period: float, count: int, pole: float, mix: float, correct: bool):
        """Return cycles per sample. Zero pole bypasses the dispersion stage."""
        integer(count, 1, 1024, 'mode count')
        require(0 <= pole < 1 and 0 <= mix <= .5 and 2*count < period < np.inf,
                'Invalid loop phase settings')

        def lag(angle):
            rotation = 2*atan2((1+pole)*sin(angle/2), (1-pole)*cos(angle/2)) if pole else 0.
            return rotation+atan2(mix*sin(angle), 1-mix+mix*cos(angle))

        delay = period-lag(tau/period)*period/tau if correct else period
        require(delay > 2*count, 'Unresolved mode after compensation')
        return np.array([brentq(lambda w: delay*w+lag(w)-tau*n, 0, pi)/tau
                         for n in range(1, count+1)])

    def decay_gain(self, period: int, rate: float, t60_s: float, return_gain: float):
        """Round-trip correction at the fundamental of a half-tap cubic loop.

        The half-sample cubic delay and adjacent-tap mean make one
        full sample of phase delay. Evaluate their total magnitude.
        """
        integer(period, 4, 1000000, 'string period')
        require(0 < rate < np.inf and 0 < t60_s < np.inf and 0 < return_gain <= 1,
                'Invalid decay clock or feedback')
        angle = pi/period
        cubic = (9*cos(angle)-cos(3*angle))/8
        gain = .001**(period/(rate*t60_s))/(return_gain*cubic*cos(angle))
        require(0 < gain <= 1, 'Target requires active gain')
        return gain


class WaveObservation:
    """Directional fixed-end echoes and differential pickup on sampled motion."""

    def echoes(self, motion, period: int, bridge_ticks: int):
        integer(period, 2, 1000000, 'return period')
        integer(bridge_ticks, 1, period-1, 'bridge path')
        samples = np.asarray(motion, float)
        require(samples.ndim == 1 and samples.size and np.isfinite(samples).all(),
                'Expected finite incident motion')
        result = np.zeros((2, samples.size+period))
        for path, lag in zip(result, (bridge_ticks, period-bridge_ticks)):
            path[lag:lag+samples.size] = -samples
        return result

    def pickup(self, motion, gap: int):
        samples = np.asarray(motion, float)
        require(samples.ndim == 1 and np.isfinite(samples).all(), 'Invalid pickup signal')
        integer(gap, 1, samples.size-1, 'pickup spacing')
        return samples[gap:]-samples[:-gap]

    def mesh_angle(self, nx: int, ny: int, horizontal: int, vertical: int):
        """Rectangular equal-spacing junction grid at the 2-D stability limit."""
        for extent, mode in ((nx, horizontal), (ny, vertical)):
            integer(extent, 2, 100000, 'mesh intervals')
            integer(mode, 1, extent-1, 'mesh mode')
        return acos(.5*(cos(pi*horizontal/nx)+cos(pi*vertical/ny)))


class SpringPath:
    """Unit masses joined by stretch and bending springs with two resonant ends."""

    def propagate(self, rates, stretch: float, bending: float, donor_hz: float,
                  receiver_hz: float, speed: float, rate: float, frames: int,
                  coupled: bool):
        """Return both end velocities and energy. Overlay suppresses donor loading."""
        damping = np.asarray(rates, float)
        integer(frames, 1, 1000000, 'frames')
        require(damping.ndim == 1 and damping.size >= 3 and np.isfinite(damping).all()
                and (damping >= 0).all() and 0 < stretch < np.inf and 0 <= bending < np.inf
                and 0 < donor_hz < np.inf and 0 < receiver_hz < np.inf
                and isfinite(speed) and 0 < rate < np.inf, 'Invalid spring path')
        ends = (tau*np.array([donor_hz, receiver_hz]))**2
        step = .5/rate
        require(step*(sqrt(4*stretch+16*bending+max(ends))+max(damping)) < 1,
                'Refine spring clock')

        def flow(state):
            x, v = state
            force = -damping*v
            difference = stretch*np.diff(x)
            force[:-1] += difference
            force[1:] -= difference
            curve = bending*np.diff(x, 2)
            force[:-2] -= curve
            force[1:-1] += 2*curve
            force[2:] -= curve
            if not coupled:
                force[0] = -damping[0]*v[0]
            force[0] -= ends[0]*x[0]
            force[-1] -= ends[1]*x[-1]
            return np.array([v, force])

        state = np.zeros((2, damping.size))
        state[1, 0] = speed
        ports, energy = np.empty((2, frames)), np.empty(frames)
        for i in range(frames):
            x, v = state
            ports[:, i] = v[0], v[-1]
            energy[i] = .5*(v@v+ends@(x[[0, -1]]**2)+stretch*sum(np.diff(x)**2)
                              +bending*sum(np.diff(x, 2)**2))
            for _ in range(2):
                a = flow(state)
                b = flow(state+step*a/2)
                c = flow(state+step*b/2)
                d = flow(state+step*c)
                state += step*(a+2*b+2*c+d)/6
        return ports, energy


class LoopPhaseConfig(Config):
    def get_loop_tuning_class(self): return LoopTuning
    def get_wave_observation_class(self): return WaveObservation
    def get_spring_path_class(self): return SpringPath

    def configure(self):
        super().configure()
        self.register(LoopTuning, self.get_loop_tuning_class(), singleton=True)
        self.register(WaveObservation, self.get_wave_observation_class(), singleton=True)
        self.register(SpringPath, self.get_spring_path_class(), singleton=True)
