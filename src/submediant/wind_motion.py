"""Acoustic packet transport and continuous wind controls in SI units."""
from dataclasses import dataclass
from math import ceil, exp, isfinite, sqrt
from typing import NamedTuple


from .component_model import require
from .luthier_acoustic_models import AcousticModelConfig
from .wind_acoustics import Cylinder
from .wind_valve import ValveScattering


@dataclass(frozen=True)
class Ramp:
    """Linear control with held endpoints, measured from the gesture clock."""
    start_s: float
    duration_s: float
    initial: float
    final: float

    def __post_init__(self):
        require(all(map(isfinite, (self.start_s, self.duration_s, self.initial, self.final)))
                and self.duration_s > 0, "Invalid ramp")

    def at(self, time_s: float) -> float:
        require(isfinite(time_s), "Invalid control time")
        weight = min(1., max(0., (time_s-self.start_s)/self.duration_s))
        return (1-weight)*self.initial + weight*self.final


class BranchRelease(NamedTuple):
    frame: int
    toward_tail: bool
    stored_j: float
    returned_j: float
    lost_j: float
    pressure_pa: float


class SlidePackets:
    def __init__(self, valve: ValveScattering):
        self.valve = valve

    def release(self, tube: Cylinder, power_w: float, reopen_frame: int,
                loss_per_s: float, rate: int) -> BranchRelease:
        """Trap a one-frame incident wave between two rigid seals until reopening."""
        require(type(rate) is int and rate > 0 and type(reopen_frame) is int and
                reopen_frame > 0 and 0 <= power_w < float("inf") and
                0 <= loss_per_s < float("inf"), "Invalid trapped pulse")
        travel = tube.length_m*rate/self.valve.bore.air.speed_m_s
        leg = round(travel)
        require(leg > 0 and abs(travel-leg) < 1e-9, "Expected integral leg delay")
        gain = exp(-loss_per_s/rate)
        wave = sqrt(power_w)*float(self.valve.junction(1.)[2, 0])
        toward_tail = True
        lost = 0.
        for frame in range(1, reopen_frame+leg):
            lost += wave**2*(1-gain**2)/rate
            wave *= gain
            if frame == reopen_frame:
                stored = wave**2/rate
            if frame % leg == 0:
                if frame >= reopen_frame:
                    out = wave*float(self.valve.junction(1.)[0, 2])
                    return BranchRelease(frame, toward_tail, stored, out**2/rate, lost,
                                         out*sqrt(self.valve.bore.characteristic(tube)))
                toward_tail = not toward_tail
        raise ValueError("Missing branch release")

    def scatter(self, left: Cylinder, right: Cylinder, left_pa: float,
                right_pa: float) -> tuple[float, float]:
        """Return signed outgoing pressures at a lossless change of section."""
        require(isfinite(left_pa) and isfinite(right_pa), "Invalid pressure")
        z1, z2 = map(self.valve.bore.characteristic, (left, right))
        a, b = left_pa/sqrt(z1), right_pa/sqrt(z2)
        r = (z2-z1)/(z1+z2)
        t = 2*sqrt(z1*z2)/(z1+z2)
        return (r*a+t*b)*sqrt(z1), (t*a-r*b)*sqrt(z2)

    def arrival(self, hand: tuple[Ramp, ...], launch_s: float, length_m: float,
                rate: int) -> float:
        """Track the first intersection with a translating elbow and return to the inlet."""
        c = self.valve.bore.air.speed_m_s
        require(type(rate) is int and rate > 0 and isfinite(launch_s) and
                0 < length_m < float("inf") and hand and
                all(min(r.initial, r.final) > -length_m/2 and
                    abs(r.final-r.initial) < c*r.duration_s for r in hand) and
                all(a.start_s+a.duration_s <= b.start_s and a.final == b.initial
                    for a, b in zip(hand, hand[1:])), "Invalid slide path")
        limit = length_m/2+max(max(r.initial, r.final) for r in hand)
        previous = length_m/2+position(hand, launch_s)
        for i in range(1, ceil(limit*rate/c)+2):
            t = launch_s+i/rate
            gap = length_m/2+position(hand, t)-c*i/rate
            if gap <= 0:
                hit = t+gap/(previous-gap)/rate
                return hit+(length_m/2+position(hand, hit))/c
            previous = gap
        raise ValueError("Missing elbow crossing")

    def packet(self, hand: tuple[Ramp, ...], launch_s: float, length_m: float,
               rate: int, duration_s: float, power_w: float) -> tuple[float, float, float]:
        """Travel, compression and momentum work for a packet on one velocity segment."""
        require(0 < duration_s < float("inf") and 0 <= power_w < float("inf"),
                "Invalid packet")
        first = self.arrival(hand, launch_s, length_m, rate)
        last = self.arrival(hand, launch_s+duration_s, length_m, rate)
        require(last > first, "Reversed packet")
        ratio = duration_s/(last-first)
        hit = (launch_s+first)/2
        velocity = rate*(position(hand, hit+.5/rate)-position(hand, hit-.5/rate))
        work = -velocity*power_w*duration_s*(1+ratio)/self.valve.bore.air.speed_m_s
        return first-launch_s, ratio, work


def position(hand: tuple[Ramp, ...], time_s: float) -> float:
    return next((r for r in reversed(hand) if r.start_s <= time_s), hand[0]).at(time_s)


class Articulation(NamedTuple):
    tongue_s: float
    breath_s: float
    lip_s: float

    @property
    def launch_s(self):
        return max(self.tongue_s, self.breath_s)


class WindControls:
    """Frame updates with caller-owned state, independent of buffer boundaries."""
    def openings(self, pads: tuple[Ramp, ...], time_s: float) -> tuple[float, ...]:
        require(all(0 <= r.initial <= 1 and 0 <= r.final <= 1 for r in pads),
                "Invalid pad area")
        return tuple(pad.at(time_s) for pad in pads)

    def attack(self, state: tuple[float, float], gesture: Articulation, time_s: float,
               supply_pa: float, ring_s: float, rate: int) -> tuple[float, float]:
        require(all(map(isfinite, (*gesture, time_s, supply_pa))), "Invalid articulation")
        return self.modes(state, supply_pa if time_s >= gesture.launch_s else 0.,
                          time_s < gesture.lip_s, ring_s, rate)

    def modes(self, state: tuple[float, float], drive_pa: float, upper: bool,
              ring_s: float, rate: int) -> tuple[float, float]:
        require(0 < ring_s < float("inf") and rate > 0 and isfinite(drive_pa)
                and all(map(isfinite, state)), "Invalid mode drive")
        low, high = state
        decay = exp(-1/(rate*ring_s))
        delta = (1-decay)*drive_pa
        return low*decay+(0 if upper else delta), high*decay+(delta if upper else 0)

    def pressure(self, state: tuple[float, float], supply_pa: float, gate: float,
                 mouth_s: float, pipe_s: float, rate: int, gain: float) -> tuple[tuple[float, float], float]:
        """Advance mouth and pipe envelopes by RK4. Output gain is downstream."""
        require(rate > 0 and min(mouth_s, pipe_s)*rate >= 1 and 0 <= gate <= 1 and
                all(map(isfinite, (*state, supply_pa, mouth_s, pipe_s, gain))), "Invalid envelope")

        def step(mouth, pipe):
            return (supply_pa-mouth)/(rate*mouth_s), (gate*mouth-pipe)/(rate*pipe_s)

        m, p = state
        a, b = step(m, p)
        c, d = step(m+a/2, p+b/2)
        e, f = step(m+c/2, p+d/2)
        g, h = step(m+e, p+f)
        pipe = p+(b+2*d+2*f+h)/6
        return (m+(a+2*c+2*e+g)/6, pipe), gain*pipe


class WindMotionConfig(AcousticModelConfig):
    def get_slide_packets_class(self): return SlidePackets
    def get_wind_controls_class(self): return WindControls

    def configure(self):
        super().configure()
        self.register(SlidePackets, self.get_slide_packets_class(), singleton=True)
        self.register(WindControls, self.get_wind_controls_class(), singleton=True)
