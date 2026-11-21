"""Typed presentation data, resolved against an immutable song definition."""
from dataclasses import dataclass
from typing import Mapping

from .song_model import Bus, SourceRef, Node, SongData, readonly


@dataclass(frozen=True)
class Panel:
    label: str
    caption: str


@dataclass(frozen=True)
class Chapter:
    frame: int
    name: str


@dataclass(frozen=True)
class DeviceGroup:
    id: str
    bus: Bus
    label: str
    caption: str
    sources: tuple[SourceRef, ...]
    controls: tuple[Node, ...]

    def __post_init__(self):
        object.__setattr__(self,'sources',tuple(self.sources))
        object.__setattr__(self,'controls',tuple(self.controls))
        if not isinstance(self.bus,Bus) or not all(isinstance(s,SourceRef) and s.bus==self.bus for s in self.sources):
            raise ValueError('Invalid typed device sources')
        if not all(isinstance(n,Node) for n in self.controls): raise ValueError('Expected typed controls')


@dataclass(frozen=True)
class VideoDefinition:
    title: str
    credit: str
    groups: tuple[DeviceGroup, ...]
    panels: Mapping[str, Panel]
    chapters: tuple[Chapter, ...]
    room_controls: tuple[Node, ...]

    def __post_init__(self):
        object.__setattr__(self,'panels',readonly(self.panels))
        object.__setattr__(self,'groups',tuple(self.groups))
        object.__setattr__(self,'chapters',tuple(self.chapters))
        object.__setattr__(self,'room_controls',tuple(self.room_controls))
        if not all(isinstance(g,DeviceGroup) for g in self.groups): raise ValueError('Expected typed device groups')
        if not all(isinstance(c,Chapter) for c in self.chapters): raise ValueError('Expected typed chapters')
        if not all(isinstance(p,Panel) for p in self.panels.values()): raise ValueError('Expected typed panels')
        if not all(isinstance(n,Node) for n in self.room_controls): raise ValueError('Expected typed room controls')

    @property
    def controls(self):
        return readonly({**{g.id:g.controls for g in self.groups},'room':self.room_controls})


def load_video_definition(sequence,data=None,*,title='Untitled sequence'):
    """Keep JSON validation in the boundary adapter; painters receive objects."""
    from .full_video_config import validate_config
    song=SongData.from_dict(sequence)
    checked=validate_config(song.to_wire(),data,title=title)
    groups=[]
    for group in checked['groups']:
        controls=()
        representative=group.get('representative')
        if representative:
            patch=song.bundles[representative['bundle']].assets[representative['root']]
            nodes={n.id:n for n in patch.recipe.nodes}
            controls=tuple(nodes[id_] for id_ in representative['nodes'])
        groups.append(DeviceGroup(group['id'],Bus(group['bus']),group['label'],group['caption'],
            tuple(SourceRef(Bus(s['bus']),s['bundle'],s['root']) for s in group['sources']),controls))
    room_nodes={n.id:n for n in song.room.recipe.nodes}
    return VideoDefinition(checked['title'],checked['credit'],tuple(groups),
        {k:Panel(v['label'],v['caption']) for k,v in checked['panels'].items()},
        tuple(Chapter(c['frame'],c['name']) for c in checked['chapters']),
        tuple(room_nodes[n['id']] for n in checked['controls']['room']))
