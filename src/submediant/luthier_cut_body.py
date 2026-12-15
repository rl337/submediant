"""Static-port-preserving cut-plate reduction and coupled monopole compilation.

The plate is a flat coupon. Its pressure output is an experimental low-frequency
model, not a reconstruction of a measured violin or a mechanical-mobility EQ.
"""
from dataclasses import dataclass, asdict
import numpy as np
from scipy import linalg, sparse
from scipy.sparse import linalg as spla
from .component_model import number, require, identity, RATE
from .luthier_fholes import CutPlateSolver
from .luthier_geometry_body import PlateGeometry, CompiledGeometryBody


@dataclass(frozen=True)
class CutBodyOptions:
    """Coupled top/back/post/cavity approximation and reduction controls.

    Soundpost stiffness is N/m; rib depth is metres. Damping ratio is dimensionless
    and its low/high anchors are Hz. Krylov levels control numerical reduction,
    not an extra physical resonance. Geometry and coupling are hypotheses; this
    reduced flat-plate system is not a complete carved-shell instrument."""
    rib_depth_m: float = .030
    post_stiffness_n_m: float = 60000.
    damping_ratio: float = .04
    damping_low_hz: float = 200.
    damping_high_hz: float = 900.
    levels: int = 6

    def __post_init__(self):
        for name, lo, hi in (('rib_depth_m', .02, .13), ('post_stiffness_n_m', 0, 300000),
                            ('damping_ratio', .01, .15), ('damping_low_hz', 50, 500),
                            ('damping_high_hz', 600, 2000)):
            number(getattr(self, name), lo, hi, name)
        require(type(self.levels) is int and 2 <= self.levels <= 8, 'Two to eight Krylov levels required')

    def damping(self):
        a, b = 2*np.pi*np.array([self.damping_low_hz, self.damping_high_hz])
        return 2*self.damping_ratio*a*b/(a+b), 2*self.damping_ratio/(a+b)


def volume_load(system):
    """Integral of transverse displacement over material, excluding the cuts."""
    nx, ny = system.material_mask.shape
    ix, iy = np.where(system.material_mask)
    first = ix*(ny+1)+iy
    corners = np.column_stack((first, first+ny+1, first+ny+2, first+1))
    load = np.zeros(3*len(system.nodes))
    np.add.at(load, (3*corners).ravel(), system.hx*system.hy/4)
    return load[system.free]


def mass_basis(columns, mass, existing=None):
    """Unit-scaled, twice-reorthogonalized block basis; no cross-unit rank test."""
    basis = [] if existing is None else [v.copy() for v in existing.T]
    for original in columns.T:
        norm = float(np.sqrt(original@(mass@original)))
        if norm == 0: continue
        v = original/norm
        for _ in range(2):
            if basis:
                q = np.column_stack(basis)
                v -= q@(q.T@(mass@v))
        residual = float(np.sqrt(max(0., v@(mass@v))))
        if residual > 1e-10: basis.append(v/residual)
    require(bool(basis), 'Empty reduction basis')
    return np.column_stack(basis)


@dataclass
class CutPlateReduction:
    system: object
    ports: np.ndarray
    basis: np.ndarray
    stiffness: np.ndarray
    projected_ports: np.ndarray
    static_ports: np.ndarray
    static_error: np.ndarray


class CutBodyCompiler:
    def __init__(self, options: CutBodyOptions, plate_solver: CutPlateSolver):
        self.options = options
        self.plate_solver = plate_solver

    def reduce(self, system, levels=None):
        levels = self.options.levels if levels is None else levels
        require(type(levels) is int and 2 <= levels <= 8, 'Bounded Krylov levels required')
        k, m = system.stiffness, system.mass
        ports = np.column_stack((system.force, volume_load(system), system.right))
        factor = spla.splu(k)
        static = factor.solve(ports)
        basis = mass_basis(static, m)
        frontier = basis.copy()
        for _ in range(1, levels):
            n = basis.shape[1]
            basis = mass_basis(factor.solve(m@frontier), m, basis)
            frontier = basis[:, n:]
            if not frontier.shape[1]: break
        require(basis.shape[1] <= 24, 'Reduction exceeds inventory')
        require(np.max(abs(basis.T@(m@basis)-np.eye(basis.shape[1]))) < 1e-8, 'Invalid reduced mass')
        kr = basis.T@(k@basis); kr = (kr+kr.T)/2
        br = basis.T@ports
        exact = ports.T@static
        approx = br.T@linalg.solve(kr, br, assume_a='pos')
        scale = np.sqrt(np.outer(np.diag(exact), np.diag(exact)))
        error = abs(approx-exact)/scale
        require(np.max(error) < 1e-7, 'Lost static multiport compliance')
        require(np.max(abs(exact-exact.T)/scale) < 1e-7, 'Nonreciprocal static ports')
        return CutPlateReduction(system, ports, basis, kr, br, exact, error)

    def back(self, system):
        o = system.options
        back = PlateGeometry(.0035, 650., 12e9, 1.5e9, .9e9, arch_height_m=0)
        mass, stiffness = back.modal(o.length_m, o.width_m, 1, 1)
        # Average sine displacement over the same finite right-foot post patch.
        post = (np.sinc(o.patch_length_m/(2*o.length_m)) *
                np.sinc(o.patch_width_m/(2*o.width_m)) *
                np.cos(np.pi*o.foot_spacing_m/(2*o.width_m)))
        return mass, stiffness, 4*o.length_m*o.width_m/np.pi**2, post

    def network(self, reduced, conductance):
        number(conductance, .001, .2, 'Aperture conductivity')
        o = reduced.system.options
        mb, kb, ab, pb = self.back(reduced.system)
        n = reduced.stiffness.shape[0]
        mass = np.r_[np.ones(n), mb, 1.2/conductance]
        stiffness = linalg.block_diag(reduced.stiffness, kb, 0.)
        force = np.r_[reduced.projected_ports[:, 0], 0., 0.]
        volume = np.r_[reduced.projected_ports[:, 1], ab, 1.]
        post = np.r_[reduced.projected_ports[:, 2], pb, 0.]
        cavity = o.length_m*o.width_m*self.options.rib_depth_m
        stiffness += self.options.post_stiffness_n_m*np.outer(post, post)
        stiffness += 1.2*343**2/cavity*np.outer(volume, volume)
        return mass, stiffness, force, volume

    def compile(self, reduced, conductance):
        mass, stiffness, force, volume = self.network(reduced, conductance)
        inv = 1/np.sqrt(mass)
        values, vectors = linalg.eigh(stiffness*np.outer(inv, inv))
        require(np.all(values > 0), 'Nonpositive coupled stiffness')
        alpha, beta = self.options.damping()
        damping = alpha+beta*values
        residues = 1.2/(4*np.pi)*((volume*inv)@vectors)*(vectors.T@(force*inv))
        filters = []
        t = 2*RATE
        for value, c, residue in zip(values, damping, residues):
            den = t*t+c*t+value
            filters.append(tuple(float(v) for v in np.r_[residue*t*t*np.array([1., -2., 1.])/den,
                [1., 2*(value-t*t)/den, (t*t-c*t+value)/den]]))
        evidence = dict(plate=reduced.system.options.payload(), options=asdict(self.options),
            conductanceM=conductance, reducedStiffness=reduced.stiffness.tolist(),
            projectedPorts=reduced.projected_ports.tolist(), assembledHz=(np.sqrt(values)/(2*np.pi)).tolist(),
            modalDampingRatio=(damping/(2*np.sqrt(values))).tolist(), pressureResidues=residues.tolist(),
            staticPortMatrix=reduced.static_ports.tolist(), staticPortNormalizedError=reduced.static_error.tolist(),
            removedAreaM2=float((~reduced.system.material_mask).sum()*reduced.system.hx*reduced.system.hy),
            dimension=len(values), rayleighAlpha=float(alpha), rayleighBeta=float(beta),
            qualification='Flat coupon with one flat back sine mode, right-foot post and cavity. Compact monopole at1m; all reduced modes retained and bilinear warped, not aliased. High-frequency poles are numerical closure, not validated acoustic modes.')
        return CompiledGeometryBody(tuple(filters), identity(evidence)), evidence

    def direct(self, system, frequencies, conductance):
        """Full sparse plate + exact small-port feedback, at bilinear-warped Hz."""
        ports = np.column_stack((system.force, volume_load(system), system.right))
        alpha, beta = self.options.damping()
        mb, kb, ab, pb = self.back(system)
        ma = 1.2/conductance
        cavity = system.options.length_m*system.options.width_m*self.options.rib_depth_m
        volume = np.array([0., 1., 0., ab, 1.])
        post = np.array([0., 0., 1., pb, 0.])
        springs = self.options.post_stiffness_n_m*np.outer(post, post)+1.2*343**2/cavity*np.outer(volume, volume)
        output = []; matrices = []
        for hz in frequencies:
            s = 2j*RATE*np.tan(np.pi*hz/RATE)
            factor = 1+beta*s
            dynamic = factor*system.stiffness+(s*s+alpha*s)*system.mass
            solved = spla.splu(dynamic.tocsc()).solve(ports.astype(complex))
            h = ports.T@solved
            receptance = linalg.block_diag(h, 1/(mb*(s*s+alpha*s)+factor*kb), 1/(ma*(s*s+alpha*s)))
            response = linalg.solve(np.eye(5)+receptance@(factor*springs), receptance[:, 0])
            output.append(1.2/(4*np.pi)*s*s*(volume@response))
            matrices.append(h)
        return np.array(output), np.array(matrices)

    def reduced_ports(self, reduced, frequencies):
        alpha, beta = self.options.damping()
        result = []
        for hz in frequencies:
            s = 2j*RATE*np.tan(np.pi*hz/RATE)
            dynamic = (1+beta*s)*reduced.stiffness+(s*s+alpha*s)*np.eye(len(reduced.stiffness))
            result.append(reduced.projected_ports.T@linalg.solve(dynamic, reduced.projected_ports))
        return np.array(result)


def response_error(approx, reference):
    require(np.isfinite(approx).all() and np.isfinite(reference).all(), 'Nonfinite response')
    norm = np.linalg.norm(reference); peak = np.max(abs(reference))
    require(norm > 1e-25 and peak > 1e-25, 'Unavailable response comparison')
    return dict(aggregate=float(np.linalg.norm(approx-reference)/norm), peakNormalized=float(np.max(abs(approx-reference))/peak))
