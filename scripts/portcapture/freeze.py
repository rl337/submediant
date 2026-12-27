from pathlib import Path
import sys

import numpy as np
from pyiv import get_injector

from submediant.felt_contact import MovingPort, FeltLaw, FeltContactConfig


def work(force, pitch, width):
    n = np.arange(1, 193)
    x, w = np.polynomial.legendre.leggauss(48)
    projection = np.sin(np.outer(n*np.pi, .13+.5*width*x))@(w/2)
    omega = 2*np.pi*pitch*n
    c, s = np.cos(omega/192000), np.sin(omega/192000)
    q, v = np.zeros_like(omega), np.zeros_like(omega)
    for sample in force:
        equilibrium = sample*projection/(.004*omega**2)
        q, v = (equilibrium+(q-equilibrium)*c+v*s/omega,
                v*c-(q-equilibrium)*omega*s)
    return .002*(v**2+(omega*q)**2)


port = get_injector(FeltContactConfig()).inject(MovingPort)
strike = port.trace(FeltLaw(.008, 2e9, 2.3, 50e-6), 1.5, np.zeros(1153), 192000,
                    mobility=1/60, impact_limit=1, substeps=3)
assert strike.departures == 1
force = strike.force_n
print('force', force.max(), force.sum()/192000)
energies = np.array([[work(force, pitch, width) for width in (0., .02, .04)]
                     for pitch in (82, 131)])
raw = np.fromfile(sys.argv[1], '<f4').astype(float).reshape(3, 2, 8448, 6)
f = np.array([187.5, 375, 750, 1500, 3000])
taps = np.exp((-2j*np.pi/48000)*np.outer(f, np.arange(8448)))@raw
print('tap floor', abs(taps).min(), 'unaltered', np.array_equal(raw[:, 0, :, :4], raw[:, 1, :, :4]))
print('spread dB', np.ptp(20*np.log10(abs(taps[:, 0, :, 1:3])), axis=0))
np.savez('tests/fixtures/pianoports/observations.npz', force=force, energies=energies, taps=taps)
