"""Group attacks for performance-conditioned room authoring only."""

from .component_model import RATE
from .luthier_equipment import PerformanceRoom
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
