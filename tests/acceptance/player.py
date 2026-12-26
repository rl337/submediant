"""Observe playable assignments for authored percussion phrases."""
from dataclasses import asdict, replace
from itertools import product

from submediant.component_model import InstrumentFamily, record, require
from submediant.percussion_events import decode_event
from submediant.percussion_models import RockDrumKitDefinition
from submediant.performance_model import MusicalPart
from submediant.player_reach import LiftLimits, LimbDemand, LimbPlanner, StickPreparation, StraightReach


OBSERVATIONS = {
    "assign_limbs": ("status", "conflict", "paths", "consistent", "preserved",
                     "greedy", "fixed", "earliest"),
    "prepare_sticks": ("cases", "matches", "greedy_misses", "misses", "worse", "gain_mm"),
}


def _demand(data: dict) -> LimbDemand:
    record(data, ('event', 'reachable', 'occupied_frames'), ('required', 'position_mm'))
    limbs = data['reachable']
    position = data.get('position_mm')
    require(limbs is None or isinstance(limbs, list), 'Expected a list of prepared limbs')
    require(position is None or isinstance(position, list), 'Expected coordinates in millimetres')
    return LimbDemand(decode_event(data['event']), None if limbs is None else tuple(limbs),
                      data['occupied_frames'], data.get('required'),
                      None if position is None else tuple(position))


class PlayerActions:
    def __init__(self, planner: LimbPlanner, reach: StraightReach, preparation: StickPreparation):
        self.reach = reach
        self.preparation = preparation
        self.planner = planner

    def assign_limbs(self, *, demands: list[dict], blocks: list[int],
                     speed_mm_s: int | None = None, fixed_frames: int | None = None) -> dict:
        """Report every assignment in native event order, independent of path ordering."""
        require(isinstance(demands, list) and demands, 'Expected a percussion phrase')
        require(isinstance(blocks, list) and blocks, 'Expected at least one block size')
        tasks = tuple(_demand(row) for row in demands)
        part = MusicalPart('kit', InstrumentFamily.PERCUSSION, (), events=tuple(t.event for t in tasks))
        RockDrumKitDefinition('rock', 'Rock').validate_events(part.events)
        by_id = {t.event.id: t for t in tasks}
        require(len(by_id) == len(tasks), 'Repeated event ID')
        ordered = tuple(by_id[event.id] for event in part.events)
        before = tuple(map(asdict, ordered))
        plans = [self.planner.assign(ordered, size, speed_mm_s=speed_mm_s) for size in blocks]
        first = plans[0]
        controls = {}
        if speed_mm_s is None:
            controls['greedy'] = _first_fit(ordered)
        if fixed_frames is not None:
            a, b = ordered
            offset = tuple(x-y for x,y in zip(b.position_mm, a.position_mm))
            controls['earliest'] = self.reach.duration(offset, 24000, speed_mm_s, a.occupied_frames)
            fixed = tuple(replace(d, occupied_frames=fixed_frames, position_mm=None) for d in ordered)
            controls['fixed'] = self.planner.assign(fixed, blocks[0]).status
        return {
            **controls,
            'status': first.status,
            'conflict': first.first_conflict or 'none',
            'paths': ' | '.join(' '.join(path) for path in sorted(first.assignments)) or 'none',
            'consistent': all(plan == first for plan in plans),
            'preserved': before == tuple(map(asdict, ordered)),
        }

    def prepare_sticks(self, *, preferences: list, gaps_ms: list, recovery_ms: int,
                       speed_mm_ms: int, cap_mm: int, ordinary_mm: int, accent_mm: int):
        limits = LiftLimits(cap_mm, speed_mm_ms*1000, recovery_ms*24)
        cases = matches = misses = greedy_misses = worse = gain = 0
        for pattern, gap in product(preferences, gaps_ms):
            require(1 <= len(pattern) <= 12, 'Outside exhaustive search budget')
            demands = (ordinary_mm,)*(len(pattern)-1)+(accent_mm,)
            frames = tuple(24*gap*i for i in range(len(pattern)))

            def height(path, hand):
                last = path.rfind(hand)
                if last < 0:
                    return cap_mm
                available_ms = max(0, (len(path)-last)*gap-recovery_ms)
                return min(cap_mm, speed_mm_ms*available_ms/2)

            def score(path):
                lifts = [height(path[:i], h) for i, h in enumerate(path)]
                return (sum(a<b for a,b in zip(lifts, demands)), -lifts[-1],
                        sum(a!=b for a,b in zip(path, pattern)), path)

            greedy = pattern[0]
            for i, want in enumerate(pattern[1:], 1):
                greedy += min('LR', key=lambda h: (height(greedy, h) < demands[i], h != want))
            paths = (pattern[0]+''.join(p) for p in product('LR', repeat=len(pattern)-1))
            target = min(paths, key=score)
            planned = self.preparation.plan(pattern, frames, demands, limits)
            old, new = score(greedy), score(planned)
            cases += 1
            matches += planned == target
            greedy_misses += old[0]
            misses += new[0]
            worse += new[0] > old[0]
            gain += old[1]-new[1]
        return dict(cases=cases, matches=matches, greedy_misses=greedy_misses,
                    misses=misses, worse=worse, gain_mm=gain)


def _first_fit(tasks):
    if any(t.reachable is None for t in tasks):
        return 'unknown'
    free = {}
    for task in tasks:
        for limb in task.reachable:
            if (task.required is None or limb == task.required) and free.get(limb, 0) <= task.event.frame:
                free[limb] = task.event.frame + task.occupied_frames
                break
        else:
            return 'infeasible'
    return 'feasible'
