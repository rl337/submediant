"""Immutable, explicit post-mix settings and mastering package inventories."""
from dataclasses import dataclass,asdict,fields
from enum import Enum
from .component_model import require,number,integer,identifier,record,typed_tuple
from .production_model import BusLayout,digest,relative_path


def boolean(value):require(type(value) is bool,'Expected boolean setting')


class CompressionRatio(Enum):
    """Common output slopes above threshold, expressed as input:output dB.

    These are descriptive presets, not complete compressor recipes. Threshold,
    knee, attack and release also determine the audible dynamics. Finite members
    can be passed to :class:`LinkedCompressor`; custom ratios from 1 to 20 remain
    supported. LIMITING describes the separate :class:`PeakLimiter` stage.
    """
    def __new__(cls,value,label,description):
        member=object.__new__(cls);member._value_=value
        member.label=label;member.__doc__=description
        return member

    #: Unity (1 to 1), no ratio-based reduction. Use enabled=False for explicit bypass.
    UNITY=(1.,'1:1','Unity slope: no ratio-based dynamic reduction; use enabled=False for bypass.')
    #: Very gentle (1.2 to 1), retaining much of the original dynamic contrast.
    VERY_GENTLE=(1.2,'1.2:1','Very gentle compression, retaining much of the original dynamic contrast.')
    #: Gentle (1.5 to 1), used by the default first mastering pass.
    GENTLE=(1.5,'1.5:1','Gentle compression; the default for the first mastering pass.')
    #: Moderate (2 to 1), each 2 dB above threshold becomes approximately 1 dB at the output.
    MODERATE=(2.,'2:1','Moderate compression: 2 dB above threshold becomes approximately 1 dB.')
    #: Firm (3 to 1), more audible dynamic control.
    FIRM=(3.,'3:1','Firm compression for more pronounced dynamic control.')
    #: Strong (4 to 1), with a substantially reduced output slope.
    STRONG=(4.,'4:1','Strong compression with a substantially reduced output slope.')
    #: Heavy (8 to 1), approaching limiting, still with a finite slope.
    HEAVY=(8.,'8:1','Heavy compression, approaching limiting while retaining a finite slope.')
    #: Conceptual infinite ratio. Configure PeakLimiter instead of a compressor ratio.
    LIMITING=('limiting','Infinity:1','Conceptual infinite ratio. Use PeakLimiter for the separate peak-ceiling stage.')


@dataclass(frozen=True)
class TonalEQ:
    """Optional matched low/high shelves for overall tone, with gain in dB.

    Flat default gains preserve the existing tonal balance. Shelf frequencies
    are in hertz; both stereo channels receive the same declared filters.
    """
    enabled: bool=True
    low_db: float=0
    low_hz: float=120
    high_db: float=0
    high_hz: float=6000
    def __post_init__(self):
        boolean(self.enabled)
        for value in (self.low_db,self.high_db):number(value,-6,6,'EQ gain')
        number(self.low_hz,20,1000,'low shelf');number(self.high_hz,1000,10000,'high shelf')


@dataclass(frozen=True)
class LinkedCompressor:
    """Maximum-channel linked dynamics; ratio accepts a preset or finite 1..20.

    Presets normalize to numbers so persisted recipes retain their numeric ratio
    and identity. Attack/release times are milliseconds; threshold is dBFS.
    """
    enabled: bool=True
    threshold_db: float=-24
    ratio: float|CompressionRatio=CompressionRatio.GENTLE
    attack_ms: float=25
    release_ms: float=150
    knee: float=2
    def __post_init__(self):
        if isinstance(self.ratio,CompressionRatio):
            require(self.ratio is not CompressionRatio.LIMITING,'Use PeakLimiter for limiting; LinkedCompressor requires a finite ratio')
            object.__setattr__(self,'ratio',self.ratio.value)
        boolean(self.enabled);number(self.threshold_db,-60,-6,'compressor threshold')
        number(self.ratio,1,20,'compression ratio');number(self.attack_ms,.01,2000,'attack')
        number(self.release_ms,1,4000,'release');number(self.knee,1,8,'linear knee')


@dataclass(frozen=True)
class PeakLimiter:
    """Linked oversampled peak-ceiling stage, separate from finite compression.

    The complete conversion chain checks final reconstructed peaks against
    ceiling_dbtp. A conservative internal safety margin allows for resampling;
    attack/release are milliseconds, and lookahead scheduling is compensated.
    """
    enabled: bool=True
    ceiling_dbtp: float=-1
    safety_margin_db: float=.3
    attack_ms: float=5
    release_ms: float=50
    def __post_init__(self):
        boolean(self.enabled);number(self.ceiling_dbtp,-12,-.1,'true-peak ceiling')
        number(self.safety_margin_db,.2,3,'oversampled limiter margin')
        number(self.attack_ms,.1,80,'limiter lookahead');number(self.release_ms,1,8000,'limiter release')


@dataclass(frozen=True)
class MasteringSettings:
    """Immutable post-mix recipe, independent of instruments and microphone mix.

    target_lufs is an authored whole-track goal, or None for no gain adjustment.
    Peak safety takes priority; strict_target requests failure outside tolerance.
    output_rate selects delivery conversion, not native synthesis bandwidth.
    tail_seconds reserves processor flush time. Seeded TPDF is applied once at
    final PCM24 conversion using dither_seed.
    """
    eq: TonalEQ=TonalEQ()
    compressor: LinkedCompressor=LinkedCompressor()
    limiter: PeakLimiter=PeakLimiter()
    target_lufs: float|None=-18
    strict_target: bool=False
    target_tolerance_lu: float=.5
    output_rate: int=48000
    tail_seconds: float=.5
    dither_seed: int=337
    def __post_init__(self):
        require(isinstance(self.eq,TonalEQ) and isinstance(self.compressor,LinkedCompressor) and isinstance(self.limiter,PeakLimiter),'Expected typed mastering processors')
        if self.target_lufs is not None:number(self.target_lufs,-36,-10,'loudness goal')
        boolean(self.strict_target);number(self.target_tolerance_lu,.1,3,'loudness tolerance')
        require(type(self.output_rate) is int and self.output_rate in (24000,48000),'Unsupported output rate')
        number(self.tail_seconds,0,2,'tail padding');integer(self.dither_seed,0,2**32-1,'dither seed')
    def to_dict(self):return asdict(self)
    @classmethod
    def from_dict(cls,d):
        record(d,tuple(f.name for f in fields(cls)))
        for key,kind in (('eq',TonalEQ),('compressor',LinkedCompressor),('limiter',PeakLimiter)):
            record(d[key],tuple(f.name for f in fields(kind)))
        return cls(**{**d,'eq':TonalEQ(**d['eq']),'compressor':LinkedCompressor(**d['compressor']),'limiter':PeakLimiter(**d['limiter'])})


@dataclass(frozen=True)
class MasterSource:
    production_id: str
    capture_id: str
    mix_id: str
    artifact_id: str
    pcm_path: str
    pcm_sha256: str
    provenance_path: str
    provenance_sha256: str
    frames: int
    rate: int
    layout: BusLayout
    algorithmic_latency_frames: int
    def __post_init__(self):
        for value in (self.production_id,self.mix_id,self.artifact_id):identifier(value)
        for value in (self.capture_id,self.pcm_sha256,self.provenance_sha256):digest(value)
        relative_path(self.pcm_path,'inputs');relative_path(self.provenance_path,'inputs')
        require(self.pcm_path!=self.provenance_path,'Source paths must differ')
        require(type(self.rate) is int and self.rate in (24000,48000),'Unsupported source clock')
        integer(self.frames,1,self.rate*244,'source frames');integer(self.algorithmic_latency_frames,0,1024,'source processing latency')
        require(isinstance(self.layout,BusLayout),'Expected ordered source layout')
    def to_dict(self):return {**asdict(self),'layout':self.layout.value}
    @classmethod
    def from_dict(cls,d):
        record(d,tuple(f.name for f in fields(cls)));return cls(**{**d,'layout':BusLayout(d['layout'])})


@dataclass(frozen=True)
class MasteringRecipe:
    id: str
    source: MasterSource
    settings: MasteringSettings
    runtime_id: str
    backend_id: str
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.source,MasterSource) and isinstance(self.settings,MasteringSettings),'Expected typed master recipe')
        digest(self.runtime_id);digest(self.backend_id)
    @property
    def identity(self):
        from .component_model import identity
        return identity(self)
    def to_dict(self):return dict(format='submediant.mastering',version=1,id=self.id,source=self.source.to_dict(),settings=self.settings.to_dict(),runtimeId=self.runtime_id,backendId=self.backend_id)
    @classmethod
    def from_dict(cls,d):
        record(d,('format','version','id','source','settings','runtimeId','backendId'))
        require(d['format']=='submediant.mastering' and type(d['version']) is int and d['version']==1,'Unsupported mastering recipe')
        return cls(d['id'],MasterSource.from_dict(d['source']),MasteringSettings.from_dict(d['settings']),d['runtimeId'],d['backendId'])


@dataclass(frozen=True)
class MasterArtifact:
    role: str
    path: str
    sha256: str
    parents: tuple[str,...]
    frames: int
    rate: int
    channels: tuple[str,...]
    encoding: str
    def __post_init__(self):
        require(self.role in ('float-master','pcm24-master','measurements','reference-listening','master-listening'),'Unknown master artifact')
        relative_path(self.path,'artifacts');digest(self.sha256)
        require(isinstance(self.parents,(tuple,list)) and len(self.parents)==2,'Expected source and recipe parents')
        for value in self.parents:digest(value)
        object.__setattr__(self,'parents',tuple(self.parents))
        require(type(self.rate) is int and self.rate in (24000,48000),'Unsupported master clock')
        integer(self.frames,1,self.rate*246,'master extent')
        require(isinstance(self.channels,(tuple,list)) and tuple(self.channels) in (('FC',),('FL','FR')),'Unqualified mastering layout')
        object.__setattr__(self,'channels',tuple(self.channels))
        require(self.encoding=={'float-master':'float64-npy','pcm24-master':'pcm24-wave','measurements':'json',
            'reference-listening':'pcm16-wave','master-listening':'pcm16-wave'}[self.role],'Invalid artifact encoding')


@dataclass(frozen=True)
class MasterManifest:
    recipe_id: str
    artifacts: tuple[MasterArtifact,...]=()
    def __post_init__(self):
        digest(self.recipe_id);typed_tuple(self,'artifacts',MasterArtifact)
        require(len(self.artifacts) in (0,5) and len({a.role for a in self.artifacts})==len(self.artifacts),'Incomplete/duplicate master inventory')
        require(len({a.path for a in self.artifacts})==len(self.artifacts),'Duplicate master paths')
    def to_dict(self):return dict(format='submediant.mastering-manifest',version=1,recipeId=self.recipe_id,artifacts=[asdict(a) for a in self.artifacts])
    @classmethod
    def from_dict(cls,d):
        record(d,('format','version','recipeId','artifacts'))
        require(d['format']=='submediant.mastering-manifest' and type(d['version']) is int and d['version']==1,'Unsupported master manifest')
        require(isinstance(d['artifacts'],list) and len(d['artifacts'])<=5,'Invalid master inventory')
        for a in d['artifacts']:record(a,tuple(f.name for f in fields(MasterArtifact)))
        return cls(d['recipeId'],tuple(MasterArtifact(**a) for a in d['artifacts']))
