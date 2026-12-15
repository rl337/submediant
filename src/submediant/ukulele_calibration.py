"""Offline, amplitude-independent calibration of the native effective ukulele.

No recording correction in this module is part of the runtime instrument.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from scipy.signal import butter, sosfilt, sosfreqz
from pyiv import Config
from .component_model import RATE, require, integer
from .spectral_energy import BandEnergyAnalyzer, BandAnalysisOptions, partition
from .ukulele_dsp import UkuleleStringCompiler, UkuleleOptions, UkuleleStringBank, UkuleleBodyFactory
from .ukulele_equipment import UkuleleDefinition
from .performance_model import Note


FRAMES=21600
RELATIVE=(.5,.75,1.,1.5,2.,3.,4.,6.,8.,10.,12.)
WINDOWS=((0,960),(960,3600),(3600,7200),(7200,14400),(14400,21600))
TEMPORAL=(0,120,360,960,2400,7200,14400,21600)


class UkuleleCalibrationRenderer:
    implementation_id='submediant.ukulele-native-calibration-prefix-v1'
    def __init__(self,compiler: UkuleleStringCompiler,body: UkuleleBodyFactory):
        self.compiler,self.body=compiler,body
    def render(self,profile,pitch,f0=None,voice=None):
        """Use native waveform/release/convolution, optionally conditioning only f0."""
        from .equipment_dsp import finite_convolve
        integer(pitch,60,81,'reference pitch')
        if voice is None:
            voice=next(f'string-{i}' for i,p in enumerate(profile.tuning,1) if p<=pitch<=p+profile.frets)
        definition=UkuleleDefinition('uke','Calibration',level=1,profile=profile)
        note=Note('reference',0,72000,pitch,1,voice)
        bank=UkuleleStringBank(definition,self.compiler)
        state=bank.block_state((note,),73000)
        try:
            if f0 is not None:
                require(math.isfinite(f0) and abs(1200*math.log2(f0/(440*2**((pitch-69)/12))))<=50,'Invalid conditioned fundamental')
                modes=self.compiler.modes(profile,69+12*math.log2(f0/440))
                state['entries']=((note,modes,min(note.duration_frames+profile.release_frames,max(m.frames for m in modes))),)
            source=bank.window(state,0,FRAMES).outputs['out']
            return finite_convolve(source,self.body.kernel(profile),FRAMES)
        finally:bank.release_block_state(state)


class UkuleleCalibrationFeatures:
    implementation_id='submediant.ukulele-900ms-11-absolute-relative-temporal-v1'
    def __init__(self,analyzer: BandEnergyAnalyzer):
        self.analyzer=analyzer;self.relative={}
        self.observation_filter=butter(6,190,fs=RATE,btype='highpass',output='sos')
        self.scale=np.r_[np.full(7,math.sqrt(.5/7)/3),np.full(110,math.sqrt(.25/55))]
    def observe(self,samples):return sosfilt(self.observation_filter,samples)
    def observe_zero_phase(self,samples):
        """Sensitivity only: same magnitude, zero phase, padded on both sides."""
        padded=np.pad(samples,(4096,4096));size=len(padded)
        _,response=sosfreqz(self.observation_filter,worN=np.fft.rfftfreq(size)*2*np.pi)
        return np.fft.irfft(np.fft.rfft(padded)*abs(response),n=size)[4096:4096+len(samples)]
    def measure(self,samples,f0):
        require(samples.shape==(FRAMES,) and np.isfinite(samples).all(),'Expected finite 900ms response')
        energy=float(samples@samples);require(energy>1e-14,'Silent calibration response')
        temporal=np.array([samples[a:b]@samples[a:b] for a,b in zip(TEMPORAL,TEMPORAL[1:])])/energy
        hz=np.fft.rfftfreq(self.analyzer.options.window_frames,1/RATE);ratio=hz/f0
        require(12*f0<RATE/2,'Relative analysis range exceeds Nyquist')
        covered=(ratio>=.5)&(ratio<=12)
        if f0 not in self.relative:
            # partition() itself permits centers above Nyquist; options restrict
            # center values, so use the identical log-linear partition directly.
            centers=np.asarray(RELATIVE)*f0;weights=np.zeros((11,len(hz)))
            weights[0,hz<=centers[0]]=1;weights[-1,hz>=centers[-1]]=1
            for i,(left,right) in enumerate(zip(centers[:-1],centers[1:])):
                mask=(hz>=left)&(hz<right);u=np.log(np.maximum(hz[mask],1)/left)/np.log(right/left)
                weights[i,mask]=1-u;weights[i+1,mask]=u
            weights[:,~covered]=0
            require(np.allclose(weights.sum(0),covered,atol=2e-15,rtol=0),'Relative energy partition failed')
            self.relative[f0]=weights
        absolute=[];relative=[];coverage=[]
        for a,b in WINDOWS:
            analysis=self.analyzer.analyze_samples(samples[a:b],sample_rate=RATE)
            spectrum=analysis.mean_power_spectrum;total=float(spectrum.sum())
            require(total>1e-20,'Silent spectral window')
            bands=self.relative[f0]@spectrum;inside=float(bands.sum())
            require(inside>1e-20,'No relative spectral coverage')
            absolute.append(analysis.composition_share);relative.append(bands/inside)
            coverage.append((inside/total,float(spectrum[ratio<.5].sum()/total),float(spectrum[ratio>12].sum()/total)))
        absolute=np.array(absolute);relative=np.array(relative)
        vector=np.r_[np.log10(np.maximum(temporal,1e-6)),np.sqrt(absolute).ravel(),np.sqrt(relative).ravel()]*self.scale
        return dict(vector=vector,absolute=absolute,relative=relative,temporal=temporal,coverage=np.array(coverage),
            rms_db=10*math.log10(energy/FRAMES))


class UkuleleCalibrationConfig(Config):
    """Compose offline, amplitude-independent calibration of the native effective ukulele.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_renderer_class()``: ``UkuleleCalibrationRenderer``.
        * ``get_features_class()``: ``UkuleleCalibrationFeatures``.
        * ``get_compiler_class()``: ``UkuleleStringCompiler``.
        * ``get_body_class()``: ``UkuleleBodyFactory``.
        * ``get_analysis_options()``: ``BandAnalysisOptions()``.
        * ``get_ukulele_options()``: ``UkuleleOptions()``.

    Examples:
        >>> config = UkuleleCalibrationConfig()
        >>> type(config.get_analysis_options()).__name__
        'BandAnalysisOptions'"""
    def get_renderer_class(self):return UkuleleCalibrationRenderer
    def get_features_class(self):return UkuleleCalibrationFeatures
    def get_compiler_class(self):return UkuleleStringCompiler
    def get_body_class(self):return UkuleleBodyFactory
    def get_analysis_options(self):return BandAnalysisOptions()
    def get_ukulele_options(self):return UkuleleOptions()
    def configure(self):
        super().configure()
        self.register_instance(BandAnalysisOptions,self.get_analysis_options())
        self.register_instance(UkuleleOptions,self.get_ukulele_options())
        self.register(BandEnergyAnalyzer,BandEnergyAnalyzer,singleton=True)
        self.register(UkuleleStringCompiler,self.get_compiler_class(),singleton=True)
        self.register(UkuleleBodyFactory,self.get_body_class(),singleton=True)
        self.register(UkuleleCalibrationRenderer,self.get_renderer_class(),singleton=True)
        self.register(UkuleleCalibrationFeatures,self.get_features_class(),singleton=True)
