"""Independent displacement reference and measured velocity and contact probes."""
from hashlib import sha256
from pathlib import Path

import numpy as np

from submediant.component_model import require
from submediant.bow_motion import BowContact, ReturningBow
from submediant.bow_return import PressureBow, Reflection, SurfaceBow, Twist
from submediant.luthier_acoustic_models import BowProbe, SplitBow


def drive(ramp, refinement=1):
    time = np.arange(640*refinement)/refinement
    return .10-.46*np.clip((time-320)/ramp, 0, 1), .16*(time < 480)


def crossing(relative, refinement=1):
    start = 320*refinement
    indices = np.flatnonzero(relative[start:480*refinement] < -1e-8)
    require(indices.size > 0, 'No reverse slip')
    return indices[0]/refinement


def grid(position, ramp, refinement, torsion, local=0.):
    """Fixed ends, centered velocity, unit Courant number on each spatial grid.

    Store displacement divided by dt. Apply the same force to each field,
    with the second field expressed in surface displacement rather than angle.
    """
    speed, normal = drive(ramp, refinement)
    grids = [(80, .4)]
    if torsion:
        grids.append((20, 1.25))
    rows = []
    for count, impedance in grids:
        nodes = count*refinement
        rows.append((np.zeros((3, nodes+1)), int(nodes*position), impedance))
    forces, relative = np.zeros((2, len(speed)))
    for i, (v, load) in enumerate(zip(speed, normal)):
        a, b, c = (i-1) % 3, i % 3, (i+1) % 3
        free, mobility = 0., local
        for q, center, z in rows:
            q[c, 1:-1] = q[b, :-2]+q[b, 2:]-q[a, 1:-1]
            free += (q[c, center]-q[a, center])/2
            mobility += .5/z
        forces[i] = max(-.8*load, min(.8*load, (v-free)/mobility))
        relative[i] = v-local*forces[i]
        for q, center, z in rows:
            q[c, center] += forces[i]/z
            relative[i] -= (q[c, center]-q[a, center])/2
    return forces, relative


def capture():
    raw = (Path(__file__).resolve().parents[1]/'fixtures/returns/bridge.bin').read_bytes()
    require(sha256(raw).hexdigest() == '29665aa4affdc8f14509b90915de07a6c18ea71d8a007e9f79f884e57f47b802', 'Changed pressure target')
    bank = np.frombuffer(raw, dtype=[('wave', '<f4'), ('stick', 'u1')]).reshape(8, 1000)
    require(np.isfinite(bank['wave']).all() and bank['stick'].max() == 1, 'Invalid pressure bank')
    return bank


def duration(mask):
    edges = np.diff(np.r_[0, mask[100:], 0].astype(int))
    runs = np.flatnonzero(edges == -1)-np.flatnonzero(edges == 1)
    return int(runs.sum()), int(runs.max(initial=0))


def distance(signal, target):
    return np.linalg.norm(signal-target)/np.linalg.norm(target)


OBSERVATIONS = {
    'end_reflections': ('force', 'speed', 'original', 'suppressed', 'lift'),
    'reverse_surface': ('timing', 'refinement', 'saved_ticks', 'surface', 'baseline'),
    'junction_velocity': ('traces', 'bridge', 'original'),
    'stick_duration': ('counts', 'runs', 'increase', 'interior'),
}


class ReturnsActions:
    def __init__(self, surface: SurfaceBow, pressure: PressureBow, original: ReturningBow,
                 split: SplitBow):
        self.surface, self.pressure = surface, pressure
        self.original, self.split = original, split

    def end_reflections(self):
        contact = BowContact(.4, .8, .8)
        targets, removed, lift = [], [], []
        for position in (.1, .2):
            ticks = int(160*position)
            force, slip = grid(position, 80, 1, False)
            require(abs(force[0]-.08) < 1e-12, 'Invalid displacement grid launch')
            original = self.original.trace(contact, 160, position, *drive(80))
            trace = self.surface.trace(contact, Reflection(ticks, 160-ticks), Twist(0.), *drive(80))
            targets.append((max(abs(trace.force_n-force)), max(abs(trace.slip_m_s-slip)),
                            max(abs(trace.force_n-original.tangential_n))))
            lift.append(max(abs(trace.force_n[480:])))
            for gains in ((0., -1.), (-1., 0.)):
                path = Reflection(ticks, 160-ticks, *gains)
                control = self.surface.trace(contact, path, Twist(0.), *drive(80))
                removed.append(max(abs(control.force_n-force)))
        force, speed, original = zip(*targets)
        return dict(force=max(force), speed=max(speed), original=max(original),
                    suppressed=min(removed), lift=max(lift))

    def reverse_surface(self):
        contact = BowContact(.4, .8, .8)
        rows = []
        for position in (.1, .2):
            ticks = int(40*position)
            path = Reflection(4*ticks, 160-4*ticks)
            twist = Twist(.4, Reflection(ticks, 40-ticks))
            for ramp in (80, 40):
                medium, fine = [crossing(grid(position, ramp, r, True)[1], r) for r in (2, 4)]
                baseline = crossing(grid(position, ramp, 1, False, .4)[1])
                local = self.surface.trace(contact, path, Twist(.4), *drive(ramp))
                candidate = self.surface.trace(contact, path, twist, *drive(ramp))
                observed = crossing(candidate.slip_m_s)
                local_time = crossing(local.slip_m_s)
                rows.append((abs(observed-fine), abs(medium-fine), abs(local_time-fine),
                             max(abs(candidate.torsional_m_s-local.torsional_m_s)),
                             abs(baseline-local_time)))
        timing, refine, instant, motion, baseline = zip(*rows)
        return dict(timing=max(timing), refinement=max(refine), saved_ticks=sum(instant)-sum(timing),
                    surface=min(motion), baseline=max(baseline))

    def junction_velocity(self):
        host = capture()
        errors, adverse = [], []
        for cc in (32, 64, 96):
            event = BowProbe(cc)
            reference = host[cc//16-1]['wave']
            trace = self.pressure.trace(event, 1000)
            errors.append(distance(trace.bridge, reference))
            adverse.append(distance(self.split.render(event, 1000), reference))
        return dict(traces=len(errors), bridge=max(errors), original=max(adverse))

    def stick_duration(self):
        counts, runs, actual = [], [], []
        for cc, row in zip(range(16, 129, 16), capture(), strict=True):
            count, longest = duration(row['stick'])
            measured, run = duration(self.pressure.trace(BowProbe(cc), 1000).sticking)
            counts.append(abs(count-measured))
            runs.append(abs(longest-run))
            actual.append(measured)
        return dict(counts=max(counts), runs=max(runs), increase=(actual[-1]-actual[0])/900,
                    interior=sum(0 < x < 900 for x in actual))
