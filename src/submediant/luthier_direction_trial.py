"""BODY04. Separate signed direct arrivals using native room path compilation."""
from hashlib import sha256
from math import hypot
import json

from .component_model import require
from .luthier_direction_study import DirectionMeasurement, Passage, evaluate, score
from .room_capture import RoomCaptureCompiler


class PatchRadiation:
    def __init__(self, compiler: RoomCaptureCompiler):
        self.compiler = compiler

    def transfer(self, passage: Passage, dry):
        positions = []
        for y in (passage.offset_m-.125, passage.offset_m+.125):
            location = y
            for _ in range(6):
                location = y-passage.velocity_m_s*hypot(1., location)/343.
            positions.append(location)
        return dry @ evaluate(self.compiler, positions)


class DirectionTrial:
    def __init__(self, measurement: DirectionMeasurement, radiation: PatchRadiation):
        self.measurement = measurement
        self.radiation = radiation

    def compare(self, raw):
        before = self.measurement.baseline()
        require(json.loads(raw) == before, 'BODY04 baseline mismatch')
        cases = []
        for row in before['cases']:
            dry = tuple(row['dry'])
            scene = Passage(row['offset_m'], row['velocity_m_s'])
            result = score(scene, dry, self.radiation.transfer(scene, dry))
            delta = [v-u for u, v in zip(row['control']['relative_errors'],
                                         result['relative_errors'], strict=True)]
            passed = result['max_error'] < 1e-9 and list(dry) == row['dry']
            if scene.offset_m or scene.velocity_m_s:
                passed = passed and max(delta) < 0
            elif dry[1] < 0:
                passed = passed and max(result['level_ratios']) < 1e-4
            else:
                passed = passed and max(abs(v-2) for v in result['level_ratios']) < 1e-9
            cases.append(dict(before=row, candidate=result, delta=delta, passed=passed))
        return dict(protocol=before['protocol'], baseline_sha256=sha256(raw).hexdigest(),
                    implementation=type(self.radiation).__qualname__, cases=cases,
                    verdict='verified' if all(c['passed'] for c in cases) else 'refuted')
