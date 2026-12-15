"""Offline, pinned physical-template resolution; playback consumes resolved models.

Explicit family contracts preserve distinct observation and rendering paths, without a
runtime registry, recursive inheritance graph or inferred numerical prior.
"""
from dataclasses import dataclass,asdict
from .component_model import require,identifier,number,integer
from .instrument_description import canonical_json,parse_json,fields
from .sonic_model import digest,hash_value,evidence
from .guitar_candidate import GuitarPhysicsModel

FAMILY='magnetic-plucked-string'
ACOUSTIC_FAMILY='endpoint-body-plucked-string'
BAR_FAMILY='struck-bar'
from .bar_templates import ResolvedBarTemplate,bar_parameters


# Version-one field contracts are deliberately explicit. Adding a runtime model
# field does not silently widen an existing template format.
NUMERIC_BOUNDS=dict(pluck_fraction=(.05,.45),pickup_fraction=(.03,.45),pickup_width=(.002,.08),
    fundamental_t60_seconds=(.3,6),damping_slope=(0,.08),electrical_tau_seconds=(.000005,.0005),output_scale=(.001,.05))


def acoustic_parameters(data):
    from .ukulele_profile import UkuleleBodyMode
    bounds=dict(pluck_fraction=(.08,.45),contact_width=(.01,.1),fundamental_t60_seconds=(.2,3),damping_slope=(0,.2),force_scale=(.001,.02),body_dry=(0,1))
    integers=dict(frets=(1,12),modes=(1,31),release_frames=(24,720),body_frames=(256,4096))
    require(isinstance(data,dict) and set(data)<=set(bounds)|set(integers)|{'tuning','body_modes','qualification'},'Unknown endpoint/body template parameter')
    for key,value in data.items():
        if key in bounds:number(value,*bounds[key],key)
        elif key in integers:integer(value,*integers[key],key)
        elif key=='tuning':
            require(isinstance(value,list) and value==[67,60,64,69] and all(type(v) is int for v in value),'Expected reentrant ukulele tuning')
        elif key=='qualification':evidence(value)
        else:
            require(isinstance(value,list) and 1<=len(value)<=8,'Invalid endpoint body modes')
            for row in value:
                fields(row,('frequency_hz','t60_seconds','weight'),'body mode');UkuleleBodyMode(**row)
    return data


def resolved_payload(model):
    return model.payload() if isinstance(model,(GuitarPhysicsModel,ResolvedBarTemplate)) else asdict(model)


def parameter_object(raw,family=FAMILY):
    data=parse_json(raw)
    if family==BAR_FAMILY:return bar_parameters(data)
    if family==ACOUSTIC_FAMILY:return acoustic_parameters(data)
    require(family==FAMILY,'Unsupported template family')
    require(isinstance(data,dict) and set(data)<=set(NUMERIC_BOUNDS)|{'mode_count','release_frames','qualification','handling'},'Unknown magnetic-string template parameter')
    for key,value in data.items():
        if key in NUMERIC_BOUNDS:number(value,*NUMERIC_BOUNDS[key],key)
        elif key=='mode_count':integer(value,1,64,key)
        elif key=='release_frames':integer(value,24,4800,key)
        elif key=='qualification':require(isinstance(value,str) and 0<len(value)<=2000,'Missing guitar physics qualification')
        elif value is not None:
            from .string_handling import StringHandlingProfile
            require(len(StringHandlingProfile.parse(value).strings)==6,'Guitar handling needs six explicit surfaces')
    return data


@dataclass(frozen=True)
class PhysicalModelTemplate:
    """Offline shared parameter contract with explicit family semantics.

    Supported contracts distinguish magnetic observation, endpoint/body acoustic
    strings, and struck bars. Equal field values do not establish equal mechanisms.
    Resolve a template and leaf overrides before playback; this is not a global
    registry or a runtime recursive inheritance graph. Unsupported fields fail."""
    id: str
    family: str
    parameters_json: str
    evidence: str
    def __post_init__(self):
        identifier(self.id);require(self.family in (FAMILY,ACOUSTIC_FAMILY,BAR_FAMILY),'Unsupported template family')
        evidence(self.evidence)
        object.__setattr__(self,'parameters_json',canonical_json(parameter_object(self.parameters_json,self.family)))
    @property
    def parameters(self):return parse_json(self.parameters_json)
    def payload(self):return dict(format='submediant.physical-template',version=1,id=self.id,family=self.family,parameters=self.parameters,evidence=self.evidence)
    @property
    def identity(self):return digest(self.payload())
    def to_json(self):return canonical_json(dict(self.payload(),identity=self.identity))
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version','id','family','parameters','evidence','identity'),'physical template')
        require(d['format']=='submediant.physical-template' and type(d['version']) is int and d['version']==1,'Unsupported physical template version')
        result=cls(d['id'],d['family'],canonical_json(d['parameters']),d['evidence'])
        require(result.identity==d['identity'],'Physical template pin mismatch');return result


@dataclass(frozen=True)
class TemplateDerivation:
    """Pinned template parent plus explicit leaf parameter overrides.

    Overrides retain the declared family's meaning and bounds. Sharing implementation
    does not tie numerical coefficients. Complete resolved leaves must replay exactly
    before extraction can be described as sound-preserving."""
    parent_identity: str
    overrides_json: str
    evidence: str
    family: str=FAMILY
    def __post_init__(self):
        hash_value(self.parent_identity);evidence(self.evidence)
        object.__setattr__(self,'overrides_json',canonical_json(parameter_object(self.overrides_json,self.family)))
    @property
    def overrides(self):return parse_json(self.overrides_json)
    def payload(self):
        data=dict(format='submediant.physical-template-derivation',version=1,parent_identity=self.parent_identity,overrides=self.overrides,evidence=self.evidence)
        if self.family!=FAMILY:data['family']=self.family
        return data
    def to_json(self):return canonical_json(self.payload())
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version','parent_identity','overrides','evidence')+(('family',) if 'family' in d else ()),'physical derivation')
        require(d['format']=='submediant.physical-template-derivation' and type(d['version']) is int and d['version']==1,'Unsupported derivation version')
        return cls(d['parent_identity'],canonical_json(d['overrides']),d['evidence'],d.get('family',FAMILY))
    def resolve(self,parent):
        require(isinstance(parent,PhysicalModelTemplate) and parent.identity==self.parent_identity,'Physical parent digest mismatch')
        require(self.family==parent.family,'Template observation family mismatch')
        # Full-schema parse rejects missing fields: no hidden current defaults.
        parameters=dict(parent.parameters,**self.overrides)
        if self.family==BAR_FAMILY:return ResolvedBarTemplate.parse(parameters)
        if self.family==ACOUSTIC_FAMILY:
            from .instrument_candidate import parse_ukulele_profile
            return parse_ukulele_profile(parameters)
        # Omission inherits; explicit null disables optional handling.
        if parameters.get('handling') is None:parameters.pop('handling',None)
        return GuitarPhysicsModel.parse(parameters)
