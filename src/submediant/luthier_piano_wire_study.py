"""Frozen P82a controls and synthetic P78a/P79a pinned-wire references."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from math import pi, sin, sqrt
from pathlib import Path

import numpy as np
from pyiv import Config
from scipy.linalg import eigh, solve

from .component_model import require
from .piano_string_scale import PianoStringScale, PianoWire

LENGTH = 1.45
CORE = .0012
STEEL = 7850.
RIGIDITY = 200e9*pi*CORE**4/64
MASS = STEEL*pi*CORE**2/4
DRIVE = .0001
RATIOS = (.35, 1.35, 2.35)
PROTOCOL = dict(id='P82a-v1', scope='Synthetic dimensional audit and pinned wire, no damping',
                hypothesis='Resolve winding mass, core bending and placement independently.',
                drive_m=DRIVE, ratios=list(RATIOS), wire_length_m=LENGTH, core_m=CORE,
                steel_kg_m3=STEEL, young_pa=200e9, wound_mass_ratio=1.6, wound_bend_ratio=1.4,
                relative_audit_limit=1e-8, cents_limit=.001, response_limit=.001,
                join_limit=1e-8, tension_limit=1e-5, mass_limit=1e-10,
                minimum_change=.01, mirror_limit=1e-6)


def hz(key):
    return 440*2**((key-69)/12)


@dataclass(frozen=True)
class ScaleEntry:
    key: int
    length_m: float
    diameter_m: float
    density_kg_m3: float
    weighed_kg_m: float
    tension_n: float

    def in_range(self):
        try:
            PianoWire(self.key, self.length_m, self.tension_n, self.diameter_m)
        except ValueError:
            return False
        return True


def scale_rows():
    for key in range(38,42):
        diameter, density = (.0015,7000.) if key < 40 else (CORE,STEEL)
        mass = density*pi*diameter**2/4
        tension = mass*(2*LENGTH*hz(key))**2 - RIGIDITY*(pi/LENGTH)**2
        entry = ScaleEntry(key,LENGTH,diameter,density,mass,tension)
        variants = dict(clean=entry, diameter=replace(entry,diameter_m=1000*diameter),
                        length=replace(entry,length_m=LENGTH*1000),
                        tension=replace(entry,tension_n=tension*1.03))
        if key < 40:
            variants['density'] = replace(entry,density_kg_m3=STEEL)
        for fault, probe in variants.items():
            yield dict(entry=asdict(probe), fault=fault, expected=fault=='clean',
                       accepted=probe.in_range())


def uniform(key, mass, diameter):
    """Match line mass and fundamental using the existing uniform scale."""
    tension = mass*(2*LENGTH*hz(key))**2 - 200e9*pi*diameter**4/64*(pi/LENGTH)**2
    scale = PianoStringScale(tuple(PianoWire(k,LENGTH,tension,diameter)
                                   for k in (key,key+1)),False)
    _, _, b, inferred = scale.properties(key,hz(key))
    partials = [hz(key)*n*sqrt((1+b*n*n)/(1+b)) for n in range(2,9)]
    return dict(mass_kg_m=inferred, tension_n=tension, hz=partials)


def cents(values, reference):
    return float(max(abs(1200*np.log2(np.array(values)/reference))))


def scale_reference(entry):
    n = np.arange(1,9)
    k2 = (2*65536*np.sin(n*pi/(2*65536))/LENGTH)**2
    mass = entry.weighed_kg_m
    tension = mass*(2*pi*hz(entry.key))**2/k2[0]-RIGIDITY*k2[0]
    target = np.sqrt(k2[1:]*(tension+RIGIDITY*k2[1:])/mass)/(2*pi)
    before = uniform(entry.key,mass,entry.diameter_m)
    return dict(entry=asdict(entry), held_out=entry.key in (39,40), reference_hz=target.tolist(),
                uniform=before, error_cents=cents(before['hz'],target))


def relative(a,b):
    return float(np.linalg.norm(np.subtract(a,b))/np.linalg.norm(b))


def errors(values, reference):
    return {name:relative(values[name],reference[name]) for name in ('left_m','right_m','bridge_n')}


def response(tension, mass, values):
    left, right, force = np.asarray(values).T
    return dict(tension_n=tension, total_kg=mass, left_m=left.tolist(),
                right_m=right.tolist(), bridge_n=force.tolist())


def hermite(start, cells):
    """Two degrees of freedom per node, displacement and slope. Prescribe end displacements."""
    first, last = cells*start//16, cells*(start+12)//16
    size = 2*(cells+1)
    h = LENGTH/cells
    bend, stretch, inertia = np.zeros((3,size,size))
    # Integrate products of Hermite shape functions and their derivatives.
    x,w = np.polynomial.legendre.leggauss(4)
    u = (x+1)/2
    shape = np.array([1-3*u**2+2*u**3,h*u*(1-u)**2,3*u**2-2*u**3,h*u**2*(u-1)])
    slope = np.array([6*u*(u-1)/h,1-4*u+3*u**2,6*u*(1-u)/h,3*u**2-2*u])
    curve = np.array([12*u-6,h*(6*u-4),6-12*u,h*(6*u-2)])/h**2
    b,s,m = [(a*w)@a.T*h/2 for a in (curve,slope,shape)]
    for i in range(cells):
        block = slice(2*i,2*i+4)
        wound = first<=i<last
        bend[block,block] += b*RIGIDITY*(1.4 if wound else 1)
        stretch[block,block] += s
        inertia[block,block] += m*MASS*(1.6 if wound else 1)
    free = np.delete(np.arange(size),[0,size-2])
    ix = np.ix_(free,free)
    omega = 2*pi*hz(39)
    # Largest positive tension at this frequency puts the first mode there.
    last_index = len(free)-1
    tension = float(eigh((omega**2*inertia-bend)[ix],stretch[ix],
                         eigvals_only=True,subset_by_index=(last_index,last_index))[0])
    states = []
    for ratio in RATIOS:
        matrix = bend+tension*stretch-(omega*ratio)**2*inertia
        state = np.zeros(size)
        state[0] = DRIVE
        state[free] = solve(matrix[ix],-DRIVE*matrix[free,0],assume_a='sym')
        states.append((state[2*first],state[2*last],matrix[-2]@state))
    return response(tension,float(inertia[::2,::2].sum()),states)


def smeared(start):
    mass = MASS*(.25+.75*1.6)
    tension = uniform(39,mass,CORE)['tension_n']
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
        values.append((displacement(LENGTH*start/16),displacement(LENGTH*(start+12)/16),force))
    return response(tension,mass*LENGTH,values)


def section_reference(start):
    coarse, fine = hermite(start,64), hermite(start,128)
    grid = errors(coarse,fine)
    grid['tension_n'] = abs(coarse['tension_n']/fine['tension_n']-1)
    require(max(grid.values())<PROTOCOL['response_limit'],'Unresolved wire reference')
    before = smeared(start)
    return dict(start_sixteenths=start, reference=fine, refinement=grid, uniform=before,
                errors=errors(before,fine))


class PianoWireMeasurement:
    def baseline(self):
        rows = list(scale_rows())
        return dict(protocol=PROTOCOL, audit=rows,
                    scale=[scale_reference(ScaleEntry(**r['entry'])) for r in rows if r['expected']],
                    sections=[section_reference(start) for start in (1,2,3)],
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    scale_sha256=sha256(Path(__file__).with_name('piano_string_scale.py').read_bytes()).hexdigest())


class PianoWireConfig(Config):
    def get_wire_measurement_class(self):
        return PianoWireMeasurement

    def configure(self):
        super().configure()
        self.register(PianoWireMeasurement,self.get_wire_measurement_class(),singleton=True)
