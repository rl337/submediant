"""HIT03. Project a finite circular unit impulse onto mass-normalized head modes."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.special import jn_zeros, jv

from .component_model import number, require


@dataclass(frozen=True)
class HeadStrike:
    radius: float
    angle_rad: float
    patch: float

    def __post_init__(self):
        number(self.patch, .001, 1., 'Footprint radius in head radii')
        number(self.radius, 0., 1.-self.patch, 'Contact center in head radii')
        number(self.angle_rad, 0., 2*np.pi, 'Contact angle')


PROTOCOL = dict(
    id='HIT03-v1', hypothesis='A finite circular hit suppresses angular modes at center and '
    'predicts pair energy at half radius independent of rotation.',
    reference='Local synthetic fixed-edge unit disk, uniform unit impulse, no air or shell',
    units='Both radii normalized by head radius. Angle in radians. Energy fraction within retained basis.',
    angular_orders=[0, 1, 2, 3], radial_orders=[1, 2], grid_orders=[10, 20],
    contact_radii=[0., .5, .85], angles_rad=[0., .7, 1.4], patches=[.05, .15],
    max_center_ratio=1e-6, max_fraction_error=.01, max_rotation_error=1e-12,
    max_reference_change=1e-10, max_signed_error=1e-8,
    rule='All cases including near-edge. Preserve both signed projections and pair energy.')


def basis():
    for m in PROTOCOL['angular_orders']:
        for root in jn_zeros(m, len(PROTOCOL['radial_orders'])):
            # Integral of J_m(root*r)^2 r dr is J_{m+1}(root)^2 / 2.
            norm = np.sqrt((2 if m else 1)/np.pi)/abs(jv(m+1, root))
            yield m, root, norm


def quadrature(hit, order):
    """Average sine/cosine coordinates over the disk in local polar coordinates."""
    nodes, weights = np.polynomial.legendre.leggauss(order)
    rho = (nodes+1)[:, None]/2
    phi = 2*np.pi*np.arange(4*order)/(4*order)
    z = hit.radius*np.exp(1j*hit.angle_rad) + hit.patch*rho*np.exp(1j*phi)
    r, theta = abs(z), np.angle(z)
    out = []
    for m, root, norm in basis():
        field = norm*jv(m, root*r)*np.exp(1j*m*theta)
        avg = np.dot(weights, (rho*field).mean(axis=1))
        out.append((avg.real, avg.imag))
    return np.array(out)


def fractions(values):
    energy = np.sum(values**2, axis=1)
    require(np.isfinite(energy).all() and energy.sum() > 0, 'Invalid head energy')
    return energy/energy.sum()


class HeadMeasurement:
    def baseline(self):
        rows = []
        for radius in PROTOCOL['contact_radii']:
            for patch in PROTOCOL['patches']:
                for angle in PROTOCOL['angles_rad']:
                    hit = HeadStrike(radius, angle, patch)
                    a, b = (quadrature(hit, n) for n in PROTOCOL['grid_orders'])
                    change = float(np.max(abs(b-a)))
                    require(change <= PROTOCOL['max_reference_change'],
                            'Inconclusive. Head quadrature failed to converge')
                    rows.append(dict(hit=asdict(hit), signed=b.tolist(),
                                     energy=fractions(b).tolist(), change=change))
        return dict(protocol=PROTOCOL, cases=rows,
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
