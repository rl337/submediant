"""Offline frequency-targeted mechanics checks; no instrument fitting."""
from dataclasses import dataclass
import numpy as np
from scipy import sparse, linalg
from scipy.sparse import linalg as spla
from .component_model import require
from .luthier_fholes import CutPlateSolver
from .luthier_cut_body import mass_basis, volume_load, CutPlateReduction, CutBodyOptions
from .luthier_spatial_body import SpatialOptions
from .luthier_geometry_body import PlateGeometry
from .luthier_source_inference import BodyInferenceConfig


@dataclass(frozen=True)
class WidebandOptions:
    maximum_dofs: int=300000
    shifts_hz: tuple=(600.,1200.,2400.,3600.,900.,1800.,3000.)
    sample_rate: int=24000
    def __post_init__(self):
        require(type(self.maximum_dofs) is int and 120000<=self.maximum_dofs<=400000,'Bounded offline mesh budget')
        require(self.shifts_hz==(600.,1200.,2400.,3600.,900.,1800.,3000.) and self.sample_rate==24000,'Version numerical protocol changes')


class WidebandPlateSolver(CutPlateSolver):
    def __init__(self,options,budget):super().__init__(options);self.budget=budget
    def maximum_degrees_of_freedom(self):return self.budget.maximum_dofs


class WidebandMechanics:
    def __init__(self,options:WidebandOptions):self.options=options

    def omega(self,hz):return 2*self.options.sample_rate*np.tan(np.pi*np.asarray(hz)/self.options.sample_rate)

    def reductions(self,system):
        ports=np.column_stack((system.force,volume_load(system),system.right))
        static=spla.splu(system.stiffness).solve(ports)
        basis=mass_basis(static,system.mass)
        alpha,beta=CutBodyOptions().damping();result={}
        for i,hz in enumerate(self.options.shifts_hz):
            w=float(self.omega(hz))
            factor=spla.splu(((1+1j*w*beta)*system.stiffness+(-w*w+1j*w*alpha)*system.mass).tocsc())
            frontier=factor.solve(ports.astype(complex))
            basis=mass_basis(np.column_stack((frontier.real,frontier.imag)),system.mass,basis)
            if i in (3,6):result['targeted4' if i==3 else 'targeted7']=self.project(system,ports,static,basis)
        return result

    @staticmethod
    def project(system,ports,static,basis):
        require(basis.shape[1]<=48,'Offline snapshot remains within48states')
        require(np.max(abs(basis.T@(system.mass@basis)-np.eye(basis.shape[1])))<1e-8,'Nonorthogonal targeted basis')
        k=basis.T@(system.stiffness@basis);k=(k+k.T)/2;b=basis.T@ports
        require(linalg.eigvalsh(k)[0]>0,'Nonpositive reduced stiffness')
        exact=ports.T@static;approx=b.T@linalg.solve(k,b,assume_a='pos')
        error=abs(exact-approx)/np.sqrt(np.outer(np.diag(exact),np.diag(exact)))
        require(error.max()<1e-7,'Static port compliance lost')
        return CutPlateReduction(system,ports,basis,k,b,exact,error)

    def patches(self,system,divisions):
        require(divisions in (4,8,12,16),'Registered wideband quadrature')
        nx,ny=system.material_mask.shape;ix,iy=np.where(system.material_mask)
        first=ix*(ny+1)+iy;corners=np.column_stack((first,first+ny+1,first+ny+2,first+1))
        ids=np.minimum(ix*divisions//nx,divisions-1)*divisions+np.minimum(iy*divisions//ny,divisions-1)
        counts=np.bincount(ids,minlength=divisions**2);require(np.all(counts>0),'Empty patch')
        centers=system.nodes[corners].mean(axis=1)
        xy=np.column_stack([np.bincount(ids,weights=centers[:,j],minlength=divisions**2)/counts for j in range(2)])
        matrix=sparse.coo_matrix((np.full(corners.size,system.hx*system.hy/4),
            (np.repeat(ids,4),(3*corners).ravel())),shape=(divisions**2,3*len(system.nodes))).tocsr()[:,system.free]
        np.testing.assert_allclose(np.asarray(matrix.sum(axis=0)).ravel(),volume_load(system),atol=1e-15,rtol=1e-12)
        return matrix,xy

    @staticmethod
    def auxiliary(plate,body_options,back,conductance):
        material=PlateGeometry(back,650.,12e9,1.5e9,.9e9,arch_height_m=0)
        mb,kb=material.modal(plate.length_m,plate.width_m,1,1)
        pb=np.sinc(plate.patch_length_m/(2*plate.length_m))*np.sinc(plate.patch_width_m/(2*plate.width_m))*np.cos(np.pi*plate.foot_spacing_m/(2*plate.width_m))
        vb=4*plate.length_m*plate.width_m/np.pi**2
        return mb,kb,pb,vb,1.2/conductance,1.2*343**2/(plate.length_m*plate.width_m*body_options.rib_depth_m)

    def direct(self,system,volume,plate,body_options,back,conductance,hz,prewarp=True):
        """Unreduced top solve and exact rank-two post/cavity coupling."""
        w=float(self.omega(hz)) if prewarp else 2*np.pi*hz
        alpha,beta=body_options.damping();ks=1+1j*w*beta;ms=-w*w+1j*w*alpha
        dynamic=(ks*system.stiffness+ms*system.mass).tocsc()
        ports=np.column_stack((system.force,system.right,volume));sol=spla.splu(dynamic).solve(ports.astype(complex))
        mb,kb,pb,vb,ma,kc=self.auxiliary(plate,body_options,back,conductance)
        db=ks*kb+ms*mb;da=ms*ma
        u=np.column_stack((system.right,volume));q=u.T@sol[:,1:]
        q+=np.outer([pb,vb],[pb,vb])/db+np.array([[0.,0.],[0.,1.]])/da
        gains=ks*np.array([body_options.post_stiffness_n_m,kc])
        correction=np.linalg.solve(np.eye(2)+gains[:,None]*q,gains*(u.T@sol[:,0]))
        top=sol[:,0]-sol[:,1:]@correction
        back_displacement=-(pb*correction[0]+vb*correction[1])/db
        air=-correction[1]/da
        post=system.right@top+pb*back_displacement;vol=volume@top+vb*back_displacement+air
        top_residual=dynamic@top+gains[0]*system.right*post+gains[1]*volume*vol-system.force
        residual=np.r_[top_residual,db*back_displacement+gains[0]*pb*post+gains[1]*vb*vol,da*air+gains[1]*vol]
        relative=float(np.linalg.norm(residual)/max(np.linalg.norm(system.force),1e-30))
        require(np.isfinite(relative) and relative<1e-6,'Direct coupled equilibrium residual too large')
        return top,back_displacement,air,relative

    def pressure(self,system,patches,divisions,plate,depth,state,receivers,hz,prewarp=True,aperture_separation=.064):
        require(0 < aperture_separation < plate.width_m, 'Apertures must lie inside the plate')
        matrix,xy=patches;top,back,air,_=state
        values=list(matrix@top);positions=[[*p,depth/2] for p in xy]
        for i in range(divisions):
            for j in range(divisions):
                area=plate.length_m*plate.width_m/np.pi**2*(np.cos(np.pi*i/divisions)-np.cos(np.pi*(i+1)/divisions))*(np.cos(np.pi*j/divisions)-np.cos(np.pi*(j+1)/divisions))
                values.append(area*back);positions.append([plate.length_m*((i+.5)/divisions-.5),plate.width_m*((j+.5)/divisions-.5),-depth/2])
        for side in (-1,1):values.append(air/2);positions.append([0.,side*aperture_separation/2,depth/2])
        o=SpatialOptions();positions=np.array(positions);n=np.arange(o.delay_taps);result=[]
        for receiver in receivers:
            distance=np.linalg.norm(positions-receiver,axis=1);delay=o.common_delay_frames+(distance-o.reference_distance_m)*24000/343
            taps=np.sinc(n[None,:]-delay[:,None])*np.kaiser(o.delay_taps,8.6);taps/=taps.sum(axis=1)[:,None];taps*=o.reference_distance_m/distance[:,None]
            response=taps@np.exp(-2j*np.pi*hz*n/24000)*np.exp(2j*np.pi*hz*o.common_delay_frames/24000)
            if not prewarp:response=o.reference_distance_m/distance*np.exp(-2j*np.pi*hz*(distance-o.reference_distance_m)/343)
            w=float(self.omega(hz)) if prewarp else 2*np.pi*hz
            result.append(-w*w*1.2/(4*np.pi)*(np.array(values)@response))
        return np.array(result)


class WidebandConfig(BodyInferenceConfig):
    """Compose offline frequency-targeted mechanics checks; no instrument fitting.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_wideband_options()``: ``WidebandOptions()``.
        * ``get_wideband_mechanics_class()``: ``WidebandMechanics``.

    Examples:
        >>> config = WidebandConfig()
        >>> type(config.get_wideband_options()).__name__
        'WidebandOptions'"""
    def get_wideband_options(self):return WidebandOptions()
    def get_wideband_mechanics_class(self):return WidebandMechanics
    def configure(self):
        super().configure();self.register_instance(WidebandOptions,self.get_wideband_options())
        self.register(WidebandMechanics,self.get_wideband_mechanics_class(),singleton=True)
