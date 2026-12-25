"""Mass-weighted modal assurance in a common sine and air basis."""
from hashlib import sha256
import json
import numpy as np
from scipy.linalg import eigh, subspace_angles
from scipy.optimize import linear_sum_assignment

from .component_model import require
from .luthier_tracking_study import TrackingMeasurement, panel


class ShapeMatcher:
    def match(self, previous, current, mass):
        cross = previous.T @ mass @ current
        norms = np.diag(previous.T @ mass @ previous)
        _, order = linear_sum_assignment(-cross**2 / norms[:,None])
        signs = np.sign(np.diag(cross[:,order]))
        return order, current[:,order]*signs

    def angle(self, a, b, mass):
        root = np.linalg.cholesky(mass).T
        return float(max(subspace_angles(root @ a, root @ b)))


def mobility(hz, shapes):
    # Unit force at the P01 bridge point, uniform modal loss of 25/s.
    port = [np.sin(m*np.pi*.61)*np.sin(n*np.pi*.375)
            for m,n in ((1,1),(2,1),(1,2),(3,1),(2,2),(1,3))] + [0.]
    s = 2j*np.pi*np.arange(20,1801,5)[:,None]
    return (s*(port @ shapes)**2/(s*s+25*s+(2*np.pi*hz)**2)).sum(axis=1)


class TrackingTrial:
    def __init__(self, measurement: TrackingMeasurement, matcher: ShapeMatcher):
        self.measurement, self.matcher = measurement, matcher

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Tracking evidence mismatch')
        results = []
        for row in base['cases']:
            previous = None
            tracks = []
            flips = 0
            error = 0.
            for w in np.linspace(.001,.06,60):
                mass, stiffness = panel(self.measurement.assembler,row['station'],w)
                values, shapes = eigh(stiffness,mass)
                hz = np.sqrt(values)/(2*np.pi)
                original = mobility(hz,shapes)
                if previous is not None:
                    order, shapes = self.matcher.match(previous,shapes,mass)
                    hz = hz[order]
                    flips += int(np.sum(np.diag(previous.T @ mass @ shapes) <= 0))
                tracks.append(hz.tolist())
                previous = shapes
                delta = mobility(hz,shapes)-original
                error = max(error,float(np.linalg.norm(delta)/np.linalg.norm(original)))
            # A double root admits arbitrary orthogonal basis rotations.
            pair = previous[:,:2]
            rotated = pair @ np.array([[.6,-.8],[.8,.6]])
            angle = self.matcher.angle(pair,rotated,mass)
            baseline = abs(np.subtract(row['target_hz'],row['baseline_hz'])) > 1e-6
            wrong = abs(np.subtract(row['target_hz'],tracks)) > 1e-6
            new = int(np.sum(wrong & ~baseline))
            count = int(wrong.sum())
            passed = (count < row['wrong_labels'] and new == flips == 0 and
                      error < 1e-10 and angle < 1e-7)
            results.append(dict(station=row['station'], before=row['wrong_labels'],
                                after=count, new=new, flips=flips, angle_rad=angle,
                                mobility_change=error, tracked_hz=tracks, passed=passed))
        return dict(study=base['study'], cases=results, matcher=type(self.matcher).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in results) else 'refuted')


class TrackingStudyConfig:
    def get_tracking_measurement_class(self): return TrackingMeasurement

    def get_tracking_solver_class(self):
        return ShapeMatcher

    def get_tracking_trial_class(self):
        return TrackingTrial

    def configure_tracking(self):
        self.register(TrackingMeasurement,self.get_tracking_measurement_class(),singleton=True)
        self.register(ShapeMatcher,self.get_tracking_solver_class(),singleton=True)
        self.register(TrackingTrial,self.get_tracking_trial_class(),singleton=True)
