"""RE13. Replay XA22 exactly, keeping previous failures and a separate new grid."""
from hashlib import sha256
import json
from pathlib import Path

from .component_model import require
from .luthier_dry_replication_study import DryReplicationMeasurement


class DryReplicationTrial:
    def __init__(self, measurement: DryReplicationMeasurement):
        self.measurement = measurement

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw) == before, 'RE13 baseline mismatch')
        dry = self.measurement.dry
        groups = []
        for group in before['groups']:
            pooled = dry.group(group)
            grids = {}
            for grid in ('XA22','RE12','RE13'):
                rows = [r for r in group['cases'] if r['grid']==grid]
                result = dry.group(dict(group,cases=rows))
                grids[grid] = dict(count=len(rows), primary_frames=result['primary_frames'],
                                   secondary_frames=result['secondary_frames'],passed=result['passed'])
            groups.append(dict(pooled,grids=grids,qualified=pooled['passed'] and grids['RE13']['passed']))
        return dict(before,groups=groups,baseline_sha256=sha256(raw).hexdigest(),
                    trial_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    implementation=type(dry.solver).__qualname__,
                    verdict='verified' if all(g['qualified'] for g in groups) else 'refuted')
