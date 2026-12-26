"""Synthetic piano wire controls. Independent references adapted from dec7828."""
from math import pi, sin, sqrt

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import eigh, solve

from submediant.component_model import RATE, require
from submediant.luthier_bridge import BridgeSolver, MechanicalSystem
from submediant.piano_action import damper_contact
from submediant.piano_string_scale import PianoWire, PianoStringScale
from submediant.wire_mechanics import WireMechanics, WireSegment
from .catalog import ROOT


OBSERVATIONS = {
    "wire_import": ("clean", "faults", "range_misses", "mismatches"),
    "wound_pitch": ("error", "mass_error", "improved", "same"),
    "winding_joins": ("grid", "relative", "gap", "mass", "tension", "reduction", "mirror", "change"),
    "core_losses": ("grid_cents", "grid_loss", "pitch", "anchor", "density", "loss", "improved",
                    "unchanged", "increasing"),
    "support_work": ("refinement", "force", "energy", "drift", "transfer", "peak", "improved"),
    "pad_location": ("refinement", "relative", "reduction", "node_spread", "fastest"),
    "source_mapping": ("mapped",),
}

LENGTH = 1.45
CORE = .0012
STEEL = 7850.
RIGIDITY = 200e9*pi*CORE**4/64
MASS = STEEL*pi*CORE**2/4
DRIVE = .0001
RATIOS = (.35, 1.35, 2.35)

def hz(key):
    return 440*2**((key-69)/12)

def uniform(key, mass, diameter):
    """Match line mass and fundamental using the existing uniform scale."""
    tension = mass*(2*LENGTH*hz(key))**2 - 200e9*pi*diameter**4/64*(pi/LENGTH)**2
    scale = PianoStringScale(tuple(PianoWire(k, LENGTH, tension, diameter)
                                   for k in (key, key+1)), False)
    _, _, b, inferred = scale.properties(key, hz(key))
    partials = [hz(key)*n*sqrt((1+b*n*n)/(1+b)) for n in range(2, 9)]
    return dict(mass_kg_m=inferred, tension_n=tension, hz=partials)

def relative(a, b):
    return float(np.linalg.norm(np.subtract(a, b))/np.linalg.norm(b))


def errors(values, reference):
    return {name:relative(values[name], reference[name]) for name in ('left_m', 'right_m', 'bridge_n')}


def response(tension, mass, values):
    left, right, force = np.asarray(values).T
    return dict(tension_n=tension, total_kg=mass, left_m=left.tolist(),
                right_m=right.tolist(), bridge_n=force.tolist())


def hermite(start, cells):
    """Two degrees of freedom per node, displacement and slope. Prescribe end displacements."""
    first, last = cells*start//16, cells*(start+12)//16
    size = 2*(cells+1)
    h = LENGTH/cells
    bend, stretch, inertia = np.zeros((3, size, size))
    # Integrate products of Hermite shape functions and their derivatives.
    x, w = np.polynomial.legendre.leggauss(4)
    u = (x+1)/2
    shape = np.array([1-3*u**2+2*u**3, h*u*(1-u)**2, 3*u**2-2*u**3, h*u**2*(u-1)])
    slope = np.array([6*u*(u-1)/h, 1-4*u+3*u**2, 6*u*(1-u)/h, 3*u**2-2*u])
    curve = np.array([12*u-6, h*(6*u-4), 6-12*u, h*(6*u-2)])/h**2
    b, s, m = [(a*w)@a.T*h/2 for a in (curve, slope, shape)]
    for i in range(cells):
        block = slice(2*i, 2*i+4)
        wound = first<=i<last
        bend[block, block] += b*RIGIDITY*(1.4 if wound else 1)
        stretch[block, block] += s
        inertia[block, block] += m*MASS*(1.6 if wound else 1)
    free = np.delete(np.arange(size), [0, size-2])
    ix = np.ix_(free, free)
    omega = 2*pi*hz(39)
    # Largest positive tension at this frequency puts the first mode there.
    last_index = len(free)-1
    tension = float(eigh((omega**2*inertia-bend)[ix], stretch[ix],
                         eigvals_only=True, subset_by_index=(last_index, last_index))[0])
    states = []
    for ratio in RATIOS:
        matrix = bend+tension*stretch-(omega*ratio)**2*inertia
        state = np.zeros(size)
        state[0] = DRIVE
        state[free] = solve(matrix[ix], -DRIVE*matrix[free, 0], assume_a='sym')
        states.append((state[2*first], state[2*last], matrix[-2]@state))
    return response(tension, float(inertia[::2,::2].sum()), states)


def smeared(start):
    mass = MASS*(.25+.75*1.6)
    tension = uniform(39, mass, CORE)['tension_n']
    values = []
    for ratio in RATIOS:
        a = mass*(2*pi*hz(39)*ratio)**2
        k = sqrt(2*a/(tension+sqrt(tension**2+4*RIGIDITY*a)))
        q = sqrt(tension/RIGIDITY+k*k)
        scale = DRIVE/(1+(k/q)**2)

        def displacement(x):
            return scale*(sin(k*(LENGTH-x))/sin(k*LENGTH)
                          +(k/q)**2*np.sinh(q*(LENGTH-x))/np.sinh(q*LENGTH))
        force = scale*(-k*(tension+RIGIDITY*k*k)/sin(k*LENGTH)
                       +RIGIDITY*k**4/q/np.sinh(q*LENGTH))
        values.append((displacement(LENGTH*start/16), displacement(LENGTH*(start+12)/16), force))
    return response(tension, mass*LENGTH, values)


def rates(displacement, velocity):
    # Each column is an independent probe struck on one partial. Read the
    # energy remaining in the launched partial, excluding transferred energy.
    omega = 2*np.pi*np.array([110., 220., 330., 440.])
    fraction = np.diag(velocity)**2+(omega*np.diag(displacement))**2
    require(np.all((fraction > 0) & (fraction < 1)), 'Invalid release energy')
    return -.5*np.log(fraction)*RATE/1200


def pad_reference(shape, pedal, step):
    omega = 2*np.pi*np.array([110., 220., 330., 440.])
    free = np.array([1.5, 2., 2.5, 3.])
    duration = 1200/RATE

    def derivative(t, state):
        q, v = state.reshape(2, 4, 4)
        force = -.06*(1-pedal)*(shape @ v)
        a = -(omega[:, None]**2*q + 2*free[:, None]*v) + np.outer(shape, force)/.003
        return np.stack((v, a)).ravel()
    x = np.vstack((np.zeros((4, 4)), np.eye(4)))
    solution = solve_ivp(derivative, (0., duration), x.ravel(), method='DOP853',
                         rtol=1e-9, atol=1e-13, max_step=step, t_eval=[duration])
    require(solution.success, 'Unresolved pedal reference')
    return tuple(rates(*solution.y[:, -1].reshape(2, 4, 4)))


class WireActions:
    def __init__(self, wire: WireMechanics, bridge: BridgeSolver):
        self.wire = wire
        self.bridge = bridge

    def wire_import(self):
        clean = faults = range_misses = mismatches = 0
        for key in range(38, 42):
            diameter, density = (.0015, 7000.) if key < 40 else (CORE, STEEL)
            mass = density*pi*diameter**2/4
            tension = mass*(2*LENGTH*hz(key))**2 - RIGIDITY*(pi/LENGTH)**2
            rows = [(LENGTH, diameter, density, tension), (LENGTH, 1000*diameter, density, tension),
                    (1000*LENGTH, diameter, density, tension), (LENGTH, diameter, density, tension*1.03)]
            if key < 40:
                rows.append((LENGTH, diameter, STEEL, tension))
            for i, (length, d, rho, force) in enumerate(rows):
                try:
                    PianoWire(key, length, force, d)
                except ValueError:
                    accepted = False
                else:
                    range_misses += int(i != 0)
                    errors = self.wire.audit(PianoWire(key, length, force, CORE), hz(key), d, rho, mass, 200e9)
                    require(np.isfinite(errors).all(), "Invalid wire audit")
                    accepted = max(errors) <= 1e-8
                clean += int(i == 0)
                faults += int(i != 0)
                mismatches += int(accepted != (i == 0))
        return dict(clean=clean, faults=faults, range_misses=range_misses, mismatches=mismatches)

    def wound_pitch(self, *, key: int):
        diameter, density = (.0015, 7000.) if key < 40 else (CORE, STEEL)
        mass = density*pi*diameter**2/4
        k2 = (131072*np.sin(np.arange(1, 9)*pi/131072)/LENGTH)**2
        tension = mass*(2*pi*hz(key))**2/k2[0]-RIGIDITY*k2[0]
        target = np.sqrt(k2[1:]*(tension+RIGIDITY*k2[1:])/mass)/(2*pi)
        before = uniform(key, mass, diameter)
        actual = self.wire.partials(PianoWire(key, LENGTH, uniform(key, mass, CORE)["tension_n"], CORE),
                                    hz(key), 8, 0.)

        def error(y):
            return np.max(abs(1200*np.log2(y/target)))
        after = actual[0][1:]
        require(after.shape == (7,), "Missing upper partials")
        return dict(error=error(after), mass_error=abs(actual[2]-mass),
                    improved=bool(error(after) < error(before["hz"])),
                    same=np.array_equal(after, before["hz"]) and actual[2] == before["mass_kg_m"])

    def winding_joins(self):
        comparisons, reactions = [], []
        for start in (1, 2, 3):
            coarse, fine = hermite(start, 64), hermite(start, 128)
            before = errors(smeared(start), fine)
            sections = (WireSegment(LENGTH*start/16, MASS, RIGIDITY),
                        WireSegment(.75*LENGTH, 1.6*MASS, 1.4*RIGIDITY),
                        WireSegment(LENGTH*(4-start)/16, MASS, RIGIDITY))
            tension = self.wire.tune(sections, hz(39), (400., 1100.))
            rows = [self.wire.drive(sections, tension, hz(39)*r, DRIVE) for r in RATIOS]
            require(all(r.joins.shape == (2, 2, 4) and np.isfinite(r.joins).all()
                        and np.isfinite([r.mass_kg, r.reaction_n]).all() for r in rows),
                    "Invalid wire interface")
            gaps = np.max([abs(r.joins[:, 0]-r.joins[:, 1]) for r in rows])
            observed = response(tension, rows[0].mass_kg,
                                [(*r.joins[:, 0, 0], r.reaction_n) for r in rows])
            discrepancy = errors(observed, fine)
            reactions.append(observed["bridge_n"])
            grid = max(*errors(coarse, fine).values(), abs(coarse["tension_n"]/fine["tension_n"]-1))
            comparisons.append((grid, max(discrepancy.values()), gaps,
                                max(abs(row.mass_kg-fine["total_kg"]) for row in rows),
                                abs(tension/fine["tension_n"]-1),
                                max(discrepancy[k]-before[k] for k in before)))
        left, center, right = reactions
        require(np.isfinite(comparisons).all(), "Invalid winding response")
        return dict(zip(("grid", "relative", "gap", "mass", "tension", "reduction"),
                        np.max(comparisons, axis=0)), mirror=relative(left, right),
                    change=min(relative(left, center), relative(right, center)))

    def core_losses(self):
        points = []
        n = np.arange(1, 9)
        free = np.log(1000)*(1+.001*(n**2-1))/8
        for radius in (.00045, .00060, .00075):
            rigidity = 200e9*pi*radius**4/4

            def mesh(cells):
                k2 = (2*cells*np.sin(n*pi/(2*cells))/1.65)**2
                tension = .025*(110*pi)**2/k2[0]-rigidity*k2[0]
                bend = rigidity*k2**2
                omega = np.sqrt((tension*k2+bend)/.025)
                return omega/(2*pi), .002*bend/(.05*omega)

            coarse, fine = mesh(65536), mesh(131072)
            tension = .025*(2*1.65*55)**2-rigidity*(pi/1.65)**2
            wire = PianoWire(33, 1.65, tension, 2*radius)
            original, _, _ = self.wire.partials(wire, 55., 8, 0.)
            pitch, loss, mass = self.wire.partials(wire, 55., 8, .002)
            require(original.shape == pitch.shape == loss.shape == (8,), "Missing bending partial")
            target = free+fine[1]
            error = np.max(abs(free+loss-target))
            points.append((np.max(abs(1200*np.log2(coarse[0]/fine[0]))), np.max(abs(coarse[1]-fine[1])),
                           np.max(abs(1200*np.log2(pitch/fine[0]))), abs(1200*np.log2(pitch[0]/55)),
                           abs(mass-.025), error, error < np.max(abs(free-target)),
                           np.array_equal(original, pitch), pitch[-1], loss[-1]))
        values = np.asarray(points)
        return dict(zip(("grid_cents", "grid_loss", "pitch", "anchor", "density", "loss"),
                        np.max(values[:, :6], axis=0)), improved=bool(values[:, 6].all()),
                    unchanged=bool(values[:, 7].all()), increasing=bool((np.diff(values[:, 8:], axis=0)>0).all()))

    def support_work(self, *, speed: float):
        mass, omega = .025*1.65/2, 110*pi
        spring = 200e9*pi*.0006**2/1.65
        support = spring/(250*pi)**2
        shortening = pi**2/(4*1.65)
        time = np.arange(512)/(128*55)

        def reference(tol):
            def rates(_, y):
                q, v, z, u = y
                reaction = spring*(z+shortening*q*q)
                return v, -omega**2*q-2*shortening*q*reaction/mass, u, -reaction/support

            sol = solve_ivp(rates, (0., time[-1]), (0., speed, 0., 0.), method="DOP853",
                            rtol=tol, atol=tol*1e-5, t_eval=time)
            require(sol.success, "Incomplete axial motion")
            q, v, z, _ = sol.y
            return spring*(z+shortening*q*q), .5*mass*(v*v+(omega*q)**2)

        target, energy = reference(1e-12)
        launch = energy[0]

        def error(force, transverse):
            return relative(force, target), np.max(abs(transverse-energy))/launch

        def peak(values):
            return 2*abs(np.mean(values*np.exp(-2j*omega*time)))

        quadratic = spring*shortening*(speed*np.sin(omega*time)/omega)**2
        before = error(np.zeros_like(time), np.full_like(time, launch))
        force, transverse, axial = self.wire.axial(mass, 55., 1.65, spring, support, speed, 7040, 512, 4)
        require(force.shape == transverse.shape == axial.shape == time.shape
                and np.isfinite([force, transverse, axial]).all(), "Invalid support trajectory")
        after = error(force, transverse)
        return dict(refinement=max(error(*reference(1e-10))), force=after[0], energy=after[1],
                    drift=np.max(abs((transverse+axial)/launch-1)), transfer=np.max(axial)/launch,
                    peak=min(peak(force), peak(quadratic)), improved=all(x < y for x, y in zip(after, before)))

    def pad_location(self):
        grid, errors, improvements, fourth = [], [], [], []
        for position in (.5, .25, .125):
            shape = np.sin(pi*position*np.arange(1, 5))
            coarse, target = [np.array(pad_reference(shape, .5, step)) for step in (.00025, .000125)]
            grid.append(np.max(abs(coarse-target)))
            free = np.array(pad_reference(shape, 1., .000125))
            scalar = free+float(damper_contact(1, 0)[0])*5
            mass = .003*np.eye(4)
            stiffness = mass*(2*pi*np.arange(1, 5)*110)**2
            damping = 2*mass*[1.5, 2., 2.5, 3.] + .03*np.outer(shape, shape)
            body = MechanicalSystem(mass, stiffness, damping, np.eye(4))
            transition = np.linalg.matrix_power(self.bridge.compile(body).transition, 1200)
            observed = rates(transition[:4, 4:], transition[4:, 4:])
            fourth.append(observed[3])
            errors.append(np.max(abs(observed/target-1)))
            improvements.append(np.mean(abs(scalar-target))-np.mean(abs(observed-target)))
        a, b, c = fourth
        return dict(refinement=np.max(grid), relative=np.max(errors), reduction=np.min(improvements),
                    node_spread=abs(a-b), fastest=bool(c > max(a, b)))

    def source_mapping(self):
        report = (ROOT/"docs/inspiration/luthier2-piano-evidence.md").read_text(encoding="utf-8")
        rows = report.split("## REF09 bibliography check")[1].split("## XK04")[0].splitlines()
        expected = (("hal-00688679", "unsampled-piano", "e1d7886"), ("0229.pdf", "open_grand", "f1e77c0"),
                    ("1.411912", "forte", "6428c4d"), ("1.1868212", "forte", "6428c4d"),
                    ("1.4809649", "bBpiano", "3df959f"))
        return dict(mapped=sum(any(all(x in line for x in row) for line in rows) for row in expected))
