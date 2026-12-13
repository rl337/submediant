"""Immutable source-project metadata, separate from capture/mix recipes."""
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from .production_handoff import Artifact, ident, text, relative_path, record, sha256

MANIFEST='production-project.json'
ROLES=('source','assets','notes','scores','editions')


def rows(value,maximum=1024):
    if not isinstance(value,list) or len(value)>maximum:raise ValueError('Expected bounded list')
    return value


@dataclass(frozen=True)
class ProjectWorkspace:
    """Explicit checkout root; private sources, reviewed examples and build outputs."""
    root:Path
    max_files:int=4096
    max_bytes:int=128_000_000
    def __post_init__(self):
        object.__setattr__(self,'root',Path(self.root).absolute())
        if type(self.max_files) is not int or not 1<=self.max_files<=100000 or type(self.max_bytes) is not int or self.max_bytes<=0:raise ValueError('Invalid project resource budget')
    def directory(self,visibility):
        if visibility not in ('private','public'):raise ValueError('Expected public/private visibility')
        return self.root/('local-music/productions' if visibility=='private' else 'examples/productions')


@dataclass(frozen=True)
class ProjectFile:
    path:str
    sha256:str
    role:str
    license:str
    def __post_init__(self):
        relative_path(self.path);sha256(self.sha256);text(self.role);text(self.license)
        if self.path=='.project-pending.json' or self.path.startswith('.project-update-'):raise ValueError('Reserved project metadata path')
    def to_dict(self):return dict(path=self.path,sha256=self.sha256,role=self.role,license=self.license)
    @classmethod
    def from_dict(cls,d):record(d,('path','sha256','role','license'));return cls(**d)


@dataclass(frozen=True)
class ProjectDependency:
    scope:str
    target:str
    purpose:str
    distributable:bool=False
    sha256:str|None=None
    def __post_init__(self):
        if self.scope not in ('workspace','private','build'):raise ValueError('Unknown dependency scope')
        relative_path(self.target);text(self.purpose)
        if self.sha256 is not None:sha256(self.sha256)
        if type(self.distributable) is not bool:raise ValueError('Expected explicit distribution declaration')
        if self.scope=='workspace' and self.target.split('/')[0] in ('local-music','build','.env','.git'):raise ValueError('Use explicit private/build scope')
    def to_dict(self):return dict(scope=self.scope,target=self.target,purpose=self.purpose,distributable=self.distributable,sha256=self.sha256)
    @classmethod
    def from_dict(cls,d):record(d,('scope','target','purpose','distributable','sha256'));return cls(**d)


@dataclass(frozen=True)
class CardSection:
    id:str
    title:str
    text:tuple[str,...]
    kind:str='text'
    def __post_init__(self):
        ident(self.id);text(self.title)
        if self.kind not in ('text','experiments','lineage'):raise ValueError('Unknown card section kind')
        if not isinstance(self.text,(tuple,list)) or len(self.text)>64:raise ValueError('Invalid card paragraphs')
        for value in self.text:text(value)
        object.__setattr__(self,'text',tuple(self.text))
    def to_dict(self):return dict(id=self.id,title=self.title,text=list(self.text),kind=self.kind)
    @classmethod
    def from_dict(cls,d):record(d,('id','title','text','kind'));return cls(d['id'],d['title'],tuple(rows(d['text'],64)),d['kind'])


@dataclass(frozen=True)
class CardExperiment:
    title:str
    attempted:str
    outcome:str
    qualification:str
    def __post_init__(self):
        for value in (self.title,self.attempted,self.outcome,self.qualification):text(value)
    def to_dict(self):return dict(title=self.title,attempted=self.attempted,outcome=self.outcome,qualification=self.qualification)
    @classmethod
    def from_dict(cls,d):record(d,('title','attempted','outcome','qualification'));return cls(**d)


@dataclass(frozen=True)
class CardMedia:
    id:str
    kind:str
    asset:str
    label:str
    caption:str
    section:str
    def __post_init__(self):
        ident(self.id);ident(self.section);relative_path(self.asset);text(self.label);text(self.caption)
        if self.kind not in ('audio','image','download'):raise ValueError('Unsupported card media')
    def to_dict(self):return dict(id=self.id,kind=self.kind,asset=self.asset,label=self.label,caption=self.caption,section=self.section)
    @classmethod
    def from_dict(cls,d):record(d,('id','kind','asset','label','caption','section'));return cls(**d)


@dataclass(frozen=True)
class ProjectCard:
    permalink:str
    summary:str
    sections:tuple[CardSection,...]
    experiments:tuple[CardExperiment,...]
    media:tuple[CardMedia,...]
    presentation_spec:str|None=None
    def __post_init__(self):
        parsed=urlsplit(self.permalink)
        if parsed.scheme!='https' or not parsed.netloc or parsed.query or parsed.fragment or not parsed.path.endswith('.html'):raise ValueError('Expected stable HTTPS card permalink')
        text(self.summary)
        for name,kind in [('sections',CardSection),('experiments',CardExperiment),('media',CardMedia)]:
            values=getattr(self,name)
            if not isinstance(values,(tuple,list)) or len(values)>128 or not all(isinstance(v,kind) for v in values):raise ValueError('Invalid card collection')
            object.__setattr__(self,name,tuple(values))
        if len({m.id for m in self.media})!=len(self.media) or len({s.id for s in self.sections})!=len(self.sections):raise ValueError('Duplicate card identity')
        if any(m.section not in {s.id for s in self.sections} for m in self.media):raise ValueError('Media references an unknown card section')
        if self.presentation_spec is not None:relative_path(self.presentation_spec)
    def to_dict(self):return dict(permalink=self.permalink,summary=self.summary,sections=[s.to_dict() for s in self.sections],experiments=[e.to_dict() for e in self.experiments],media=[m.to_dict() for m in self.media],presentation_spec=self.presentation_spec)
    @classmethod
    def from_dict(cls,d):
        record(d,('permalink','summary','sections','experiments','media','presentation_spec'))
        return cls(d['permalink'],d['summary'],tuple(CardSection.from_dict(s) for s in rows(d['sections'],128)),tuple(CardExperiment.from_dict(e) for e in rows(d['experiments'],128)),tuple(CardMedia.from_dict(m) for m in rows(d['media'],128)),d['presentation_spec'])


@dataclass(frozen=True)
class ProjectPublication:
    reviewed:bool
    notes:str
    files:tuple[str,...]
    def __post_init__(self):
        if type(self.reviewed) is not bool:raise ValueError('Expected explicit publication review')
        text(self.notes)
        if not isinstance(self.files,(tuple,list)) or len(self.files)>4096:raise ValueError('Invalid public selection')
        for path in self.files:relative_path(path)
        object.__setattr__(self,'files',tuple(self.files))
        if len(set(self.files))!=len(self.files):raise ValueError('Duplicate public selection')
    def to_dict(self):return dict(reviewed=self.reviewed,notes=self.notes,files=list(self.files))
    @classmethod
    def from_dict(cls,d):record(d,('reviewed','notes','files'));return cls(d['reviewed'],d['notes'],tuple(rows(d['files'],4096)))


@dataclass(frozen=True)
class ProjectRelocation:
    ready:bool
    notes:str
    def __post_init__(self):
        if type(self.ready) is not bool:raise ValueError('Expected portability declaration')
        text(self.notes)
    def to_dict(self):return dict(ready=self.ready,notes=self.notes)
    @classmethod
    def from_dict(cls,d):record(d,('ready','notes'));return cls(**d)


@dataclass(frozen=True)
class ProductionProject:
    """A source project plus its card, owned inventory and explicit release review.

    Status is creative state, never inferred publication or directory visibility.
    Card fields are authoritative; an optional old presentation spec owns clip
    timing only. Paths and handoff receipts are data, never executable providers.
    """
    id:str
    title:str
    kind:str
    edition:str
    status:str
    author:str
    licenses:tuple[tuple[str,str],...]
    layout:str
    paths:tuple[tuple[str,str],...]
    files:tuple[ProjectFile,...]
    artifacts:tuple[Artifact,...]
    handoffs:tuple[str,...]
    dependencies:tuple[ProjectDependency,...]
    card:ProjectCard
    publication:ProjectPublication
    relocation:ProjectRelocation
    def __post_init__(self):
        ident(self.id);ident(self.edition);text(self.title);text(self.author)
        if self.kind not in ('song','album','foley','study'):raise ValueError('Unknown production kind')
        if self.status not in ('draft','active','complete','archived'):raise ValueError('Unknown creative status')
        if self.layout not in ('standard','legacy'):raise ValueError('Unknown source layout')
        for name in ('licenses','paths'):
            values=getattr(self,name)
            if not isinstance(values,(tuple,list)) or any(not isinstance(v,(tuple,list)) or len(v)!=2 for v in values):raise ValueError('Expected explicit role pairs')
            object.__setattr__(self,name,tuple(tuple(v) for v in values))
            if len(dict(values))!=len(values):raise ValueError('Duplicate metadata role')
        if set(dict(self.licenses))!={'software','artwork'}:raise ValueError('Expected software/artwork licenses')
        for _,value in self.licenses:text(value)
        if set(dict(self.paths))-set(ROLES) or (self.layout=='standard' and set(dict(self.paths))!=set(ROLES)):raise ValueError('Invalid source role map')
        for _,path in self.paths:relative_path(path)
        for name,kind in [('files',ProjectFile),('artifacts',Artifact),('dependencies',ProjectDependency)]:
            values=getattr(self,name)
            if not isinstance(values,(tuple,list)) or len(values)>4096 or not all(isinstance(v,kind) for v in values):raise ValueError('Invalid project inventory')
            object.__setattr__(self,name,tuple(values))
        if len({f.path for f in self.files})!=len(self.files):raise ValueError('Duplicate owned file')
        if any(f.path==MANIFEST for f in self.files):raise ValueError('Project descriptor must not hash itself')
        if not isinstance(self.handoffs,(tuple,list)) or len(self.handoffs)>128:raise ValueError('Invalid receipt list')
        object.__setattr__(self,'handoffs',tuple(self.handoffs))
        if len(set(self.handoffs))!=len(self.handoffs):raise ValueError('Duplicate handoff receipt')
        for path in self.handoffs:relative_path(path)
        if not isinstance(self.card,ProjectCard) or not isinstance(self.publication,ProjectPublication) or not isinstance(self.relocation,ProjectRelocation):raise ValueError('Expected typed card/publication')
        owned={f.path for f in self.files}
        if set(self.handoffs)-owned or set(self.publication.files)-owned or (self.card.presentation_spec and self.card.presentation_spec not in owned):raise ValueError('Reference outside declared project inventory')
        for artifact in self.artifacts:
            if artifact.key.producer!='submediant' or artifact.key.project!=self.id:raise ValueError('Project must own its output artifacts')
            matching=next((f for f in self.files if f.path==artifact.path),None)
            if artifact.root=='project' and (matching is None or matching.sha256!=artifact.key.sha256):raise ValueError('Output artifact differs from owned bytes')
    def to_dict(self):return dict(schema='submediant.production-project/1',id=self.id,title=self.title,kind=self.kind,edition=self.edition,status=self.status,author=self.author,licenses=dict(self.licenses),layout=self.layout,paths=dict(self.paths),files=[f.to_dict() for f in self.files],artifacts=[a.to_dict() for a in self.artifacts],handoffs=list(self.handoffs),dependencies=[d.to_dict() for d in self.dependencies],card=self.card.to_dict(),publication=self.publication.to_dict(),relocation=self.relocation.to_dict())
    @classmethod
    def from_dict(cls,d):
        keys=('schema','id','title','kind','edition','status','author','licenses','layout','paths','files','artifacts','handoffs','dependencies','card','publication','relocation');record(d,keys)
        if d['schema']!='submediant.production-project/1' or not isinstance(d['licenses'],dict) or not isinstance(d['paths'],dict):raise ValueError('Unsupported production project schema')
        return cls(d['id'],d['title'],d['kind'],d['edition'],d['status'],d['author'],tuple(d['licenses'].items()),d['layout'],tuple(d['paths'].items()),tuple(ProjectFile.from_dict(f) for f in rows(d['files'],4096)),tuple(Artifact.from_dict(a) for a in rows(d['artifacts'],1024)),tuple(rows(d['handoffs'],128)),tuple(ProjectDependency.from_dict(x) for x in rows(d['dependencies'],1024)),ProjectCard.from_dict(d['card']),ProjectPublication.from_dict(d['publication']),ProjectRelocation.from_dict(d['relocation']))
