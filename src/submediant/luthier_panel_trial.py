"""L2-P01. Integrate the reinforcement over its physical footprint."""
from hashlib import sha256
import json
import math

from .component_model import require
from .luthier_bridge import BridgeAssembler, Soundboard
from .luthier_panel_study import PanelMeasurement, PROTOCOL


class FiniteWidthBridge(BridgeAssembler):
    """Exact transverse sine-product integral for a uniform longitudinal rib."""
    implementation_id = 'submediant.finite-width-bridge-v1'

    def rib_weight(self, board: Soundboard, n, k):
        if board.rib_height_m == 0:
            return 0.
        radius = board.rib_width_m/(2*board.width_m)
        require(radius <= board.rib_station <= 1-radius, 'Rib extends outside panel')

        def average_cosine(order):
            if not order:
                return 1.
            arg = math.pi*order*radius
            return math.cos(math.pi*order*board.rib_station)*math.sin(arg)/arg

        # Longitudinal sine squared integrates to L/2. Across the width,
        # 2 sin(n x) sin(k x) = cos((n-k)x) - cos((n+k)x).
        return (board.length_m*board.rib_width_m/4
                * (average_cosine(abs(n-k))-average_cosine(n+k)))


class PanelTrial:
    def __init__(self, measurement: PanelMeasurement, candidate: FiniteWidthBridge):
        self.measurement, self.candidate = measurement, candidate

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. Panel replay mismatch')
        after = self.measurement.measure(self.candidate)
        rows = []
        shifts = 0
        for old,new in zip(before['cases'],after['cases'],strict=True):
            require(old['board'] == new['board'] and old['reference_sha256'] == new['reference_sha256'],
                    'Inconclusive. Panel reference mismatch')
            peak_error = abs(new['peak_hz']-new['reference_peak_hz'])
            if old['board']['rib_height_m']:
                limit = old['relative_error']*PROTOCOL['max_error_ratio']
                if abs(new['shift_hz']) >= PROTOCOL['min_shift_hz']:
                    shifts += 1
            else:
                limit = PROTOCOL['max_unreinforced_error']
            passed = new['relative_error'] <= limit and peak_error <= PROTOCOL['max_peak_error_hz']
            rows.append(dict(before=old,after=new,passed=passed,peak_error_hz=peak_error,
                             peak_change_hz=new['peak_hz']-old['peak_hz'],
                             error_change=new['relative_error']-old['relative_error']))
        passed = shifts >= PROTOCOL['min_shift_cases'] and all(row['passed'] for row in rows)
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=after['implementation'],cases=rows,shift_cases=shifts,
                    verdict='verified' if passed else 'refuted')
