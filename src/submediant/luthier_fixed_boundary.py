"""Nested fixed raster boundaries and enriched research modal banks."""
from dataclasses import dataclass, asdict
import numpy as np
from scipy import sparse, linalg
from .component_model import require, identity
from .luthier_fholes import CutPlateSolver
from .luthier_cut_body import volume_load
from .luthier_numerical_refinement import NumericalRefinementConfig
from .luthier_wideband import WidebandMechanics
from .luthier_spatial_body import SpatialBody, SpatialOptions
from .luthier_discretization import DiscretizationOptions, DiscretizationAnalyzer
from .luthier_oversampled_body import OversampledBodyOptions, OversampledBodyRenderer
from .luthier_resonance_attribution import ResonanceAttributionOptions, ResonanceAttributor


@dataclass(frozen=True)
class FixedBoundaryOptions:
    """Registered nested-mesh resource envelope, not a free fitting parameter.

    Supported pairs are 500000 DOFs with factors (1,2,3), or the opt-in 900000 DOF
    family study with factors (1,2,3,4). Boundary raster identity must stay fixed
    while comparing meshes. A larger budget alone does not establish convergence.

    Examples:
        >>> FixedBoundaryOptions().factors
        (1, 2, 3)
        >>> FixedBoundaryOptions(900000, (1, 2, 3, 4)).maximum_dofs
        900000"""
    maximum_dofs: int = 500000
    factors: tuple = (1, 2, 3)
    def __post_init__(self):
        require((self.maximum_dofs,self.factors) in ((500000,(1,2,3)),(900000,(1,2,3,4))), 'Version nested mesh budget changes')


@dataclass(frozen=True)
class FixedCutBoundary:
    length: float
    width: float
    holes: np.ndarray
    def __post_init__(self):
        a=np.asarray(self.holes)
        require(a.ndim==2 and a.dtype==bool and all(n>1 for n in a.shape), 'Boolean base raster required')
        require(np.isfinite([self.length,self.width]).all() and self.length>0 and self.width>0, 'Positive rectangle required')
        object.__setattr__(self,'holes',np.frombuffer(a.tobytes(),dtype=bool).reshape(a.shape))

    def contains(self,x,y,kind='f',area=None):
        x,y=np.broadcast_arrays(x,y)
        require(np.all(abs(x)<self.length/2) and np.all(abs(y)<self.width/2), 'Expected interior mesh centers')
        ix=np.floor((x/self.length+.5)*self.holes.shape[0]).astype(int)
        iy=np.floor((y/self.width+.5)*self.holes.shape[1]).astype(int)
        return self.holes[ix,iy]

    @classmethod
    def from_shape(cls,plate,shape,spacing,area):
        nx=int(np.ceil(plate.length_m/spacing));ny=int(np.ceil(plate.width_m/spacing))
        x=(np.arange(nx)+.5)*plate.length_m/nx-plate.length_m/2
        y=(np.arange(ny)+.5)*plate.width_m/ny-plate.width_m/2
        return cls(plate.length_m,plate.width_m,shape.contains(x[:,None],y[None,:],'f',area))


class FixedBoundaryPlateSolver(CutPlateSolver):
    def __init__(self,plate,boundary,factor,options):
        super().__init__(plate)
        require(factor in options.factors and type(factor) is int, 'Registered refinement factor required')
        require(plate.length_m==boundary.length and plate.width_m==boundary.width, 'Boundary rectangle mismatch')
        self.boundary=boundary;self.factor=factor;self.budget=options
    def maximum_degrees_of_freedom(self):return self.budget.maximum_dofs
    def grid_counts(self,spacing):return tuple(n*self.factor for n in self.boundary.holes.shape)
    def assemble_fixed(self,spacing,area):
        system=super().assemble(self.boundary,'f',spacing,area)
        expected=np.repeat(np.repeat(~self.boundary.holes,self.factor,axis=0),self.factor,axis=1)
        require(np.array_equal(system.material_mask,expected),'Represented boundary moved')
        return system


class FixedBoundaryGeometry:
    def __init__(self,options:FixedBoundaryOptions):self.options=options
    def patches(self,system,boundary,factor,divisions=16):
        require(divisions in (4,16) and factor in self.options.factors,'Registered radiation inventory required')
        nx,ny=system.material_mask.shape;bx,by=boundary.holes.shape
        require((nx,ny)==(bx*factor,by*factor),'Nested shape mismatch')
        ix,iy=np.where(system.material_mask);first=ix*(ny+1)+iy
        corners=np.column_stack((first,first+ny+1,first+ny+2,first+1))
        ids=((ix//factor)*divisions//bx)*divisions+(iy//factor)*divisions//by
        counts=np.bincount(ids,minlength=divisions**2);require(np.all(counts>0),'Empty radiation patch')
        centers=system.nodes[corners].mean(axis=1)
        xy=np.column_stack([np.bincount(ids,weights=centers[:,j],minlength=divisions**2)/counts for j in range(2)])
        matrix=sparse.coo_matrix((np.full(corners.size,system.hx*system.hy/4),
            (np.repeat(ids,4),(3*corners).ravel())),shape=(divisions**2,3*len(system.nodes))).tocsr()[:,system.free]
        np.testing.assert_allclose(np.asarray(matrix.sum(axis=0)).ravel(),volume_load(system),atol=1e-15,rtol=1e-12)
        return matrix,xy


@dataclass(frozen=True)
class EnrichedModalBank:
    """Offline artifact only; does not relax the native SpatialBody contract."""
    filters: np.ndarray
    observations: np.ndarray
    positions: np.ndarray
    compact: np.ndarray
    squared_frequency: np.ndarray
    damping: np.ndarray
    force: np.ndarray
    options: SpatialOptions
    case_identity: str
    sample_rate: int = 24000
    def __post_init__(self):
        for name in ('filters','observations','positions','compact','squared_frequency','damping','force'):
            a=np.asarray(getattr(self,name),dtype=float);require(np.isfinite(a).all(),'Finite enriched bank required')
            object.__setattr__(self,name,np.frombuffer(a.tobytes(),dtype=float).reshape(a.shape))
        n=len(self.filters)
        require(self.sample_rate==24000 and type(self.options) is SpatialOptions and isinstance(self.case_identity,str) and len(self.case_identity)==64,'Typed physical-case identity required')
        require(3<=n<=646 and self.filters.shape==(n,6),'Bounded research modal bank required')
        require(self.observations.shape==(len(self.positions),n) and self.positions.shape[1:]==(3,),'Observation mismatch')
        require(all(getattr(self,k).shape==(n,) for k in ('compact','squared_frequency','damping','force')),'Modal data mismatch')
        require(np.all(self.squared_frequency>0) and np.all(self.damping>0),'Positive modal mechanics required')
        require(all(row[3]==1 and max(abs(np.roots(row[3:])))<1 for row in self.filters),'Stable enriched filters required')
        np.testing.assert_allclose(self.filters,DiscretizationAnalyzer.coefficients(self.squared_frequency,self.damping,self.force,self.sample_rate),rtol=1e-12,atol=1e-14)
    kernels=SpatialBody.kernels
    modal_transfer=SpatialBody.modal_transfer
    transfer=SpatialBody.transfer

    def components(self,hz,receiver,continuous=False):
        hz=np.asarray(hz);omega=2*np.pi*hz
        if continuous:
            distance=np.linalg.norm(self.positions-np.asarray(receiver),axis=1)
            propagation=self.options.reference_distance_m/distance[:,None]*np.exp(-1j*omega[None,:]*(distance[:,None]-self.options.reference_distance_m)/343)
            modal=self.force[:,None]*(-omega**2)/(self.squared_frequency[:,None]-omega**2+1j*self.damping[:,None]*omega)
            return (self.observations.T@propagation)*modal
        kernels=self.kernels(receiver)
        phase=np.exp(-1j*omega[None,:]*np.arange(kernels.shape[1])[:,None]/24000)
        return (kernels@phase)*self.modal_transfer(hz)*np.exp(1j*omega*self.options.common_delay_frames/24000)


class EnrichedBodyCompiler:
    def __init__(self,mechanics:WidebandMechanics,analyzer:DiscretizationAnalyzer):
        self.mechanics=mechanics;self.analyzer=analyzer
    def compile(self,reduced,patches,divisions,options,back,conductance,aperture_separation=.064):
        plate=reduced.system.options;b=reduced.projected_ports;n=len(b)
        require(0 < aperture_separation < plate.width_m, 'Apertures must lie inside the plate')
        mb,kb,pb,vb,ma,kc=self.mechanics.auxiliary(plate,options,back,conductance)
        mass=np.r_[np.ones(n),mb,ma];post=np.r_[b[:,2],pb,0.];volume=np.r_[b[:,1],vb,1.]
        stiffness=linalg.block_diag(reduced.stiffness,kb,0.)+options.post_stiffness_n_m*np.outer(post,post)+kc*np.outer(volume,volume)
        inv=1/np.sqrt(mass);values,vectors=linalg.eigh(stiffness*np.outer(inv,inv))
        require(values.min()>0,'Positive coupled mechanics required')
        force=vectors.T@(np.r_[b[:,0],0.,0.]*inv)
        rows=[];positions=[];top,xy=patches;depth=options.rib_depth_m
        for row,point in zip(top@reduced.basis,xy):rows.append(np.r_[row,0.,0.]);positions.append([*point,depth/2])
        for i in range(divisions):
            for j in range(divisions):
                area=plate.length_m*plate.width_m/np.pi**2*(np.cos(np.pi*i/divisions)-np.cos(np.pi*(i+1)/divisions))*(np.cos(np.pi*j/divisions)-np.cos(np.pi*(j+1)/divisions))
                row=np.zeros(n+2);row[n]=area;rows.append(row)
                positions.append([plate.length_m*((i+.5)/divisions-.5),plate.width_m*((j+.5)/divisions-.5),-depth/2])
        for side in (-1,1):
            row=np.zeros(n+2);row[-1]=.5;rows.append(row);positions.append([0.,side*aperture_separation/2,depth/2])
        observations=1.2/(4*np.pi)*(np.array(rows)*inv)@vectors
        alpha,beta=options.damping();damping=alpha+beta*values
        filters=self.analyzer.coefficients(values,damping,force,24000)
        case=identity(dict(plate=plate.payload(),body=asdict(options),back=back,conductance=conductance,stiffness=reduced.stiffness.tolist(),ports=b.tolist(),observations=observations.tolist(),positions=positions))
        return EnrichedModalBank(filters,observations,np.array(positions),observations.sum(axis=0),values,damping,force,SpatialOptions(back_thickness_m=back),case)


class FixedBoundaryConfig(NumericalRefinementConfig):
    """Compose nested fixed raster boundaries and enriched research modal banks.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_fixed_boundary_options()``: ``FixedBoundaryOptions()``.
        * ``get_fixed_boundary_geometry_class()``: ``FixedBoundaryGeometry``.
        * ``get_enriched_body_compiler_class()``: ``EnrichedBodyCompiler``.
        * ``get_discretization_options()``: ``DiscretizationOptions()``.
        * ``get_discretization_analyzer_class()``: ``DiscretizationAnalyzer``.
        * ``get_oversampled_body_options()``: ``OversampledBodyOptions()``.
        * ``get_oversampled_body_renderer_class()``: ``OversampledBodyRenderer``.
        * ``get_resonance_attribution_options()``: ``ResonanceAttributionOptions()``.
        * ``get_resonance_attributor_class()``: ``ResonanceAttributor``.

    Examples:
        >>> config = FixedBoundaryConfig()
        >>> type(config.get_fixed_boundary_options()).__name__
        'FixedBoundaryOptions'"""
    def get_fixed_boundary_options(self):return FixedBoundaryOptions()
    def get_fixed_boundary_geometry_class(self):return FixedBoundaryGeometry
    def get_enriched_body_compiler_class(self):return EnrichedBodyCompiler
    def get_discretization_options(self):return DiscretizationOptions()
    def get_discretization_analyzer_class(self):return DiscretizationAnalyzer
    def get_oversampled_body_options(self):return OversampledBodyOptions()
    def get_oversampled_body_renderer_class(self):return OversampledBodyRenderer
    def get_resonance_attribution_options(self):return ResonanceAttributionOptions()
    def get_resonance_attributor_class(self):return ResonanceAttributor
    def configure(self):
        super().configure()
        self.register_instance(FixedBoundaryOptions,self.get_fixed_boundary_options())
        self.register(FixedBoundaryGeometry,self.get_fixed_boundary_geometry_class(),singleton=True)
        self.register_instance(DiscretizationOptions,self.get_discretization_options())
        self.register(DiscretizationAnalyzer,self.get_discretization_analyzer_class(),singleton=True)
        self.register_instance(OversampledBodyOptions,self.get_oversampled_body_options())
        self.register(OversampledBodyRenderer,self.get_oversampled_body_renderer_class(),singleton=True)
        self.register(EnrichedBodyCompiler,self.get_enriched_body_compiler_class(),singleton=True)
        self.register_instance(ResonanceAttributionOptions,self.get_resonance_attribution_options())
        self.register(ResonanceAttributor,self.get_resonance_attributor_class(),singleton=True)
