"""Reduced-order plate/cavity compiler and opt-in stopped-string excitation."""
from dataclasses import dataclass,asdict,replace
import math
import numpy as np
from .component_model import require,number,identity
from .instrument_description import parse_json,fields
from .bowed_physics import (BowedPhysicsModel,TUNINGS,PhysicsHarmonicSource,PhysicsHarmonicFactory,PhysicsBowedConfig)
from .bowed_equipment import BowedSynthesisProfile,BodyMode
from .bowed_performance import Excitation

PLATE_MODES=tuple((m,n) for m in range(1,5) for n in range(1,5))


@dataclass(frozen=True)
class GeometryFirstDescription:
    family: str
    body_length_mm: float
    body_width_mm: float
    rib_depth_mm: float
    plate_thickness_mm: float
    cavity_shape_factor: float
    opening_area_mm2: float
    effective_opening_length_mm: float
    density_kg_m3: float
    longitudinal_modulus_gpa: float
    transverse_modulus_gpa: float
    shear_modulus_gpa: float
    poisson_lt: float
    speaking_length_mm: float
    bow_distance_mm: float
    contact_footprint_mm: float
    rolloff: float
    damping: float
    stiffness_correction: float
    body_gain: float
    pluck_fraction: float
    air_t60_s: float
    plate_t60_s: float
    evidence: tuple[str,...]
    assumptions: str

    def __post_init__(self):
        require(self.family in TUNINGS,'Unsupported geometry family')
        ranges=dict(body_length_mm=(300,850),body_width_mm=(100,500),rib_depth_mm=(20,160),plate_thickness_mm=(1,10),
            cavity_shape_factor=(.4,1),opening_area_mm2=(100,15000),effective_opening_length_mm=(5,100),density_kg_m3=(250,900),
            longitudinal_modulus_gpa=(1,30),transverse_modulus_gpa=(.05,5),shear_modulus_gpa=(.05,5),poisson_lt=(.05,.49),
            speaking_length_mm=(300,750),bow_distance_mm=(1,130),contact_footprint_mm=(.1,20),rolloff=(.5,2),damping=(0,.008),
            stiffness_correction=(.5,2),body_gain=(0,1),pluck_fraction=(.02,.5),air_t60_s=(.02,.65),plate_t60_s=(.02,.65))
        for name,(lo,hi) in ranges.items():number(getattr(self,name),lo,hi,name)
        require(self.poisson_lt**2*self.transverse_modulus_gpa/self.longitudinal_modulus_gpa<1,'Nonpositive plate stiffness')
        position=self.bow_distance_mm/self.speaking_length_mm;footprint=self.contact_footprint_mm/self.speaking_length_mm
        number(position,.04,.16,'Open-string bow fraction');number(footprint,.002,.02,'Open-string contact fraction')
        require(position>footprint/2 and 4*(position+footprint/2)<1,'Contact outside supported stopped-string register')
        require(isinstance(self.evidence,tuple) and self.evidence and all(isinstance(x,str) and x for x in self.evidence),'Missing physical evidence')
        require(isinstance(self.assumptions,str) and bool(self.assumptions.strip()),'Missing physical assumptions')

    @property
    def bounds(self):
        length=self.speaking_length_mm
        return (('bow_distance_mm',.04*length,.16*length),('rolloff',.5,2),('contact_footprint_mm',.002*length,.02*length),
                ('damping',0,.008),('stiffness_correction',.5,2),('body_gain',0,1))

    def payload(self):return dict(format='submediant.geometry-first-description',version=1,**asdict(self))

    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'geometry-first description')
        require(d.pop('format')=='submediant.geometry-first-description' and type(d['version']) is int and d.pop('version')==1,'Unsupported physical description')
        require(isinstance(d['evidence'],list),'Expected evidence list')
        return cls(**dict(d,evidence=tuple(d['evidence'])))


def plate_frequencies(d,modes=PLATE_MODES):
    """Simply supported orthotropic plate; grain runs along body length; SI internally."""
    length=d.body_length_mm*.001;width=d.body_width_mm*.001;h=d.plate_thickness_mm*.001
    ex=d.longitudinal_modulus_gpa*1e9*d.stiffness_correction;ey=d.transverse_modulus_gpa*1e9*d.stiffness_correction
    shear=d.shear_modulus_gpa*1e9*d.stiffness_correction;nu_xy=d.poisson_lt;nu_yx=nu_xy*ey/ex
    denominator=1-nu_xy*nu_yx;require(denominator>0,'Nonpositive orthotropic stiffness')
    dx=ex*h**3/(12*denominator);dy=ey*h**3/(12*denominator);dxy=nu_xy*ey*h**3/(12*denominator);ds=shear*h**3/12
    result=[]
    for m,n in modes:
        kx=m*math.pi/length;ky=n*math.pi/width
        omega2=(dx*kx**4+2*(dxy+2*ds)*kx*kx*ky*ky+dy*ky**4)/(d.density_kg_m3*h)
        result.append(math.sqrt(omega2)/(2*math.pi))
    return tuple(result)


def plate_inventory(d):
    # Choose the lowest four supported modes by geometry, never by recording error.
    # Membership is invariant over the declared global stiffness search interval.
    reference=replace(d,stiffness_correction=1.)
    pool=sorted(zip(plate_frequencies(reference),PLATE_MODES))
    eligible=[(f,m) for f,m in pool if f*math.sqrt(.5)>=30 and f*math.sqrt(2)<=4000]
    require(len(eligible)>=4,'Insufficient plate modes within runtime bounds')
    chosen=tuple(m for f,m in eligible[:4]);omitted=[]
    for f,m in pool:
        if m not in chosen:
            omitted.append(dict(indices=m,reference_frequency_hz=f,reason='outside runtime band over stiffness range' if (f,m) not in eligible else 'beyond four-mode budget'))
    return chosen,omitted


def cavity_frequency(d):
    volume=d.body_length_mm*d.body_width_mm*d.rib_depth_mm*1e-9*d.cavity_shape_factor
    return 343/(2*math.pi)*math.sqrt(d.opening_area_mm2*1e-6/(volume*d.effective_opening_length_mm*.001))


@dataclass(frozen=True)
class GeometryFirstBowedModel(BowedPhysicsModel):
    pluck_fraction: float=.18
    def __post_init__(self):
        super().__post_init__()
        require(self.path=='scratch' and self.body_scale==1,'Geometry-first snapshot needs compiled body modes')
        number(self.pluck_fraction,.02,.5,'Independent pluck fraction')
        require(self.bow_fraction>self.contact_width/2 and 4*(self.bow_fraction+self.contact_width/2)<1,'Contact outside supported stopped-string register')
    @property
    def bounds(self):
        # Physical optimization uses GeometryFirstDescription and recompilation.
        return (('rolloff',.5,2),('damping',0,.008),('body_gain',0,1))
    def payload(self):return dict(super().payload(),format='submediant.geometry-first-bowed-model')
    @classmethod
    def parse(cls,raw):
        d=parse_json(raw);fields(d,('format','version',*cls.__dataclass_fields__),'geometry-first runtime model')
        require(d.pop('format')=='submediant.geometry-first-bowed-model' and type(d['version']) is int and d.pop('version')==1,'Unsupported geometry-first model')
        profile=d['profile'];fields(profile,tuple(BowedSynthesisProfile.__dataclass_fields__),'geometry-first profile')
        d['profile']=BowedSynthesisProfile(**dict(profile,modes=tuple(BodyMode(**m) for m in profile['modes'])))
        return cls(**d)


class GeometryFirstCompiler:
    def compile(self,d:GeometryFirstDescription)->GeometryFirstBowedModel:
        require(isinstance(d,GeometryFirstDescription),'Expected typed physical description')
        modes,_=plate_inventory(d)
        frequencies=(cavity_frequency(d),*plate_frequencies(d,modes))
        profile=BowedSynthesisProfile('geometry-first-'+d.family,tuple(float(x) for x in np.geomspace(90,10000,13)),(0.,)*13,
            (1.,3.,9.,27.,65.),(0.,)*5,(.008,.06,.3,.7),
            tuple(BodyMode(f,d.air_t60_s if i==0 else d.plate_t60_s,g) for i,(f,g) in enumerate(zip(frequencies,(.35,.4,.3,.2,.12)))),
            '0'*40,(('geometry-first-description',identity(d)),))
        return GeometryFirstBowedModel(d.family,'scratch',profile,bow_fraction=d.bow_distance_mm/d.speaking_length_mm,
            contact_width=d.contact_footprint_mm/d.speaking_length_mm,rolloff=d.rolloff,damping=d.damping,
            body_scale=1.,body_gain=d.body_gain,pluck_fraction=d.pluck_fraction)

    def report(self,d):
        m=self.compile(d);modes,omitted=plate_inventory(d)
        return dict(description=d.payload(),model_identity=m.identity,air_frequency_hz=cavity_frequency(d),plate_frequencies_hz=plate_frequencies(d,modes),
            plate_mode_indices=modes,omitted_plate_modes=omitted,grain_direction='body length',boundary='simply supported rectangular flat plate proxy',
            equations=dict(plate='omega²=(D11*kx⁴+2*(D12+2*D66)*kx²*ky²+D22*ky⁴)/(rho*h)',
                cavity='f=343/(2*pi)*sqrt(A/(V*effective_opening_length))',
                source='L_stopped/L_open=2**((open_pitch-nominal_note_pitch)/12); fixed contact distance and footprint normalized to stopped length'),
            assumptions=['Uncoupled top-plate and air modes; no arching, back plate, bass bar, soundpost or cavity-plate coupling.',
                'Coupling weights and T60 are fixed authored priors; stiffness correction is effective, not recovered material modulus.',
                'Geometry follows nominal authored notes; bends/vibrato/portamento retain prescribed frequency contours.',
                'Pizzicato has its own fixed relative pluck position; not inferred from arco or bow distance.',
                'Periodic source, not a nonlinear bow friction or tension solver.'])


class GeometryFirstHarmonicSource(PhysicsHarmonicSource):
    def weights(self,n):
        m=self.definition.model;h=np.arange(1,66,dtype=float)
        if n.bow.excitation is Excitation.ARCO:
            ratio=2**((n.pitch-self.string.open_pitch.as_int())/12)
            position=m.bow_fraction*ratio;footprint=m.contact_width*ratio
            require(position>footprint/2 and position+footprint/2<1,'Unsupported contact geometry')
            w=np.sin(np.pi*h*position)*np.sinc(h*footprint)/h**m.rolloff*np.exp(-m.damping*h*h)
        else:w=np.sin(np.pi*h*m.pluck_fraction)/h**2
        w/=max(float(np.linalg.norm(w)),1e-12)
        return h,w


class GeometryFirstHarmonicFactory(PhysicsHarmonicFactory):
    @property
    def implementation_id(self):return 'submediant.geometry-first-bowed-harmonics-v1:'+identity(self.options)
    def create(self,definition,string):
        if isinstance(definition.model,GeometryFirstBowedModel):return GeometryFirstHarmonicSource(definition,string,self.options)
        return super().create(definition,string)


class GeometryFirstBowedConfig(PhysicsBowedConfig):
    """Compose reduced-order plate/cavity compiler and opt-in stopped-string excitation.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_bowed_harmonic_factory_class()``: ``GeometryFirstHarmonicFactory``."""
    def get_bowed_harmonic_factory_class(self):return GeometryFirstHarmonicFactory


def parse_bowed_candidate(raw):
    if parse_json(raw).get('format')=='submediant.geometry-first-bowed-model':return GeometryFirstBowedModel.parse(raw)
    return BowedPhysicsModel.parse(raw)
