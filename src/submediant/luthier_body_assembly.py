"""Fixed-mechanics radiation observations and explicitly delayed assembly probes."""
from dataclasses import dataclass, asdict
import numpy as np
from scipy import signal, linalg
from .component_model import require, number, integer, identity, RATE
from .luthier_fholes import CutPlateOptions
from .luthier_cut_body import CutBodyOptions
from .luthier_geometry_body import PlateGeometry, CompiledGeometryBody


@dataclass(frozen=True)
class RadiationSnapshot:
    plate: CutPlateOptions
    options: CutBodyOptions
    conductance: float
    stiffness: tuple
    ports: tuple

    def __post_init__(self):
        require(type(self.plate) is CutPlateOptions and type(self.options) is CutBodyOptions,'Typed physical options required')
        number(self.conductance,.001,.2,'Conductance')
        k=np.asarray(self.stiffness,dtype=float);b=np.asarray(self.ports,dtype=float)
        require(k.ndim==2 and 3<=len(k)<=24 and k.shape==(len(k),len(k)) and b.shape==(len(k),3),'Invalid reduced port inventory')
        require(np.isfinite(k).all() and np.isfinite(b).all(),'Nonfinite port snapshot')
        require(np.max(abs(k-k.T))<=1e-9*np.max(abs(k)) and linalg.eigvalsh(k)[0]>0,'Nonpositive reduced stiffness')
        object.__setattr__(self,'stiffness',tuple(tuple(float(x) for x in row) for row in k))
        object.__setattr__(self,'ports',tuple(tuple(float(x) for x in row) for row in b))

    @classmethod
    def from_evidence(cls,e):
        p=e['plate']
        require(p.get('format')=='submediant.cut-plate-diagnostic' and p.get('version')==1,'Unsupported plate evidence')
        return cls(CutPlateOptions(**{k:v for k,v in p.items() if k not in ('format','version')}),
            CutBodyOptions(**e['options']),e['conductanceM'],e['reducedStiffness'],e['projectedPorts'])


class RadiationCompiler:
    def network(self,snapshot):
        require(type(snapshot) is RadiationSnapshot,'Typed snapshot required')
        o=snapshot.plate;opts=snapshot.options;k=np.array(snapshot.stiffness);b=np.array(snapshot.ports)
        # Reconstruct the archived fixed network. Default transfer parity is a gate;
        # this adapter neither re-solves the FEM nor changes its physical coefficients.
        back=PlateGeometry(.0035,650.,12e9,1.5e9,.9e9,arch_height_m=0)
        mb,kb=back.modal(o.length_m,o.width_m,1,1)
        ab=4*o.length_m*o.width_m/np.pi**2
        pb=np.sinc(o.patch_length_m/(2*o.length_m))*np.sinc(o.patch_width_m/(2*o.width_m))*np.cos(np.pi*o.foot_spacing_m/(2*o.width_m))
        n=len(k);mass=np.r_[np.ones(n),mb,1.2/snapshot.conductance]
        stiffness=linalg.block_diag(k,kb,0.)
        observation=np.zeros((3,n+2));observation[0,:n]=b[:,1];observation[1,n]=ab;observation[2,n+1]=1.
        volume=observation.sum(axis=0);post=np.r_[b[:,2],pb,0.]
        stiffness+=opts.post_stiffness_n_m*np.outer(post,post)
        stiffness+=1.2*343**2/(o.length_m*o.width_m*opts.rib_depth_m)*np.outer(volume,volume)
        return mass,stiffness,np.r_[b[:,0],0.,0.],observation

    def compile(self,snapshot):
        mass,k,force,observations=self.network(snapshot);inv=1/np.sqrt(mass)
        values,vectors=linalg.eigh(k*np.outer(inv,inv));require(np.all(values>0),'Nonpositive network')
        alpha,beta=snapshot.options.damping();damping=alpha+beta*values;t=2*RATE
        parts={}
        for name,obs in zip(('top','back','aperture'),observations):
            residues=1.2/(4*np.pi)*((obs*inv)@vectors)*(vectors.T@(force*inv));rows=[]
            for value,c,r in zip(values,damping,residues):
                den=t*t+c*t+value
                rows.append(tuple(float(v) for v in np.r_[r*t*t*np.array([1.,-2.,1.])/den,
                    [1.,2*(value-t*t)/den,(t*t-c*t+value)/den]]))
            parts[name]=CompiledGeometryBody(tuple(rows),identity(dict(snapshot=asdict(snapshot),observation=name)))
        return parts


def combine_radiation(parts,back=1.,aperture=1.):
    number(back,0,2,'Back observation weight');number(aperture,0,2,'Aperture observation weight')
    require(set(parts)=={'top','back','aperture'},'Three physical observation paths required')
    arrays=[np.array(parts[n].filters) for n in ('top','back','aperture')]
    require(all(a.shape==arrays[0].shape and np.array_equal(a[:,3:],arrays[0][:,3:]) for a in arrays),'Observation poles differ')
    rows=arrays[0].copy();rows[:,:3]+=back*arrays[1][:,:3]+aperture*arrays[2][:,:3]
    return CompiledGeometryBody(tuple(tuple(float(x) for x in row) for row in rows),identity(dict(parts={n:p.payload() for n,p in parts.items()},back=back,aperture=aperture)))


@dataclass(frozen=True)
class AssemblyOptions:
    crossover_hz: float=700.
    fir_taps: int=513
    max_frames: int=24000*90

    def __post_init__(self):
        number(self.crossover_hz,300,900,'Crossover')
        integer(self.fir_taps,129,2049,'FIR length');require(self.fir_taps%2==1,'Odd FIR length required')
        integer(self.max_frames,24000,24000*300,'Assembly frame budget')


class BodyAssembler:
    def __init__(self,options:AssemblyOptions):
        self.options=options
        self.sos=signal.butter(4,options.crossover_hz,fs=RATE,output='sos')
        hz=np.linspace(0,RATE/2,4097);magnitude=abs(signal.sosfreqz(self.sos,worN=hz,fs=RATE)[1])
        self.fir=signal.firwin2(options.fir_taps,hz,magnitude,fs=RATE,window='hann')
        self.delay=(options.fir_taps-1)//2

    def low(self,x,method):
        require(method in ('iir','aligned-fir'),'Unknown assembly method')
        x=np.asarray(x,dtype=float)
        require(x.ndim==1 and 0<len(x)<=self.options.max_frames and np.isfinite(x).all(),'Invalid bounded assembly waveform')
        if method=='iir':return signal.sosfilt(self.sos,x)
        # Causal FIR and delayed dry branch; remove ONLY the declared common delay
        # for the offline comparison. This is not a zero-latency native instrument.
        return signal.lfilter(self.fir,[1.],np.pad(x,(0,self.delay)))[self.delay:self.delay+len(x)]

    def transfer(self,hz,method):
        if method=='iir':return signal.sosfreqz(self.sos,worN=hz,fs=RATE)[1]
        require(method=='aligned-fir','Unknown assembly method')
        return signal.freqz(self.fir,[1.],worN=hz,fs=RATE)[1]*np.exp(2j*np.pi*np.asarray(hz)*self.delay/RATE)

    def features(self,drive,legacy,pressure,method,mix=.5):
        number(mix,0,1,'Physical replacement')
        require(set(pressure)=={'top','back','aperture'},'Physical observation paths required')
        return dict(direct=drive-mix*self.low(drive,method),legacy=legacy-mix*self.low(legacy,method),
            **{n:mix*self.low(y,method) for n,y in pressure.items()})

    def diagnostics(self):
        hz=np.linspace(0,900,901);a=self.transfer(hz,'iir');b=self.transfer(hz,'aligned-fir')
        at=self.transfer(np.array([self.options.crossover_hz]),'iir')[0]
        return dict(causalDelayFrames=self.delay,causalDelayMs=1000*self.delay/RATE,
            iirAtCutoffReal=float(at.real),iirAtCutoffImag=float(at.imag),
            oldPathMagnitudeAtHalfMix=float(abs(1-.5*at)),physicalPathMagnitudeAtHalfMix=float(abs(.5*at)),
            maximumLowMagnitudeDifference=float(np.max(abs(abs(a)-abs(b)))),
            qualification='FIR approximates the IIR magnitude but removes relative crossover phase after known common-delay compensation. Small magnitude differences remain a measured confound; offline diagnostic only.')
