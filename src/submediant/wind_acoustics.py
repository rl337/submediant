"""Wind input impedance, reed loading and jet velocity observations in SI units.

Pressure and volume flow use exp(+i omega t), positive flow toward the foot.
The bore uses lossless cylindrical sections with explicit chimney branches.
"""
from cmath import rect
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
class SplitPort:
    """Parallel open and capped areas of a single chimney."""
    chimney: Cylinder
    fraction: float

    def __post_init__(self):
        require(isinstance(self.chimney, Cylinder) and 0 < self.fraction < 1,
                "Expected partial vent opening")


@dataclass(frozen=True)
class BoreSection:
    """A port, when present, connects at the upstream face of this section."""
    tube: Cylinder
    port: SidePort | SplitPort | None = None

    def __post_init__(self):
        require(isinstance(self.tube,Cylinder) and
                (self.port is None or isinstance(self.port, (SidePort, SplitPort))), 'Invalid bore section')


class ImpedanceReader:
    """Read positive Hz and absolute impedance in Pa s/m³ with explicit phase units."""
    def read(self, text: str, columns: str) -> tuple[tuple[float, complex], ...]:
        require(columns in ('real-imag', 'magnitude-deg', 'magnitude-rad'),
                'Explicit impedance columns required')
        rows = []
        previous = 0.
        for line in text.splitlines():
            if not line.strip():
                continue
            hz, x, y = map(float, line.split())
            require(all(map(isfinite, (hz, x, y))) and hz > previous,
                    'Expected increasing positive frequency and finite measurements')
            if columns == 'real-imag':
                impedance = complex(x, y)
            else:
                require(x >= 0, 'Negative impedance magnitude')
                impedance = rect(x, y*(pi/180) if columns == 'magnitude-deg' else y)
            rows.append((hz, impedance))
            previous = hz
        require(rows, 'Expected impedance measurements')
        return tuple(rows)


@dataclass(frozen=True)
class SideCavity:
    """Lumped compliance with a lossy neck. Zero throat area disconnects the branch."""
    volume_m3: float
    neck_m: float
    throat_m2: float
    resistance_pa_s_m3: float

    def __post_init__(self):
        require(all(isfinite(v) and v > 0 for v in (self.volume_m3, self.neck_m))
                and all(isfinite(v) and v >= 0 for v in (self.throat_m2, self.resistance_pa_s_m3)),
                'Invalid side cavity')


class BoreSolver:
    def __init__(self, air: AirProperties):
        self.air = air

    def characteristic(self, tube: Cylinder) -> float:
        return self.air.density_kg_m3*self.air.speed_m_s/(pi*tube.radius_m**2)

    def matched_branch(self, incident_pa: Sequence[float], distance_m: float, rate_hz: int,
                       area_ratio: float, speed_m_s: float):
        """Reflected pressure and side flow times main characteristic impedance.

        A matched side line taps a matched main line. Sample pressure back at
        the source and flow at the junction, rounding each flight to one clock.
        """
        require(all(isfinite(x) and x > 0 for x in (distance_m, speed_m_s))
                and type(rate_hz) is int and rate_hz > 0
                and isfinite(area_ratio) and area_ratio >= 0, "Invalid matched branch")
        delay = round(distance_m*rate_hz/speed_m_s)
        returned = [0.] * (len(incident_pa)+2*delay)
        flow = [0.] * (len(incident_pa)+delay)
        for i, pressure in enumerate(incident_pa):
            require(isfinite(pressure), "Invalid incident wave")
            node = 2*pressure/(2+area_ratio)
            returned[i+2*delay] = node-pressure
            flow[i+delay] = area_ratio*node
        return returned, flow

    def outlet_flow(self, inlet: Cylinder, outlet: Cylinder, branch: SideCavity,
                    hz: float, load_pa_s_m3: float) -> complex:
        """Outlet flow per unit inlet flow for two ducts joined at a cavity neck."""
        require(isfinite(hz) and hz > 0 and isfinite(load_pa_s_m3) and load_pa_s_m3 >= 0,
                'Invalid flow frequency or load')
        omega = tau*hz
        k = omega/self.air.speed_m_s
        angle = k*outlet.length_m
        z = self.characteristic(outlet)
        pressure = load_pa_s_m3*cos(angle) + 1j*z*sin(angle)
        flow = cos(angle) + 1j*load_pa_s_m3*sin(angle)/z
        if branch.throat_m2:
            mass = self.air.density_kg_m3*branch.neck_m/branch.throat_m2
            stiffness = self.air.density_kg_m3*self.air.speed_m_s**2/branch.volume_m3
            neck = branch.resistance_pa_s_m3 + 1j*(omega*mass-stiffness/omega)
            if neck == 0:
                return 0j
            flow += pressure/neck
        angle = k*inlet.length_m
        drive = flow*cos(angle) + 1j*pressure*sin(angle)/self.characteristic(inlet)
        require(drive != 0 and isfinite(abs(drive)), 'Unresolved inlet flow')
        return 1/drive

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
                if isinstance(section.port, SplitPort):
                    f = section.port.fraction
                    num, den = f*c*c+(1-f)*s*s, c*s
                else:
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

    def diffuser(self, flow_m3_s: float, inlet_m: float, tap: float, loss: float) -> tuple[float, float]:
        """Static rise and total loss in Pa along a diffuser doubling in radius linearly.

        Tap is fractional length. Loss is per unit fractional length in local dynamic heads.
        """
        require(all(isfinite(v) for v in (flow_m3_s, inlet_m, tap, loss)) and flow_m3_s >= 0
                and inlet_m > 0 and 0 <= tap <= 1 and loss >= 0, 'Invalid diffuser geometry or flow')
        pressure = .5*self.air.density_kg_m3*(flow_m3_s/(pi*inlet_m**2))**2
        dissipated = pressure*loss*(1-(1+tap)**-3)/3
        return pressure*(1-(1+tap)**-4)-dissipated, dissipated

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
    law: str = "tanh"

    def __post_init__(self):
        require(self.law in ("tanh", "cubic"), "Unknown aperture transfer")
        require(isfinite(self.scale) and self.scale>0 and isfinite(self.offset), 'Invalid jet geometry')

    def transfer(self, displacement: float) -> float:
        require(isfinite(displacement), 'Invalid jet displacement')
        if self.law == "tanh" and self.offset == 0.:
            return tanh(self.scale*displacement)
        u = self.scale*displacement+self.offset
        if self.law == "cubic":
            return (u-u**3/3)-(self.offset-self.offset**3/3)
        return tanh(u)-tanh(self.offset)

    def offset_from_pair(self, displacement: float, positive: float, negative: float) -> float:
        """Infer bias from equal and opposite deflections at the known scale."""
        require(isfinite(displacement) and displacement>0 and positive>0>negative,
                'Unresolved jet deflections')
        if self.law == "cubic":
            return -(positive+negative)/(2*(self.scale*displacement)**2)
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
    def resolve(self, projections: Sequence[Sequence[float]], window_frames: int,
                rate_hz: float, frequency_hz: float) -> tuple[float, float]:
        """Recover a continuous-phase fit from equal windows of local dot products.

        Each pair is the sum of velocity times cosine and sine respectively,
        with phase reset at the beginning of that window.
        """
        require(type(window_frames) is int and window_frames > 0
                and isfinite(rate_hz) and 0 < frequency_hz < rate_hz/2, "Invalid jet clock")
        step = tau*frequency_hz/rate_hz
        total = 0j
        for i, pair in enumerate(projections):
            require(len(pair) == 2 and all(map(isfinite, pair)), "Invalid local projection")
            total += complex(*pair)*rect(1., step*window_frames*i)
        frames = len(projections)*window_frames
        # Sum exp(2i*phase) geometrically to recover both norms and the cross term.
        double = rect(sin(frames*step)/sin(step), (frames-1)*step)
        return self._solve(frames, (frames+double.real)/2, (frames-double.real)/2,
                           double.imag/2, total.real, total.imag)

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
        require(isfinite(energy), 'Unresolved jet quadrature')
        a, b = self._solve(frames, cc, ss, cs, x, y)
        return JetMoments(frames, a, b, sqrt(energy/frames))

    @staticmethod
    def _solve(frames, cc, ss, cs, x, y):
        # The two basis vectors need not be orthogonal on this interval.
        det = cc*ss-cs*cs
        require(det>1e-14*frames**2 and isfinite(x) and isfinite(y), 'Unresolved jet quadrature')
        return (x*ss-y*cs)/det, (y*cc-x*cs)/det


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
    def get_impedance_reader_class(self): return ImpedanceReader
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
        self.register(ImpedanceReader, self.get_impedance_reader_class(), singleton=True)
        self.register(BoreSolver,self.get_bore_solver_class(),singleton=True)
        self.register(ReedSolver,self.get_reed_solver_class(),singleton=True)
        self.register(JetQuadrature,self.get_jet_quadrature_class(),singleton=True)
