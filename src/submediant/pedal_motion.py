"""Isolated pedal and limb planning models. All times use the caller's frame clock."""
from dataclasses import dataclass
from math import ceil, exp, isfinite, log

from pyiv import Config

from .component_model import require


@dataclass(frozen=True)
class PedalResponse:
    """Contact is relative to the command. Loss and snapshot are relative to contact."""
    contact_frame: int
    impulse_ns: float
    gap_m: float
    wash_j: float
    ping_j: float
    loss_frame: int | None


class PedalMotion:
    """Ideal arrest within one second and two lossy reservoirs sampled after contact.

    The wash fraction reaches unity at 1.5 m/s. Faster strokes need a new split law.
    """
    def close(self, rate: int, speed_m_s: float, grip: float, hold_frames: int,
              sample_frame: int, silent: bool = False, gap_m=.004, mass_kg=.04,
              retained=.1) -> PedalResponse:
        require(type(rate) is int and rate > 0 and type(silent) is bool
                and all(type(n) is int and n >= 0 for n in (hold_frames, sample_frame))
                and 0 <= grip <= 1 and 0 < retained < 1
                and 0 < speed_m_s <= 1.5 and 0 < gap_m <= speed_m_s
                and isfinite(mass_kg) and mass_kg > 0, "Invalid pedal motion")
        step = speed_m_s/rate
        require(step > 0, "Unresolved closing speed")
        # Stop on the first frame at the plate, allowing for accumulated rounding.
        contact = 0
        remaining = gap_m
        while contact < rate and remaining > gap_m*1e-12:
            remaining -= step
            contact += 1
        impulse = 0. if silent else mass_kg*speed_m_s
        energy = impulse*speed_m_s/2
        wash = energy*(.25+.5*speed_m_s)
        ping = energy-wash
        load = max(0., (grip-.2)/.8)
        factors = [(exp(-(12+96*p)/rate), exp(-(8+32*p)/rate)) for p in (0., load)]
        loss = None
        gap = 0.
        frame = 0
        snapshot = (gap, wash, ping)
        deadline = ceil(-log(retained)*rate/8)+1
        while frame < sample_frame or (energy and loss is None and frame < deadline):
            held = frame < hold_frames
            if not held:
                gap = min(gap_m, gap+step)
            a, b = factors[held]
            wash *= a
            ping *= b
            frame += 1
            if frame == sample_frame:
                snapshot = (gap, wash, ping)
            if energy and loss is None and wash+ping <= retained*energy:
                loss = frame
        require(not energy or loss is not None, "Unresolved decay")
        return PedalResponse(contact, impulse, *snapshot, loss)

    def transitions(self, rate, pressures, smoothing_s=.005, low=.45, high=.55):
        require(type(rate) is int and rate > 0 and 0 < smoothing_s < float("inf")
                and 0 <= low < high <= 1, "Invalid pedal sensor")
        alpha = 1-exp(-1/(rate*smoothing_s))
        closed, level = False, 0.
        for frame, pressure in enumerate(pressures):
            require(0 <= pressure <= 1, "Pressure out of range")
            level += alpha*(pressure-level)
            if (closed and level <= low) or (not closed and level >= high):
                closed = not closed
                yield frame, closed


@dataclass(frozen=True)
class Movement:
    hand: str
    frame: int
    distance_mm: int


@dataclass(frozen=True)
class ReachBudget:
    range_mm: float
    late_frames: int
    strike_m_s: float


class HandRecovery:
    """Carry effort between blocks of a single passage, independently per hand."""
    def plan(self, blocks, rate, period_frames, recovery_frames, travel_mm_s,
             strike_m_s, relaxation_s=.4, dose_per_m=.5):
        require(all(type(n) is int and n > 0 for n in (rate, period_frames))
                and type(recovery_frames) is int and 0 <= recovery_frames <= period_frames
                and all(0 < x < float("inf") for x in (travel_mm_s, strike_m_s, relaxation_s))
                and 0 <= dose_per_m < float("inf"), "Invalid movement budget")
        state = {}
        for block in blocks:
            for move in block:
                last, effort = state.get(move.hand, (0, 0.))
                require(move.hand and type(move.frame) is int and move.frame >= last
                        and type(move.distance_mm) is int and move.distance_mm >= 0,
                        "Invalid or out-of-order movement")
                effort *= exp(-(move.frame-last)/(rate*relaxation_s))
                state[move.hand] = move.frame, effort + move.distance_mm*dose_per_m/1000
                available = period_frames-recovery_frames
                travel = ceil(move.distance_mm*rate*(1+effort)/travel_mm_s)
                yield ReachBudget(travel_mm_s*available/(rate*(1+effort)),
                                  max(0, travel-available), strike_m_s/(1+effort))


class PedalConfig(Config):
    def get_pedal_motion_class(self): return PedalMotion
    def get_hand_recovery_class(self): return HandRecovery

    def configure(self):
        super().configure()
        self.register(PedalMotion, self.get_pedal_motion_class(), singleton=True)
        self.register(HandRecovery, self.get_hand_recovery_class(), singleton=True)
