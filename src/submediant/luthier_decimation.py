"""Optional equal-delay FIR for Luthier2 high-rate contact."""
from scipy.signal import remez

from .component_model import RATE
from .luthier_contact import HammerContact, ContactResolution


class EquirippleContact(HammerContact):
    """Suppress high-rate stopband ripple while preserving the native contact clock."""
    implementation_id = 'submediant.midpoint-equiripple-v1'

    def __init__(self, resolution: ContactResolution):
        super().__init__(resolution)
        factor = self.resolution.factor
        rate = factor*RATE
        taps = remez(16*factor+1,[0.,8000.,14000.,rate/2],[1.,0.],
                     weight=[1.,16.],fs=rate,grid_density=32)
        taps /= taps.sum()
        self._taps = tuple(map(float,taps))

    def coefficients(self):
        return self._taps
