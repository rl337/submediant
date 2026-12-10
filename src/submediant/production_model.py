"""Versioned immutable recipes and inventories for local production packages."""
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath
from .component_model import require, identifier, integer, number, record, typed_tuple, RATE, MAX_RENDER_FRAMES, MAX_RENDER_TAIL_FRAMES
from .session_equipment import MixerChannel


def digest(value):
    require(isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value),'Expected SHA-256')
    return value


def relative_path(value,prefix=None):
    require(isinstance(value,str) and value and '\\' not in value,'Expected portable relative path')
    p=PurePosixPath(value)
    require(not p.is_absolute() and all(c not in ('..','.') for c in value.split('/')) and str(p)==value,'Unsafe package path')
    require(prefix is None or p.parts[0]==prefix,'Unexpected package path root')
    return value


class BusLayout(Enum):
    MONO='mono'
    STEREO='stereo'
    SURROUND='5.1-side'
    @property
    def channels(self):
        return {self.MONO:('FC',),self.STEREO:('FL','FR'),self.SURROUND:('FL','FR','FC','LFE','SL','SR')}[self]
    @property
    def ffmpeg(self):return '5.1(side)' if self is self.SURROUND else self.value


@dataclass(frozen=True)
class MixStrip:
    capture: str
    settings: MixerChannel
    sends: tuple[float,...]
    def __post_init__(self):
        identifier(self.capture);require(isinstance(self.settings,MixerChannel),'Expected mono strip settings')
        require(isinstance(self.sends,(tuple,list)) and len(self.sends) in (1,2,6),'Invalid send matrix row')
        for value in self.sends:number(value,-4,4,'send gain')
        object.__setattr__(self,'sends',tuple(float(v) for v in self.sends))


@dataclass(frozen=True)
class MixRevision:
    id: str
    layout: BusLayout
    strips: tuple[MixStrip,...]
    gain: float=.7
    levels: tuple[float,...]=(1,1)
    def __post_init__(self):
        identifier(self.id);require(isinstance(self.layout,BusLayout),'Expected named channel layout')
        typed_tuple(self,'strips',MixStrip)
        require(0<len(self.strips)<=24 and len({s.settings.id for s in self.strips})==len(self.strips),'Invalid mix strips')
        require(all(len(s.sends)==len(self.layout.channels) for s in self.strips),'Send matrix does not match layout')
        number(self.gain,0,4,'master gain');object.__setattr__(self,'gain',float(self.gain))
        require(isinstance(self.levels,(tuple,list)) and len(self.levels)==len(self.layout.channels),'Invalid master levels')
        for value in self.levels:number(value,0,4,'master level')
        object.__setattr__(self,'levels',tuple(float(v) for v in self.levels))
    def to_dict(self):
        return dict(id=self.id,layout=self.layout.value,gain=self.gain,levels=list(self.levels),strips=[dict(capture=s.capture,
            settings={k:(getattr(s.settings,k).as_dsp_float() if k not in ('id','label') else getattr(s.settings,k))
                for k in ('id','label','gain','trim','input_db','low','mid','high')},
            sends=[dict(channel=c,gain=g) for c,g in zip(self.layout.channels,s.sends)]) for s in self.strips])
    @classmethod
    def from_dict(cls,d):
        record(d,('id','layout','strips','gain','levels'))
        layout=BusLayout(d['layout']);require(isinstance(d['strips'],list) and len(d['strips'])<=24,'Invalid strips')
        strips=[]
        for s in d['strips']:
            record(s,('capture','settings','sends'));record(s['settings'],('id','label','gain','trim','input_db','low','mid','high'))
            require(isinstance(s['sends'],list) and len(s['sends'])==len(layout.channels),'Invalid sends')
            for send in s['sends']:record(send,('channel','gain'))
            require(tuple(g['channel'] for g in s['sends'])==layout.channels,'Send channels must match declared order')
            strips.append(MixStrip(s['capture'],MixerChannel(**s['settings']),tuple(g['gain'] for g in s['sends'])))
        return cls(d['id'],layout,tuple(strips),d['gain'],d['levels'])


@dataclass(frozen=True)
class InputSnapshot:
    role: str
    path: str
    sha256: str
    def __post_init__(self):
        require(self.role in ('song','studio','binding','room','authored-studio','resolved-studio','capture-timing'),'Unknown input role')
        relative_path(self.path,'inputs');digest(self.sha256)


@dataclass(frozen=True)
class CaptureTrack:
    id: str
    source_device: str
    source_port: str
    frames: int
    tail_frames: int
    origin_frame: int=0
    def __post_init__(self):
        identifier(self.id);identifier(self.source_device);identifier(self.source_port)
        integer(self.frames,1,MAX_RENDER_FRAMES,'capture extent')
        integer(self.tail_frames,0,MAX_RENDER_TAIL_FRAMES,'capture tail');integer(self.origin_frame,0,0,'capture origin')


@dataclass(frozen=True)
class ProductionRecipe:
    id: str
    inputs: tuple[InputSnapshot,...]
    runtime_id: str
    capture_id: str
    tracks: tuple[CaptureTrack,...]
    mixes: tuple[MixRevision,...]
    sample_rate: int=RATE
    def __post_init__(self):
        identifier(self.id);digest(self.runtime_id);digest(self.capture_id);integer(self.sample_rate,RATE,RATE,'production clock')
        typed_tuple(self,'inputs',InputSnapshot);typed_tuple(self,'tracks',CaptureTrack);typed_tuple(self,'mixes',MixRevision)
        roles={s.role for s in self.inputs}
        require({'song','studio','binding','resolved-studio'}<=roles and len(roles)==len(self.inputs),'Incomplete or duplicate inputs')
        require(len({s.path for s in self.inputs})==len(self.inputs),'Duplicate input paths')
        require(0<len(self.tracks)<=24 and len({t.id for t in self.tracks})==len(self.tracks),'Invalid capture tracks')
        require(0<len(self.mixes)<=16 and len({m.id for m in self.mixes})==len(self.mixes),'Invalid mix revisions')
        require(all(s.capture in {t.id for t in self.tracks} for m in self.mixes for s in m.strips),'Unknown capture in mix')
    @property
    def capture_recipe_id(self):
        from .component_model import identity
        return identity((self.id,self.inputs,self.runtime_id,self.capture_id,self.tracks,self.sample_rate))
    def to_dict(self):
        from dataclasses import asdict
        return dict(format='submediant.production',version=1,id=self.id,sampleRate=self.sample_rate,
            runtimeId=self.runtime_id,captureId=self.capture_id,inputs=[asdict(s) for s in self.inputs],
            tracks=[asdict(t) for t in self.tracks],mixes=[m.to_dict() for m in self.mixes])
    @classmethod
    def from_dict(cls,d):
        record(d,('format','version','id','sampleRate','runtimeId','captureId','inputs','tracks','mixes'))
        require(d['format']=='submediant.production' and type(d['version']) is int and d['version']==1,'Unsupported production recipe')
        for key,limit in (('inputs',7),('tracks',24),('mixes',16)):
            require(isinstance(d[key],list) and len(d[key])<=limit,'Invalid recipe inventory')
        for s in d['inputs']:record(s,('role','path','sha256'))
        for t in d['tracks']:record(t,('id','source_device','source_port','frames','tail_frames','origin_frame'))
        return cls(d['id'],tuple(InputSnapshot(**s) for s in d['inputs']),d['runtimeId'],d['captureId'],
            tuple(CaptureTrack(**t) for t in d['tracks']),tuple(MixRevision.from_dict(m) for m in d['mixes']),d['sampleRate'])


@dataclass(frozen=True)
class Artifact:
    id: str
    subject: str
    role: str
    path: str
    sha256: str
    parents: tuple[str,...]
    frames: int
    channels: tuple[str,...]
    sample_rate: int=RATE
    dtype: str='<f8'
    origin_frame: int=0
    gain: float=1
    def __post_init__(self):
        number(self.gain,0,1,'artifact derivative gain')
        identifier(self.id);identifier(self.subject);require(self.role in ('capture','mix','measurement','listening'),'Unknown artifact role')
        relative_path(self.path,'artifacts');digest(self.sha256)
        require(isinstance(self.parents,(tuple,list)) and len(self.parents)<=25,'Invalid parents')
        for p in self.parents:digest(p)
        object.__setattr__(self,'parents',tuple(self.parents))
        require(isinstance(self.channels,(tuple,list)) and len(self.channels) in (1,2,6),'Invalid artifact channels')
        for c in self.channels:identifier(c)
        require(len(set(self.channels))==len(self.channels),'Duplicate channel names')
        object.__setattr__(self,'channels',tuple(self.channels))
        integer(self.frames,1,MAX_RENDER_FRAMES,'artifact extent');integer(self.sample_rate,RATE,RATE,'artifact clock')
        integer(self.origin_frame,0,0,'artifact origin')
        require(self.dtype=={'capture':'<f8','mix':'<f8','measurement':'json','listening':'<i2'}[self.role],'Invalid artifact dtype')


@dataclass(frozen=True)
class ProductionManifest:
    capture_id: str
    mixes: tuple[MixRevision,...]
    artifacts: tuple[Artifact,...]=()
    capture_render_id: str|None=None
    capture_recipe_id: str=''
    def __post_init__(self):
        digest(self.capture_id);digest(self.capture_recipe_id);typed_tuple(self,'mixes',MixRevision);typed_tuple(self,'artifacts',Artifact)
        require(len(self.mixes)<=16 and len({m.id for m in self.mixes})==len(self.mixes),'Invalid published mix revisions')
        require(len(self.artifacts)<=24+16*3 and len({a.id for a in self.artifacts})==len(self.artifacts),'Invalid artifact inventory')
        require(len({a.path for a in self.artifacts})==len(self.artifacts),'Duplicate artifact paths')
        if self.capture_render_id is not None:digest(self.capture_render_id)
    def to_dict(self):
        from dataclasses import asdict
        return dict(format='submediant.production-manifest',version=1,captureId=self.capture_id,
            captureRenderId=self.capture_render_id,captureRecipeId=self.capture_recipe_id,mixes=[m.to_dict() for m in self.mixes],artifacts=[asdict(a) for a in self.artifacts])
    @classmethod
    def from_dict(cls,d):
        record(d,('format','version','captureId','captureRenderId','captureRecipeId','mixes','artifacts'))
        require(d['format']=='submediant.production-manifest' and type(d['version']) is int and d['version']==1,'Unsupported production manifest')
        require(isinstance(d['artifacts'],list) and len(d['artifacts'])<=72 and isinstance(d['mixes'],list) and len(d['mixes'])<=16,'Invalid manifest inventory')
        for a in d['artifacts']:record(a,('id','subject','role','path','sha256','parents','frames','channels','sample_rate','dtype','origin_frame','gain'))
        return cls(d['captureId'],tuple(MixRevision.from_dict(m) for m in d['mixes']),tuple(Artifact(**a) for a in d['artifacts']),d['captureRenderId'],d['captureRecipeId'])
