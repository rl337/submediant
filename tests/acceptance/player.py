"""Observe playable assignments for authored percussion phrases."""
from dataclasses import asdict

from submediant.component_model import InstrumentFamily, record, require
from submediant.percussion_events import decode_event
from submediant.percussion_models import RockDrumKitDefinition
from submediant.performance_model import MusicalPart
from submediant.player_reach import LimbDemand, LimbPlanner


OBSERVATIONS = {"assign_limbs": ("status", "conflict", "paths", "consistent", "preserved")}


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
    def __init__(self, planner: LimbPlanner):
        self.planner = planner

    def assign_limbs(self, *, demands: list[dict], blocks: list[int],
                     speed_mm_s: int | None = None) -> dict:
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
        return {
            'status': first.status,
            'conflict': first.first_conflict or 'none',
            'paths': ' | '.join(' '.join(path) for path in sorted(first.assignments)) or 'none',
            'consistent': all(plan == first for plan in plans),
            'preserved': before == tuple(map(asdict, ordered)),
        }
