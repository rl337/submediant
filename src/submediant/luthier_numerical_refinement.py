"""Shared offline spectral refinement; no source-specific physics branches."""
from dataclasses import dataclass
from types import SimpleNamespace
import numpy as np
from scipy import sparse, linalg
from scipy.sparse import linalg as spla
from .component_model import require
from .luthier_cut_body import mass_basis, volume_load, CutPlateReduction
from .luthier_wideband import WidebandConfig, WidebandMechanics


@dataclass(frozen=True)
class NumericalRefinementOptions:
    """Versioned modal-tier and eigensolve inventories for convergence checks.

    ``tiers`` requests retained mode counts; a near-degenerate cluster may extend a
    tier. ``eigenvectors`` is the larger solve inventory, not the retained count.
    ``cluster_gap`` is the fixed relative cluster threshold 0.005. Supported tuples
    are validated together; insufficient inventory fails rather than cutting a cluster.

    Examples:
        >>> options = NumericalRefinementOptions()
        >>> options.tiers, options.eigenvectors
        ((48, 96, 144), 160)"""
    tiers: tuple = (48, 96, 144)
    eigenvectors: int = 160
    cluster_gap: float = .005
    def __post_init__(self):
        require((self.tiers,self.eigenvectors) in (((48,96,144),160),((144,256,384),416),((256,384,512),560),((256,384,512),640)) and self.cluster_gap == .005,
                'Version spectral refinement inventory changes')


class NumericalRefinement:
    """Build nested, cluster-complete reductions from one mechanical system.

    Injected mechanics and immutable inventory options separate equation evaluation
    from numerical policy. Reductions check eigensolve residuals, mass orthogonality
    and complete clusters before producing bases. Do not optimize acoustic loss on
    a candidate whose numerical qualification is unresolved."""
    def __init__(self, options: NumericalRefinementOptions, mechanics: WidebandMechanics):
        self.options = options
        self.mechanics = mechanics

    def reductions(self, system):
        k, m = system.stiffness, system.mass
        ports = np.column_stack((system.force, volume_load(system), system.right))
        factor = spla.splu(k)
        static = factor.solve(ports)
        inverse = spla.LinearOperator(k.shape, matvec=factor.solve, dtype=float)
        values, vectors = spla.eigsh(k, k=self.options.eigenvectors, M=m, sigma=0.,
            OPinv=inverse, which='LM', v0=np.linspace(1, 2, len(system.force)), tol=1e-9)
        order = np.argsort(values); values = values[order]; vectors = vectors[:, order]
        residual = np.linalg.norm(k@vectors-(m@vectors)*values, axis=0)/(np.linalg.norm(k@vectors, axis=0)+np.linalg.norm((m@vectors)*values, axis=0))
        require(values.min()>0 and residual.max()<1e-6, 'Unconverged spectral basis')
        require(np.max(abs(vectors.T@(m@vectors)-np.eye(len(values))))<1e-7, 'Invalid spectral mass')
        exact = ports.T@static; reductions = {}; counts = {}
        for tier in self.options.tiers:
            n = tier
            while n < len(values)-1 and np.sqrt(values[n]/values[n-1])-1 < self.options.cluster_gap:
                n += 1
            require(n < len(values)-1, f'Incomplete eigenvalue cluster at tier {tier}, reaches {n} of {len(values)} vectors; increase registered inventory')
            basis = mass_basis(static, m, vectors[:, :n])
            kr = basis.T@(k@basis); kr = (kr+kr.T)/2; b = basis.T@ports
            error = abs(b.T@linalg.solve(kr, b, assume_a='pos')-exact)/np.sqrt(np.outer(np.diag(exact), np.diag(exact)))
            require(error.max()<1e-7 and linalg.eigvalsh(kr)[0]>0, 'Static compliance or positivity lost')
            require(np.max(abs(basis.T@(m@basis)-np.eye(len(kr))))<1e-7, 'Invalid residual mass basis')
            reductions[tier] = CutPlateReduction(system, ports, basis, kr, b, exact, error)
            counts[str(tier)] = dict(eigenmodes=n, states=len(kr), nextOmittedHz=float(np.sqrt(values[n])/(2*np.pi)), staticError=float(error.max()))
        return reductions, values, vectors, dict(tiers=counts, eigenResidual=float(residual.max()))

    def response(self, reduced, patches, divisions, body_options, back, conductance, hz, receivers):
        """Evaluate the existing direct-coupling implementation on projected matrices."""
        b = reduced.projected_ports; n = len(b)
        projected = SimpleNamespace(stiffness=sparse.csc_matrix(reduced.stiffness),
            mass=sparse.eye(n, format='csc'), force=b[:,0], right=b[:,2])
        plate = reduced.system.options
        observations = (patches[0]@reduced.basis, patches[1]); result = []
        for frequency in hz:
            state = self.mechanics.direct(projected, b[:,1], plate, body_options, back, conductance, frequency)
            result.append(self.mechanics.pressure(projected, observations, divisions, plate,
                body_options.rib_depth_m, state, receivers, frequency))
        return np.array(result).T


class NumericalRefinementConfig(WidebandConfig):
    """Compose shared offline spectral refinement; no source-specific physics branches.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_numerical_refinement_options()``: ``NumericalRefinementOptions()``.
        * ``get_numerical_refinement_class()``: ``NumericalRefinement``.

    Examples:
        >>> config = NumericalRefinementConfig()
        >>> type(config.get_numerical_refinement_options()).__name__
        'NumericalRefinementOptions'"""
    def get_numerical_refinement_options(self): return NumericalRefinementOptions()
    def get_numerical_refinement_class(self): return NumericalRefinement
    def configure(self):
        super().configure()
        self.register_instance(NumericalRefinementOptions, self.get_numerical_refinement_options())
        self.register(NumericalRefinement, self.get_numerical_refinement_class(), singleton=True)
