"""Pinned pressure, velocity and impedance observations at the entrance plane."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.wind_acoustics import BoreSection, BoreSolver, Cylinder
from submediant.bore_geometry import ApertureLoad, ExponentialBore, NormalizedImpedance


def reference(name, digest):
    data = (Path(__file__).resolve().parents[1]/'fixtures'/'bores'/name).read_bytes()
    require(sha256(data).hexdigest() == digest, 'Changed bore reference')
    return data


def relative(x, y):
    return float(np.linalg.norm(x-y)/np.linalg.norm(y))


def slide_rows():
    return np.loadtxt(BytesIO(reference('slide',
        'a3d5e3f182bf2e2ae4011fe6c35fa351f5c2f72efead0380215128cacac26f2d')), delimiter=',')


def aperture_rows():
    rows = np.loadtxt(BytesIO(reference('load',
        '265c36f9879a37bf90f00410b4623f83632f9b09468b074829e8a1490b48f2d4')), delimiter=',')
    for row in rows:
        values = row[5::2] + 1j*row[6::2]
        yield row[:5], values[:4].reshape((2, 2), order='F'), values[4:]


def step_data():
    return reference('steps', 'e2c6861a2d1f0581d1f4b0531ef5df0b0d7be314e2a415eb677296460e61548a').decode()


def normalized(bore, sections, grid):
    # Lossless p/ZcU depends on kL and area ratios alone. Match k in the injected air.
    return np.array([bore.impedance(sections, hz*bore.air.speed_m_s/347.1324091790734, 0.)
                     /bore.characteristic(sections[0].tube) for hz in grid])


OBSERVATIONS = {
    'flare_response': ('cases', 'reactance_error', 'root_error', 'scale_error', 'rise_rad_m',
                       'blind_error', 'cylinder_error', 'grid_error', 'grid_rad_m'),
    'aperture_pressure': ('cases', 'pressure_pa', 'power_w', 'blind_pa', 'mesh_change',
                          'residual', 'reciprocity', 'minimum_power_w'),
    'resolve_steps': ('cases', 'relative_error', 'held_error', 'straight_error', 'polar_error',
                      'sign_error'),
}


class BoresActions:
    def __init__(self, bore: BoreSolver, flare: ExponentialBore, aperture: ApertureLoad,
                 normalized_reader: NormalizedImpedance):
        self.bore, self.flare = bore, flare
        self.aperture, self.reader = aperture, normalized_reader

    def flare_response(self):
        rows = slide_rows()
        coarse, fine = rows[rows[:, 0] == 512], rows[rows[:, 0] == 1024]
        require(np.array_equal(coarse[:, 1:4], fine[:, 1:4]), 'Unpaired flare references')
        error, roots, scale, rises, blind, cylinder = [], [], [], [], [], []
        for _, slope, k, radius, *target in fine:
            tube = Cylinder(1., radius)
            z = self.flare.impedance(tube, slope, k)
            modes = np.array([self.flare.resonance(tube, slope, i) for i in range(3)])
            error.append(abs(z/(1j*target[-1])-1))
            roots.append(max(abs(modes-target[:3])))
            if radius == .012:
                small = self.flare.impedance(Cylinder(1., .006), slope, k)
                scale.append(abs(4*z/small-1))
                blind.append(abs(small/(1j*target[-1])-1))
            if slope:
                rises.append(modes[0]-np.pi/2)
                hz = k*self.bore.air.speed_m_s/(2*np.pi)
                straight = self.bore.impedance([BoreSection(tube)], hz, 0.)
                cylinder.append(abs(straight/(1j*target[-1])-1))
        return dict(cases=len(error), reactance_error=float(max(error)), root_error=float(max(roots)),
                    scale_error=float(max(scale)), rise_rad_m=float(min(rises)),
                    blind_error=float(min(blind)), cylinder_error=float(min(cylinder)),
                    grid_error=float(max(abs(coarse[:, -1]/fine[:, -1]-1))),
                    grid_rad_m=float(np.max(abs(coarse[:, 4:7]-fine[:, 4:7]))))

    def aperture_pressure(self):
        v = np.array([1., .25+.5j])
        area = np.pi*.06**2
        pressure, power, blind, residual, reciprocity, output = [], [], [], [], [], []
        matrices = {}
        for (n, hz, base, asymmetry, held), z, target in aperture_rows():
            sample = self.aperture.apply(z, v, area, .15)
            matrices[n, hz] = z
            pressure.append(max(abs(sample.pressure_pa-target)))
            power.append(abs(sample.power_w-area*np.real(target[0]+(.25-.5j)*target[1])/2))
            blind.append(max(abs(z.diagonal()*v-target)))
            residual.extend((base, held))
            reciprocity.append(asymmetry)
            output.append(sample.power_w)
        change = max(relative(matrices[16, f], matrices[24, f]) for f in (1800, 2600))
        return dict(cases=len(pressure), pressure_pa=float(max(pressure)), power_w=float(max(power)),
                    blind_pa=float(min(blind)), mesh_change=change, residual=float(max(residual)),
                    reciprocity=float(max(reciprocity)), minimum_power_w=float(min(output)))

    def resolve_steps(self):
        scale = 3613503.794815534
        grid, impedance = zip(*self.reader.read(step_data(), 'real-imag', scale))
        _, polar = zip(*self.reader.read(step_data(), 'magnitude-rad', scale))
        sections = [BoreSection(Cylinder(length, radius)) for length, radius in
                    ((.2, .006), (.25, .008), (.15, .005))]
        expected = normalized(self.bore, sections, grid)*scale
        straight = normalized(self.bore, [BoreSection(Cylinder(.6, .006))], grid)*scale
        target = np.asarray(impedance)
        return dict(cases=len(grid), relative_error=relative(expected, target),
                    held_error=relative(expected[-2:], target[-2:]),
                    straight_error=relative(straight, target), polar_error=relative(np.asarray(polar), expected),
                    sign_error=relative(np.conj(target), expected))
