"""Energy-derived, experimental connection interventions on an archived body.

Coordinates are plate outward-normal motion and outward aperture volume displacement.
Orientation-mismatch variants deliberately violate that geometry; they remain passive.
"""
from dataclasses import dataclass, asdict
import numpy as np
from scipy import linalg
from .component_model import require, number, identity, RATE
from .luthier_body_assembly import RadiationSnapshot
from .luthier_geometry_body import PlateGeometry, CompiledGeometryBody


@dataclass(frozen=True)
class CouplingOptions:
    post_mode: str = 'linked'
    cavity_mode: str = 'shared'
    post_factor: float = 1.

    def __post_init__(self):
        require(self.post_mode in ('linked','grounded','released','reversed'), 'Unknown post connection')
        require(self.cavity_mode in ('shared','grounded','reversed'), 'Unknown cavity connection')
        number(self.post_factor,.25,4.,'Post stiffness factor')


@dataclass(frozen=True)
class CouplingNetwork:
    mass: np.ndarray
    stiffness: np.ndarray
    force: np.ndarray
    observations: np.ndarray
    post: np.ndarray
    volume: np.ndarray
    post_spring: np.ndarray
    cavity_spring: np.ndarray

    def __post_init__(self):
        for name in self.__dataclass_fields__:
            a=np.asarray(getattr(self,name),dtype=float)
            require(np.isfinite(a).all(),'Nonfinite mechanical network')
            frozen=np.frombuffer(a.tobytes(),dtype=float).reshape(a.shape)
            object.__setattr__(self,name,frozen)
        n=len(self.mass)
        require(self.mass.shape==(n,) and np.all(self.mass>0),'Positive diagonal mass required')
        require(self.stiffness.shape==(n,n) and self.force.shape==(n,) and self.observations.shape==(3,n),'Invalid network dimensions')
        require(np.allclose(self.stiffness,self.stiffness.T) and linalg.eigvalsh(self.stiffness)[0]>0,'Nonpositive stiffness')

    def coordinates(self, signs):
        signs=np.asarray(signs,dtype=float)
        require(signs.shape==self.mass.shape and np.all(np.isin(signs,[-1.,1.])),'Coordinate reflections required')
        transform=np.outer(signs,signs)
        return CouplingNetwork(self.mass,self.stiffness*transform,self.force*signs,self.observations*signs,
            self.post*signs,self.volume*signs,self.post_spring*transform,self.cavity_spring*transform)


class CouplingCompiler:
    def __init__(self, options: CouplingOptions): self.options=options

    def network(self,snapshot):
        require(type(snapshot) is RadiationSnapshot,'Typed mechanical snapshot required')
        o=snapshot.plate; b=np.asarray(snapshot.ports); k=np.asarray(snapshot.stiffness); n=len(k)
        back=PlateGeometry(.0035,650.,12e9,1.5e9,.9e9,arch_height_m=0)
        mb,kb=back.modal(o.length_m,o.width_m,1,1)
        ab=4*o.length_m*o.width_m/np.pi**2
        pb=np.sinc(o.patch_length_m/(2*o.length_m))*np.sinc(o.patch_width_m/(2*o.width_m))*np.cos(np.pi*o.foot_spacing_m/(2*o.width_m))
        mass=np.r_[np.ones(n),mb,1.2/snapshot.conductance]
        obs=np.zeros((3,n+2));obs[0,:n]=b[:,1];obs[1,n]=ab;obs[2,n+1]=1.
        post=np.r_[b[:,2],pb,0.];volume=obs.sum(axis=0)
        if self.options.post_mode=='reversed':post[n]*=-1
        if self.options.cavity_mode=='reversed':volume[n]*=-1
        def spring(port,grounded):
            result=np.outer(port,port)
            if grounded:
                # Preserve each complete plate block: never diagonalize reduced top modes.
                result=linalg.block_diag(result[:n,:n],result[n:n+1,n:n+1],result[n+1:,n+1:])
            return result
        post_spring=snapshot.options.post_stiffness_n_m*self.options.post_factor*spring(post,self.options.post_mode=='grounded')
        if self.options.post_mode=='released':post_spring*=0
        cavity_spring=1.2*343**2/(o.length_m*o.width_m*snapshot.options.rib_depth_m)*spring(volume,self.options.cavity_mode=='grounded')
        stiffness=linalg.block_diag(k,kb,0.)+post_spring+cavity_spring
        return CouplingNetwork(mass,stiffness,np.r_[b[:,0],0.,0.],obs,post,volume,post_spring,cavity_spring)

    def compile(self,network,damping_options):
        inv=1/np.sqrt(network.mass)
        values,vectors=linalg.eigh(network.stiffness*np.outer(inv,inv))
        require(np.all(values>0),'Nonpositive coupled modes')
        alpha,beta=damping_options.damping();damping=alpha+beta*values;t=2*RATE;parts={}
        for name,obs in zip(('top','back','aperture'),network.observations):
            residues=1.2/(4*np.pi)*((obs*inv)@vectors)*(vectors.T@(network.force*inv));rows=[]
            for value,c,r in zip(values,damping,residues):
                den=t*t+c*t+value
                rows.append(tuple(float(v) for v in np.r_[r*t*t*np.array([1.,-2.,1.])/den,[1.,2*(value-t*t)/den,(t*t-c*t+value)/den]]))
            parts[name]=CompiledGeometryBody(tuple(rows),identity(dict(options=asdict(self.options),stiffness=network.stiffness.tolist(),mass=network.mass.tolist(),force=network.force.tolist(),observation=obs.tolist())))
        return parts

    def evidence(self,network,damping_options,hz):
        alpha,beta=damping_options.damping();m=np.diag(network.mass)
        eigen=linalg.eigvalsh(network.stiffness,m)
        ports=np.column_stack((network.force,network.observations.T,network.post))
        static=ports.T@linalg.solve(network.stiffness,ports,assume_a='pos')
        mobility=[];pressure=[]
        for f in hz:
            s=48000j*np.tan(np.pi*f/24000)
            x=linalg.solve((1+beta*s)*network.stiffness+(s*s+alpha*s)*m,network.force)
            mobility.append(s*network.force@x)
            pressure.append(1.2/(4*np.pi)*s*s*(network.observations@x))
        return dict(analogModeHz=(np.sqrt(eigen)/(2*np.pi)).tolist(),mappedModeHz=(RATE/np.pi*np.arctan(np.sqrt(eigen)/(2*RATE))).tolist(),
            staticPortOrder=['drive','top-volume','back-volume','aperture-volume','post-extension'],staticCompliance=static.tolist(),
            frequencyHz=hz.tolist(),mobilityReal=np.real(mobility).tolist(),mobilityImag=np.imag(mobility).tolist(),
            pressureReal=np.real(pressure).tolist(),pressureImag=np.imag(pressure).tolist(),
            minimumMass=float(network.mass.min()),minimumStiffnessEigenvalue=float(linalg.eigvalsh(network.stiffness)[0]),
            minimumDampingEigenvalue=float(linalg.eigvalsh(alpha*m+beta*network.stiffness)[0]),
            qualification='Generalized drive mobility; units follow archived drive port. Outward-normal geometry; back and air sign mismatches are diagnostics, not physically eligible candidates.')
