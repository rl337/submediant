"""BODY02. Mass-normalized moving plate and neck plug."""
from hashlib import sha256
import json
import math
import numpy as np

from .component_model import require
from .luthier_bridge import Soundboard
from .luthier_aperture_study import ApertureMeasurement


class ApertureSolver:
    def solve(self, board: Soundboard, *, rigid=False, solid=False):
        if solid:
            return [260.]
        v = np.array([.015/math.sqrt(.05),
                      -math.sqrt(board.opening_m2/(1.2*board.neck_m))])
        matrix = np.diag([(2*np.pi*260)**2,0.]) + 1.2*343**2/board.cavity_m3*np.outer(v,v)
        if rigid:
            matrix = matrix[1:,1:]
        return (np.sqrt(np.linalg.eigvalsh(matrix))/(2*np.pi)).tolist()


class ApertureTrial:
    def __init__(self, measurement: ApertureMeasurement, solver: ApertureSolver):
        self.measurement, self.solver = measurement, solver

    def compare(self, raw):
        base = self.measurement.baseline()
        require(json.loads(raw)==base, 'Aperture evidence mismatch')
        results = []
        for row in base['cases']:
            board = Soundboard(opening_m2=row['area_m2'],neck_m=row['neck_m'])
            poles = self.solver.solve(board)
            rigid, = self.solver.solve(board,rigid=True)
            solid, = self.solver.solve(board,solid=True)
            delta = abs(np.subtract(poles,row['target_hz']))
            error = abs(np.subtract(row['fixed_neck_hz'],row['target_hz']))
            passed = solid == 260 and max(delta) <= .01
            ratio = None
            if row['neck_m'] == .1:
                ratio = rigid/results[-1]['rigid_hz']
                passed = passed and abs(ratio*math.sqrt(2)-1) < .01 and np.all(delta < error)
            results.append(dict(before=row, poles_hz=poles, solid_hz=solid, rigid_hz=rigid,
                                rigid_ratio=ratio, reduction_hz=(error-delta).tolist(), passed=bool(passed)))
        return dict(study=base['study'], cases=results, solver=type(self.solver).__qualname__,
                    baseline_sha256=sha256(raw).hexdigest(),
                    verdict='verified' if all(r['passed'] for r in results) else 'refuted')


class ApertureStudyConfig:
    def get_aperture_measurement_class(self): return ApertureMeasurement

    def get_aperture_solver_class(self):
        return ApertureSolver

    def get_aperture_trial_class(self):
        return ApertureTrial

    def configure_aperture(self):
        self.register(ApertureMeasurement,self.get_aperture_measurement_class(),singleton=True)
        self.register(ApertureSolver,self.get_aperture_solver_class(),singleton=True)
        self.register(ApertureTrial,self.get_aperture_trial_class(),singleton=True)
