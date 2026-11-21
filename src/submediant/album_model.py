"""Typed album sequencing data, independent of executable studio configuration."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Mapping

from .song_model import readonly
from .wire_format import RATE, integer, require


def pin(value):
    require(isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value),'Invalid album digest')
    return value


@dataclass(frozen=True)
class AlbumTrack:
    id: str
    slot: str
    sequence: str
    sequence_sha256: str
    wav_sha256: str
    frames: int
    side_start_frame: int

    def __post_init__(self):
        require(all(isinstance(v,str) and v for v in (self.id,self.slot,self.sequence)),'Invalid album track identity')
        pin(self.sequence_sha256);pin(self.wav_sha256)
        integer(self.frames,1,240*RATE,'track frame count')
        integer(self.side_start_frame,0,2**53-1,'side start frame')


@dataclass(frozen=True)
class AlbumSide:
    id: str
    track_ids: tuple[str, ...]
    frames: int

    def __post_init__(self):
        object.__setattr__(self,'track_ids',tuple(self.track_ids))
        require(self.id in ('A','B') and self.track_ids and all(isinstance(v,str) and v for v in self.track_ids)
                and len(set(self.track_ids))==len(self.track_ids),'Invalid album side')
        integer(self.frames,1,2**53-1,'side frame count')


@dataclass(frozen=True)
class AlbumData:
    tracks: Mapping[str, AlbumTrack]
    sides: Mapping[str, AlbumSide]
    gap_frames: int

    def __post_init__(self):
        object.__setattr__(self,'tracks',readonly(self.tracks))
        object.__setattr__(self,'sides',readonly(self.sides))
        integer(self.gap_frames,0,10*RATE,'inter-track gap')
        require(bool(self.tracks) and all(isinstance(v,AlbumTrack) and k==v.id for k,v in self.tracks.items()),'Expected typed album tracks')
        require(set(self.sides)=={'A','B'} and all(isinstance(v,AlbumSide) and k==v.id for k,v in self.sides.items()),'Expected typed album sides')
        seen=set()
        for side in self.sides.values():
            frames=0
            for i,id_ in enumerate(side.track_ids):
                require(id_ in self.tracks and id_ not in seen,'Unknown or repeated album track')
                seen.add(id_);track=self.tracks[id_]
                require(track.side_start_frame==frames,f'{id_}: Cue does not match assembled frame')
                frames+=track.frames+(self.gap_frames if i<len(side.track_ids)-1 else 0)
            require(frames==side.frames,f'Side {side.id}: assembled length mismatch')
        require(seen==set(self.tracks),'Every album track must belong to one side')

    @classmethod
    def load(cls,path):
        return cls.from_dict(json.loads(Path(path).read_bytes()))

    @classmethod
    def from_dict(cls,data):
        require(isinstance(data,dict) and data.get('format')=='submediant.wiggle-album' and
                type(data.get('version')) is int and data['version']==1 and type(data.get('sampleRate')) is int and data['sampleRate']==RATE,
                'Unsupported Wiggle album')
        gap=integer(data['interTrackGapFrames'],0,10*RATE,'inter-track gap')
        raw_tracks=data['tracks'];require(isinstance(raw_tracks,list) and raw_tracks,'Invalid album tracks')
        tracks={}
        for record in raw_tracks:
            require(isinstance(record,dict),'Invalid album track')
            id_=record.get('id');slot=record.get('slot');source=record.get('sequence')
            require(all(isinstance(x,str) and x for x in (id_,slot,source)) and id_ not in tracks,'Duplicate or invalid album track')
            tracks[id_]=AlbumTrack(id_,slot,source,pin(record['sequenceSha256']),pin(record['wavSha256']),
                integer(record['frameCount'],1,240*RATE,'track frame count'),
                integer(record['sideStartFrame'],0,2**53-1,'side start frame'))
        raw_sides=data['sides'];require(isinstance(raw_sides,dict) and set(raw_sides)=={'A','B'},'Expected album sides A and B')
        sides={}
        for key,record in raw_sides.items():
            require(isinstance(record,dict) and isinstance(record.get('trackIds'),list),'Invalid album side')
            sides[key]=AlbumSide(key,tuple(record['trackIds']),record['frames'])
        return cls(tracks,sides,gap)
