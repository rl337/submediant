"""HIT03. Closed-form disk average of a circular membrane eigenfunction."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.special import jv

from .component_model import require
from .luthier_head_study import HeadMeasurement, HeadStrike, PROTOCOL, basis, fractions


class HeadProjection:
    implementation_id = 'submediant.uniform-disk-bessel-v1'

    def project(self, hit: HeadStrike):
        rows = []
        for m, root, norm in basis():
            # Average a Helmholtz eigenfunction over an interior disk.
            x = root*hit.patch
            weight = 2*jv(1, x)/x
            radial = norm*jv(m, root*hit.radius)*weight
            rows.append((radial*np.cos(m*hit.angle_rad), radial*np.sin(m*hit.angle_rad)))
        return np.array(rows)


class HeadTrial:
    def __init__(self, measurement: HeadMeasurement, projection: HeadProjection):
        self.measurement = measurement
        self.projection = projection

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(), 'Inconclusive. Head reference mismatch')
        rows = []
        first = {}
        axisymmetric = np.array([m == 0 for m, _, _ in basis()])
        for ref in before['cases']:
            hit = HeadStrike(**ref['hit'])
            calculated = self.projection.project(hit)
            require(calculated.shape == (len(axisymmetric), 2), 'Invalid projection shape')
            energy = fractions(calculated)
            original = first.setdefault((hit.radius, hit.patch), energy)
            rotation = float(max(abs(energy-original)))
            signed_error = float(np.max(abs(calculated-ref['signed'])))
            delta = energy-ref['energy']
            ratio = None
            if hit.radius == 0:
                denominator = energy[axisymmetric].sum()
                require(denominator > 0, 'Missing axisymmetric energy')
                ratio = float(energy[~axisymmetric].sum()/denominator)
            passed = (rotation <= PROTOCOL['max_rotation_error']
                      and signed_error <= PROTOCOL['max_signed_error']
                      and max(abs(delta)) <= PROTOCOL['max_fraction_error']
                      and (ratio is None or ratio < PROTOCOL['max_center_ratio']))
            rows.append(dict(reference=ref, signed=calculated.tolist(), pair_delta=delta.tolist(),
                             signed_error=signed_error, rotation_error=rotation,
                             center_ratio=ratio, passed=bool(passed)))
        return dict(protocol=PROTOCOL, baseline_sha256=sha256(evidence).hexdigest(),
                    implementation=self.projection.implementation_id,
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    cases=rows, verdict='verified' if all(r['passed'] for r in rows) else 'refuted')
