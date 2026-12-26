"""Isolated tine mechanics, magnetic sensing and fractional loop calibration."""
from dataclasses import dataclass

import numpy as np
from pyiv import Config
from scipy.optimize import brentq, least_squares
from scipy.signal import lfilter

from .component_model import require


class TineBank:
    """Free vertical and lateral modes with a one-way forced tonebar."""
    def ring(self, rate, frames, frequencies, losses, side_share, drive):
        hz, damping = np.asarray(frequencies, float), np.asarray(losses, float)
        require(hz.shape == damping.shape == (3,) and isinstance(frames, int) and frames > 0
                and np.isfinite([rate, side_share, drive]).all()
                and np.all((0 < hz) & (hz < rate/2))
                and np.isfinite(damping).all() and np.all(damping >= 0), 'Invalid tine modes')
        poles = np.exp((2j*np.pi*hz-damping)/rate)
        ticks = np.arange(1, frames+1)
        vertical = (poles[0]**ticks).real
        lateral = side_share*(poles[1]**ticks).real
        # Drive is force per unit displacement divided by bar mass and angular frequency.
        bar = lfilter([-1j*drive*poles[2]/rate], [1., -poles[2]], vertical)
        return vertical, lateral, bar.real


@dataclass(frozen=True)
class Coil:
    gap_mm: float
    offset_mm: float
    gain_db: float = 0.


class MagneticPickup:
    """Harmonics of the negative time derivative of inverse quadratic flux."""
    def levels(self, coil: Coil, excursions_mm, count, angular_speed=1.):
        a = np.asarray(excursions_mm, float)
        require(a.ndim == 1 and a.size and np.isfinite(a).all() and np.all(a > 0)
                and np.isfinite([coil.gap_mm, coil.offset_mm, coil.gain_db, angular_speed]).all()
                and coil.gap_mm > 0 and angular_speed > 0
                and isinstance(count, int) and count > 0, 'Invalid pickup geometry or motion')
        samples = max(1024, 16*count)
        phase = 2*np.pi*np.arange(samples)/samples
        flux = 1/(1+((coil.offset_mm+a[:, None]*np.cos(phase))/coil.gap_mm)**2)
        coefficients = np.fft.rfft(flux)/samples
        magnitude = 2*abs(coefficients[:, 1:count+1])*angular_speed*np.arange(1, count+1)
        return coil.gain_db + 20*np.log10(np.maximum(magnitude, 1e-12))

    def estimate(self, excursions_mm, levels_db, initial: Coil, angular_speed=1.):
        """Fit positive geometry locally. Magnitudes cannot identify offset sign."""
        y = np.asarray(levels_db, float)
        require(y.ndim == 2 and y.shape[0] == len(excursions_mm) and min(y.shape) >= 2
                and np.isfinite(y).all() and len(set(excursions_mm)) >= 2
                and initial.gap_mm > 0 and initial.offset_mm > 0, 'Unresolved pickup fit')

        def differences(log_geometry):
            return self.levels(Coil(*np.exp(log_geometry)), excursions_mm, y.shape[1],
                               angular_speed)-y

        def residual(x):
            diff = differences(x)
            return (diff-diff.mean()).ravel()

        fit = least_squares(residual, np.log([initial.gap_mm, initial.offset_mm]))
        require(fit.success and np.linalg.matrix_rank(fit.jac) == 2, 'Pickup fit did not converge')
        return Coil(*np.exp(fit.x), -differences(fit.x).mean())


class StrikeCurve:
    """Convert normalized strike strength into calibrated peak displacement."""
    def excursions(self, strengths, full_mm, exponent):
        s = np.asarray(strengths, float)
        require(s.ndim == 1 and s.size and np.all((s > 0) & (s <= 1))
                and np.isfinite([full_mm, exponent]).all() and full_mm > 0 and exponent > 0,
                'Invalid strike calibration')
        return full_mm*s**exponent


@dataclass(frozen=True)
class TapResponse:
    delay_samples: float
    level_db: float


class FeedbackDelay:
    """Phase delays at a single frequency. Integer delay is kept unwrapped."""
    def stages(self, rate, hz, delay, pole):
        require(np.isfinite([rate, hz, delay, pole]).all() and 0 < hz < rate/2
                and delay >= 0 and 0 <= pole < 1, 'Invalid loop')
        omega = 2*np.pi*hz/rate
        z = np.exp(-1j*omega)
        whole = np.floor(delay)
        tap = 1+(delay-whole)*(z-1)
        low = (1-pole)/(1-pole*z)
        return (TapResponse(whole-np.angle(tap)/omega, 20*np.log10(abs(tap))),
                TapResponse(-np.angle(low)/omega, 20*np.log10(abs(low))))

    def tune(self, rate, hz, pole):
        _, low = self.stages(rate, hz, 0., pole)
        target = rate/hz-low.delay_samples
        integer = np.floor(target)
        return brentq(lambda d: self.stages(rate, hz, d, pole)[0].delay_samples-target,
                      integer, integer+1.)


class TineResponseConfig(Config):
    def get_tine_bank_class(self): return TineBank
    def get_magnetic_pickup_class(self): return MagneticPickup
    def get_strike_curve_class(self): return StrikeCurve
    def get_feedback_delay_class(self): return FeedbackDelay

    def configure(self):
        super().configure()
        self.register(TineBank, self.get_tine_bank_class(), singleton=True)
        self.register(MagneticPickup, self.get_magnetic_pickup_class(), singleton=True)
        self.register(StrikeCurve, self.get_strike_curve_class(), singleton=True)
        self.register(FeedbackDelay, self.get_feedback_delay_class(), singleton=True)
