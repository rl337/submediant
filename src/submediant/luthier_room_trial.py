"""A01. Group attacks for performance-conditioned room authoring only."""
from hashlib import sha256
import json

from .component_model import RATE, require
from .luthier_equipment import PerformanceRoom
from .luthier_room_study import PROTOCOL, RoomMeasurement
from .room_capture import RoomCaptureCompiler, RoomScene


class GroupedRoom(PerformanceRoom):
    """Count one attack per voice within 30 ms of a group's first onset."""
    implementation_id = 'submediant.grouped-room-30ms-v1'

    def __init__(self, compiler: RoomCaptureCompiler):
        super().__init__(compiler)

    def resolve(self, scene: RoomScene, notes, lively):
        active = sorted((n for n in notes if n.velocity>0),key=lambda n:n.start_frame)
        by_frame = {}
        for note in active:
            by_frame.setdefault(note.start_frame,[]).append(note)
        groups = []
        voices = set()
        for frame,events in by_frame.items():
            incoming = {n.voice for n in events}
            if (not groups or frame-groups[-1].start_frame > round(.03*RATE)
                    or voices.intersection(incoming)):
                groups.append(events[0])
                voices.clear()
            voices.update(incoming)
        # One rolled attack supplies no repeat interval. Preserve the old fallback.
        return super().resolve(scene,groups if len(groups)>=2 else active,lively)


class RoomTrial:
    def __init__(self, measurement: RoomMeasurement, candidate: GroupedRoom):
        self.measurement,self.candidate = measurement,candidate

    def compare(self, evidence: bytes):
        before = json.loads(evidence)
        require(before == self.measurement.baseline(),'Inconclusive. Room replay mismatch')
        after = self.measurement.measure(self.candidate)
        require(after['inputs'] == before['inputs'] and after['compiler'] == before['compiler'],
                'Inconclusive. Changed capture fixture')
        rows = []
        for old,new in zip(before['cases'],after['cases'],strict=True):
            require(all(old[k]==new[k] for k in ('spacing_ms','offsets_ms','reference')),
                    'Inconclusive. Changed room target')
            reference = new['reference']
            delay_error = max(abs(x-y) for a,b in zip(new['paths'],reference['paths'],strict=True)
                              for x,y in zip(a['delays'],b['delays'],strict=True))
            directional = all(a['id']==b['id'] and a['angles']==b['angles'] and a['direct']==b['direct']
                              for a,b in zip(new['paths'],reference['paths'],strict=True))
            passed = (new['relative_error'] <= min(PROTOCOL['max_relative_error'],
                                                   PROTOCOL['max_ratio']*old['relative_error'])
                      and new['dry_sha256'] == reference['dry_sha256']
                      and delay_error <= PROTOCOL['max_delay_error_frames'] and directional)
            rows.append(dict(before=old,after=new,passed=passed,max_delay_error_frames=delay_error,
                             error_change=new['relative_error']-old['relative_error']))
        distinct = rows[0]['after']['early_sha256'] != rows[-1]['after']['early_sha256']
        passed = distinct and all(row['passed'] for row in rows)
        return dict(protocol=PROTOCOL,baseline_sha256=sha256(evidence).hexdigest(),cases=rows,
                    distinct_end_treatments=distinct,implementation=after['implementation'],
                    verdict='verified' if passed else 'refuted')
