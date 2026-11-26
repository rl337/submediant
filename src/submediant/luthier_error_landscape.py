"""Bounded coherent mean-spectrum cache for parameterized body assembly studies."""
from dataclasses import dataclass
from itertools import combinations_with_replacement
import numpy as np
from .component_model import require,integer
from .spectral_energy import BandEnergyAnalyzer


@dataclass(frozen=True)
class LandscapeOptions:
    max_basis: int=6
    max_frames: int=24000*90
    batch_size: int=128

    def __post_init__(self):
        integer(self.max_basis,1,8,'Basis count')
        integer(self.max_frames,24000,24000*300,'Observation frame budget')
        integer(self.batch_size,1,256,'Candidate batch size')


@dataclass(frozen=True)
class SpectralGram:
    cross_power: np.ndarray
    pairs: tuple
    basis_count: int


class LandscapeSpectra:
    def __init__(self,options:LandscapeOptions,energy:BandEnergyAnalyzer):
        self.options=options;self.energy=energy

    def prepare(self,basis):
        values=np.asarray(basis,dtype=float)
        require(values.ndim==2 and 1<=len(values)<=self.options.max_basis and 0<values.shape[1]<=self.options.max_frames,'Bounded basis required')
        require(np.isfinite(values).all(),'Nonfinite basis')
        o=self.energy.options;n=o.window_frames;half=n//2
        pairs=tuple(combinations_with_replacement(range(len(values)),2))
        cross=np.zeros((len(pairs),n//2+1));count=0
        for center in range(0,values.shape[1],o.hop_frames):
            block=np.zeros((len(values),n));left=max(0,center-half);right=min(values.shape[1],center+half)
            block[:,left-center+half:right-center+half]=values[:,left:right]
            block-=block.mean(axis=1)[:,None]
            z=np.fft.rfft(block*self.energy.window,axis=1)
            for row,(i,j) in enumerate(pairs):cross[row]+=(z[i]*z[j].conj()).real*(1 if i==j else 2)
            count+=1
        cross/=count*self.energy.normalization;cross[:,1:-1]*=2
        cross=np.frombuffer(cross.tobytes(),dtype=np.float64).reshape(cross.shape)
        return SpectralGram(cross,pairs,len(values))

    def power(self,gram,coefficients):
        c=np.asarray(coefficients,dtype=float)
        require(c.ndim==2 and c.shape[1]==gram.basis_count and 0<len(c)<=self.options.batch_size and np.isfinite(c).all(),'Invalid bounded coefficient batch')
        products=np.column_stack([c[:,i]*c[:,j] for i,j in gram.pairs])
        power=products@gram.cross_power
        bound=abs(products)@abs(gram.cross_power)
        require(np.all(power>=-2e-12*np.maximum(bound,1e-30)),'Materially negative coherent power')
        return np.maximum(power,0.)

    def scores(self,gram,coefficients,target,band_weights):
        target=np.asarray(target,dtype=float);total=float(target.sum())
        require(np.isfinite(target).all() and np.all(target>=0) and total>1e-30,'Positive finite reference required')
        p=self.power(gram,coefficients);difference=np.sqrt(p)-np.sqrt(target)
        error=difference**2;power=p.sum(axis=1)
        normalized=np.divide(p,power[:,None],out=np.zeros_like(p),where=power[:,None]>1e-30)
        shape=.5*np.sum((np.sqrt(normalized)-np.sqrt(target/total))**2,axis=1)
        # A silent prediction uses the documented maximal normalized shape mismatch.
        shape=np.where(power>1e-30,shape,1.)
        return dict(loss=error.sum(axis=1)/total,shape=shape,power_ratio=power/total,
            bands=error@band_weights.T/total,
            excess=np.maximum(difference,0.)**2@band_weights.T/total,
            missing=np.minimum(difference,0.)**2@band_weights.T/total)
