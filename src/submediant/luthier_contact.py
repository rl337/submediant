"""Local high-rate contact inspired by DustyTable. Submediant owns the felt law."""
from dataclasses import dataclass
from math import cos, tau
import numpy as np
from scipy.signal import firwin

from .component_model import RATE, number, require, identity
from .piano_hammer import PianoHammer


@dataclass(frozen=True)
class ContactResolution:
    factor: int = 4
    lowpass: bool = False

    def __post_init__(self):
        require(type(self.factor) is int and self.factor in (2,4,8,16), 'Unsupported contact rate')
        require(type(self.lowpass) is bool, 'Expected filter switch')


class HammerContact:
    """Explicit midpoint at an independent contact clock with causal force bins."""
    implementation_id = 'submediant.midpoint-hammer-v1'

    def __init__(self, resolution: ContactResolution):
        self.resolution = resolution

    def implementation_identity(self):
        return self.implementation_id, identity(self.resolution)

    def coefficients(self):
        """Symmetric pre-decimation filter used when lowpass is enabled."""
        factor = self.resolution.factor
        return firwin(16*factor+1,.9/factor)

    def force(self, hammer: PianoHammer, hz, velocity, shifted=False, *, impedance=None,
              pitch=None, reflected_strike=None, reflection_t60=1., crossing_m_s=0.):
        """Mean force bins at a displacement zero crossing of the free fundamental.

        Positive wire velocity points along the strike. The wire's free motion
        continues during contact alongside the incremental outgoing waves.
        """
        number(hz, 10, 8000, 'hammer frequency')
        number(velocity, 0, 1, 'hammer velocity')
        require(reflected_strike is None, 'Reflected strikes require the native contact solver')
        mass, stiffness = hammer.effective_parameters(hz,pitch)
        if impedance is None:
            impedance = hammer.tension_n/(2*hammer.speaking_length(hz)*hz)
        number(impedance,.01,150.,'string contact impedance')
        factor = self.resolution.factor
        dt = 1/(RATE*factor)
        speed = .19+2.8*velocity if shifted else .25+3.7*velocity
        require(np.isfinite(crossing_m_s) and crossing_m_s < speed,
                'Expected closing motion at impact')
        phase_step = tau*hz*dt
        stiffness *= .72 if shifted else 1.
        compression = 0.
        forces = np.zeros(RATE*factor//70)
        for i in range(len(forces)):
            initial = stiffness*max(0., compression)**hammer.felt_exponent
            mid_speed = speed-.5*dt*initial/mass
            relative = speed-crossing_m_s*cos(i*phase_step)
            mid_relative = mid_speed-crossing_m_s*cos((i+.5)*phase_step)
            mid_compression = compression+.5*dt*(relative-initial/(2*impedance))
            forces[i] = stiffness*max(0., mid_compression)**hammer.felt_exponent
            compression += dt*(mid_relative-forces[i]/(2*impedance))
            speed -= dt*forces[i]/mass
            if compression <= 0 and (mid_relative if crossing_m_s else speed) < 0:
                forces = forces[:i+1]
                break
        if self.resolution.lowpass:
            # Preserve the entire FIR tail and its eight output-frame delay.
            forces = np.convolve(forces, self.coefficients())
        require(np.isfinite(forces).all() and forces.sum() > 0, 'Invalid hammer impulse')
        return np.pad(forces,(0,-len(forces)%factor)).reshape(-1,factor).mean(axis=1)
