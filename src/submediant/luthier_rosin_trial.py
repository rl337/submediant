"""L2-S02. Integrate the sticking interval under constant bow velocity."""
from hashlib import sha256
import json
import math

from .component_model import RATE, require
from .luthier_equipment import BowSurface, RosinContact
from .luthier_rosin_grid import GRID
from .luthier_rosin_study import RosinMeasurement, measure


class ExponentialRosin(RosinContact):
    """PMS-inspired thermal contact. Retain the native sliding law at the cap."""
    implementation_id = 'submediant.rosin-exponential-stick-v1'

    def __init__(self, surface: BowSurface):
        super().__init__(surface)
        a = surface.torsional_admittance
        self.step = -math.expm1(-surface.stiffness_n_m*a/RATE)/a if a else 0.

    def _response(self, displacement, speed_m_s, limit):
        a = self.surface.torsional_admittance
        if not a:
            return super()._response(displacement,speed_m_s,limit)
        initial = self.surface.stiffness_n_m*displacement
        trial = initial+self.step*(speed_m_s-a*initial)
        if abs(trial) <= limit:
            return trial, 0.
        force = math.copysign(limit,trial)
        sliding = speed_m_s-a*force-(force-initial)*RATE/self.surface.stiffness_n_m
        return force, math.copysign(max(0.,math.copysign(1.,force)*sliding),force)


class RosinDesign:
    def create(self, surface: BowSurface) -> RosinContact:
        return ExponentialRosin(surface)


class RosinTrial:
    def __init__(self, baseline: RosinMeasurement, design: RosinDesign):
        self.baseline, self.design = baseline, design

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.baseline.baseline() and before['protocol'] == GRID,
                'Inconclusive. Rosin replay mismatch')
        rows = []
        previous = current = 0
        for old in before['cases']:
            surface = BowSurface(**old['surface'])
            model = self.design.create(surface)
            require(model.surface == surface, 'Inconclusive. Changed surface')
            new = measure(model,old['rest_s'],old['speed_m_s'])
            work = new['drive_work_j']/old['drive_work_j']-1
            delta = new['onset_frame']-old['onset_frame']
            passed = (new['error_frames'] <= GRID['max_error_frames']
                      and abs(work) <= GRID['max_work_change_fraction']
                      and new['cooling_error'] <= GRID['max_cooling_error'])
            if surface.torsional_admittance:
                previous += old['error_frames']
                current += new['error_frames']
            else:
                passed = passed and delta == 0
            rows.append(dict(before=old,after=new,implementation=model.implementation_id,
                             work_change_fraction=work,onset_delta_frames=delta,passed=passed))
        # Each pair shares speed and surface. Only the rest duration changes.
        for short,long in zip(rows[::2],rows[1::2]):
            shift = long['after']['onset_frame']-short['after']['onset_frame']
            heated = short['after']['surface']['heat_gain']
            ok = (shift >= GRID['minimum_heated_shift_frames'] if heated
                  else shift == GRID['unheated_shift_frames'])
            for row in (short,long):
                row['rest_shift_frames'] = shift
                row['passed'] &= ok
        require(previous > 0, 'Inconclusive. No resolvable baseline error')
        passed = 2*current <= previous and all(row['passed'] for row in rows)
        return dict(protocol=GRID,baseline_sha256=sha256(evidence).hexdigest(),cases=rows,
                    original_error_frames=previous,candidate_error_frames=current,
                    verdict='verified' if passed else 'refuted')
