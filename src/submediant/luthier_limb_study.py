"""MOVE01. Event validation, right-first control and independent occupancy oracle."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path

from .component_model import RATE, InstrumentFamily, require
from .percussion_events import Choke, CymbalStrike, DrumStrike, HatPosition, HatState, PercussionEvent
from .percussion_models import RockDrumKitDefinition
from .performance_model import MusicalPart


PROTOCOL = dict(
    id='MOVE01-v1', rate_hz=RATE, block_frames=[1, 127, 512, 4096],
    hypothesis='Recovery-aware assignment detects impossible valid events and rescues greedy misses.',
    decision='Every case must match all exhaustive assignments and first impossible prefix or unknown. '
             'Preserve constraints, event content/order and answers across blocks. Require at least one '
             'event-valid conflict and at least one rescued greedy miss including the restricted snare.',
    setup='Authored prepared positions, one contact per limb, half-open [frame, free_frame) in frames. '
          'The interval includes any hold and recovery or transfer. No dynamics or retiming.',
    reference='Enumerate the Cartesian product of allowed limbs for every prefix. Check every pair.',
    control='Native Rock v2 validation and ordering plus independent right-first greedy assignment.',
    origin='Submediant authored synthetic fixtures, docs/inspiration/luthier2-technique.md')


@dataclass(frozen=True)
class Demand:
    event: PercussionEvent
    reachable: tuple[str, ...] | None
    occupied_frames: int
    required: str | None = None

    def __post_init__(self):
        require(type(self.occupied_frames) is int and self.occupied_frames > 0, 'Invalid occupancy')
        require(self.reachable is None or (isinstance(self.reachable, tuple)
                and len(set(self.reachable)) == len(self.reachable)
                and all(isinstance(l, str) and l for l in self.reachable)), 'Invalid limb set')

    @property
    def free_frame(self):
        return self.event.frame + self.occupied_frames


def fixtures():
    hands = ('RH', 'LH')
    snare = Demand(DrumStrike('s', 0, 'snare', .7), hands, 480)
    ride = Demand(CymbalStrike('r', 0, 'ride', .6), hands, 480)
    kick = Demand(DrumStrike('k', 0, 'kick', .8), ('RF',), 480, 'RF')
    hat = Demand(HatPosition('h', 0, 'hi-hat', HatState.CLOSED), ('LF',), 4800, 'LF')
    tom = DrumStrike('t', 0, 'floor-tom', .7)
    group = (snare, ride, kick, hat)
    yield 'prepared', group
    yield 'third-stick', group + (Demand(tom, hands, 480),)
    yield 'second-player', group + (Demand(tom, hands + ('P2-RH',), 480),)
    for frame in (2399, 2400):
        yield f'choke-{frame}', (
            Demand(CymbalStrike('crash', 0, 'crash', .8), hands, 480, 'RH'),
            Demand(Choke('hold', 480, 'crash'), hands, 1920, 'LH'),
            Demand(CymbalStrike('r', frame, 'ride', .6), hands, 480, 'RH'),
            Demand(DrumStrike('s', frame, 'snare', .7), hands, 480))
    for hand in (None, 'RH', 'LH'):
        yield 'restricted-snare-' + (hand or 'free'), (
            Demand(snare.event, hands, 2880, hand),
            Demand(CymbalStrike('r', 1000, 'ride', .6), ('RH',), 480))
    pedal = Demand(DrumStrike('second', 960, 'kick', .6), ('RF','LF'), 480, 'LF')
    yield 'pedal-held', (hat, pedal)
    yield 'pedal-clutch', (Demand(hat.event, ('LF',), 960, 'LF'), pedal)
    yield 'unreachable', (Demand(tom, ('RH',), 480, 'LH'),)
    yield 'unknown-layout', (Demand(tom, None, 480),)


def result(paths, conflict=None):
    return dict(status='feasible' if paths else 'infeasible',
                assignments=[list(p) for p in paths], first_conflict=conflict)


def unknown():
    return dict(status='unknown', assignments=[], first_conflict=None)


def exhaustive(tasks):
    if any(t.reachable is None for t in tasks):
        return unknown()
    choices = []
    for t in tasks:
        choices.append([l for l in t.reachable if t.required in (None, l)])
        valid = [p for p in product(*choices) if all(
            p[i] != p[j] or tasks[i].event.frame + tasks[i].occupied_frames <= tasks[j].event.frame
            for i, j in combinations(range(len(p)), 2))]
        if not valid:
            return result([], t.event.id)
    return result(valid if choices else [()])


def greedy(tasks):
    if any(t.reachable is None for t in tasks):
        return unknown()
    available = {}
    path = []
    for t in tasks:
        for limb in t.reachable:
            if t.required in (None, limb) and available.get(limb, 0) <= t.event.frame:
                path.append(limb)
                available[limb] = t.free_frame
                break
        else:
            return dict(**result([], t.event.id), partial=path)
    return result([path])


def snapshot(tasks):
    return [dict(kind=type(t.event).__name__, free_frame=t.free_frame,
                 **json.loads(json.dumps(asdict(t), default=lambda v: v.value))) for t in tasks]


class LimbMeasurement:
    def observe(self, candidate=None):
        kit = RockDrumKitDefinition('rock', 'Rock')
        rows = []
        for name, authored in fixtures():
            part = MusicalPart('kit', InstrumentFamily.PERCUSSION, (), events=tuple(t.event for t in authored))
            kit.validate_events(part.events)
            by_id = {t.event.id:t for t in authored}
            tasks = tuple(by_id[e.id] for e in part.events)
            inputs = snapshot(tasks)
            row = dict(name=name, authored_order=[t.event.id for t in authored], ordered=inputs,
                       event_valid=True, native_limb_verdict='unavailable',
                       reference=exhaustive(tasks), greedy=greedy(tasks))
            if candidate is not None:
                row['runs'] = []
                for size in PROTOCOL['block_frames']:
                    plan = candidate.assign(tasks, size)
                    row['runs'].append(dict(block_frames=size, plan=plan, preserved=inputs == snapshot(tasks)))
            rows.append(row)
        files = [Path(__file__), *(Path(__file__).with_name(n+'.py') for n in
                 ('performance_model','percussion_models','percussion_events'))]
        return dict(protocol=PROTOCOL, source_sha256={p.name:sha256(p.read_bytes()).hexdigest()
                                                    for p in files}, cases=rows)

    def baseline(self):
        return self.observe()


class LimbStudyConfig:
    def get_limb_measurement_class(self): return LimbMeasurement

    def get_limb_planner_class(self):
        from .luthier_limb_trial import LimbPlanner
        return LimbPlanner

    def get_limb_trial_class(self):
        from .luthier_limb_trial import LimbTrial
        return LimbTrial

    def configure_limb(self):
        from .luthier_limb_trial import LimbPlanner, LimbTrial
        self.register(LimbMeasurement, self.get_limb_measurement_class(), singleton=True)
        self.register(LimbPlanner, self.get_limb_planner_class(), singleton=True)
        self.register(LimbTrial, self.get_limb_trial_class(), singleton=True)
