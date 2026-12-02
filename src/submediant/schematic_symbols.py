"""Original monochrome functional symbols; artwork never declares DSP capability."""
from dataclasses import dataclass
from enum import Enum
from importlib.resources import files
import json
from types import MappingProxyType
import xml.etree.ElementTree as ET
from .component_model import require,identity,identifier,text


class ConnectionStyle(Enum):
    ELECTRICAL='electrical'
    BUS='multichannel-bus'
    ACOUSTIC='acoustic'
    MUSIC='musical-events'
    CONTROL='control'
    RECORDED='recorded-value'

    @property
    def dash(self):
        return {self.ELECTRICAL:'',self.BUS:'',self.ACOUSTIC:'2 7',
                self.MUSIC:'14 6',self.CONTROL:'12 4 2 4',self.RECORDED:''}[self]


@dataclass(frozen=True)
class SchematicSymbol:
    id: str
    label: str
    family: str
    parent: str|None
    anchors: tuple[tuple[int,int],...]=((0,32),(64,32),(32,0),(32,64))
    def __post_init__(self):
        identifier(self.id);text(self.label);identifier(self.family)
        if self.parent is not None:identifier(self.parent)
        require(isinstance(self.anchors,(tuple,list)) and len(self.anchors)==4,'Expected four symbol anchor slots')
        require(all(isinstance(a,(tuple,list)) and len(a)==2 and all(type(v) is int and 0<=v<=64 for v in a) for a in self.anchors),'Invalid symbol anchor geometry')
        object.__setattr__(self,'anchors',tuple(tuple(a) for a in self.anchors))


class SchematicSymbols:
    """Read the packaged, original vocabulary without Pillow or a source checkout.

    Glyphs have a 64-unit viewBox. Port instance bindings belong to the rendering
    plan; the four geometric slots do not manufacture semantic inputs or outputs.
    """
    implementation_id='submediant.schematic-symbols-v1'

    def __init__(self):
        assets=files('submediant').joinpath('data/schematic')
        catalogue=json.loads(assets.joinpath('catalog.json').read_text())
        self.identity=identity((catalogue,assets.joinpath('symbols.svg').read_text()))
        self.symbols=tuple(SchematicSymbol(**entry) for entry in catalogue['symbols'])
        self._by_id=MappingProxyType({s.id:s for s in self.symbols})
        self._aliases=MappingProxyType(dict(catalogue['aliases']))
        root=ET.fromstring(assets.joinpath('symbols.svg').read_text())
        self._definitions=ET.tostring(next(iter(root)),encoding='unicode')
        require(len(self._by_id)==len(self.symbols),'Duplicate schematic symbols')

    def resolve(self,id):
        symbol=self._by_id.get(self._aliases.get(id,id))
        require(symbol is not None,f'Unknown schematic symbol: {id}')
        return symbol

    def definitions(self):return self._definitions
