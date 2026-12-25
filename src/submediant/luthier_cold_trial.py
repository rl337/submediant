"""CORE04. Apply the existing S02 design to S01's matched-heat subframe protocol."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_cold_study import ColdMeasurement, PROTOCOL, observe
from .luthier_equipment import BowSurface
from .luthier_rosin_study import measure
from .luthier_rosin_trial import RosinDesign


class ColdTrial:
    def __init__(self, measurement: ColdMeasurement, design: RosinDesign):
        self.measurement, self.design = measurement, design

    def compare(self, evidence):
        before = self.measurement.baseline()
        require(json.loads(evidence)==before, 'Cold baseline mismatch')
        p = PROTOCOL
        rows = []
        for old in before['cases']:
            source = old['original']
            surface = BowSurface(**source['surface'])
            model = self.design.create(surface)
            require(model.surface==surface, 'Inconclusive. Changed surface')
            time = observe(model,old['heat'],source['speed_m_s'])
            target = old['target_frame']
            error = abs(time-target)
            delta = time-old['observed_frame']
            torsion_delay = time-old['matched_no_torsion_frame']
            # Each implementation warms itself for the separate work safeguard.
            actual = measure(model,source['rest_s'],source['speed_m_s'])
            work = actual['drive_work_j']/source['drive_work_j']-1
            passed = (error <= p['max_error_frames'] and
                      abs(work) <= p['max_work_change_fraction'] and
                      actual['cooling_error'] <= p['max_cooling_error'])
            if surface.torsional_admittance:
                passed &= torsion_delay > 0
            else:
                passed &= abs(delta) <= p['max_zero_admittance_change_frames']
            rows.append(dict(before=old, observed_frame=time, time_delta_frames=delta,
                             error_frames=error, change_frames=error-old['error_frames'],
                             torsion_delay_frames=torsion_delay, work_change_fraction=work,
                             cooling_error=actual['cooling_error'], implementation=model.implementation_id,
                             passed=passed))
        for short,long in zip(rows[::2],rows[1::2],strict=True):
            shift = long['observed_frame']-short['observed_frame']
            heated = short['before']['original']['surface']['heat_gain']
            ok = (shift >= p['minimum_heated_rest_shift_frames'] if heated
                  else abs(shift) <= p['unheated_rest_shift_tolerance_frames'])
            for row in (short,long):
                row['rest_shift_frames'] = shift
                row['passed'] &= ok
        groups = []
        for gain in (0.,6.):
            group = [row for row in rows if row['before']['original']['surface']['heat_gain']==gain
                     and row['before']['original']['surface']['torsional_admittance']]
            previous = sum(row['before']['error_frames'] for row in group)
            current = sum(row['error_frames'] for row in group)
            require(previous > 1e-6, 'Inconclusive. Baseline below resolution')
            groups.append(dict(heat_gain=gain, previous_frames=previous, current_frames=current,
                               passed=2*current<=previous))
        return dict(study=p['id'], cases=rows, groups=groups, baseline_sha256=sha256(evidence).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    verdict='verified' if all(row['passed'] for row in groups+rows) else 'refuted')
