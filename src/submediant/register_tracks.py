"""Finite-window wind register measurements."""
from dataclasses import dataclass
from math import exp, log2, pi, sqrt

import numpy as np
from pyiv import Config
from scipy.signal import fftconvolve, lfilter

from .component_model import integer, number, require
from .vent_response import RegisterPipe


@dataclass(frozen=True)
class RegisterReading:
    first_hz: float
    last_hz: float
    minimum_db: float
    change_db: float
    state: str


class RegisterMeter:
    """Check two disjoint settled windows against the attack under an ongoing drive."""

    def periodic(self, samples, rate: int, window: int, *, band, minimum=.95,
                 drift_cents=100.) -> bool:
        """Confirm the strongest peak against the first repeating period in both windows."""
        require(0 < minimum <= 1, 'Invalid repetition threshold')
        reading = self.read(samples, rate, window, band=band, drift_cents=drift_cents)
        if reading.state != 'sustained':
            return False
        low, high = band
        start, end = int(np.ceil(rate/high)), int(rate/low)
        require(start <= end and end+1 <= window//2, 'Insufficient period support')
        for block in np.asarray(samples, float)[-2*window:].reshape(2, window):
            x = block-block.mean()
            energy = np.r_[0., np.cumsum(x*x)]
            lag = np.arange(start-1, end+2)
            norm = np.sqrt(energy[window-lag]*(energy[-1]-energy[lag]))
            if np.any(norm <= 0):
                return False
            ac = fftconvolve(x, x[::-1])[window-1+lag]/norm
            peaks = np.flatnonzero((ac[1:-1] >= minimum) & (ac[1:-1] > ac[:-2])
                                   & (ac[1:-1] > ac[2:]))
            if not peaks.size or abs(1200*log2(rate/(start+peaks[0])/reading.last_hz)) > drift_cents:
                return False
        return True

    def read(self, samples, rate: int, window: int, *, band=(20., 300.),
             floor_db=-40., tolerance_db=3., drift_cents=100.) -> RegisterReading:
        integer(rate, 8000, 384000, 'sample rate')
        x = np.asarray(samples, dtype=float)
        integer(window, 32, x.size//3, 'analysis length')
        low, high = band
        require(x.ndim == 1 and np.isfinite(x).all() and 0 < low < high < rate/2
                and floor_db < 0 and tolerance_db >= 0 and drift_cents >= 0,
                'Invalid register measurement')
        blocks = np.stack((x[:window], x[-2*window:-window], x[-window:]))
        blocks -= blocks.mean(axis=1, keepdims=True)
        rms = np.sqrt((blocks**2).mean(axis=1))
        require(rms[0] > 0 and np.isfinite(rms).all(), 'No reference level')
        levels = 20*np.log10(np.maximum(rms[1:]/rms[0], 1e-15))
        change = levels[1]-levels[0]
        n = max(65536, window)
        start = int(np.ceil(low*n/rate))
        stop = int(high*n/rate)+1
        require(start < stop, 'No bins in band')
        power = abs(np.fft.rfft(blocks[1:]*np.hanning(window), n))
        frequency = (start+power[:, start:stop].argmax(axis=1))*rate/n
        frequency[rms[1:] == 0] = 0.
        first, last = map(float, frequency)
        if min(levels) < floor_db or change < -tolerance_db or min(first, last) == 0:
            state = 'decay'
        elif change > tolerance_db or abs(1200*log2(last/first)) > drift_cents:
            state = 'unsettled'
        else:
            state = 'sustained'
        return RegisterReading(first, last, float(min(levels)), float(change), state)


@dataclass(frozen=True)
class VentGuide:
    """Uniform section grid with a fractional-delay, one-pole bell termination."""
    pipe: RegisterPipe
    rate: int
    opening: float
    bell_gain: float
    bell_pole: float
    dispersion_hz: float = 150.
    loss_hz: float = 250.

    def __post_init__(self):
        integer(self.rate, 16000, 192000, 'guide sample rate')
        number(self.opening, 0., 1., 'vent opening')
        number(self.bell_gain, 0., 1., 'bell gain')
        number(self.bell_pole, 0., .9999, 'bell pole')
        for hz in (self.dispersion_hz, self.loss_hz):
            number(hz, 1., self.rate/2, 'wall reference')


class VentTransfer:
    """Eliminate the vent junction to obtain incident-to-return and bell transfers."""
    speed = 331.45*sqrt(1.+20/273.15)
    density = 1.2929*273.15/293.15
    boundary = sqrt(1.708e-5*1.058/density)*(1+.4017/sqrt(.708))

    def response(self, guide: VentGuide, hz, *, disperse=True):
        f = np.asarray(hz, dtype=float)
        rate, shape = guide.rate, guide.pipe
        require(f.ndim == 1 and f.size and np.all((0 <= f) & (f <= rate/2)),
                'Frequency outside grid')
        q = np.exp(-2j*pi*f/rate)
        cell = self.speed/rate
        count = round(shape.length_m/cell)
        # The branch is connected after the cell containing the rounded coordinate.
        near = min(count-1, max(2, round(shape.position_m/cell)+1))
        loss = exp(-self.boundary*sqrt(pi*guide.loss_hz)/(rate*shape.radius_m))
        lag = self.boundary/(2*shape.radius_m*sqrt(pi*guide.dispersion_hz)) if disperse else 0.
        step = q*loss/(1.+lag*(1.-q))

        extension = max(0., 1.2266*shape.radius_m/cell-1.)
        fraction = extension % 1.
        delay = q**int(extension)*(1.+fraction*(q-1.))
        end = -guide.bell_gain*delay*(1-guide.bell_pole)/(1.-guide.bell_pole*q)

        vent = 1.
        if guide.opening:
            cutoff = self.speed*guide.opening*(shape.hole_m/shape.radius_m)**2
            pole = exp(-cutoff/(2*rate*(shape.chimney_m+1.5*shape.hole_m)))
            vent = pole*(1.-q)/(1.-pole*q)
        load = step**(2*(count-near))*end
        pressure = vent/(1.-(vent-1.)*load)
        returned = step**(2*near)*(vent-1.+vent*load*pressure)
        radiated = step**count*(1.+end)*pressure
        return returned, radiated


class GuideBreath:
    """Drive a fixed passive guide by causal convolution and an outward spring valve."""
    def __init__(self, transfer: VentTransfer):
        self.transfer = transfer

    def _opening_scale(self, impedance, gap):
        # Rest slit 12 mm wide by 0.3 mm high. Preserve the original order.
        return impedance*.012*.0003*gap

    def _flow_pressure(self, delta, impedance, gap):
        """Pressure contribution from signed flow at the current relative gap."""
        scale = self._opening_scale(impedance, gap)
        density = self.transfer.density
        return 2*scale*delta/(scale+sqrt(scale**2+2*density*abs(delta))) if scale else 0.

    def blow(self, guide: VentGuide, pressure_pa: float, lip_hz: float, frames: int):
        integer(frames, 1, 480000, 'breath duration')
        number(lip_hz, 20., 500., 'lip frequency')
        return self.follow(guide, pressure_pa, np.full(frames, lip_hz, dtype=float))

    def follow(self, guide: VentGuide, pressure_pa: float, tuning_hz):
        """Follow one tuning per frame without resetting lip or propagation history."""
        number(pressure_pa, 0., 15000., 'supply pressure')
        tuning = np.asarray(tuning_hz, dtype=float)
        require(tuning.ndim == 1 and 1 <= tuning.size <= 480000 and
                np.all((tuning >= 20.) & (tuning <= 500.)), 'Invalid lip trajectory')
        frames = len(tuning)
        rate = guide.rate
        # Increase frequency resolution until folding from previous periods is negligible.
        count = 1 << (2*frames-1).bit_length()
        while True:
            frequency = np.linspace(0., rate/2, count//2+1)
            response = self.transfer.response(guide, frequency)
            impulse = np.fft.irfft(response, axis=1)
            if np.max(abs(impulse[:, count//2:])) < 1e-14:
                break
            require(count < 1 << 20, 'Unresolved bore tail')
            count *= 2
        back, bell = impulse[:, :frames]
        # Choose the shortest measured propagation path as a safe leaf size.
        nonzero = np.flatnonzero(abs(back) > 1e-14)
        leaf = int(nonzero[0]) if nonzero.size else frames
        require(leaf > 0, 'Instantaneous feedback')
        back[:leaf] = 0.
        incident = np.zeros(frames)
        returned = np.zeros(frames)
        velocity = offset = 0.
        steps = 2*pi*tuning/rate
        density = self.transfer.density
        impedance = density*self.transfer.speed/(pi*guide.pipe.radius_m**2)

        def evolve(start, end):
            nonlocal velocity, offset
            size = end-start
            if size > leaf:
                # Apply each causal interaction exactly once across its partition.
                mid = (start+end)//2
                evolve(start, mid)
                echoes = fftconvolve(incident[start:mid], back[:size])
                returned[mid:end] += echoes[mid-start:size]
                evolve(mid, end)
                return
            for i in range(start, end):
                delta = pressure_pa-2*returned[i]
                flow_pa = self._flow_pressure(delta, impedance, 1+offset)
                step = steps[i]
                velocity += step*((delta-flow_pa)/12000-offset-velocity/15)
                offset += step*velocity
                if offset < -1. or offset > 2.:
                    offset, velocity = min(2., max(-1., offset)), 0.
                incident[i] = returned[i]+flow_pa

        evolve(0, frames)
        radiation = fftconvolve(incident, bell)[:frames]
        return lfilter([1., -1.], [1., -.995], radiation)


class RegisterTracksConfig(Config):
    def get_guide_breath_class(self): return GuideBreath
    def get_vent_transfer_class(self): return VentTransfer
    def get_register_meter_class(self): return RegisterMeter

    def configure(self):
        super().configure()
        self.register(GuideBreath, self.get_guide_breath_class(), singleton=True)
        self.register(VentTransfer, self.get_vent_transfer_class(), singleton=True)
        self.register(RegisterMeter, self.get_register_meter_class(), singleton=True)
