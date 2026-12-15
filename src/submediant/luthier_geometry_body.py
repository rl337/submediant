"""Geometry-derived low-frequency body; equivalent plates/openings, not shell FEM."""
from dataclasses import dataclass, field, asdict
import numpy as np
from scipy import linalg, signal, special
from .component_model import number, require, identity, RATE
from .audio_component import ComponentState
from .bowed_dsp import BowedBodyFactory
from .luthier_body_response import BodyResponseOptions, ReducedBowedBody, BodyResponseRuntimeConfig


def strict(value, cls):
    require(isinstance(value, dict) and set(value) == set(cls.__dataclass_fields__),
            'Strict ' + cls.__name__ + ' fields required')


@dataclass(frozen=True)
class PlateGeometry:
    """Equivalent orthotropic plate hypothesis; not measured carved-shell geometry.

    Thickness and arch height are metres, density kg/m³ and the longitudinal,
    transverse and shear moduli pascals. ``poisson_lt`` is dimensionless.
    ``arch_restraint`` scales the effective shallow-shell contribution (0–.15);
    it is not a recovered material property. Defaults describe a 2.8 mm,
    440 kg/m³ top plate. Reciprocal orthotropic stiffness must stay positive.
    ``modal`` returns mass and stiffness for integer rectangular mode indices.

    >>> mass, stiffness = PlateGeometry().modal(.355, .155, 1, 1)
    >>> mass > 0 and stiffness > 0
    True"""
    thickness_m: float = .0028
    density_kg_m3: float = 440.
    longitudinal_pa: float = 11e9
    transverse_pa: float = .8e9
    shear_pa: float = .65e9
    poisson_lt: float = .3
    arch_height_m: float = .015
    arch_restraint: float = .03

    def __post_init__(self):
        for name, lo, hi in (
            ('thickness_m', .001, .008), ('density_kg_m3', 250, 900),
            ('longitudinal_pa', 1e9, 25e9), ('transverse_pa', .05e9, 5e9),
            ('shear_pa', .05e9, 5e9), ('poisson_lt', .05, .49),
            ('arch_height_m', 0, .025), ('arch_restraint', 0, .15),
        ): number(getattr(self, name), lo, hi, name)
        require(self.poisson_lt**2*self.transverse_pa/self.longitudinal_pa < 1,
                'Nonpositive reciprocal orthotropic stiffness')

    def modal(self, length, width, m, n):
        h = self.thickness_m; ex = self.longitudinal_pa; ey = self.transverse_pa
        den = 1-self.poisson_lt**2*ey/ex
        d11 = ex*h**3/(12*den); d22 = ey*h**3/(12*den)
        d12 = self.poisson_lt*ey*h**3/(12*den); d66 = self.shear_pa*h**3/12
        kx = m*np.pi/length; ky = n*np.pi/width; integral = length*width/4
        bending = integral*(d11*kx**4+2*(d12+2*d66)*kx*kx*ky*ky+d22*ky**4)
        # Constant-curvature shallow-shell energy with explicit effective restraint.
        # This is not the relaxed in-plane solution of an actual carved plate.
        cx = 8*self.arch_height_m/length**2; cy = 8*self.arch_height_m/width**2
        arch = integral*self.arch_restraint*h/den*(ex*cx*cx+2*self.poisson_lt*ey*cx*cy+ey*cy*cy)
        return self.density_kg_m3*h*integral, bending+arch


@dataclass(frozen=True)
class ApertureGeometry:
    """One or two equivalent elliptical openings, all dimensions in metres.

    ``length_m``/``width_m`` are full major/minor axes, not radii. ``wall_m``
    adds finite neck resistance to the thin-aperture conductance. Conductance
    has units of length. This approximation differs from the resolved S-shaped
    f-hole mesh. ``equal_area_circle`` conserves total opening area, not airflow.

    >>> aperture = ApertureGeometry()
    >>> aperture.equal_area_circle().count
    1
    >>> aperture.conductance() > 0
    True"""
    count: int = 2
    length_m: float = .070
    width_m: float = .006
    wall_m: float = .0028

    def __post_init__(self):
        require(type(self.count) is int and 1 <= self.count <= 2, 'One or two openings')
        number(self.length_m, .005, .100, 'Opening length')
        number(self.width_m, .001, .100, 'Opening width')
        number(self.wall_m, 0, .008, 'Opening wall thickness')
        require(self.width_m <= self.length_m, 'Opening major axis smaller than minor axis')

    def conductance(self):
        a = self.length_m/2; b = self.width_m/2
        thin = np.pi*a/special.ellipk(1-(b/a)**2)
        return float(self.count/(1/thin+self.wall_m/(np.pi*a*b)))

    def equal_area_circle(self):
        diameter = np.sqrt(self.count*self.length_m*self.width_m)
        return ApertureGeometry(1, float(diameter), float(diameter), self.wall_m)


@dataclass(frozen=True)
class CoupledBodyGeometry:
    """Shared top/back/air mechanical model with independent physical coefficients.

    Length, equivalent width, rib depth, bridge dimensions and post offsets are
    metres. ``bridge_length_fraction`` locates the bridge along body length.
    Post stiffness is N/m; ``damping_ratio`` is dimensionless (.01–.15).
    ``air_coupled`` adds a cavity/opening coordinate to the three plate modes.
    These are coupled mechanical coordinates, not cascaded audio filters.

    Defaults are violin-scale hypotheses, not measurements of corpus instruments.
    The version-1 parser requires every declared field and rejects unknown keys.
    Compilation is separate from playback; geometry alone is not a qualified fit.

    >>> geometry = CoupledBodyGeometry()
    >>> CoupledBodyGeometry.parse(geometry.payload()) == geometry
    True
    >>> len(geometry.mechanical()[0])
    4"""
    length_m: float = .355
    equivalent_width_m: float = .155
    rib_depth_m: float = .030
    top: PlateGeometry = field(default_factory=PlateGeometry)
    back: PlateGeometry = field(default_factory=lambda: PlateGeometry(.0035, 650., 12e9, 1.5e9, .9e9))
    openings: ApertureGeometry = field(default_factory=ApertureGeometry)
    bridge_height_m: float = .032
    bridge_foot_spacing_m: float = .032
    bridge_length_fraction: float = .56
    post_length_offset_m: float = .008
    post_width_offset_m: float = .016
    post_stiffness_n_m: float = 60000.
    damping_ratio: float = .025
    air_coupled: bool = True

    def __post_init__(self):
        require(type(self.top) is PlateGeometry and type(self.back) is PlateGeometry,
                'Typed top and back required')
        require(type(self.openings) is ApertureGeometry, 'Typed openings required')
        for name, lo, hi in (
            ('length_m', .30, .45), ('equivalent_width_m', .12, .22),
            ('rib_depth_m', .02, .05), ('bridge_height_m', .02, .045),
            ('bridge_foot_spacing_m', .02, .045), ('bridge_length_fraction', .4, .65),
            ('post_length_offset_m', -.025, .025), ('post_width_offset_m', -.03, .03),
            ('post_stiffness_n_m', 0, 300000), ('damping_ratio', .01, .15),
        ): number(getattr(self, name), lo, hi, name)
        require(type(self.air_coupled) is bool, 'Boolean air-coupling flag required')

    def payload(self): return dict(format='submediant.coupled-body-geometry', version=1, **asdict(self))

    @classmethod
    def parse(cls, value):
        require(isinstance(value, dict) and value.get('format') == 'submediant.coupled-body-geometry'
                and type(value.get('version')) is int and value['version'] == 1,
                'Unsupported coupled body geometry format/version')
        value = {k: v for k, v in value.items() if k not in ('format', 'version')}
        strict(value, cls)
        for key in ('top', 'back'): strict(value[key], PlateGeometry)
        strict(value['openings'], ApertureGeometry)
        return cls(**dict(value, top=PlateGeometry(**value['top']), back=PlateGeometry(**value['back']),
                          openings=ApertureGeometry(**value['openings'])))

    def mechanical(self):
        length = self.length_m; width = self.equivalent_width_m
        modal = [self.top.modal(length, width, 1, 1), self.top.modal(length, width, 1, 2),
                 self.back.modal(length, width, 1, 1)]
        masses = np.array([v[0] for v in modal]); stiffness = np.diag([v[1] for v in modal])
        area = 4*length*width/np.pi**2
        radiation = np.array([area, 0., area])
        volume = length*width*(self.rib_depth_m+4/9*(self.top.arch_height_m+self.back.arch_height_m))
        x = self.bridge_length_fraction+self.post_length_offset_m/length
        y = .5+self.post_width_offset_m/width
        post = np.array([np.sin(np.pi*x)*np.sin(np.pi*y), np.sin(np.pi*x)*np.sin(2*np.pi*y),
                         np.sin(np.pi*x)*np.sin(np.pi*y)])
        stiffness += self.post_stiffness_n_m*np.outer(post, post)
        # Lateral string force -> bridge torque -> equal/opposite vertical feet forces.
        half = self.bridge_foot_spacing_m/(2*width)
        rocking = np.sin(np.pi*self.bridge_length_fraction)*(np.sin(2*np.pi*(.5-half))-np.sin(2*np.pi*(.5+half)))
        force = np.array([0., rocking*self.bridge_height_m/self.bridge_foot_spacing_m, 0.])
        conductance = self.openings.conductance()
        if self.air_coupled:
            masses = np.r_[masses, 1.2/conductance]
            stiffness = np.pad(stiffness, ((0, 1), (0, 1)))
            radiation = np.r_[radiation, 1.]; force = np.r_[force, 0.]
            stiffness += (1.2*343**2/volume)*np.outer(radiation, radiation)
        return masses, stiffness, force, radiation, dict(
            cavityVolumeM3=volume, apertureConductanceM=conductance,
            rigidWallAirHz=float(343/(2*np.pi)*np.sqrt(conductance/volume)),
            integratedModeAreasM2=[area, 0., area],
            coordinates=['top-breathing-m', 'top-rocking-m', 'back-breathing-m']+(['expelled-air-m3'] if self.air_coupled else []))


@dataclass(frozen=True)
class CompiledGeometryBody:
    """Portable modal transfer snapshot; runtime does not perform physical compilation."""
    filters: tuple[tuple[float, ...], ...]
    geometry_id: str

    def __post_init__(self):
        require(isinstance(self.filters, (tuple, list)) and 3 <= len(self.filters) <= 32, 'Three to thirty-two modal filters required')
        filters = tuple(tuple(row) for row in self.filters)
        for row in filters:
            require(len(row) == 6 and all(type(v) in (int, float) and np.isfinite(v) for v in row), 'Finite biquad required')
            require(row[3] == 1 and np.all(abs(np.roots(row[3:])) < 1), 'Unstable or unnormalized modal filter')
        require(isinstance(self.geometry_id, str) and len(self.geometry_id) == 64 and all(c in '0123456789abcdef' for c in self.geometry_id), 'Geometry identity required')
        object.__setattr__(self, 'filters', filters)

    def payload(self): return asdict(self)

    @classmethod
    def parse(cls, value):
        strict(value, cls)
        return cls(**value)

    def transfer(self, frequencies):
        return sum(signal.freqz(row[:3], row[3:], worN=frequencies, fs=RATE)[1] for row in self.filters)


class GeometryBodyCompiler:
    def compile(self, geometry: CoupledBodyGeometry):
        require(type(geometry) is CoupledBodyGeometry, 'Typed coupled body geometry required')
        masses, stiffness, force, radiation, evidence = geometry.mechanical()
        invroot = 1/np.sqrt(masses)
        eigenvalues, vectors = linalg.eigh(stiffness*invroot[:, None]*invroot[None, :])
        require(np.isfinite(eigenvalues).all() and np.all(eigenvalues > 0), 'Nonpositive mechanical system')
        omega = np.sqrt(eigenvalues)
        # Compact far-field monopole at 1m: pressure = rho/(4*pi*r) * d²(total volume)/dt².
        residues = (1.2/(4*np.pi))*(radiation*invroot @ vectors)*(vectors.T @ (force*invroot))
        filters = []
        for w, residue in zip(omega, residues):
            # Explicit bilinear coefficients retain zero/tiny physical residues;
            # generic polynomial normalization may trim these to a scalar.
            t = 2*RATE; damping = 2*geometry.damping_ratio*w
            den = t*t+damping*t+w*w
            b = residue*t*t*np.array([1., -2., 1.])/den
            a = np.array([1., 2*(w*w-t*t)/den, (t*t-damping*t+w*w)/den])
            filters.append(tuple(float(v) for v in np.r_[b, a]))
        compiled = CompiledGeometryBody(tuple(filters), identity(geometry))
        evidence.update(massDiagonal=masses.tolist(), stiffnessMatrix=stiffness.tolist(), forceVector=force.tolist(),
            volumeVector=radiation.tolist(), assembledHz=(omega/(2*np.pi)).tolist(),
            pressureResidues=residues.tolist(), assembledAmplitudeT60=(np.log(1000)/(geometry.damping_ratio*omega)).tolist(),
            mechanicalMinimumEigenvalue=float(eigenvalues.min()), radiation='Compact monopole Pa/N at1m; force waveform and microphone chain uncalibrated',
            approximation='Two top rectangular sine modes and one back mode; effective shallow arch restraint; independent elliptical openings; installed post spring; assembled modal damping')
        return compiled, evidence


@dataclass(frozen=True)
class GeometryBodyOptions:
    base: BodyResponseOptions = field(default_factory=BodyResponseOptions)
    compiled: CompiledGeometryBody | None = None
    pressure_scale: float = 1.
    mix: float = 0.
    crossover_hz: float = 700.

    def __post_init__(self):
        require(type(self.base) is BodyResponseOptions, 'Typed baseline required')
        require(self.compiled is None or type(self.compiled) is CompiledGeometryBody, 'Typed compiled body required')
        number(self.pressure_scale, .0001, 1e6, 'Uncalibrated pressure-to-audio scale')
        number(self.mix, 0, 1, 'Low-frequency replacement fraction')
        number(self.crossover_hz, 300, 900, 'Model boundary crossover')
        require(self.compiled is not None or self.mix == 0, 'Missing compiled response')

    def payload(self): return asdict(self)

    @classmethod
    def parse(cls, value):
        strict(value, cls)
        return cls(BodyResponseOptions.parse(value['base']),
                   CompiledGeometryBody.parse(value['compiled']) if value['compiled'] is not None else None,
                   value['pressure_scale'], value['mix'], value['crossover_hz'])


@dataclass
class GeometryBodyState(ComponentState):
    base: ComponentState
    modes: list
    crossover: np.ndarray
    def close(self):
        self.base.close(); self.modes.clear(); self.crossover = np.empty((0, 2))


class GeometryBowedBody(ReducedBowedBody):
    def __init__(self, definition, options):
        super().__init__(definition, options.base)
        self.geometry = options
        self.crossover = signal.butter(4, options.crossover_hz, fs=RATE, output='sos')

    def block_state(self, notes, frames):
        count = len(self.geometry.compiled.filters) if self.geometry.compiled else 0
        return GeometryBodyState(super().block_state(notes, frames), [np.zeros(2) for _ in range(count)], np.zeros((len(self.crossover), 2)))

    def apply(self, x, state):
        body = super().apply(x, state.base)
        if self.geometry.mix == 0: return body
        pressure = np.zeros(len(x))
        for i, row in enumerate(self.geometry.compiled.filters):
            y, state.modes[i] = signal.lfilter(row[:3], row[3:], x, zi=state.modes[i])
            pressure += y
        difference = self.geometry.pressure_scale*pressure-(x+body)
        correction, state.crossover = signal.sosfilt(self.crossover, difference, zi=state.crossover)
        return body+self.geometry.mix*correction

    def transfer(self, frequencies):
        old = super().transfer(frequencies)
        if self.geometry.mix == 0: return old
        low = signal.sosfreqz(self.crossover, worN=frequencies, fs=RATE)[1]
        return old+self.geometry.mix*low*(self.geometry.pressure_scale*self.geometry.compiled.transfer(frequencies)-old)


class GeometryBodyFactory(BowedBodyFactory):
    def __init__(self, options: GeometryBodyOptions): self.options = options
    @property
    def implementation_id(self): return 'submediant.coupled-geometry-body-v1:'+identity(self.options)
    def create(self, definition): return GeometryBowedBody(definition, self.options)


class GeometryBodyRuntimeConfig(BodyResponseRuntimeConfig):
    """Compose geometry-derived low-frequency body; equivalent plates/openings, not shell fem.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_geometry_body_options()``: ``GeometryBodyOptions()``.
        * ``get_bowed_body_factory_class()``: ``GeometryBodyFactory``."""
    def get_geometry_body_options(self): return GeometryBodyOptions()
    def get_bowed_body_factory_class(self): return GeometryBodyFactory
    def configure(self):
        super().configure()
        self.register_instance(GeometryBodyOptions, self.get_geometry_body_options())
