"""Strict experimental xylophone IDL. Physical unknowns never become defaults.

This deliberately small vocabulary is not the proposed general-purpose IDL.
No imports, expressions, external references or executable selectors are read.
"""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json

from .component_model import identifier, integer, number, require, typed_tuple


def fields(data, expected, context):
    require(isinstance(data,dict), f'{context}: expected an object')
    missing=set(expected)-set(data); extra=set(data)-set(expected)
    require(not missing and not extra,
            f'{context}: missing {sorted(missing)}, unsupported {sorted(extra)}')


def canonical_json(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False)


def parse_json(payload):
    require(isinstance(payload,str) and len(payload.encode('utf8'))<=1_000_000,
            'Document must be UTF-8 JSON of at most 1 MB')
    def pairs(items):
        result={}
        for key,value in items:
            require(key not in result, f'Duplicate JSON key: {key}')
            result[key]=value
        return result
    def constant(value): raise ValueError(f'Nonfinite JSON number: {value}')
    try: return json.loads(payload, object_pairs_hook=pairs, parse_constant=constant)
    except RecursionError as exc: raise ValueError('JSON nesting exceeds parser limit') from exc


@dataclass(frozen=True)
class PhysicalValue:
    """Physical quantity with units, evidence and optional uncertainty bounds.

    Supported units are mm, m, kg/m3, GPa and Pa. Provenance is measured,
    manufacturer-specified, literature-derived, inferred or unknown. Known values
    require a citation or inference rationale. Unknowns retain ``None`` for value,
    source and uncertainty. Bounds, when supplied, contain the positive value in
    the stated units. ``si`` and ``si_uncertainty`` convert without inventing data.

    >>> quantity = PhysicalValue(350, 'mm', 'inferred', 'Example hypothesis', (340, 360))
    >>> round(quantity.si, 3)
    0.35
    >>> PhysicalValue(None, 'mm', 'unknown', None, None).si is None
    True"""
    value: float | None
    unit: str
    provenance: str
    source: str | None
    uncertainty: tuple[float,float] | None

    def __post_init__(self):
        require(self.unit in ('mm','m','kg/m3','GPa','Pa'), f'Unsupported physical unit: {self.unit}')
        require(self.provenance in ('measured','manufacturer-specified','literature-derived','inferred','unknown'),
                'Unsupported physical provenance (effective fitted coefficients are not physical measurements)')
        if self.provenance=='unknown':
            require(self.value is None and self.source is None and self.uncertainty is None,
                    'Unknown physical value requires null value, source and uncertainty')
        else:
            number(self.value,1e-12,1e15,'positive physical value')
            require(isinstance(self.source,str) and 0<len(self.source.strip())<=1000,
                    'Known physical value requires a source citation or explicit inference rationale')
            if self.uncertainty is not None:
                require(isinstance(self.uncertainty,(tuple,list)) and len(self.uncertainty)==2,
                        'Expected uncertainty [lower,upper] in the stated unit')
                lo,hi=self.uncertainty
                number(lo,1e-12,self.value,'uncertainty lower bound')
                number(hi,self.value,1e15,'uncertainty upper bound')
                object.__setattr__(self,'uncertainty',(lo,hi))

    @property
    def factor(self): return {'mm':.001,'m':1.,'kg/m3':1.,'GPa':1e9,'Pa':1.}[self.unit]
    @property
    def si(self): return None if self.value is None else self.value*self.factor
    @property
    def si_uncertainty(self):
        return None if self.uncertainty is None else tuple(v*self.factor for v in self.uncertainty)

    @classmethod
    def from_dict(cls,data,dimension):
        fields(data,('value','unit','provenance','source','uncertainty'),dimension)
        result=cls(**data)
        units={'length':('mm','m'),'width':('mm','m'),'thickness':('mm','m'),
               'density':('kg/m3',),'elasticModulus':('GPa','Pa')}
        require(result.unit in units[dimension], f'{dimension}: incompatible unit {result.unit}')
        return result


@dataclass(frozen=True)
class ElasticBar:
    """One xylophone bar with evidence-bearing dimensions and material properties.

    ``pitch`` is concert MIDI 53–108. Length, width and thickness are PhysicalValue
    quantities in mm or m; density uses kg/m3 and elastic modulus Pa or GPa.
    Unknown dimensions remain unknown. Known width/thickness cannot exceed the
    bar length. This strict experimental type does not imply a general-purpose
    instrument language or infer measurements from note frequency alone."""
    id: str
    pitch: int
    length: PhysicalValue
    width: PhysicalValue
    thickness: PhysicalValue
    density: PhysicalValue
    elastic_modulus: PhysicalValue

    def __post_init__(self):
        identifier(self.id);integer(self.pitch,53,108,'concert xylophone MIDI pitch')
        for name,units in (('length',('mm','m')),('width',('mm','m')),('thickness',('mm','m')),
                           ('density',('kg/m3',)),('elastic_modulus',('Pa','GPa'))):
            value=getattr(self,name)
            require(isinstance(value,PhysicalValue) and value.unit in units, f'{self.id}.{name}: invalid physical quantity')
        for name in ('width','thickness'):
            value=getattr(self,name).si
            require(value is None or self.length.si is None or value<self.length.si,
                    f'{self.id}.{name}: must be smaller than bar length')
        for name,lo,hi in (('length',.005,2),('width',.001,.3),('thickness',.0001,.2),
                           ('density',50,30000),('elastic_modulus',1e5,1e12)):
            value=getattr(self,name).si
            if value is not None: number(value,lo,hi,f'{self.id}.{name} in SI units')

    @property
    def complete(self):
        return all(getattr(self,n).value is not None for n in ('length','width','thickness','density','elastic_modulus'))

    def to_dict(self):
        return dict(id=self.id,pitch=self.pitch,**{wire:asdict(getattr(self,name)) for wire,name in
            (('length','length'),('width','width'),('thickness','thickness'),('density','density'),('elasticModulus','elastic_modulus'))})


@dataclass(frozen=True)
class StrikeRelation:
    kind: str
    source: str
    target: str
    def __post_init__(self):
        require(self.kind=='struck','Only explicit struck relations are supported in IDL 0.1-experimental')
        identifier(self.source);identifier(self.target)


@dataclass(frozen=True)
class InstrumentDescription:
    instrument_id: str
    bars: tuple[ElasticBar,...]
    mallets: tuple[str,...]
    relations: tuple[StrikeRelation,...]

    def __post_init__(self):
        identifier(self.instrument_id);typed_tuple(self,'bars',ElasticBar)
        typed_tuple(self,'relations',StrikeRelation);typed_tuple(self,'mallets',str)
        require(1<=len(self.bars)<=56 and len({b.id for b in self.bars})==len(self.bars), 'Expected 1–56 unique bars')
        require(len({b.pitch for b in self.bars})==len(self.bars),'Duplicate bar pitch')
        require(1<=len(self.mallets)<=4 and len(set(self.mallets))==len(self.mallets),'Expected 1–4 unique mallets')
        for mallet in self.mallets: identifier(mallet)
        ids={b.id for b in self.bars}
        require(not ids.intersection(self.mallets),'Bar/mallet identities must be disjoint')
        require(len(self.relations)<=224 and len(set(self.relations))==len(self.relations),'Duplicate or excessive relations')
        require(all(r.source in self.mallets and r.target in ids for r in self.relations),'Dangling strike relation')
        require({r.target for r in self.relations}==ids and {r.source for r in self.relations}==set(self.mallets),
                'Every bar and mallet requires an explicit strike relationship')
        object.__setattr__(self,'bars',tuple(sorted(self.bars,key=lambda b:b.id)))
        object.__setattr__(self,'mallets',tuple(sorted(self.mallets)))
        object.__setattr__(self,'relations',tuple(sorted(self.relations,key=lambda r:(r.source,r.target))))

    @property
    def identity(self): return sha256(self.to_json().encode()).hexdigest()

    def to_json(self):
        return canonical_json(dict(idlVersion='0.1-experimental',family='tuned-bar-percussion',
            instrumentId=self.instrument_id,bars=[b.to_dict() for b in self.bars],
            mallets=self.mallets,relations=[asdict(r) for r in self.relations]))

    @classmethod
    def parse(cls,payload):
        data=parse_json(payload)
        fields(data,('idlVersion','family','instrumentId','bars','mallets','relations'),'IDL')
        require(data['idlVersion']=='0.1-experimental' and data['family']=='tuned-bar-percussion','Unsupported IDL version/family')
        require(isinstance(data['bars'],list) and 1<=len(data['bars'])<=56,'Expected bounded bars array')
        require(isinstance(data['relations'],list) and len(data['relations'])<=224,'Expected bounded relations array')
        bars=[]
        for b in data['bars']:
            names=('length','width','thickness','density','elasticModulus')
            fields(b,('id','pitch',*names),'bar')
            bars.append(ElasticBar(b['id'],b['pitch'],*(PhysicalValue.from_dict(b[n],n) for n in names)))
        relations=[]
        for r in data['relations']:
            fields(r,('kind','source','target'),'relation');relations.append(StrikeRelation(**r))
        return cls(data['instrumentId'],tuple(bars),data['mallets'],tuple(relations))
