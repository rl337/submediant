"""Pinned plate hosts and independent reference bars for numerical comparisons."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from submediant.bar_geometry import FreeBarSolver, UndercutShape
from submediant.bar_bending import BarSection, GridModes, PlateScale, ThickBar
from submediant.component_model import require

DIGESTS = {
    'bar.json': 'a7d39d3a7d240d47d27db4051666b362422cef6d219b5cee2a700f6d034ed710',
    'grid.txt': '3d2bb3204a245f869c331fbbe4e05690aac5997f1a6fbe185b81af4a1be8ba41',
    'mag.json': 'da2e330465c8edb266c150f53b893aa814b548d7eb26a250921031a2ac3e5e1d',
}


def reference(name):
    path = Path(__file__).resolve().parents[1]/'fixtures/bending'/name
    data = path.read_bytes()
    require(sha256(data).hexdigest() == DIGESTS[name], 'Changed plate or bar evidence')
    return np.loadtxt(path, delimiter=',') if name == 'grid.txt' else json.loads(data)


def upper_rms(hz, target):
    return np.sqrt(np.mean((hz[1:]/target[1:]-1)**2))


def modes(nx, ny):
    x, y = np.meshgrid(np.linspace(0, np.pi, nx+1), np.linspace(0, np.pi, ny+1))
    return np.stack([np.sin(i*x)*np.sin(j*y) for i, j in ((1, 1), (2, 1), (1, 2))], axis=-1)


OBSERVATIONS = {
    'tune_bars': ('cases', 'thin_change', 'reference_change', 'tuning', 'refinement',
                  'worst', 'rms_ratio', 'shear_only', 'rotary_only'),
    'infer_plate': ('modulus', 'host', 'held_error', 'held_count'),
    'change_edges': ('transfer', 'wrong_edges', 'modes'),
    'compare_grid': ('ids', 'shape', 'oriented', 'unsorted'),
}


class BendingActions:
    def __init__(self, thin: FreeBarSolver, beam: ThickBar, scale: PlateScale, grid: GridModes):
        self.thin, self.beam, self.scale, self.grid = thin, beam, scale, grid

    def tune_bars(self):
        rows = []
        for case in reference('bar.json'):
            shape = UndercutShape(case['depth'], .6)
            section = BarSection(shape, case['height'], 12e9, 750., .3)
            low, target = np.asarray(case['spectra'])
            baseline = 440*self.thin.solve(shape, 64).ratios

            def run(n=160, **options):
                return self.beam.tune(section, 440., (.15, .75), n, **options)[1]

            coarse, fine = run(80), run()
            shear, rotary = run(rotary=False), run(shear=False)
            rows.append((max(abs(baseline/case['thin']-1)), max(abs(low/target-1)),
                         max(abs(f[0]-440) for f in (fine, coarse, shear, rotary)),
                         max(abs(coarse/fine-1)), max(abs(fine/target-1)),
                         upper_rms(fine, target)/upper_rms(baseline, target),
                         upper_rms(shear, target), upper_rms(rotary, target)))
        return dict(cases=len(rows), **dict(zip(OBSERVATIONS['tune_bars'][1:],
                                                 np.max(rows, axis=0), strict=True)))

    def _plate(self):
        fixture = reference('mag.json')
        base, restrained = np.array(fixture['spectra'])
        fitted = self.scale.fit(base[0, :3], base[1, :3], 2e11)
        return fitted, fixture['fit'], base, restrained

    def infer_plate(self):
        fitted, host, (nominal, actual), _ = self._plate()
        held = self.scale.predict(nominal[3:], 2e11, fitted)
        return dict(modulus=abs(fitted/72e9-1), host=abs(fitted/host-1),
                    held_error=max(abs(held/actual[3:]-1)), held_count=len(held))

    def change_edges(self):
        fitted, _, base, (nominal, actual) = self._plate()
        predicted = self.scale.predict(nominal, 2e11, fitted)
        wrong = self.scale.predict(base[0], 2e11, fitted)
        return dict(transfer=max(abs(predicted/actual-1)),
                    wrong_edges=max(abs(wrong/actual-1)), modes=len(predicted))

    def compare_grid(self):
        host = reference('grid.txt')
        measured = modes(16, 12)[:, :, [1, 0, 2]]*[1., -1., -1.]
        order, aligned, mapped = self.grid.align(modes(8, 6), measured)

        def unit(values):
            columns = values.reshape((-1, 3), order='F')
            return columns/np.linalg.norm(columns, axis=0)

        a, b = unit(aligned), unit(host[1:])
        errors = np.minimum(np.linalg.norm(a-b, axis=0), np.linalg.norm(a+b, axis=0))
        return dict(ids=int(np.array_equal(order, [1, 0, 2]) and
                            np.array_equal(host[0], np.array([2, 1, 3])[order])),
                    shape=max(errors), oriented=min((unit(mapped)*a).sum(axis=0)),
                    unsorted=min(abs((unit(mapped)*unit(measured)).sum(axis=0))))
