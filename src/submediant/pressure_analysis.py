"""Low-order bore identification, calibrated probes and lip stability."""
from dataclasses import dataclass
from math import cos, pi, sin

import numpy as np
from scipy.integrate import quad, solve_ivp
from scipy.linalg import expm
from scipy.optimize import brentq

from .component_model import require
from .reference_outlet import ModalSeparation
from .wind_feedback import InterfaceWaves, WaveSeparator


class CurvatureSeparator:
    """Correct the local plane wave average on a uniform lossless staggered grid."""
    def __init__(self, projection: WaveSeparator):
        self.projection = projection

    def separate(self, pressure_pa, flow_m3_s, impedance_pa_s_m3, courant=.975):
        waves = self.projection.separate(pressure_pa, flow_m3_s, impedance_pa_s_m3)
        require(0 < courant <= 1, 'Invalid Courant number')
        # Rest before the first pair. Extrapolate curvature half a tick forward.
        mean = np.asarray(pressure_pa).mean(axis=1)
        second = np.diff(np.pad(mean, (2, 0)), n=2)
        bias = (1+courant**-2)*(1.5*second[1:]-.5*second[:-1])/16
        return InterfaceWaves(waves.outgoing_pa-bias, waves.incoming_pa-bias)
