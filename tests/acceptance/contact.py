"""Compare spatial excitation with disk integrals and prescribed mark locations."""
import numpy as np
from scipy.special import jn_zeros, jv

from submediant.component_model import integer, require
from submediant.luthier_acoustic_models import MembraneProjection, SurfaceMark, SurfaceTravel


OBSERVATIONS = {
    "disk_impulse": ("signed_error", "fraction_error", "rotation_error", "angular_ratio"),
    "track_surface": ("events", "partitions_match"),
}


def integrate_disk(order, roots, distance, angle, radius, *, nodes=32, angles=64):
    # Normalize on the whole head by direct integration, then average over the patch.
    x, w = np.polynomial.legendre.leggauss(nodes)
    r = (1+x)/2
    norm2 = (jv(order, np.outer(roots, r))**2) @ (w*r/2) * np.pi * (1 if order else 2)
    phi = np.arange(angles)*2*np.pi/angles
    points = distance*np.exp(1j*angle) + radius*np.outer(r, np.exp(1j*phi))
    field = jv(order, roots[:, None, None]*abs(points))*np.exp(1j*order*np.angle(points))
    average = field.mean(axis=2) @ (w*r) / np.sqrt(norm2)
    return np.column_stack((average.real, average.imag))


class ContactActions:
    def __init__(self, membrane: MembraneProjection, travel: SurfaceTravel):
        self.membrane, self.travel = membrane, travel

    def disk_impulse(self, *, distance: float, radius: float, angles: list,
                     max_order: int, radial_count: int):
        def fractions(rows):
            energy = np.sum(rows**2, axis=1)
            require(energy.sum() > 0, "Silent projection")
            return energy/energy.sum()

        errors, differences, distributions, ratios = [], [], [], []
        for angle in angles:
            actual, reference = [], []
            for order in range(max_order+1):
                pair = self.membrane.project(distance=distance, angle_rad=angle, radius=radius,
                                             angular_order=order, radial_count=radial_count)
                require(pair.shape == (radial_count, 2) and np.isfinite(pair).all(), "Invalid modal pair")
                actual.extend(pair)
                reference.extend(integrate_disk(order, jn_zeros(order, radial_count), distance, angle, radius))
            values = np.asarray(actual)
            energies = fractions(values)
            distributions.append(energies)
            errors.append(np.max(abs(values-reference)))
            differences.append(np.max(abs(energies-fractions(np.asarray(reference)))))
            ratios.append(energies[radial_count:].sum()/energies[:radial_count].sum())
        return dict(signed_error=max(errors), fraction_error=max(differences),
                    rotation_error=np.max(abs(np.asarray(distributions)-distributions[0])),
                    angular_ratio=max(ratios))

    def track_surface(self, *, spacing_um: int, offset_um: int, segments: list, blocks: list):
        mark = SurfaceMark(spacing_um, offset_um)

        def trace(size):
            integer(size, 1, 10**6, "block size")
            elapsed = start = 0
            events = []
            for count, speed in segments:
                remaining = integer(count, 1, 10**6, "segment length")
                while remaining:
                    length = min(remaining, size-elapsed % size)
                    end = start + length*speed
                    for point in self.travel.crossings(mark, start, end):
                        frame = elapsed + (abs(point-start)+abs(speed)-1)//abs(speed)
                        events.append(f"{frame}@{point}{'+' if speed > 0 else '-'}")
                    start = end
                    elapsed += length
                    remaining -= length
            return ",".join(events)

        runs = [trace(size) for size in blocks]
        return dict(events=runs[0], partitions_match=len(set(runs)) == 1)
