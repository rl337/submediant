"""Experimental SI-unit force and radiation observations for an isolated piano key."""
from dataclasses import dataclass
from itertools import product
import math

import numpy as np
from scipy.signal import fftconvolve

from .component_model import MAX_FRAMES, RATE, integer, number
from .piano_hammer import PianoHammer, forced_mode


def string_bridge_force(hammer: PianoHammer, force, fundamental, stiffness, strike, t60, damping, frames, partials, *, length=None, tension=None, bridge_losses=None, bending_shear=False):
    """Signed endpoint force, using stiff-string frequencies and a fixed bridge."""
    integer(frames, 1, MAX_FRAMES + RATE * 4, 'piano observation frames')
    length = hammer.speaking_length(fundamental) if length is None else length
    tension = hammer.tension_n if tension is None else tension
    # Correct the flexible-string frequency so the first stiff mode is tuned.
    linear_density = tension * (1 + stiffness) / (2 * length * fundamental)**2
    modal_mass = linear_density * length / 2
    age = np.arange(frames) / RATE
    bridge = np.zeros(frames)
    for n in range(1, partials + 1):
        hz = n * fundamental * math.sqrt((1 + stiffness * n*n) / (1 + stiffness))
        if hz >= .48 * RATE:
            break
        decay = math.log(1000) * (1 + damping * (n*n - 1)) / t60
        if bridge_losses is not None:
            decay += bridge_losses[n-1]
        wave_number = math.pi*n/length
        endpoint = (-1)**n * tension * wave_number
        if bending_shear:
            endpoint *= 1 + stiffness*n*n
        excitation = math.sin(math.pi*n*strike) / (modal_mass * 2*math.pi*hz)
        bridge += endpoint * excitation * forced_mode(force / RATE, hz, decay, age)
    return bridge


@dataclass(frozen=True)
class PianoPanelObservation:
    """Equivalent orthotropic rectangular plate and compact on-axis radiator."""

    length_m: float = 1.65
    width_m: float = 1.24
    thickness_m: float = .008
    density_kg_m3: float = 420.
    longitudinal_pa: float = 11e9
    transverse_pa: float = 1.4e9
    ribs_frequency_ratio: float = 2.

    def __post_init__(self):
        number(self.length_m,.5,3,'panel length')
        number(self.width_m,.4,2,'panel width')
        number(self.thickness_m,.003,.025,'panel thickness')
        number(self.density_kg_m3,200,900,'panel density')
        number(self.longitudinal_pa,1e9,25e9,'longitudinal effective modulus')
        number(self.transverse_pa,1e8,8e9,'transverse effective modulus')
        number(self.ribs_frequency_ratio,1,5,'effective rib frequency ratio')

    def observe(self, bridge_force):
        """Return bridge velocity in m/s and compact pressure proxy in Pa at 1 m."""
        length, width, thick = self.length_m, self.width_m, self.thickness_m
        rho_area = self.density_kg_m3 * thick
        mass = rho_area * length * width / 4
        dx, dy = (e*thick**3/(12*.95) for e in (self.longitudinal_pa, self.transverse_pa))
        age = np.arange(min(len(bridge_force), RATE//2)) / RATE
        local_kernel = np.zeros(len(age))
        area_kernel = np.zeros(len(age))
        for m,n in product(range(1,12),range(1,14)):
            kx,ky=m/length,n/width
            hz=self.ribs_frequency_ratio*math.pi/2*math.sqrt(
                (dx*kx**4+2*math.sqrt(dx*dy)*kx*kx*ky*ky+dy*ky**4)/rho_area)
            if not 30 <= hz <= 1100:
                continue
            source = math.sin(math.pi*m*.39)*math.sin(math.pi*n*.29)
            # Velocity of the unit-mass modal displacement impulse.
            w = 2*math.pi*hz
            decay = math.log(1000) / min(.58,.34*(160/hz)**.38)
            velocity = np.exp(-decay*age)*(np.cos(w*age)-decay/w*np.sin(w*age)) / mass
            local_kernel += source**2 * velocity
            if m%2 and n%2:
                area_kernel += source*4*length*width/(math.pi**2*m*n)*velocity
        taper=min(len(age), RATE//100)
        fade=.5+.5*np.cos(np.linspace(0,math.pi,taper))
        local_kernel[-taper:] *= fade
        area_kernel[-taper:] *= fade
        local = fftconvolve(bridge_force,local_kernel)[:len(bridge_force)]/RATE
        volume_velocity = fftconvolve(bridge_force,area_kernel)[:len(bridge_force)]/RATE
        pressure = 1.2/(2*math.pi)*np.diff(volume_velocity,prepend=0.)*RATE
        return local, pressure
