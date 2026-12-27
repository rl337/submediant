"""Offline free-free beam inversion for explicitly effective undercut geometry."""
from dataclasses import dataclass,asdict
import math
import numpy as np
from scipy.linalg import eigh,qr
from scipy.optimize import least_squares
from pyiv import Config
from .component_model import integer,number,require


@dataclass(frozen=True)
class UndercutShape:
    depth_fraction: float
    span_fraction: float
    flat_fraction: float=0.
    def __post_init__(self):
        number(self.depth_fraction,0,.8,'undercut depth fraction')
        number(self.span_fraction,.2,.9,'undercut span fraction')
        number(self.flat_fraction,0,.7,'undercut flat fraction')
    def thickness(self,x):
        u=(np.asarray(x)-.5)/self.span_fraction
        if self.flat_fraction:
            r=2*np.abs(u);t=np.clip((r-self.flat_fraction)/(1-self.flat_fraction),0,1)
            return 1-self.depth_fraction*np.where(r<1,np.cos(np.pi*t/2)**2,0)
        return 1-self.depth_fraction*np.where(np.abs(u)<.5,np.cos(np.pi*u)**2,0)


@dataclass(frozen=True)
class BeamModes:
    angular_frequencies: tuple[float,...]
    rigid_residual: float
    eigen_residual: float
    mass_orthogonality_error: float
    @property
    def ratios(self):return np.asarray(self.angular_frequencies)/self.angular_frequencies[0]


class FreeBarSolver:
    implementation_id='submediant.quadrature-free-beam-v2'
    def matrices(self,shape,elements):
        require(isinstance(shape,UndercutShape),'Expected bounded undercut shape')
        integer(elements,8,128,'beam element count')
        n=2*(elements+1);length=1/elements
        stiffness=np.zeros((n,n));mass=np.zeros((n,n))
        points,weights=np.polynomial.legendre.leggauss(4)
        for i in range(elements):
            indices=np.arange(2*i,2*i+4);ke=np.zeros((4,4));me=np.zeros((4,4))
            # Split new-family integration at contour joins, keeping the original
            # q=0 quadrature path exactly intact for archived regression checks.
            cuts=[0.,1.]
            if shape.flat_fraction:
                joins=[.5+sign*shape.span_fraction*f/2 for sign in (-1,1) for f in (1,shape.flat_fraction)]
                cuts=sorted(cuts+[(x-i*length)/length for x in joins if i*length<x<(i+1)*length])
            quadrature=[(a+(point+1)*(b-a)/2,weight*(b-a)) for a,b in zip(cuts,cuts[1:]) for point,weight in zip(points,weights)]
            for s,weight in quadrature:
                x=(i+s)*length;h=float(shape.thickness(x))
                basis=np.array([1-3*s*s+2*s**3,length*(s-2*s*s+s**3),3*s*s-2*s**3,length*(-s*s+s**3)])
                curvature=np.array([(-6+12*s)/length**2,(-4+6*s)/length,(6-12*s)/length**2,(-2+6*s)/length])
                # Unit E, rho, width, outer thickness and length. I = h^3/12.
                ke+=weight*length/2*h**3/12*np.outer(curvature,curvature)
                me+=weight*length/2*h*np.outer(basis,basis)
            stiffness[np.ix_(indices,indices)]+=ke;mass[np.ix_(indices,indices)]+=me
        return stiffness,mass
    def solve(self,shape,elements=32,count=4):
        integer(count,1,6,'flexible mode count')
        stiffness,mass=self.matrices(shape,elements);n=len(mass)
        rigid=np.zeros((n,2));rigid[::2,0]=1
        rigid[::2,1]=np.linspace(-.5,.5,elements+1);rigid[1::2,1]=1
        rigid_error=float(np.linalg.norm(stiffness@rigid)/(np.linalg.norm(stiffness)*np.linalg.norm(rigid)))
        require(rigid_error<1e-12,'Beam stiffness does not preserve rigid motion')
        # Q's remaining columns satisfy R^T M Z = 0: free motion is projected,
        # never removed by clamping an endpoint or discarding arbitrary roots.
        basis=qr(mass@rigid,mode='full',check_finite=False)[0][:,2:]
        k=basis.T@stiffness@basis;m=basis.T@mass@basis
        values,vectors=eigh((k+k.T)/2,(m+m.T)/2,subset_by_index=(0,count-1),check_finite=False)
        require(np.isfinite(values).all() and (values>0).all(),'Nonpositive flexible eigenvalue')
        modes=basis@vectors;kv=stiffness@modes;mv=(mass@modes)*values
        residual=float(np.max(np.linalg.norm(kv-mv,axis=0)/(np.linalg.norm(kv,axis=0)+np.linalg.norm(mv,axis=0))))
        orthogonal=float(np.max(np.abs(modes.T@mass@modes-np.eye(count))))
        require(residual<2e-5 and orthogonal<1e-7,'Beam eigensystem failed residual/orthogonality checks')
        return BeamModes(tuple(float(v) for v in np.sqrt(values)),rigid_error,residual,orthogonal)


@dataclass(frozen=True)
class GeometryFitOptions:
    max_nfev: int=60
    flat_fraction: float=0.
    def __post_init__(self):
        integer(self.max_nfev,1,100,'geometry fit budget')
        number(self.flat_fraction,0,.7,'fixed undercut flat fraction')


class GeometryFitter:
    def __init__(self,solver: FreeBarSolver,options: GeometryFitOptions):self.solver,self.options=solver,options
    def shape(self,x):return UndercutShape(float(.8*x[0]),float(.2+.7*x[1]),self.options.flat_fraction)
    @staticmethod
    def coordinates(shape):return np.array([shape.depth_fraction/.8,(shape.span_fraction-.2)/.7])
    def residual(self,x,targets,elements):
        ratios=self.solver.solve(self.shape(x),elements,3).ratios[1:]
        return (1200*np.log2(ratios/(targets[:,1:]/targets[:,0,None]))).ravel()
    def jacobian(self,x,targets,elements,step=1e-3):
        columns=[]
        for axis in range(2):
            lower=x.copy();upper=x.copy();lower[axis]=max(0,x[axis]-step);upper[axis]=min(1,x[axis]+step)
            columns.append((self.residual(upper,targets,elements)-self.residual(lower,targets,elements))/(upper[axis]-lower[axis]))
        return np.column_stack(columns)
    def optimize(self,targets,start,elements):
        result=least_squares(lambda x:self.residual(x,targets,elements),start,
            jac=lambda x:self.jacobian(x,targets,elements),bounds=(np.zeros(2),np.ones(2)),
            max_nfev=self.options.max_nfev,ftol=1e-8,xtol=1e-8,gtol=1e-6)
        return dict(shape=asdict(self.shape(result.x)),coordinates=result.x.tolist(),
                    rms_cents=float(np.sqrt(np.mean(result.fun**2))),residual_cents=result.fun.tolist(),
                    converged=bool(result.success),nfev=int(result.nfev),termination=str(result.message),
                    at_bounds=[bool(v<1e-4 or v>1-1e-4) for v in result.x])
    def fit(self,targets):
        targets=np.asarray(targets,dtype=float)
        require(targets.ndim==2 and targets.shape[1]==3 and 1<=len(targets)<=24 and np.isfinite(targets).all()
                and (targets>0).all() and (np.diff(targets,axis=1)>0).all(),'Expected ordered positive modal triplets')
        starts=[(d,s) for d in (.15,.5,.85) for s in (.15,.5,.85)]
        trials=[dict(start=list(start),**self.optimize(targets,start,32)) for start in starts]
        candidates=[]
        for trial in sorted(trials,key=lambda r:r['rms_cents']):
            if not any(np.linalg.norm(np.array(trial['coordinates'])-np.array(c['coordinates']))<.005 for c in candidates):
                candidates.append(trial)
        refined=[self.optimize(targets,c['coordinates'],64) for c in candidates[:3]]
        best=min(refined,key=lambda r:r['rms_cents']);shape=UndercutShape(**best['shape']);x=np.array(best['coordinates'])
        coarse=self.solver.solve(shape,64);fine=self.solver.solve(shape,128)
        mesh_cents=1200*np.log2(fine.ratios/coarse.ratios)
        verified_residual=(1200*np.log2(fine.ratios[1:3]/(targets[:,1:]/targets[:,0,None]))).ravel()
        jac=self.jacobian(x,targets,64);sv=np.linalg.svd(jac,compute_uv=False)
        alternate=self.jacobian(x,targets,64,step=.0005)
        return dict(best=best,starts=trials,refined_minima_found=refined,
            verified_ratios=fine.ratios.tolist(),verified_residual_cents=verified_residual.tolist(),
            mesh_64_to_128_cents=mesh_cents.tolist(),mesh_qualified=bool(np.max(np.abs(mesh_cents[:3]))<3),
            ratio_fit_within_10_cents=bool(np.max(np.abs(verified_residual))<10),
            rigid_residual=fine.rigid_residual,eigen_residual=fine.eigen_residual,mass_orthogonality_error=fine.mass_orthogonality_error,
            normalized_jacobian=jac.tolist(),jacobian_singular_values=sv.tolist(),
            jacobian_step_change=float(np.linalg.norm(alternate-jac)/max(np.linalg.norm(jac),1e-20)),
            span_unidentified=bool(shape.depth_fraction<1e-4),
            effective_scale_coefficient=fine.angular_frequencies[0]/(2*math.pi))


def illustrative_dimensions(shape,coefficient,fundamental,*,thickness_m=.02,modulus_pa=12e9,density_kg_m3=750.):
    require(isinstance(shape,UndercutShape),'Expected shape')
    number(coefficient,1e-6,100,'dimensionless frequency coefficient');number(fundamental,20,20000,'target fundamental')
    number(thickness_m,.001,.1,'assumed thickness');number(modulus_pa,1e8,1e11,'assumed modulus');number(density_kg_m3,100,2000,'assumed density')
    length=math.sqrt(thickness_m*math.sqrt(modulus_pa/density_kg_m3)*coefficient/fundamental)
    return dict(assumption='Arbitrary scale representative, not inferred physical material or measured dimensions',
        outer_thickness_m=thickness_m,modulus_pa=modulus_pa,density_kg_m3=density_kg_m3,length_m=length,
        undercut_length_m=shape.span_fraction*length,minimum_thickness_m=thickness_m*(1-shape.depth_fraction),
        thickness_over_length=thickness_m/length,
        maximum_undercut_slope=thickness_m*shape.depth_fraction*math.pi/(shape.span_fraction*length*(1-shape.flat_fraction)))


class BarGeometryConfig(Config):
    """Compose offline free-free beam inversion for explicitly effective undercut geometry.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bar_solver_class()``: ``FreeBarSolver``.
        * ``get_geometry_fitter_class()``: ``GeometryFitter``.
        * ``get_geometry_fit_options()``: ``GeometryFitOptions()``.

    Examples:
        >>> config = BarGeometryConfig()
        >>> type(config.get_geometry_fit_options()).__name__
        'GeometryFitOptions'"""
    def get_bar_solver_class(self):return FreeBarSolver
    def get_geometry_fitter_class(self):return GeometryFitter
    def get_geometry_fit_options(self):return GeometryFitOptions()
    def configure(self):
        super().configure()
        self.register(FreeBarSolver,self.get_bar_solver_class(),singleton=True)
        self.register_instance(GeometryFitOptions,self.get_geometry_fit_options())
        self.register(GeometryFitter,self.get_geometry_fitter_class(),singleton=True)
