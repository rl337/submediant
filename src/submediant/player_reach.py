"""Assign authored percussion events to prepared limbs without changing timing."""
from dataclasses import dataclass
from itertools import groupby
from math import isqrt

from pyiv import Config

from .component_model import RATE, require
from .percussion_events import EVENT_TYPES, PercussionEvent


@dataclass(frozen=True)
class LimbDemand:
    """Reserve contact and recovery before any travel to the next assigned event."""
    event: PercussionEvent
    reachable: tuple[str, ...] | None
    occupied_frames: int
    required: str | None = None
    position_mm: tuple[int, int, int] | None = None

    def __post_init__(self):
        require(isinstance(self.event, EVENT_TYPES), 'Expected percussion event')
        require(type(self.occupied_frames) is int and self.occupied_frames > 0, 'Invalid occupancy')
        require(self.reachable is None or (isinstance(self.reachable, tuple)
                and all(isinstance(name, str) and name for name in self.reachable)
                and len(set(self.reachable)) == len(self.reachable)), 'Invalid limb set')
        require(self.required is None or (isinstance(self.required, str) and self.required),
                'Invalid required limb')
        p = self.position_mm
        require(p is None or (isinstance(p, tuple) and len(p) == 3
                and all(type(v) is int for v in p)), 'Invalid position in millimetres')


@dataclass(frozen=True)
class LimbPlan:
    """Paths follow input order. An unknown layout has no conflict attribution."""
    assignments: tuple[tuple[str, ...], ...]
    first_conflict: str | None = None

    @property
    def status(self):
        if self.assignments:
            return 'feasible'
        return 'infeasible' if self.first_conflict is not None else 'unknown'


class StraightReach:
    """Constant-speed tip travel in a common coordinate frame after recovery."""
    def duration(self, offset_mm, rate, speed_mm_s, recovery_frames):
        require(len(offset_mm) == 3 and all(type(x) is int for x in offset_mm),
                'Expected three integer millimetre coordinates')
        require(all(type(n) is int and n > 0 for n in (rate, speed_mm_s, recovery_frames)),
                'Invalid reach limits')
        squared = sum(x*x for x in offset_mm)*rate*rate
        travel = 0 if not squared else isqrt(squared-1)//speed_mm_s + 1
        return recovery_frames + travel


class LimbPlanner:
    """Enumerate viable assignments for short phrases across absolute-frame blocks."""
    def __init__(self, reach: StraightReach):
        self.reach = reach

    def assign(self, tasks: tuple[LimbDemand, ...], block_frames: int, *,
               speed_mm_s: int | None = None, max_paths: int = 4096) -> LimbPlan:
        """Omit speed and coordinates for occupancy alone. Never guess missing reach."""
        require(type(block_frames) is int and block_frames > 0, 'Invalid partition')
        require(type(max_paths) is int and max_paths > 0, 'Invalid path budget')
        require(all(a.event.frame <= b.event.frame for a,b in zip(tasks, tasks[1:])),
                'Expected ordered events')
        if speed_mm_s is None:
            require(all(t.position_mm is None for t in tasks), 'Travel requires a speed')
        else:
            require(type(speed_mm_s) is int and speed_mm_s > 0, 'Invalid speed')
            if any(t.position_mm is None for t in tasks):
                return LimbPlan(())
        if any(t.reachable is None for t in tasks):
            return LimbPlan(())
        frontier = [((), {})]
        for _, block in groupby(tasks, key=lambda t: t.event.frame // block_frames):
            for task in block:
                following = []
                for path, previous in frontier:
                    for limb in task.reachable:
                        if task.required is not None and task.required != limb:
                            continue
                        if limb in previous:
                            prior = previous[limb]
                            wait = prior.occupied_frames
                            if speed_mm_s is not None:
                                offset = tuple(x-y for x,y in zip(task.position_mm, prior.position_mm))
                                wait = self.reach.duration(offset, RATE, speed_mm_s, wait)
                            if prior.event.frame + wait > task.event.frame:
                                continue
                        require(len(following) < max_paths, 'Assignment budget exceeded')
                        following.append((path + (limb,), {**previous, limb:task}))
                if not following:
                    return LimbPlan((), task.event.id)
                frontier = following
        return LimbPlan(tuple(path for path, _ in frontier))


@dataclass(frozen=True)
class LiftLimits:
    """Prepared hands, symmetric lift and descent, with a fixed post-hit recovery."""
    height_mm: int
    speed_mm_s: int
    recovery_frames: int

    def __post_init__(self):
        require(all(type(value) is int and value > 0 for value in (self.height_mm, self.speed_mm_s))
                and type(self.recovery_frames) is int and self.recovery_frames >= 0,
                'Invalid stick preparation limits')

    def available(self, gap_frames: int) -> float:
        free = max(0, gap_frames-self.recovery_frames)
        return min(self.height_mm, free*self.speed_mm_s/(2*RATE))


class StickPreparation:
    """Minimize missed heights, then favor a high final accent and preferred hands."""
    def plan(self, preferred: str, frames: tuple[int, ...], heights_mm: tuple[int, ...],
             limits: LiftLimits) -> str:
        require(len(frames) == len(preferred) == len(heights_mm) > 0
                and set(preferred) <= {'L', 'R'}, 'Expected paired hands and strokes')
        require(all(type(f) is int and f >= 0 for f in frames)
                and all(a <= b for a, b in zip(frames, frames[1:]))
                and all(type(h) is int and h >= 0 for h in heights_mm), 'Invalid stroke demands')
        # Equivalent pairs of last contacts admit the same suffixes. Keep the
        # cheapest prefix for each pair, fixing the opening hand as authored.
        frontier = {(None, None): (0, 0, '')}
        for i, (frame, height, want) in enumerate(zip(frames, heights_mm, preferred)):
            following = {}
            finals = []
            for last, (missed, changes, path) in frontier.items():
                for j, hand in enumerate('LR'):
                    if i == 0 and hand != want:
                        continue
                    lift = limits.height_mm if last[j] is None else limits.available(frame-last[j])
                    cost = missed + (lift < height), changes + (hand != want), path + hand
                    if i == len(frames)-1:
                        finals.append((cost[0], -lift, cost[1], cost[2]))
                    else:
                        key = (frame, last[1]) if j == 0 else (last[0], frame)
                        if key not in following or cost < following[key]:
                            following[key] = cost
            frontier = following
        return min(finals)[-1]


class PlayerReachConfig(Config):
    def get_stick_preparation_class(self): return StickPreparation
    def get_reach_policy_class(self): return StraightReach
    def get_limb_planner_class(self): return LimbPlanner

    def configure(self):
        super().configure()
        self.register(StickPreparation, self.get_stick_preparation_class(), singleton=True)
        self.register(StraightReach, self.get_reach_policy_class(), singleton=True)
        self.register(LimbPlanner, self.get_limb_planner_class(), singleton=True)
