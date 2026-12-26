"""Compare spatial excitation with disk integrals and prescribed mark locations."""
import numpy as np
from scipy.special import jn_zeros, jv

from submediant.luthier_fault import SmoothSwitch
from submediant.component_model import integer, require
from submediant.luthier_acoustic_models import MembraneProjection, SurfaceMark, SurfaceTravel


OBSERVATIONS = {
    "disk_impulse": ("signed_error", "fraction_error", "rotation_error", "angular_ratio", "refinement"),
    "surface_pressure": ("offset", "changes", "events", "clock_at_rest", "error_frames",
                         "partitions_match", "peak_fs", "monotone", "endpoints"),
    "track_surface": ("events", "partitions_match"),
}


def integrate_disk(order, roots, distance, angle, radius, *, nodes=32, angles=64):
    # Use a fixed high-order normalization while refining only the local patch.
    x, w = np.polynomial.legendre.leggauss(nodes)
    r = (1+x)/2
    u, v = np.polynomial.legendre.leggauss(32)
    radial = (1+u)/2
    norm2 = (jv(order, np.outer(roots, radial))**2) @ (v*radial/2) * np.pi * (1 if order else 2)
    phi = np.arange(angles)*2*np.pi/angles
    points = distance*np.exp(1j*angle) + radius*np.outer(r, np.exp(1j*phi))
    field = jv(order, roots[:, None, None]*abs(points))*np.exp(1j*order*np.angle(points))
    average = field.mean(axis=2) @ (w*r) / np.sqrt(norm2)
    return np.column_stack((average.real, average.imag))


class ContactActions:
    def __init__(self, membrane: MembraneProjection, travel: SurfaceTravel, switch: SmoothSwitch):
        self.switch = switch
        self.membrane, self.travel = membrane, travel

    def disk_impulse(self, *, distance: float, radius: float, angles: list,
                     max_order: int, radial_count: int):
        def fractions(rows):
            energy = np.sum(rows**2, axis=1)
            require(energy.sum() > 0, "Silent projection")
            return energy/energy.sum()

        errors, differences, distributions, ratios = [], [], [], []
        refinement = []
        for angle in angles:
            actual, reference = [], []
            for order in range(max_order+1):
                pair = self.membrane.project(distance=distance, angle_rad=angle, radius=radius,
                                             angular_order=order, radial_count=radial_count)
                require(pair.shape == (radial_count, 2) and np.isfinite(pair).all(), "Invalid modal pair")
                actual.extend(pair)
                args = order, jn_zeros(order, radial_count), distance, angle, radius
                coarse = integrate_disk(*args, nodes=10, angles=40)
                fine = integrate_disk(*args, nodes=20, angles=80)
                refinement.append(np.max(abs(fine-coarse)))
                reference.extend(fine)
            values = np.asarray(actual)
            energies = fractions(values)
            distributions.append(energies)
            errors.append(np.max(abs(values-reference)))
            differences.append(np.max(abs(energies-fractions(np.asarray(reference)))))
            ratios.append(energies[radial_count:].sum()/energies[:radial_count].sum())
        return dict(signed_error=max(errors), fraction_error=max(differences),
                    rotation_error=np.max(abs(np.asarray(distributions)-distributions[0])),
                    angular_ratio=max(ratios), refinement=np.max(refinement))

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

    def surface_pressure(self, *, seed: int, blocks: list):
        offset = int(np.random.default_rng(seed).integers(100, 1100))
        mark = SurfaceMark(1200, offset)
        segments = [(3000, 1), (2400, 2), (1800, 0), (4800, -1)]
        motion, expected = [], []
        position = 0
        for count, speed in segments:
            end = position+count*speed
            if speed:
                for point in range(offset, 7801, 1200):
                    crossing = (point-position)/speed
                    frame = len(motion)+crossing
                    if 0 < crossing <= count and 600 <= frame < 11600:
                        expected.append((frame, point, 1 if speed > 0 else -1))
            for _ in range(count):
                i = len(motion)+1
                motion.append((speed, min(1., i/1000, (12000-i)/1000)))
            position = end
        runs = [self.travel.engaged(mark, (motion[i:i+n] for i in range(0, 12000, n)), .6, .4)
                for n in blocks]
        changes, events = runs[0]
        errors = []
        for (frame, x, sign), (ideal, y, direction) in zip(events, sorted(expected), strict=True):
            require((x, sign) == (y, direction) and not 5400 < frame <= 7200, "Wrong spatial trigger")
            errors.append(abs(frame-ideal))
        w = self.switch.weights(np.arange(12000), 601, 480)
        return dict(offset=offset, changes=",".join(map(str, changes)), events=len(events),
                    clock_at_rest=sum(5400 < f <= 7200 for f in range(offset, 12000, 1200)),
                    error_frames=max(errors), partitions_match=all(r == runs[0] for r in runs),
                    peak_fs=np.max(abs(np.diff(w))), monotone=bool(np.all(np.diff(w) >= 0)),
                    endpoints=bool(np.all(w[:601] == 0) and np.all(w[1081:] == 1)))
