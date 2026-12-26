"""Use the P14 solver directly with explicit metrology and no teaching code."""
from pathlib import Path
import sys

import numpy as np
from openwind import ImpedanceComputation

root = Path(sys.argv[1])
# Independently enter the hose dimensions in millimetres for a fresh calculation.
hose = [
    [0, 3, 8.4, 8.4, "Cone"],
    [3, 20.7, 8.4, 1.825, "Spline", 8, 13, 7.1, 3.4],
    [20.7, 88, 1.825, 4.25, "Cone"],
    [88, 1380, 5.82, 5.82, "Cone"],
    [1380, 1530, 4.75, 15, "Cone"],
    [1530, 1608.5, 15, 33.25, "Cone"],
]
stepped = [[0, 200, 6, 6, "Cone"], [200, 450, 8, 8, "Cone"], [450, 600, 5, 5, "Cone"]]
for name, geometry, grid, kwargs in [
    ("hose", hose, np.arange(20., 2000.), dict(compute_method="FEM", losses=True)),
    ("steps", stepped, np.array([40., 60., 110., 200., 360., 640.]),
     dict(compute_method="TMM", losses=False, radiation_category="perfectly_open",
          discontinuity_mass=False)),
]:
    result = ImpedanceComputation(grid, geometry, unit="mm", diameter=False,
                                  temperature=25., **kwargs)
    print(name, result.Zc, result.get_entry_coefs("rho", "c"))
    result.write_impedance(str(root/name), column_sep=" ", normalize=True)
    f, real, imag = np.loadtxt(root/name).T
    z = result.impedance/result.Zc
    assert np.array_equal(grid, f)
    for candidate in [real + 1j*imag, real - 1j*imag, real*np.exp(1j*imag)]:
        print(np.linalg.norm(candidate-z)/np.linalg.norm(z))
    a = abs(z)
    print(f[1:-1][(a[1:-1] > a[:-2]) & (a[1:-1] > a[2:])][:8])
