"""MOVE02 paired travel-time measurement on the unchanged MOVE01 allocator."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from .component_model import RATE
from .luthier_limb_study import Demand
from .luthier_limb_trial import LimbPlanner
from .percussion_events import DrumStrike


PROTOCOL = dict(
    id='MOVE02-v1', rate_hz=RATE, speed_mm_s=3000, recovery_frames=480,
    fixed_frames=2880, blocks=[1, 127, 4096],
    hypothesis='Geometry reduces both early acceptance and late refusal relative to fixed MOVE01 transfer.',
    decision='Exact same-hand earliest frame and full assignment set in every case and partition. '
             'Eliminate at least one false positive and one false negative with no new errors.',
    source='Authored Submediant technique fixtures. Prepared hands, straight tip path, instantaneous '
           'acceleration. Integer mm from snare centre, x right, y forward and z up.',
    reference='Count whole frames until squared available distance covers squared displacement.')


@dataclass(frozen=True)
class Transfer:
    name: str
    offset_mm: tuple[int, int, int]
    gap_frames: int
    first_hand: str
    alternate_allowed: bool


def transfers():
    for name, xyz, gaps in (
        ('repeat', (0,0,0), (479,480)),
        ('near', (90,120,0), (1679,1680)),
        ('control', (300,0,0), (2879,2880,2881)),
        ('far', (360,0,270), (2880,4079,4080)),
        ('diagonal', (100,100,100), (1865,1866))):
        for gap in gaps:
            for sign, hand in ((1,'RH'),(-1,'LH')):
                for alternate in (False, True):
                    yield Transfer(name, (sign*xyz[0], *xyz[1:]), gap, hand, alternate)


def reference(t):
    threshold = sum((axis*RATE)**2 for axis in t.offset_mm)
    elapsed = 0
    while (elapsed*PROTOCOL['speed_mm_s'])**2 < threshold:
        elapsed += 1
    minimum = PROTOCOL['recovery_frames'] + elapsed
    valid = [[t.first_hand,t.first_hand]] if t.gap_frames >= minimum else []
    if t.alternate_allowed:
        valid.append([t.first_hand, 'LH' if t.first_hand == 'RH' else 'RH'])
    return minimum, valid


class ReachMeasurement:
    def __init__(self, planner: LimbPlanner):
        self.planner = planner

    def measure(self, policy=None):
        rows = []
        for t in transfers():
            expected, paths = reference(t)
            frames = PROTOCOL['fixed_frames'] if policy is None else policy.duration(
                t.offset_mm, RATE, PROTOCOL['speed_mm_s'], PROTOCOL['recovery_frames'])
            other = 'LH' if t.first_hand == 'RH' else 'RH'
            hands = (t.first_hand, other)
            first = DrumStrike('first', 100, 'snare', .7)
            second = DrumStrike('second', 100+t.gap_frames, 'snare' if t.name=='repeat' else 'floor-tom', .7)
            tasks = (Demand(first, hands, frames, t.first_hand),
                     Demand(second, hands, 480, None if t.alternate_allowed else t.first_hand))
            runs = [self.planner.assign(tasks, size) for size in PROTOCOL['blocks']]
            rows.append(dict(asdict(t), offset_mm=list(t.offset_mm), reference_frames=expected,
                             expected_paths=paths, same_hand_frames=frames, runs=runs,
                             error_frames=frames-expected, slack_frames=t.gap_frames-frames))
        root = Path(__file__).parent
        hashes = {p.name:sha256(p.read_bytes()).hexdigest() for p in
                  (Path(__file__), root/'luthier_limb_study.py', root/'luthier_limb_trial.py')}
        return dict(protocol=PROTOCOL, planner=self.planner.implementation_id,
                    source_sha256=hashes, cases=rows)

    def baseline(self):
        return self.measure()


class ReachStudyConfig:
    def get_reach_measurement_class(self): return ReachMeasurement

    def get_reach_policy_class(self):
        from .luthier_reach_trial import StraightReach
        return StraightReach

    def get_reach_trial_class(self):
        from .luthier_reach_trial import ReachTrial
        return ReachTrial

    def configure_reach(self):
        from .luthier_reach_trial import StraightReach, ReachTrial
        self.register(ReachMeasurement, self.get_reach_measurement_class(), singleton=True)
        self.register(StraightReach, self.get_reach_policy_class(), singleton=True)
        self.register(ReachTrial, self.get_reach_trial_class(), singleton=True)
