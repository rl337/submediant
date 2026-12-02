"""Provisional V1 rendering values, independent of executable equipment identity."""
from dataclasses import dataclass
from enum import Enum
from .component_model import SignalRef,identifier,integer,require,typed_tuple


class RepresentationFamily(Enum):
    SCHEMATIC='schematic'
    MINIMAL='minimal-equipment'
    NUMERIC='numeric-readout'
    METER='signal-meter'
    PLOT='component-plot'
    FACE='equipment-face'
    GRAPH='expanded-graph'


@dataclass(frozen=True)
class ViewSize:
    width: int
    height: int
    def __post_init__(self):
        integer(self.width,1,3840,'representation width');integer(self.height,1,3840,'representation height')
    def contains(self,other):return self.width>=other.width and self.height>=other.height


class ComponentPlot(Enum):
    """Select the meaning of a plot; a response model is not measured audio."""
    POLAR='microphone-polar-model'
    WAVEFORM='retained-waveform'
    SPECTRUM='retained-hann-power-spectrum'


def _detail(family,setting,signal,plot,path):
    require(isinstance(family,RepresentationFamily),'One explicit representation family is required')
    if setting is not None:identifier(setting)
    require(signal is None or isinstance(signal,SignalRef) and signal.path==path,'Observation reference must belong to represented component')
    require(plot is None or isinstance(plot,ComponentPlot),'Expected typed component plot')
    require((family is RepresentationFamily.PLOT)==(plot is not None),'Plot representation requires an explicit plot meaning')
    require(family not in (RepresentationFamily.METER,RepresentationFamily.PLOT) or plot is ComponentPlot.POLAR or signal is not None,'Measured representation requires an explicit signal')
    require(plot is not ComponentPlot.POLAR or signal is None,'Polar model does not consume a retained signal')
    require(setting is None or family is RepresentationFamily.NUMERIC,'Setting selection belongs to numeric representation')
    require(signal is None or family in (RepresentationFamily.METER,RepresentationFamily.PLOT),'Signal selection belongs to a measured representation')


@dataclass(frozen=True)
class ComponentDetail:
    """Explicit per-path override inside an expanded graph."""
    path: tuple[str,...]
    family: RepresentationFamily
    setting: str|None=None
    signal: SignalRef|None=None
    plot: ComponentPlot|None=None
    def __post_init__(self):
        object.__setattr__(self,'path',SignalRef(self.path,'out').path)
        _detail(self.family,self.setting,self.signal,self.plot,self.path)
        require(self.family is not RepresentationFamily.GRAPH,'Graph descendants cannot recursively select expanded graph')


@dataclass(frozen=True)
class GraphLayout:
    """Required policy for each boundary and descendant, with explicit overrides."""
    boundary: RepresentationFamily
    descendants: RepresentationFamily
    overrides: tuple[ComponentDetail,...]=()
    def __post_init__(self):
        static=(RepresentationFamily.SCHEMATIC,RepresentationFamily.MINIMAL,RepresentationFamily.FACE)
        require(self.boundary in static and self.descendants in static,'Graph default layouts must be schematic, minimal or equipment face')
        typed_tuple(self,'overrides',ComponentDetail)
        require(len(self.overrides)<=256 and len({d.path for d in self.overrides})==len(self.overrides),'Duplicate/excessive graph layout overrides')


@dataclass(frozen=True)
class EquipmentViewRequest:
    """One mandatory representation, never a fallback list or scaling hint.

    Measured plots require explicit signal/meaning. Expanded graphs additionally
    require a boundary/descendant layout policy. Empty numeric/face/leaf-graph
    presentations identify actual absence rather than invent content.
    """
    id: str
    path: tuple[str,...]
    family: RepresentationFamily
    available: ViewSize
    setting: str|None=None
    signal: SignalRef|None=None
    plot: ComponentPlot|None=None
    graph_layout: GraphLayout|None=None
    ports: tuple[str,...]|None=None
    def __post_init__(self):
        identifier(self.id)
        object.__setattr__(self,'path',SignalRef(self.path,'out').path)
        _detail(self.family,self.setting,self.signal,self.plot,self.path)
        require(isinstance(self.available,ViewSize),'Expected representation bounds')
        if self.ports is not None:
            require(self.family in (RepresentationFamily.SCHEMATIC,RepresentationFamily.MINIMAL,RepresentationFamily.FACE),'Port subsets require a static boundary representation')
            require(isinstance(self.ports,(tuple,list)) and len(self.ports)>0,'Explicit port selection cannot be empty')
            object.__setattr__(self,'ports',tuple(identifier(p) for p in self.ports))
            require(len(self.ports)==len(set(self.ports)),'Duplicate selected ports')
        require(isinstance(self.graph_layout,GraphLayout) if self.family is RepresentationFamily.GRAPH else self.graph_layout is None,'Expanded graph requires an explicit graph layout; other families cannot carry one')


@dataclass(frozen=True)
class RepresentationLayout:
    """Required blueprint for one family, before content-specific measurement."""
    family: RepresentationFamily
    minimum: ViewSize
    data: tuple[str,...]
    def __post_init__(self):
        require(isinstance(self.family,RepresentationFamily) and isinstance(self.minimum,ViewSize),'Invalid representation layout contract')
        require(isinstance(self.data,tuple) and all(isinstance(d,str) and d for d in self.data),'Invalid layout data requirements')


@dataclass(frozen=True)
class ComponentRepresentations:
    """Every component must declare exactly the complete seven-family contract."""
    path: tuple[str,...]
    layouts: tuple[RepresentationLayout,...]
    def __post_init__(self):
        object.__setattr__(self,'path',SignalRef(self.path,'out').path)
        typed_tuple(self,'layouts',RepresentationLayout)
        require(len(self.layouts)==len(RepresentationFamily) and {l.family for l in self.layouts}==set(RepresentationFamily),'Every component requires all seven representation layouts')
    def layout(self,family):return next(l for l in self.layouts if l.family is family)


@dataclass(frozen=True)
class EquipmentViewOptions:
    width: int=1920
    height: int=1080
    start_frame: int=0
    stop_frame: int=1000
    max_instances: int=64
    max_edges: int=512
    def __post_init__(self):
        ViewSize(self.width,self.height)
        integer(self.start_frame,0,48000*244-1,'observation start')
        integer(self.stop_frame,self.start_frame+1,self.start_frame+48000,'observation stop')
        integer(self.max_instances,1,256,'visual instance limit');integer(self.max_edges,1,4096,'visual edge limit')


@dataclass(frozen=True)
class RouteOccurrence:
    """Explicit visual endpoints for one actual external studio connection."""
    source: str
    source_port: str
    target: str
    target_port: str
    def __post_init__(self):
        for value in (self.source,self.source_port,self.target,self.target_port):identifier(value)
