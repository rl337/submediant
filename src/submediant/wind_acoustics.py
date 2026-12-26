"""Wind input impedance, reed loading and jet velocity observations in SI units.

Pressure and volume flow use exp(+i omega t), positive flow toward the foot.
The bore uses lossless cylindrical sections with explicit chimney branches.
"""
from dataclasses import dataclass
from math import atanh, copysign, cos, isfinite, pi, sin, sqrt, tanh, tau
from typing import Iterable, Sequence

from pyiv import Config

from .component_model import number, require
from .wind_turbulence import JetSignature
from .wind_dry import DryTiming
from .wind_forecast import JetCorrection
from .wind_hiss import WindHiss
from .wind_envelope import WindEnvelope
from .wind_lag import EnergyCrossing, RampCurve


@dataclass(frozen=True)
class AirProperties:
    density_kg_m3: float = 1.2
    speed_m_s: float = 344.

    def __post_init__(self):
        require(all(isfinite(v) and v>0 for v in (self.density_kg_m3,self.speed_m_s)),
                'Invalid air properties')


@dataclass(frozen=True)
class Cylinder:
    length_m: float
    radius_m: float

    def __post_init__(self):
        require(all(isfinite(v) and v>0 for v in (self.length_m,self.radius_m)),
                'Invalid cylinder dimensions')


@dataclass(frozen=True)
class SidePort:
    chimney: Cylinder
    opened: bool

    def __post_init__(self):
        require(isinstance(self.chimney,Cylinder) and type(self.opened) is bool, 'Invalid side port')


@dataclass(frozen=True)
class BoreSection:
    """A port, when present, connects at the upstream face of this section."""
    tube: Cylinder
    port: SidePort | None = None

    def __post_init__(self):
        require(isinstance(self.tube,Cylinder) and
                (self.port is None or isinstance(self.port,SidePort)), 'Invalid bore section')


class BoreSolver:
    def __init__(self, air: AirProperties):
        self.air = air

    def characteristic(self, tube: Cylinder) -> float:
        return self.air.density_kg_m3*self.air.speed_m_s/(pi*tube.radius_m**2)

    def impedance(self, sections: Sequence[BoreSection], hz: float, load_pa_s_m3: complex) -> complex:
        """Return inlet pressure divided by flow for an ordered inlet-to-foot path."""
        require(len(sections)>0 and isfinite(hz) and hz>0, 'Invalid bore or frequency')
        require(isfinite(abs(load_pa_s_m3)), 'Invalid foot load')
        k = tau*hz/self.air.speed_m_s
        p, u = load_pa_s_m3, 1.
        for section in reversed(sections):
            z = self.characteristic(section.tube)
            angle = k*section.tube.length_m
            c, s = cos(angle), 1j*sin(angle)
            p, u = c*p+z*s*u, s*p/z+c*u
            if section.port is not None:
                side = section.port.chimney
                angle = k*side.length_m
                c, s = cos(angle), 1j*sin(angle)
                # Keep the branch admittance as a fraction until the final division.
                num, den = (c,s) if section.port.opened else (s,c)
                p, u = den*p, den*u+num*p/self.characteristic(side)
        require(u!=0 and isfinite(abs(p/u)), 'Unresolved bore impedance')
        return p/u


@dataclass(frozen=True)
class ReedLoading:
    tip_volume_m3: float
    blade_m3_pa: float
    resonance_hz: float
    damping_ratio: float

    def __post_init__(self):
        require(all(isfinite(v) and v>=0 for v in (self.tip_volume_m3,self.blade_m3_pa)) and
                all(isfinite(v) and v>0 for v in (self.resonance_hz,self.damping_ratio)),
                'Invalid reed loading')


class ReedSolver:
    """A signed Bernoulli aperture and parallel air and moving-blade compliance."""
    def __init__(self, air: AirProperties):
        self.air = air

    def flow(self, area_m2: float, drop_pa: float, loss_per_m4: float = 0.) -> float:
        """Volume flow in m³/s including a quadratic series pressure loss."""
        require(isfinite(drop_pa) and all(isfinite(v) and v>=0 for v in (area_m2,loss_per_m4)),
                'Invalid reed flow input')
        effective = area_m2/sqrt(1+loss_per_m4*area_m2**2)
        speed = sqrt(2*abs(drop_pa)/self.air.density_kg_m3)
        return effective*copysign(speed,drop_pa)

    def admittance(self, load: ReedLoading, hz: float) -> complex:
        require(isfinite(hz) and hz>=0, 'Invalid reed frequency')
        ratio = hz/load.resonance_hz
        blade = load.blade_m3_pa/(1-ratio**2+2j*load.damping_ratio*ratio)
        air = load.tip_volume_m3/(self.air.density_kg_m3*self.air.speed_m_s**2)
        return 1j*tau*hz*(air+blade)


@dataclass(frozen=True)
class JetAperture:
    """Static edge response to normalized transverse displacement."""
    scale: float
    offset: float = 0.

    def __post_init__(self):
        require(isfinite(self.scale) and self.scale>0 and isfinite(self.offset), 'Invalid jet geometry')

    def transfer(self, displacement: float) -> float:
        require(isfinite(displacement), 'Invalid jet displacement')
        return tanh(self.scale*displacement+self.offset)-tanh(self.offset)

    def offset_from_pair(self, displacement: float, positive: float, negative: float) -> float:
        """Infer bias from equal and opposite deflections at the known scale."""
        require(isfinite(displacement) and displacement>0 and positive>0>negative,
                'Unresolved jet deflections')
        value = -(positive+negative)/(positive-negative)/tanh(self.scale*displacement)
        require(abs(value)<1, 'Unresolved jet bias')
        return atanh(value)


@dataclass(frozen=True)
class JetMoments:
    frames: int
    cosine_m_s: float
    sine_m_s: float
    rms_m_s: float


class JetQuadrature:
    def measure(self, blocks_m_s: Iterable[Iterable[float]], rate_hz: float, frequency_hz: float) -> JetMoments:
        """Fit cosine and sine over the supplied prefix, including fractional cycles."""
        require(isfinite(rate_hz) and 0<frequency_hz<rate_hz/2, 'Invalid jet frequency')
        step = tau*frequency_hz/rate_hz
        cc = ss = cs = x = y = energy = 0.
        frames = 0
        for block in blocks_m_s:
            for v in block:
                require(isfinite(v), 'Invalid jet velocity')
                c, s = cos(step*frames), sin(step*frames)
                cc += c*c
                ss += s*s
                cs += c*s
                x += v*c
                y += v*s
                energy += v*v
                frames += 1
        # The two basis vectors need not be orthogonal on this interval.
        det = cc*ss-cs*cs
        require(det>1e-14*frames**2 and isfinite(energy), 'Unresolved jet quadrature')
        return JetMoments(frames,(x*ss-y*cs)/det,(y*cc-x*cs)/det,sqrt(energy/frames))


@dataclass(frozen=True)
class JetTransit:
    """Convective flight time for a prescribed fraction of the measured jet speed.

    The calibration offset represents all other delays. A caller can reuse
    the same offset across ramps without using the observed arrival as input.
    """
    fraction: float

    def __post_init__(self):
        number(self.fraction, 0., 1., "convection fraction")
        require(self.fraction > 0, "Expected positive convection fraction")

    def delay_ms(self, distance_mm: float, speed_m_s: float) -> float:
        require(isfinite(distance_mm) and distance_mm >= 0 and
                isfinite(speed_m_s) and speed_m_s > 0, "Invalid jet travel")
        return distance_mm / (self.fraction * speed_m_s)


class JetClock:
    """Predict onset relative to the midpoint of a linear pressure ramp."""
    implementation_id = "submediant.midpoint-jet-clock-v1"

    def __init__(self, transit: JetTransit):
        self.transit = transit

    def onset_ms(self, ramp_ms: float, offset_ms: float, distance_mm: float,
                 speed_m_s: float) -> float:
        require(isfinite(ramp_ms) and ramp_ms >= 0 and isfinite(offset_ms), "Invalid breath timing")
        return ramp_ms/2 + offset_ms + self.transit.delay_ms(distance_mm, speed_m_s)


class WindAcousticsConfig(Config):
    def get_jet_signature_class(self): return JetSignature
    def get_dry_timing_class(self): return DryTiming
    def get_jet_correction_class(self): return JetCorrection
    def get_wind_hiss_class(self): return WindHiss
    def get_jet_transit(self): return JetTransit(.175)
    def get_jet_clock_class(self): return JetClock
    def get_wind_envelope_class(self): return WindEnvelope
    def get_ramp_curve_class(self): return RampCurve
    def get_energy_crossing_class(self): return EnergyCrossing
    def get_air_properties(self): return AirProperties()
    def get_bore_solver_class(self): return BoreSolver
    def get_reed_solver_class(self): return ReedSolver
    def get_jet_quadrature_class(self): return JetQuadrature

    def configure(self):
        super().configure()
        self.register(JetSignature, self.get_jet_signature_class(), singleton=True)
        self.register(DryTiming, self.get_dry_timing_class(), singleton=True)
        self.register(JetCorrection, self.get_jet_correction_class(), singleton=True)
        self.register(WindHiss, self.get_wind_hiss_class(), singleton=True)
        self.register_instance(JetTransit, self.get_jet_transit())
        self.register(JetClock, self.get_jet_clock_class(), singleton=True)
        self.register(WindEnvelope, self.get_wind_envelope_class(), singleton=True)
        self.register(RampCurve, self.get_ramp_curve_class(), singleton=True)
        self.register(EnergyCrossing, self.get_energy_crossing_class(), singleton=True)
        self.register_instance(AirProperties,self.get_air_properties())
        self.register(BoreSolver,self.get_bore_solver_class(),singleton=True)
        self.register(ReedSolver,self.get_reed_solver_class(),singleton=True)
        self.register(JetQuadrature,self.get_jet_quadrature_class(),singleton=True)
