"""Integrate the sticking interval under constant bow velocity."""
import math

from .component_model import RATE
from .luthier_equipment import BowSurface, RosinContact


class ExponentialRosin(RosinContact):
    """PMS-inspired thermal contact. Retain the native sliding law at the cap."""
    implementation_id = 'submediant.rosin-exponential-stick-v1'

    def __init__(self, surface: BowSurface):
        super().__init__(surface)
        a = surface.torsional_admittance
        self.step = -math.expm1(-surface.stiffness_n_m*a/RATE)/a if a else 0.

    def _response(self, displacement, speed_m_s, limit):
        a = self.surface.torsional_admittance
        if not a:
            return super()._response(displacement,speed_m_s,limit)
        initial = self.surface.stiffness_n_m*displacement
        trial = initial+self.step*(speed_m_s-a*initial)
        if abs(trial) <= limit:
            return trial, 0.
        force = math.copysign(limit,trial)
        sliding = speed_m_s-a*force-(force-initial)*RATE/self.surface.stiffness_n_m
        return force, math.copysign(max(0.,math.copysign(1.,force)*sliding),force)
