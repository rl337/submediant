"""Bowed instruments compose strings and a passive body beside the guitar family."""
from dataclasses import dataclass,field,replace
from abc import ABC,abstractmethod
from importlib.resources import files
from typing import ClassVar
import json
from .equipment_model import EquipmentDefinition,panel,wire
from .centered_body_mode import CenteredBodyMode
from .component_model import *
from .ranged_values import FixedRange,RangedNumber,RangedInteger,IntegerRange
from .skin_model import GUITAR
from .parameter_bindings import ParameterNode,ParameterSlot,ParameterAddress

LEVEL=FixedRange(0,1,3,3)
COLOR=FixedRange(-12,12,1,3,'dB')
MIDI=IntegerRange(0,127,3)


@dataclass(frozen=True)
class BowedStringSetup:
    """Bowed string ID and open MIDI pitch, validated through its exact integer range."""
    id: str
    open_pitch: RangedInteger
    def __post_init__(self):
        identifier(self.id);object.__setattr__(self,'open_pitch',MIDI.from_dsp(self.open_pitch))


@dataclass(frozen=True)
class BodyMode(CenteredBodyMode):
    def __post_init__(self):
        number(self.frequency,30,4000,'body frequency');number(self.t60,.02,.65,'body amplitude T60');number(self.gain,0,1,'body center gain')


@dataclass(frozen=True)
class BowedSynthesisProfile:
    id: str
    knots: tuple[float,...]
    spectral: tuple[float,...]
    harmonic_knots: tuple[float,...]
    excitation: tuple[float,...]
    pizzicato: tuple[float,float,float,float]
    modes: tuple[BodyMode,...]
    source_commit: str
    source_pins: tuple[tuple[str,str],...]
    def __post_init__(self):
        identifier(self.id)
        for name in ('knots','spectral','harmonic_knots','excitation','pizzicato','modes','source_pins'):
            require(isinstance(getattr(self,name),(tuple,list)),f'Expected immutable profile sequence: {name}')
            object.__setattr__(self,name,tuple(getattr(self,name)))
        require(len(self.knots)==len(self.spectral)==13 and len(self.harmonic_knots)==len(self.excitation)==5,'Invalid spectral profile dimensions')
        for xs,upper in ((self.knots,RATE/2),(self.harmonic_knots,128)):
            for x in xs: number(x,.001,upper,'profile knot')
            require(all(a<b for a,b in zip(xs,xs[1:])),'Invalid profile knots')
        for x in (*self.spectral,*self.excitation): number(x,-60,60,'spectral correction')
        require(len(self.pizzicato)==4,'Invalid pluck envelope')
        a,f,s,w=self.pizzicato;number(a,.001,.1,'pluck attack');number(f,.001,1,'fast decay');number(s,f,2,'slow decay');number(w,0,1,'fast weight')
        require(1<=len(self.modes)<=16 and all(isinstance(m,BodyMode) for m in self.modes),'Invalid body modes')
        require(isinstance(self.source_commit,str) and len(self.source_commit)==40 and all(c in '0123456789abcdef' for c in self.source_commit),'Missing profile evidence commit')
        require(self.source_pins and all(isinstance(p,(tuple,list)) and len(p)==2 for p in self.source_pins),'Missing profile evidence pins')
        object.__setattr__(self,'source_pins',tuple(tuple(p) for p in self.source_pins))
        for path,digest in self.source_pins:
            require(isinstance(path,str) and bool(path) and isinstance(digest,str) and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'Invalid profile source pin')


def cello_profile():
    data=json.loads(files('submediant').joinpath('data/bowed/cello-v1.json').read_text())
    p=data['pizzicato']
    return BowedSynthesisProfile('study-cello-v1',tuple(data['knotsHz']),tuple(a+b for a,b in zip(data['pooled'],data['cello'])),tuple(data['harmonicKnots']),tuple(data['excitation']),
        (p['attack_s'],p['fast_tau_s'],p['slow_tau_s'],p['fast_weight']),
        tuple(BodyMode(*m) for m in ((98,.47,.33),(147,.43,.33),(220,.62,.62),(330,.52,.49),(443,.30,.29),(588,.23,.24),(744,.18,.18))),data['studyCommit'],tuple((s['path'],s['sha256']) for s in data['sources']))

CELLO_PROFILE=cello_profile()


@dataclass(frozen=True)
class BowedInstrumentDefinition(EquipmentDefinition,ABC):
    """Abstract bowed-string inventory, synthesis profile, level, body, and contact controls."""
    strings: tuple[BowedStringSetup,...]=field(kw_only=True)
    profile: BowedSynthesisProfile=field(kw_only=True)
    level: RangedNumber=.6
    body_gain: RangedNumber=.5
    bite: RangedNumber=.03
    color: RangedNumber=0
    seed: int=337
    FAMILY_SKIN: ClassVar=GUITAR
    @property
    @abstractmethod
    def string_count(self): ...
    def __post_init__(self):
        super().__post_init__();typed_tuple(self,'strings',BowedStringSetup)
        require(len(self.strings)==self.string_count and len({s.id for s in self.strings})==len(self.strings),'Invalid bowed string inventory')
        require(isinstance(self.profile,BowedSynthesisProfile),'Expected typed bowed synthesis profile')
        integer(self.seed,0,2**31-1,'bowed seed')
        for name,spec in (('level',LEVEL),('body_gain',LEVEL),('bite',LEVEL),('color',COLOR)):
            object.__setattr__(self,name,spec.from_dsp(getattr(self,name)))
    @property
    def family(self): return InstrumentFamily.STRING
    @property
    def tail_frames(self): return round((.6+2*max(m.t60 for m in self.profile.modes))*RATE)
    @property
    def parameter_node(self):
        return ParameterNode(self.id,tuple(ParameterSlot(n,n.replace('_',' ').title(),getattr(self,n)) for n in ('level','body_gain','bite','color')),bindings=self.parameter_bindings)
    def with_parameter_values(self,values):
        return replace(self,**{n:values[ParameterAddress((self.id,),n)] for n in ('level','body_gain','bite','color')})
    def string_component(self,string):
        path=(self.id,'strings',string.id)
        harmonic=ComponentDefinition('harmonic','Harmonic string source',(performance_in(),audio_out()),generator=True,panel=panel((*path,'harmonic'),'Harmonic source'))
        contact=ComponentDefinition('contact','Bow contact noise',(performance_in(),audio_out()),generator=True,panel=panel((*path,'contact'),'Contact noise'))
        mix=ComponentDefinition('mix','String mix',(audio_in(),audio_out()),panel=panel((*path,'mix'),'String mix'))
        return ComponentDefinition(string.id,f'{string.id} / MIDI {string.open_pitch.as_int()}',(performance_in(),audio_out(),audio_out('pitched'),audio_out('bite')),(harmonic,contact,mix),
            (wire(None,'notes','harmonic','notes'),wire(None,'notes','contact','notes'),wire('harmonic','out',None,'pitched'),wire('contact','out',None,'bite'),wire('harmonic','out','mix','in'),wire('contact','out','mix','in'),wire('mix','out',None,'out')),
            panel=panel(path,f'{string.id} / bowed or plucked',signals=('out',)),children_presentation=Presentation.COMPACT)
    @property
    def component(self):
        path=(self.id,);voices=tuple(self.string_component(s) for s in self.strings)
        sums=tuple(ComponentDefinition(p,p.title()+' sum',(audio_in(),audio_out())) for p in ('pitched','bite'))
        bank=ComponentDefinition('strings','Physical strings',(performance_in(),audio_out('pitched'),audio_out('bite'),*(audio_out(s.id) for s in self.strings)),(*voices,*sums),
            (*tuple(wire(None,'notes',s.id,'notes') for s in self.strings),*tuple(wire(s.id,p,p,'in') for s in self.strings for p in ('pitched','bite')),
             *tuple(wire(p,'out',None,p) for p in ('pitched','bite')),*tuple(wire(s.id,'out',None,s.id) for s in self.strings)),children_presentation=Presentation.COMPACT,child_layout=ChildLayout.GRID,child_columns=2)
        body=ComponentDefinition('body','Passive cello body / pitched feed',(audio_in(),audio_out()),panel=panel((*path,'body'),'Passive body'))
        output=ComponentDefinition('output','Instrument output',(audio_in(),audio_out()))
        root=panel(path,self.label,signals=('out','pitched','bite','body'))
        root=replace(root,elements=tuple(replace(e,id=e.id+'-signal') for e in root.elements))
        names=('C','C#','D','D#','E','F','F#','G','G#','A','A#','B')
        strips=tuple(DisplayElement(f'string_{i+1}',f'String {i+1} / {names[s.open_pitch.as_int()%12]}{s.open_pitch.as_int()//12-1}',
            DisplayKind.LED_STRIP,signal=SignalRef((*path,'strings'),s.id)) for i,s in enumerate(self.strings))
        root=replace(root,elements=(*root.elements,*strips))
        component=self.project_component(ComponentDefinition(self.id,self.label,(performance_in(),audio_out(),audio_out('pitched'),audio_out('bite'),audio_out('body')),(bank,body,output),
            (wire(None,'notes','strings','notes'),wire('strings','pitched','body','in'),wire('strings','pitched','output','in'),wire('strings','bite','output','in'),wire('body','out','output','in'),wire('output','out',None,'out'),
             wire('strings','pitched',None,'pitched'),wire('strings','bite',None,'bite'),wire('body','out',None,'body')),root,children_presentation=Presentation.COMPACT))
        from .panel_arrangement import with_readout_bank,RowContainer
        ids=tuple(e.id for e in component.panel.elements if e.id in {strip.id for strip in strips})
        return with_readout_bank(component,ids,RowContainer,beside=True,
            control_groups=(('level','color'),('body_gain','bite')),output_columns=2)


@dataclass(frozen=True)
class CelloDefinition(BowedInstrumentDefinition):
    """Concrete four-string cello using its configured synthesis profile and open-string setup."""
    string_count: ClassVar[int]=4
    KIND: ClassVar[str]='cello'
    strings: tuple[BowedStringSetup,...]=field(default_factory=lambda:tuple(BowedStringSetup(f'string-{i+1}',p) for i,p in enumerate((36,43,50,57))),kw_only=True)
    profile: BowedSynthesisProfile=field(default=CELLO_PROFILE,kw_only=True)
