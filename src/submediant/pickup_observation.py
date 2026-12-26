"""Offline pickup and propagation observations. See the Luthier2 pickup study
for Pajupilli's asymmetric slot and BYOD scanner provenance.
"""
from math import cos, isfinite, tau

import numpy as np
from pyiv import Config
from scipy.signal import lfilter

from .component_model import require


class ElectricPickup:
    def slot_current(self, displacement_m, speed_m_s, width_m: float, offset_m: float,
                     asymmetry: float, charge_c: float):
        """Derivative of charge on a biased reed slot, in amperes."""
        require(all(map(isfinite, (width_m, offset_m, asymmetry, charge_c)))
                and width_m > 0 and abs(asymmetry) < 2, 'Invalid slot geometry')
        x, v = np.asarray(displacement_m), np.asarray(speed_m_s)
        require(x.shape == v.shape and np.isfinite(x).all() and np.isfinite(v).all(),
                'Mismatched slot motion')
        u = (x+offset_m)/width_m
        return -charge_c*v*(2*u+asymmetry)/(width_m*(1+u*u+asymmetry*u)**2)

    def bar_voltage(self, currents_a, ohms: float, farads: float, rate_hz: float):
        """Sum all keys before depositing each charge packet on the leaking node."""
        currents = np.asarray(currents_a)
        require(all(0 < v < np.inf for v in (ohms, farads, rate_hz))
                and currents.ndim == 2 and currents.size and np.isfinite(currents).all(),
                'Invalid current bank or RC parameters')
        pole = np.exp(-1/(ohms*farads*rate_hz))
        return lfilter([1/(farads*rate_hz)], [1., -pole], currents.sum(axis=0))

    def clearance_voltage(self, displacement_m, gap_m: float, bias_v: float):
        """Ideal inverse-gap sensor with the resting voltage removed."""
        x = np.asarray(displacement_m)
        require(0 < gap_m < np.inf and isfinite(bias_v) and np.isfinite(x).all()
                and (x < gap_m).all(), 'Invalid gap or collision')
        return bias_v*x/(gap_m-x)


class CircularRadiation:
    def propagate(self, channels, hz: float, turns: float, radius_m: float,
                  distance_m: float, sound_m_s: float):
        """Single-frequency stereo snapshot at opposite microphones, free field."""
        source = np.asarray(channels)
        require(source.shape == (2,) and np.isfinite(source).all() and isfinite(turns)
                and 0 <= radius_m < distance_m < np.inf and 0 < sound_m_s < np.inf
                and 0 < hz < np.inf, 'Invalid circular source')
        projection = 2*radius_m*distance_m*cos(tau*turns)
        paths = np.sqrt(distance_m**2+radius_m**2+np.array([-projection, projection]))
        return source*np.exp(-1j*tau*hz*paths/sound_m_s)/paths


class PickupObservationConfig(Config):
    def get_electric_pickup_class(self): return ElectricPickup
    def get_circular_radiation_class(self): return CircularRadiation

    def configure(self):
        super().configure()
        self.register(ElectricPickup, self.get_electric_pickup_class(), singleton=True)
        self.register(CircularRadiation, self.get_circular_radiation_class(), singleton=True)
