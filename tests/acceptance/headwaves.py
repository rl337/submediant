"""Independent membrane and plate controls, before response changes."""
import json
from hashlib import sha256
from math import acos, exp, pi, sqrt, tau
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.special import jn_zeros

from submediant.component_model import require
from submediant.head_waves import HeadPair, HeadResponse, RingingModes, SurfaceSheet, SurfaceSpectrum
from submediant.loop_phase import WaveObservation


def grid_control(nx, ny, m, n):
    x = np.sin(pi*m*np.arange(nx+1)/nx)
    y = np.sin(pi*n*np.arange(ny+1)/ny)
    field = np.outer(x, y)
    interior = field[1:-1, 1:-1]
    # One time step with zero initial velocity.
    next_field = .25*(field[2:, 1:-1]+field[:-2, 1:-1]+field[1:-1, 2:]+field[1:-1, :-2])
    return acos(np.sum(interior*next_field)/np.sum(interior**2))*sqrt(2)*50*nx/.3/tau


def plate_control(m, n, density):
    wave = pi*sqrt((m/.3)**2+(n/.24)**2)
    # Potential-flow vertical and horizontal kinetic energies on both faces.
    added = 2*density*quad(lambda z: 2*exp(-2*wave*z), 0, np.inf)[0]
    return wave**2*sqrt(5/(1.8+added))/tau


def all_modes(thickness, tension, modulus, limit, extent):
    indices = np.arange(1, extent+1)
    square = (indices[:, None]/.3)**2+(indices[None, :]/.24)**2
    membrane = tension*square/(4*900*thickness)
    plate = modulus*thickness**2*pi**2*square**2/(48*900*(1-.3**2))
    hz = np.sqrt(membrane+plate)
    return {(int(i+1), int(j+1)): hz[i, j] for i, j in zip(*np.where(hz < limit))}


def sweep_reference():
    first, second = 3288, 2184
    u, v = np.arange(first)/24000, np.arange(second)/24000
    cycles = np.r_[100*u+57*u*u/(2*.137), .137*128.5+157*v-38*v*v/(2*.091)]
    return first, cycles


OBSERVATIONS = {
    'head_split': ('poles', 'lug_gap', 'air_gap', 'error_cents', 'strong', 'ratio', 'linear'),
    'pedal_sweep': ('phase', 'partition', 'reset', 'upper', 'main'),
    'head_grid': ('stencil', 'ratio', 'plate', 'shift'),
    'sheet_budget': ('cases', 'mismatch', 'omitted', 'frequency', 'scaling', 'growth'),
}


def periods(signal, rate):
    i = np.flatnonzero((signal[:-1] <= 0) & (signal[1:] > 0))
    require(len(i) >= 19, 'Short ring')
    ticks = i-signal[i]/(signal[i+1]-signal[i])
    return 3*rate/(ticks[[3, 18]]-ticks[[0, 15]])


class HeadwavesActions:
    def __init__(self, head: HeadResponse, modes: RingingModes, sheet: SurfaceSpectrum,
                 mesh: WaveObservation):
        self.head, self.modes, self.sheet, self.mesh = head, modes, sheet, mesh

    def head_split(self):
        gaps, direction, discrepancies = [], [], []
        for mass in (.01, .012):
            for spring in (0., 800.):
                for contrast in (0., .03):
                    pair = HeadPair(.01, 150., 240., spring, contrast, .37)
                    hz = self.head.frequencies(pair, mass-.01)
                    expected = np.sqrt(.01/mass)*np.array([
                        [150, sqrt(150**2+2*spring/(.01*tau**2))],
                        [240*sqrt(1-contrast), 240*sqrt(1+contrast)]])
                    discrepancies.append(abs(hz-expected).max())
                    if spring:
                        gaps.append(hz[0, 1]-hz[0, 0])
                    if contrast:
                        direction.append(hz[1, 1]-hz[1, 0])
        raw = (Path(__file__).resolve().parents[1]/'fixtures/headroom/glide.json').read_bytes()
        require(sha256(raw).hexdigest() ==
                'd3b5d6e449df0204b3fdb2df7cfb17d02fcbef1443ccabb4ac905b72ccef409f',
                'Changed crossing targets')
        falls, errors, linear = {}, [], []
        for mass, energy, cubic, early, late in json.loads(raw):
            for rate in (48000, 96000):
                signal = self.head.ring(mass, .01*(tau*150)**2, cubic, 8., energy, rate, rate*4//25)
                pitches = periods(signal, rate)
                errors.append(max(abs(1200*np.log2(pitches/[early, late]))))
                fall = 1200*np.log2(pitches[0]/pitches[1])
                if cubic:
                    falls[mass, rate, energy] = fall
                else:
                    linear.append(abs(fall))
        pairs = [(falls[m, r, .008], falls[m, r, .0002])
                 for m in (.01, .012) for r in (48000, 96000)]
        return dict(poles=max(discrepancies), lug_gap=min(direction), air_gap=min(gaps),
                    error_cents=max(errors), strong=min(x for x, y in pairs),
                    ratio=min(x/y for x, y in pairs), linear=max(linear))

    def pedal_sweep(self):
        turn, cycles = sweep_reference()
        hz = np.r_[np.linspace(100, 157, turn+1), np.linspace(157, 119, 2185)[1:]]
        zeros = np.array([jn_zeros(i, 1)[0] for i in (1, 2, 3)])
        signals, errors, partitions, resets = [], [], [], []
        for ratios in (zeros/zeros[0], np.array([1., 1.50, 1.98])):
            edges = np.column_stack((hz[:, None]*ratios, 65+.46*hz))
            target = np.column_stack((cycles[:, None]*ratios, 65*np.arange(len(cycles))/24000+.46*cycles))
            initial = np.ones(4, complex)
            full, end = self.modes.advance(initial, edges, 24000)
            first, state = self.modes.advance(initial, edges[:turn-16], 24000)
            second, final = self.modes.advance(state, edges[turn-17:], 24000)
            reset, _ = self.modes.advance(initial, edges[turn:], 24000)
            signals.append(full)
            errors.append(abs(full-np.exp(1j*tau*target)).max())
            partitions.extend((abs(full-np.vstack((first, second))).max(), max(abs(end-final))))
            resets.append(abs(reset-full[turn:]).max())
        delta = abs(signals[0]-signals[1])
        return dict(phase=max(errors), partition=max(partitions), reset=min(resets),
                    upper=min(delta[:, 1:3].max(axis=0)), main=max(delta[:, 0]))

    def head_grid(self):
        stencil, convergence, plate = [], [], []
        sheet = SurfaceSheet(.30, .24, 1.8, 0., 5.)
        indices = ((1, 1), (3, 1), (2, 4))
        for nx in (15, 30, 60):
            ny = 4*nx//5
            errors = []
            for m, n in indices:
                hz = self.mesh.mesh_angle(nx, ny, m, n)*sqrt(2)*50*nx/.3/tau
                stencil.append(abs(hz-grid_control(nx, ny, m, n)))
                errors.append(abs(hz/(25*sqrt((m/.3)**2+(n/.24)**2))-1))
            convergence.append(max(errors))
        for m, n in indices:
            for rho in (0., 1.2):
                frequency = self.sheet.frequency(sheet, m, n, rho)
                plate.append(abs(frequency/plate_control(m, n, rho)-1))
        shift = 1-self.sheet.frequency(sheet, 1, 1, 1.2)/self.sheet.frequency(sheet, 1, 1)
        return dict(stencil=max(stencil), ratio=convergence[-1]/convergence[0],
                    plate=max(plate), shift=shift)

    def sheet_budget(self):
        mismatch, omitted, cases = 0, 0, 0
        errors, scaling, growth = [], [], []
        for tension, modulus in ((900., 0.), (0., 6e9), (900., 6e9)):
            first = []
            for height in (.001, .002):
                sheet = SurfaceSheet(.3, .24, 900*height, tension, modulus*height**3/(12*(1-.3**2)))
                first.append(self.sheet.frequency(sheet, 1, 1))
                sizes = []
                for rate in (12000, 24000):
                    limit = .45*rate
                    actual = self.sheet.retained(sheet, limit)
                    cases += 1
                    sizes.append(len(actual))
                    for extent in (256, 512, 1024):
                        ref = all_modes(height, tension, modulus, limit, extent)
                        domain = {k for k in actual if max(k) <= extent}
                        mismatch += len(domain ^ ref.keys())
                        if extent == 256:
                            omitted += len(actual)-len(domain)
                        else:
                            mismatch += len(actual)-len(domain)
                        errors.append(max(abs(actual[k]/ref[k]-1) for k in domain & ref.keys()))
                growth.append(sizes[1]-sizes[0])
            if not tension or not modulus:
                scaling.append(abs(first[1]/first[0]-(2 if modulus else 1/sqrt(2))))
        return dict(cases=cases, mismatch=mismatch, omitted=omitted, frequency=max(errors),
                    scaling=max(scaling), growth=min(growth))
