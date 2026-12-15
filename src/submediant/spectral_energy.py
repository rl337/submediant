"""Windowed spectral-energy shares, independent of synthesis and source material."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from math import ceil,floor
import wave
import struct
import numpy as np
from pyiv import Config
from .component_model import require,integer,number,identity

RATE=24000
DEFAULT_CENTERS=(45.,90.,180.,360.,720.,1440.,2600.,4000.,5800.,8200.,11000.)


@dataclass(frozen=True)
class BandAnalysisOptions:
    """FFT measurement protocol and retained legacy absolute-band partition.

    ``centers_hz`` contains 2–32 ascending centers below Nyquist (12 kHz).
    ``window_frames`` is a power of two from 128–8192, with ``hop_frames`` no
    larger than half the window. Defaults are 2048 samples and a 240-sample hop.
    ``quiet_dbfs`` gates displays, not accumulated summary energy. ``read_frames``
    bounds streaming chunks; ``max_windows`` bounds report size.
    New percentile diagnostics reuse this spectrum protocol but derive their
    reporting regions from reference energy instead of ``centers_hz``.

    >>> options = BandAnalysisOptions()
    >>> options.method()['sampleRate'], options.hop_frames
    (24000, 240)"""
    centers_hz: tuple[float,...]=DEFAULT_CENTERS
    window_frames: int=2048
    hop_frames: int=240
    quiet_dbfs: float=-70
    read_frames: int=4096
    max_windows: int=360000
    def __post_init__(self):
        require(isinstance(self.centers_hz,(tuple,list)) and 2<=len(self.centers_hz)<=32,'Expected 2–32 analysis bands')
        object.__setattr__(self,'centers_hz',tuple(self.centers_hz))
        for f in self.centers_hz:number(f,1,RATE/2-1,'band center Hz')
        require(all(a<b for a,b in zip(self.centers_hz,self.centers_hz[1:])),'Band centers must increase')
        integer(self.window_frames,128,8192,'analysis window');require(self.window_frames&(self.window_frames-1)==0,'Analysis window must be a power of two')
        integer(self.hop_frames,1,self.window_frames//2,'analysis hop');number(self.quiet_dbfs,-150,-10,'quiet threshold dBFS')
        integer(self.read_frames,1,65536,'analysis read size');integer(self.max_windows,1,1000000,'analysis record limit')
    def method(self):
        return dict(sampleRate=RATE,bandCentersHz=self.centers_hz,windowFrames=self.window_frames,hopFrames=self.hop_frames,quietDbfs=self.quiet_dbfs,
                    window='symmetric Hann',framing='centered; zero padding at selected clip boundaries',power='one-sided Parseval power of per-window demeaned channels; channel powers averaged',
                    weighting='log-frequency triangular partition with endpoint shoulders; sum of weights is one',aggregation='sum all analysis-window powers, then normalize once; display gating does not remove summary energy')


def partition(options):
    hz=np.fft.rfftfreq(options.window_frames,1/RATE);centers=np.asarray(options.centers_hz)
    weights=np.zeros((len(centers),len(hz)))
    weights[0,hz<=centers[0]]=1;weights[-1,hz>=centers[-1]]=1
    for i,(left,right) in enumerate(zip(centers[:-1],centers[1:])):
        mask=(hz>left)&(hz<right);u=(np.log(hz[mask])-np.log(left))/(np.log(right)-np.log(left))
        weights[i,mask]=1-u;weights[i+1,mask]=u
        weights[i,hz==left]=1;weights[i+1,hz==right]=1
    require(np.allclose(weights.sum(axis=0),1,atol=2e-15,rtol=0),'Invalid spectral-power partition')
    return weights


def immutable(values):
    a=np.asarray(values,dtype=np.float64);return np.frombuffer(a.tobytes(),dtype=np.float64).reshape(a.shape)


def _window_spectrum(values,window,normalization):
    centered=values-values.mean(axis=0)
    power=(abs(np.fft.rfft(centered*window[:,None],axis=0))**2).mean(axis=1)/normalization
    power[1:-1]*=2
    return power


@dataclass(frozen=True)
class SpectralEnergyAnalysis:
    options: BandAnalysisOptions
    source_sha256: str
    source_name: str
    start_frame: int
    sample_frames: int
    channels: int
    band_power: np.ndarray
    mean_power_spectrum: np.ndarray
    implementation_id: str='submediant.spectral-energy-share-v1'
    source_encoding: str='wav-file-bytes'
    def __post_init__(self):
        require(isinstance(self.options,BandAnalysisOptions),'Expected typed analysis options')
        integer(self.start_frame,0,10**12,'analysis start frame');integer(self.sample_frames,1,10**12,'analysis sample count');integer(self.channels,1,2,'analysis channels')
        require(isinstance(self.source_sha256,str) and len(self.source_sha256)==64 and all(c in '0123456789abcdef' for c in self.source_sha256),'Invalid analysis source digest')
        require(isinstance(self.source_name,str) and bool(self.source_name),'Missing analysis source name')
        require(isinstance(self.source_encoding,str) and bool(self.source_encoding),'Missing analysis source encoding')
        require(isinstance(self.implementation_id,str) and bool(self.implementation_id.strip()),'Missing analysis implementation identity')
        require(isinstance(self.band_power,np.ndarray) and self.band_power.shape==(ceil(self.sample_frames/self.options.hop_frames),len(self.options.centers_hz)),'Invalid analysis record shape')
        require(np.isfinite(self.band_power).all() and np.all(self.band_power>=0),'Invalid analysis powers')
        require(self.mean_power_spectrum.shape==(self.options.window_frames//2+1,) and np.isfinite(self.mean_power_spectrum).all() and np.all(self.mean_power_spectrum>=0),'Invalid mean spectrum')
        object.__setattr__(self,'band_power',immutable(self.band_power));object.__setattr__(self,'mean_power_spectrum',immutable(self.mean_power_spectrum))
    @property
    def active(self):return self.band_power.sum(axis=1)>=10**(self.options.quiet_dbfs/10)
    @property
    def composition_share(self):
        power=self.band_power.sum(axis=0);total=float(power.sum())
        return immutable(power/total) if total>0 else None
    @property
    def analysis_id(self):return identity((self.implementation_id,self.source_sha256,self.start_frame,self.sample_frames,self.options.method()))
    def report(self,display_seconds=.1):
        number(display_seconds,self.options.hop_frames/RATE,10,'display time bin')
        count=max(1,floor(display_seconds*RATE/self.options.hop_frames+.5));rows=[]
        threshold=10**(self.options.quiet_dbfs/10)
        for first in range(0,len(self.band_power),count):
            last=min(len(self.band_power),first+count);energy=self.band_power[first:last].mean(axis=0);total=float(energy.sum())
            center=(first+last-1)/2*self.options.hop_frames/RATE+self.start_frame/RATE
            rows.append(dict(seconds=center,shares=(energy/total).tolist() if total>=threshold else None))
        spectrum_total=float(self.mean_power_spectrum.sum())
        centers=self.options.centers_hz
        bands=[dict(centerHz=c,supportHz=[centers[i-1] if i else 0,centers[i+1] if i+1<len(centers) else RATE/2],label=f'{c:g} Hz'+(' lower shoulder' if i==0 else ' upper shoulder' if i==len(centers)-1 else '')) for i,c in enumerate(centers)]
        return dict(format='submediant.spectral-energy-share',version=1,implementationId=self.implementation_id,analysisId=self.analysis_id,source=self.source_name,sourceSha256=self.source_sha256,sourceEncoding=self.source_encoding,channels=self.channels,
                    startSeconds=self.start_frame/RATE,seconds=self.sample_frames/RATE,method=self.options.method(),bands=bands,shareUnits='fraction of analyzed total energy',
                    displayAggregation=dict(requestedSeconds=display_seconds,windowsPerBin=count,effectiveSeconds=count*self.options.hop_frames/RATE,finalBinWindows=(len(self.band_power)-1)%count+1),
                    compositionShare=None if self.composition_share is None else self.composition_share.tolist(),activeWindowFraction=float(self.active.mean()),timeline=rows,
                    meanSpectrumShare=(self.mean_power_spectrum/spectrum_total).tolist() if spectrum_total>0 else None,
                    limitations=['Absolute-frequency balance includes register, instrumentation and recording effects, not timbre alone.','Integrated band energy depends on band width; this is not spectral density.','Summary is a windowed estimate with zero-padded boundaries, not an exact full-sample-energy decomposition.','An 85.3 ms default window smears fast transitions; silence-gated percentages are undefined, not zero.'])


class BandEnergyAnalyzer:
    implementation_id='submediant.spectral-energy-share-v1'
    def __init__(self,options: BandAnalysisOptions):
        require(isinstance(options,BandAnalysisOptions),'Expected typed analysis options')
        self.options=options;self.window=immutable(np.hanning(options.window_frames))
        self.normalization=options.window_frames*float(np.dot(self.window,self.window))
        self.weights=immutable(partition(options))

    def analyze_samples(self,samples,*,sample_rate,source_name='decoded-float-audio'):
        """Analyze caller-owned normalized floats with the identical window protocol.

        Hash domain: ASCII prefix, little-endian (uint64 frames, uint32 channels,
        uint32 rate), then interleaved IEEE754 float64-LE; signed zero is preserved.
        Validation and hashing are tiled; the input is never copied as a whole.
        """
        require(type(sample_rate) is int and sample_rate==RATE,'Analysis requires a common 24 kHz rate')
        require(isinstance(samples,np.ndarray) and samples.dtype.kind=='f' and samples.ndim in (1,2),
                'Expected a floating mono/stereo sample array')
        values=samples[:,None] if samples.ndim==1 else samples
        count,channels=values.shape;o=self.options
        require(count>0 and channels in (1,2),'Expected nonempty mono/stereo samples')
        windows=ceil(count/o.hop_frames)
        require(windows<=o.max_windows,'Analysis record limit exceeded; select a shorter interval')
        require(isinstance(source_name,str) and bool(source_name),'Missing analysis source name')
        digest=sha256(b'submediant.float-spectral-source-v1\0'+struct.pack('<QII',count,channels,RATE))
        for first in range(0,count,o.read_frames):
            tile=values[first:first+o.read_frames]
            require(np.isfinite(tile).all() and np.max(np.abs(tile),initial=0)<=1,'Expected finite normalized float samples')
            digest.update(tile.astype('<f8').tobytes(order='C'))
        n=o.window_frames;half=n//2
        powers=np.empty((windows,len(o.centers_hz)));spectrum=np.zeros(n//2+1)
        for i,center in enumerate(range(0,count,o.hop_frames)):
            block=np.zeros((n,channels));left=max(0,center-half);right=min(count,center+half)
            block[left-(center-half):right-(center-half)]=values[left:right]
            p=_window_spectrum(block,self.window,self.normalization)
            powers[i]=self.weights@p;spectrum+=p
        return SpectralEnergyAnalysis(o,digest.hexdigest(),source_name,0,count,channels,powers,spectrum/windows,
            self.implementation_id,'float-spectral-source-v1: IEEE754-f64le; frame-major-interleaved; header=<QII frames,channels,rate; signed-zero-preserved')
    def analyze_wav(self,path,*,start_seconds=0,duration_seconds=None):
        path=Path(path);o=self.options;number(start_seconds,0,10**8,'analysis start')
        if duration_seconds is not None:number(duration_seconds,1/RATE,10**8,'analysis duration')
        digest=sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda:stream.read(65536),b''):digest.update(chunk)
        with wave.open(str(path),'rb') as source:
            require(source.getframerate()==RATE,'Analysis requires a common 24 kHz rate; convert with ffmpeg -ar 24000 first')
            require(source.getsampwidth()==2 and source.getcomptype()=='NONE' and source.getnchannels() in (1,2),'Analysis requires mono/stereo signed-16 PCM WAV')
            channels=source.getnchannels();start=floor(start_seconds*RATE+.5)
            count=source.getnframes()-start if duration_seconds is None else floor(duration_seconds*RATE+.5)
            require(count>0 and start+count<=source.getnframes(),'Analysis interval is empty or outside source')
            windows=ceil(count/o.hop_frames);require(windows<=o.max_windows,'Analysis record limit exceeded; select a shorter interval')
            source.setpos(start);n=o.window_frames;half=n//2;pending=np.zeros((half,channels));pending_start=-half;read=0
            w=self.window;normalization=self.normalization;weights=self.weights
            powers=np.empty((windows,len(o.centers_hz)));spectrum=np.zeros(n//2+1)
            for i,center in enumerate(range(0,count,o.hop_frames)):
                needed=center+half
                while pending_start+len(pending)<needed:
                    take=min(o.read_frames,count-read)
                    if take:
                        raw=source.readframes(take);require(len(raw)==take*channels*2,'Truncated PCM analysis input')
                        values=np.frombuffer(raw,dtype='<i2').reshape(-1,channels).astype(float)/32768;read+=take
                    else:values=np.zeros((needed-pending_start-len(pending),channels))
                    pending=np.concatenate((pending,values))
                offset=center-half-pending_start;values=pending[offset:offset+n]
                p=_window_spectrum(values,w,normalization)
                powers[i]=weights@p;spectrum+=p
                drop=center+o.hop_frames-half-pending_start;pending=pending[drop:];pending_start+=drop
        return SpectralEnergyAnalysis(o,digest.hexdigest(),path.name,start,count,channels,powers,spectrum/windows,self.implementation_id)


class BandAnalysisConfig(Config):
    """Compose windowed spectral-energy shares, independent of synthesis and source material.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_options()``: ``BandAnalysisOptions()``.
        * ``get_analyzer_class()``: ``BandEnergyAnalyzer``.

    Examples:
        >>> config = BandAnalysisConfig()
        >>> type(config.get_options()).__name__
        'BandAnalysisOptions'"""
    def get_options(self):return BandAnalysisOptions()
    def get_analyzer_class(self):return BandEnergyAnalyzer
    def configure(self):
        super().configure();self.register_instance(BandAnalysisOptions,self.get_options());self.register(BandEnergyAnalyzer,self.get_analyzer_class(),singleton=True)
