"""Pinned stiff strings. Independent SI implementation informed by Resonant Grand,
Pajupilli and PMS. See docs/guides/physical-modeler.md for scope and sources.
"""
from dataclasses import dataclass
import math

from .component_model import RATE, integer, number, require, typed_tuple
from .instrument_description import fields


@dataclass(frozen=True)
class StringCourse:
    """Effective flexing core and total moving mass, including any winding."""
    length_m: float
    linear_density_kg_m: float
    core_diameter_m: float
    young_pa: float
    loss_tangent: float

    def __post_init__(self):
        number(self.length_m,.3,1.2,'scale length')
        number(self.linear_density_kg_m,1e-5,.1,'string linear density')
        number(self.core_diameter_m,1e-5,.003,'effective core diameter')
        number(self.young_pa,1e7,4e11,'Young modulus')
        number(self.loss_tangent,0,.05,'bending loss tangent')

    @property
    def rigidity_nm2(self):
        return self.young_pa*math.pi*self.core_diameter_m**4/64

    def tension_n(self, open_hz):
        tension = self.linear_density_kg_m*(2*self.length_m*open_hz)**2
        return tension-self.rigidity_nm2*(math.pi/self.length_m)**2

    def partial(self, open_hz, fret, harmonic):
        """Return modal frequency (Hz) and extra amplitude loss (1/s)."""
        integer(fret,0,24,'fret')
        integer(harmonic,1,64,'harmonic')
        tension = self.tension_n(open_hz)
        wave_number = math.pi*harmonic*2**(fret/12)/self.length_m
        flex = self.rigidity_nm2*wave_number**2
        omega = wave_number*math.sqrt((tension+flex)/self.linear_density_kg_m)
        return omega/(2*math.pi), .5*omega*self.loss_tangent*flex/(tension+flex)


@dataclass(frozen=True)
class GuitarScale:
    courses: tuple[StringCourse,...]
    version: int = 1

    def __post_init__(self):
        integer(self.version,1,1,'guitar scale version')
        typed_tuple(self,'courses',StringCourse)
        require(len(self.courses)==6,'Expected six courses in physical string order')

    @classmethod
    def parse(cls, data):
        fields(data,('version','courses'),'guitar scale')
        rows = data['courses']
        require(isinstance(rows,(list,tuple)) and len(rows)==6,'Expected six string records')
        for row in rows:
            fields(row,tuple(StringCourse.__dataclass_fields__),'string course')
        return cls(tuple(StringCourse(**row) for row in rows),data['version'])

    def validate(self, tuning):
        for course,pitch in zip(self.courses,tuning,strict=True):
            hz = 440*2**((pitch-69)/12)
            number(course.tension_n(hz),1.,1000.,'open tension')
            require(course.partial(hz,24,1)[0] < .49*RATE,'Fundamental exceeds guitar bandwidth')


@dataclass(frozen=True)
class BridgeMode:
    """Passive body coordinate and signed displacement at the six saddle ports."""
    hz: float
    mass_kg: float
    q: float
    shape: tuple[float,...]

    def __post_init__(self):
        number(self.hz,20.,.49*RATE,'bridge mode frequency')
        number(self.mass_kg,.001,10.,'bridge modal mass')
        number(self.q,1.,500.,'bridge quality factor')
        require(isinstance(self.shape,(list,tuple)) and len(self.shape)==6,'Expected six modal ordinates')
        object.__setattr__(self,'shape',tuple(number(v,-1.,1.,'saddle participation') for v in self.shape))

    def conductance(self, hz, index):
        """Real part of the collocated velocity/force response in m/(N s)."""
        resistance = 2*math.pi*self.hz*self.mass_kg/self.q
        reactance = 2*math.pi*self.mass_kg*(hz-self.hz**2/hz)
        return self.shape[index]**2*resistance/(resistance**2+reactance**2)


@dataclass(frozen=True)
class BridgeLoad:
    modes: tuple[BridgeMode,...]
    version: int = 1

    def __post_init__(self):
        integer(self.version,1,1,'bridge load version')
        typed_tuple(self,'modes',BridgeMode)
        require(1<=len(self.modes)<=32,'Expected 1 to 32 bridge modes')

    @classmethod
    def parse(cls, data):
        fields(data,('version','modes'),'bridge load')
        rows = data['modes']
        require(isinstance(rows,(list,tuple)) and 1<=len(rows)<=32,'Invalid bridge modes')
        for row in rows:
            fields(row,tuple(BridgeMode.__dataclass_fields__),'bridge mode')
        return cls(tuple(BridgeMode(**row) for row in rows),data['version'])

    def decay(self, course: StringCourse, index, fret, harmonic, hz):
        # P/(2E) for a pinned mode with unit displacement and end force
        # mu * omega^2 / k. Neglect reactive frequency and shape changes.
        length = course.length_m*2**(-fret/12)
        force_scale = course.linear_density_kg_m*(2*length*hz/harmonic)**2
        return force_scale*sum(mode.conductance(hz,index) for mode in self.modes)/length


class CourseFit:
    """Infer bending rigidity from the slope of squared modal phase speed."""

    def identify(self, length_m: float, mass_kg: float, young_pa: float,
                 open_hz: tuple[float, ...], mode: int, bending_decay_s: float) -> StringCourse:
        number(length_m, .3, 1.2, 'scale length')
        number(mass_kg, 1e-6, .12, 'mass')
        number(young_pa, 1e7, 4e11, 'Young modulus')
        require(2 <= len(open_hz) <= 64 and all(0 < f < math.inf for f in open_hz),
                'Expected consecutive positive partials')
        integer(mode, 1, len(open_hz), 'decay mode')
        require(0 <= bending_decay_s < math.inf, "Invalid bending decay")
        density = mass_kg/length_m
        squares = [(n*math.pi/length_m)**2 for n in range(1, len(open_hz)+1)]
        center = sum(squares)/len(squares)
        moment = sum((k-center)*(math.tau*f)**2/k for k, f in zip(squares, open_hz))
        rigidity = density*moment/sum((k-center)**2 for k in squares)
        require(rigidity > 0, 'No resolved bending stiffness')
        diameter = (64*rigidity/(math.pi*young_pa))**.25
        tangent = 2*bending_decay_s*density*math.tau*open_hz[mode-1]/(rigidity*squares[mode-1]**2)
        return StringCourse(length_m, density, diameter, young_pa, tangent)
