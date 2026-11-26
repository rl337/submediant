"""Finite-size point-volume quadrature for a flat body; not a boundary acoustic solve."""
from dataclasses import dataclass
import numpy as np
from scipy import linalg,signal,fft
from scipy.sparse import linalg as spla
from .component_model import require,number,RATE
from .luthier_body_assembly import RadiationSnapshot
from .luthier_coupling import CouplingCompiler,CouplingOptions,CouplingNetwork
from .luthier_geometry_body import PlateGeometry
from .luthier_cut_body import CutPlateReduction,CutBodyOptions,mass_basis,volume_load
from .luthier_fholes import CutPlateOptions


@dataclass(frozen=True)
class SpatialSnapshot:
    plate: CutPlateOptions
    options: CutBodyOptions
    conductance: float
    stiffness: tuple
    ports: tuple
    def __post_init__(self):
        require(type(self.plate) is CutPlateOptions and type(self.options) is CutBodyOptions,'Typed mechanics required')
        number(self.conductance,.001,.2,'Aperture conductivity')
        k=np.array(self.stiffness);b=np.array(self.ports)
        require(k.ndim==2 and 3<=len(k)<=48 and k.shape==(len(k),len(k)) and b.shape==(len(k),3),'Offline48-state snapshot bound')
        require(np.isfinite(k).all() and np.isfinite(b).all() and np.allclose(k,k.T) and linalg.eigvalsh(k)[0]>0,'Invalid reduced network')


@dataclass(frozen=True)
class SpatialReductionOptions:
    maximum_basis: int=48
    def __post_init__(self):require(self.maximum_basis==48,'Offline48-state reduction bound')


class SpatialReducer:
    def __init__(self,options:SpatialReductionOptions):self.options=options
    def reduce(self,system,levels):
        require(levels in (12,16),'Registered spatial reduction levels')
        ports=np.column_stack((system.force,volume_load(system),system.right))
        factor=spla.splu(system.stiffness);static=factor.solve(ports)
        basis=mass_basis(static,system.mass);frontier=basis.copy()
        for _ in range(1,levels):
            n=basis.shape[1];basis=mass_basis(factor.solve(system.mass@frontier),system.mass,basis);frontier=basis[:,n:]
            if not frontier.shape[1]:break
        require(basis.shape[1]<=self.options.maximum_basis,'Spatial reduction inventory exceeded')
        require(np.max(abs(basis.T@(system.mass@basis)-np.eye(basis.shape[1])))<1e-8,'Nonorthogonal spatial basis')
        k=basis.T@(system.stiffness@basis);k=(k+k.T)/2;b=basis.T@ports
        require(linalg.eigvalsh(k)[0]>0,'Nonpositive reduced plate')
        exact=ports.T@static;approx=b.T@linalg.solve(k,b,assume_a='pos');scale=np.sqrt(np.outer(np.diag(exact),np.diag(exact)))
        error=abs(exact-approx)/scale;require(error.max()<1e-7,'Static ports lost')
        return CutPlateReduction(system,ports,basis,k,b,exact,error)


@dataclass(frozen=True)
class SpatialOptions:
    back_thickness_m: float=.0035
    reference_distance_m: float=1.
    common_delay_frames: int=64
    delay_taps: int=129

    def __post_init__(self):
        number(self.back_thickness_m,.002,.005,'Back thickness')
        number(self.reference_distance_m,.5,3.,'Receiver distance')
        require(self.common_delay_frames==64 and self.delay_taps==129,'Fixed bounded delay protocol')


def patch_ports(system,basis,divisions):
    require(divisions in (2,4,8),'Bounded spatial quadrature')
    nx,ny=system.material_mask.shape;ix,iy=np.where(system.material_mask)
    first=ix*(ny+1)+iy;corners=np.column_stack((first,first+ny+1,first+ny+2,first+1))
    ids=np.minimum(ix*divisions//nx,divisions-1)*divisions+np.minimum(iy*divisions//ny,divisions-1)
    centers=system.nodes[corners].mean(axis=1);rows=[];positions=[]
    for i in range(divisions**2):
        mask=ids==i;require(mask.any(),'Empty radiation patch')
        load=np.zeros(3*len(system.nodes));np.add.at(load,(3*corners[mask]).ravel(),system.hx*system.hy/4)
        rows.append(load[system.free]@basis);positions.append(centers[mask].mean(axis=0))
    return np.array(rows),np.array(positions)


@dataclass(frozen=True)
class SpatialBody:
    filters: np.ndarray
    observations: np.ndarray
    positions: np.ndarray
    compact: np.ndarray
    options: SpatialOptions

    def __post_init__(self):
        for name in ('filters','observations','positions','compact'):
            a=np.asarray(getattr(self,name),dtype=float);require(np.isfinite(a).all(),'Nonfinite spatial body')
            object.__setattr__(self,name,np.frombuffer(a.tobytes(),dtype=float).reshape(a.shape))
        require(3<=len(self.filters)<=50 and self.filters.shape==(len(self.filters),6),'Offline50-mode bound')
        require(self.positions.shape==(len(self.observations),3) and self.observations.shape[1]==len(self.filters),'Spatial observation mismatch')
        require(self.compact.shape==(len(self.filters),),'Compact observation mismatch')
        require(all(row[3]==1 and max(abs(np.roots(row[3:])))<1 for row in self.filters),'Unstable spatial filters')

    def kernels(self,receiver=None,positions=None):
        if receiver is None:
            result=np.zeros((len(self.filters),self.options.delay_taps));result[:,self.options.common_delay_frames]=self.compact
            return result
        positions=self.positions if positions is None else np.asarray(positions)
        receiver=np.asarray(receiver,dtype=float)
        require(receiver.shape==(3,) and np.isfinite(receiver).all(),'Finite receiver required')
        distances=np.linalg.norm(positions-receiver,axis=1)
        require(np.min(distances)>.2,'Receiver too close to quadrature source')
        delays=self.options.common_delay_frames+(distances-self.options.reference_distance_m)*RATE/343.
        require(np.min(delays)>10 and np.max(delays)<self.options.delay_taps-10,'Propagation exceeds delay support')
        t=np.arange(self.options.delay_taps)
        taps=np.sinc(t[None,:]-delays[:,None])*np.kaiser(self.options.delay_taps,8.6)
        taps/=taps.sum(axis=1)[:,None]
        taps*=self.options.reference_distance_m/distances[:,None]
        return self.observations.T@taps

    def modal_transfer(self,hz):
        return np.array([signal.freqz(row[:3],row[3:],worN=hz,fs=RATE)[1] for row in self.filters])

    def transfer(self,hz,receiver=None,positions=None):
        kernels=self.kernels(receiver,positions)
        responses=np.array([signal.freqz(row,[1.],worN=hz,fs=RATE)[1] for row in kernels])
        return np.sum(self.modal_transfer(hz)*responses,axis=0)*np.exp(2j*np.pi*np.asarray(hz)*self.options.common_delay_frames/RATE)

    def regional_transfer(self,hz):return self.observations@self.modal_transfer(hz)

    def tail_frames(self):
        pole=max(abs(p) for row in self.filters for p in np.roots(row[3:]))
        require(pole<1,'Unstable spatial body')
        tail=int(np.ceil(np.log(1e-14)/np.log(pole)))
        require(tail<240000,'Modal tail exceeds10seconds')
        return tail

    def render_many(self,drive,receivers):
        drive=np.asarray(drive);require(drive.ndim==1 and len(drive)<=24000*90 and np.isfinite(drive).all(),'Bounded mono drive')
        n=fft.next_fast_len(len(drive)+self.tail_frames()+self.options.delay_taps)
        hz=np.fft.rfftfreq(n,1/RATE);modal=self.modal_transfer(hz)*np.fft.rfft(drive,n)[None,:]
        result=[]
        for receiver in receivers:
            spectrum=np.sum(modal*np.fft.rfft(self.kernels(receiver),n,axis=1),axis=0)
            causal=np.fft.irfft(spectrum,n)
            result.append(causal[self.options.common_delay_frames:self.options.common_delay_frames+len(drive)])
        return result

    def direct_render(self,drive,receiver=None):
        result=np.zeros(len(drive)+self.options.delay_taps-1)
        for row,kernel in zip(self.filters,self.kernels(receiver)):
            modal=signal.lfilter(row[:3],row[3:],np.pad(drive,(0,self.options.delay_taps-1)))
            result+=signal.lfilter(kernel,[1.],modal)
        d=self.options.common_delay_frames
        return result[d:d+len(drive)]


class SpatialBodyCompiler:
    def __init__(self,options:SpatialOptions):self.options=options

    def compile(self,snapshot,top_ports,top_positions,divisions,positions_depth=None):
        require(type(snapshot) in (RadiationSnapshot,SpatialSnapshot),'Typed mechanics required')
        n=len(snapshot.stiffness);o=snapshot.plate;b=np.array(snapshot.ports)
        original_back=PlateGeometry(.0035,650.,12e9,1.5e9,.9e9,arch_height_m=0)
        mb,kb=original_back.modal(o.length_m,o.width_m,1,1)
        mass=np.r_[np.ones(n),mb,1.2/snapshot.conductance]
        obs=np.zeros((3,n+2));obs[0,:n]=b[:,1];obs[1,n]=4*o.length_m*o.width_m/np.pi**2;obs[2,n+1]=1.
        post=np.r_[b[:,2],np.sinc(o.patch_length_m/(2*o.length_m))*np.sinc(o.patch_width_m/(2*o.width_m))*np.cos(np.pi*o.foot_spacing_m/(2*o.width_m)),0.]
        volume=obs.sum(axis=0);ps=snapshot.options.post_stiffness_n_m*np.outer(post,post)
        cs=1.2*343**2/(o.length_m*o.width_m*snapshot.options.rib_depth_m)*np.outer(volume,volume)
        base=CouplingNetwork(mass,linalg.block_diag(snapshot.stiffness,kb,0.)+ps+cs,np.r_[b[:,0],0.,0.],obs,post,volume,ps,cs)
        require(top_ports.shape==(divisions**2,n) and top_positions.shape==(divisions**2,2),'Invalid patch observation shapes')
        np.testing.assert_allclose(top_ports.sum(axis=0),np.array(snapshot.ports)[:,1],atol=1e-12,rtol=1e-8)
        o=snapshot.plate;oldback=PlateGeometry(.0035,650.,12e9,1.5e9,.9e9,arch_height_m=0)
        newback=PlateGeometry(self.options.back_thickness_m,650.,12e9,1.5e9,.9e9,arch_height_m=0)
        _,oldk=oldback.modal(o.length_m,o.width_m,1,1);mb,kb=newback.modal(o.length_m,o.width_m,1,1)
        mass=base.mass.copy();mass[n]=mb;k=base.stiffness.copy();k[n,n]+=kb-oldk
        network=CouplingNetwork(mass,k,base.force,base.observations,base.post,base.volume,base.post_spring,base.cavity_spring)
        obs=[];positions=[];depth=snapshot.options.rib_depth_m if positions_depth is None else positions_depth
        for row,xy in zip(top_ports,top_positions):obs.append(np.r_[row,0.,0.]);positions.append([*xy,depth/2])
        for i in range(divisions):
            for j in range(divisions):
                area=o.length_m*o.width_m/np.pi**2*(np.cos(np.pi*i/divisions)-np.cos(np.pi*(i+1)/divisions))*(np.cos(np.pi*j/divisions)-np.cos(np.pi*(j+1)/divisions))
                row=np.zeros(n+2);row[n]=area;obs.append(row)
                positions.append([o.length_m*((i+.5)/divisions-.5),o.width_m*((j+.5)/divisions-.5),-depth/2])
        for side in (-1,1):
            row=np.zeros(n+2);row[-1]=.5;obs.append(row);positions.append([0.,side*.032,depth/2])
        obs=np.array(obs);positions=np.array(positions);inv=1/np.sqrt(mass)
        values,vectors=linalg.eigh(k*np.outer(inv,inv));require(values.min()>0,'Nonpositive coupled body')
        force=vectors.T@(base.force*inv);projection=1.2/(4*np.pi)*(obs*inv)@vectors
        alpha,beta=snapshot.options.damping();t=2*RATE;filters=[]
        for w,c,f in zip(values,alpha+beta*values,force):
            den=t*t+c*t+w
            filters.append(np.r_[f*t*t*np.array([1.,-2.,1.])/den,[1.,2*(w-t*t)/den,(t*t-c*t+w)/den]])
        return SpatialBody(np.array(filters),projection,positions,projection.sum(axis=0),self.options)
