"""BODY03. Analytic surface crossings independent of frame-wise transport."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .component_model import RATE, require
from .luthier_fault_study import PROTOCOL as WEAR, AbruptSwitch, measure


@dataclass(frozen=True)
class Surface:
    seed: int
    spacing_um: int = 1200

    @property
    def mark(self):
        return int(np.random.default_rng(self.seed).integers(100, self.spacing_um-100))


SEGMENTS = ((3000, 1), (2400, 2), (1800, 0), (4800, -1))
FRAMES = sum(n for n, _ in SEGMENTS)
PROTOCOL = dict(id='BODY03-v1', seeds=WEAR['seeds'], rate=RATE,
                travel_frames_um_per_step=[list(s) for s in SEGMENTS], spacing_um=1200,
                press=.6, release=.4, ramp_frames=1000, blocks=[1, 127, 512, FRAMES],
                max_step_fs=.004, transition_frames=WEAR['transition_frames'],
                reference='Analytic path intersections, seeded local geometry, unit contrast switch.',
                hypothesis='Travel replaces stationary clock triggers under speed changes and reversal.',
                rule='Exactly one trigger per engaged crossing within one frame, no rest events, '
                'identical outputs across partitions. Grip switches exactly at 600 and 11600. '
                'Peak weight step at most .004 FS, exact endpoints and lower than abrupt.')


def crossings(surface, segments):
    """Intersect each affine segment with all relevant copies of the mark."""
    start = origin = 0
    rows = []
    for count, velocity in segments:
        end = origin+count*velocity
        if velocity:
            lo, hi = sorted((origin, end))
            for k in range(lo//surface.spacing_um, hi//surface.spacing_um+1):
                x = surface.mark + surface.spacing_um*k
                t = (x-origin)/velocity
                if 0 < t <= count and 600 <= start+t < 11600:
                    rows.append(dict(frame=start+t, position_um=x, direction=1 if velocity > 0 else -1))
        start += count
        origin = end
    return sorted(rows, key=lambda row: row['frame'])


class DefectMeasurement:
    def baseline(self):
        rows = []
        for seed in PROTOCOL['seeds']:
            surface = Surface(seed)
            expected = crossings(surface, SEGMENTS)
            require(expected and all(not 5400 < r['frame'] <= 7200 for r in expected), 'Invalid stop')
            rows.append(dict(seed=seed, mark_um=surface.mark, target=expected,
                             clock=crossings(surface, ((FRAMES, 1),))))
        return dict(protocol=PROTOCOL, cases=rows,
                    abrupt=measure(AbruptSwitch(), np.zeros(FRAMES), np.ones(FRAMES)),
                    measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


class DefectStudyConfig:
    def get_defect_measurement_class(self): return DefectMeasurement

    def get_surface_motion_class(self):
        from .luthier_defect_trial import SurfaceMotion
        return SurfaceMotion

    def get_defect_trial_class(self):
        from .luthier_defect_trial import DefectTrial
        return DefectTrial

    def configure_defect(self):
        from .luthier_defect_trial import SurfaceMotion, DefectTrial
        self.register(DefectMeasurement, self.get_defect_measurement_class(), singleton=True)
        self.register(SurfaceMotion, self.get_surface_motion_class(), singleton=True)
        self.register(DefectTrial, self.get_defect_trial_class(), singleton=True)
