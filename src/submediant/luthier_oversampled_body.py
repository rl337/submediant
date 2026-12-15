"""Opt-in finite-waveform body rendering with shared multirate mechanics.

Resampling is whole-waveform. Only modal IIR filtering is block partitioned;
this adapter does not claim to be a realtime/streaming VM component.
"""
from dataclasses import dataclass
import numpy as np
from scipy import signal
from .component_model import require
from .luthier_discretization import DiscretizationConfig, DiscretizationAnalyzer


@dataclass(frozen=True)
class OversampledBodyOptions:
    factor: int = 8
    filter_half_frames: int = 64
    maximum_input_frames: int = 24000*90
    def __post_init__(self):
        require(type(self.factor) is int and self.factor in (1,2,4,8), 'Supported integer rate factor required')
        require(self.filter_half_frames == 64 and self.maximum_input_frames == 24000*90, 'Version finite-waveform budget changes')


class OversampledBodyRenderer:
    def __init__(self, options: OversampledBodyOptions, analyzer: DiscretizationAnalyzer):
        self.options = options; self.analyzer = analyzer

    def resampler(self):
        f = self.options.factor
        return np.ones(1) if f == 1 else signal.firwin(128*f+1, 1/f, window=('kaiser',14.))

    def kernels(self, body, receiver):
        f = self.options.factor; n = np.arange(128*f+1)
        if receiver is None:
            kernels = np.zeros((len(body.filters), len(n))); kernels[:,64*f] = body.compact
            return kernels
        receiver = np.asarray(receiver, dtype=float)
        require(receiver.shape==(3,) and np.isfinite(receiver).all(), 'Finite receiver required')
        distance = np.linalg.norm(body.positions-receiver, axis=1)
        delays = 64*f+(distance-body.options.reference_distance_m)*24000*f/343
        require(distance.min()>.2 and delays.min()>10*f and delays.max()<118*f, 'Unsupported receiver delay')
        taps = np.sinc(n[None,:]-delays[:,None])*np.kaiser(len(n),8.6)
        taps /= taps.sum(axis=1)[:,None]
        taps *= body.options.reference_distance_m/distance[:,None]
        return body.observations.T@taps

    def filters(self, body):
        if self.options.factor == 1: return body.filters
        return self.analyzer.coefficients(*self.analyzer.recover(body.filters), 24000*self.options.factor)

    def latency_frames(self): return 64 if self.options.factor == 1 else 192

    def render(self, body, drive, receiver=None, block_frames=4096, include_tail=False):
        drive = np.asarray(drive, dtype=float)
        require(drive.ndim==1 and 0<len(drive)<=self.options.maximum_input_frames and np.isfinite(drive).all(), 'Bounded finite mono drive required')
        require(type(block_frames) is int and block_frames>0, 'Positive internal block size required')
        f = self.options.factor; fir = self.resampler(); filters = self.filters(body)
        pole = max(abs(p) for row in filters for p in np.roots(row[3:]))
        require(0<pole<1, 'Stable modal filters required')
        tail = int(np.ceil(np.log(1e-14)/np.log(pole)))
        require(tail<240000*f, 'Modal tail exceeds ten seconds')
        extra = int(np.ceil(tail/f))+256 if include_tail else self.latency_frames()+256
        up = signal.upfirdn(fir*f, np.pad(drive,(0,extra)), up=f)
        total = np.zeros(len(up)+128*f)
        for row, kernel in zip(filters, self.kernels(body,receiver)):
            state = np.zeros(2); modal = np.empty_like(up)
            for start in range(0,len(up),block_frames):
                end = min(start+block_frames,len(up))
                modal[start:end],state = signal.lfilter(row[:3],row[3:],up[start:end],zi=state)
            total += signal.fftconvolve(modal,kernel)
        down = signal.upfirdn(fir,total,down=f)
        length = len(drive)+extra if include_tail else len(drive)
        result = down[self.latency_frames():self.latency_frames()+length].copy()
        require(len(result)==length and np.isfinite(result).all(), 'Invalid multirate output')
        result.flags.writeable=False
        return result

    def transfer(self, body, hz, receiver=None):
        """Exact multirate steady-state response, including every interpolation image."""
        hz = np.asarray(hz,dtype=float); f = self.options.factor
        require(hz.ndim==1 and np.isfinite(hz).all() and np.all((hz>=0)&(hz<=12000)), 'Base-rate frequencies required')
        fir = self.resampler(); filters = self.filters(body); kernels = self.kernels(body,receiver)
        result = np.zeros(len(hz),complex)
        for image in range(f):
            omega = 2*np.pi*(hz/24000+image)/f
            response = np.zeros(len(hz),complex)
            for row,kernel in zip(filters,kernels):
                response += signal.freqz(row[:3],row[3:],worN=omega)[1]*signal.freqz(kernel,[1.],worN=omega)[1]
            # Interpolation gain f cancels the 1/f image amplitude.
            response *= signal.freqz(fir,[1.],worN=omega)[1]**2
            result += response
        return result*np.exp(2j*np.pi*hz*self.latency_frames()/24000)


class OversampledBodyConfig(DiscretizationConfig):
    """Compose opt-in finite-waveform body rendering with shared multirate mechanics.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_oversampled_body_options()``: ``OversampledBodyOptions()``.
        * ``get_oversampled_body_renderer_class()``: ``OversampledBodyRenderer``.

    Examples:
        >>> config = OversampledBodyConfig()
        >>> type(config.get_oversampled_body_options()).__name__
        'OversampledBodyOptions'"""
    def get_oversampled_body_options(self): return OversampledBodyOptions()
    def get_oversampled_body_renderer_class(self): return OversampledBodyRenderer
    def configure(self):
        super().configure()
        self.register_instance(OversampledBodyOptions,self.get_oversampled_body_options())
        self.register(OversampledBodyRenderer,self.get_oversampled_body_renderer_class(),singleton=True)
