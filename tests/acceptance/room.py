"""Measure selected room treatments and free-field paths independently of playback."""
from cmath import exp
from math import hypot, tau

from submediant.component_model import RATE
from submediant.equipment_model import Endpoint
from submediant.luthier_equipment import PerformanceRoom
from submediant.luthier_room import GroupedRoom
from submediant.microphone_model import MicrophoneArrival, MicrophoneDefinition, MicrophonePattern
from submediant.performance_model import Note
from submediant.room_acoustics import RoomAcoustics
from submediant.room_capture import (MicrophonePosition, Point3, RoomCaptureCompiler, RoomScene,
                                     RoomSurface, ShoeboxRoom, SourcePosition)


OBSERVATIONS = {
    "attack_spacing": ("direct_error_frames", "delay_drift", "paths", "grouped_error",
                       "baseline_error", "grouped_absorption"),
    "patch_response": ("worst_error", "least_improvement", "level_ratio", "delay_error"),
}


def _scene(offsets, order, acoustics=None):
    room = ShoeboxRoom(Point3(8, 12, 6), (RoomSurface("Wall", 0.),) * 6)
    sources = tuple(SourcePosition(Endpoint(f"voice-{i}", "out"), Point3(2, 3+y, 2))
                    for i, y in enumerate(offsets))
    mic = MicrophonePosition("front", Point3(3, 3, 2), Point3(-1, 0, 0))
    return RoomScene("studio", room, sources, (mic,), order, "Authored geometry", acoustics)


class RoomActions:
    def __init__(self, compiler: RoomCaptureCompiler, original: PerformanceRoom, grouped: GroupedRoom):
        self.compiler, self.original, self.grouped = compiler, original, grouped

    def _arrivals(self, scene):
        arrivals = tuple(MicrophoneArrival(s.source.device, s.source, 1., 0.) for s in scene.sources)
        mic = MicrophoneDefinition("front", "Front", pattern=MicrophonePattern.OMNI, arrivals=arrivals)
        return self.compiler.compile_microphones((mic,), scene)[0].arrivals

    def attack_spacing(self, *, spacing_ms: int, offsets_ms: list[int], voices: list[int]):
        def treatment(alpha):
            return RoomAcoustics(((alpha,)*3,)*6, (.1,)*6, 0., (0.,)*3, .1, 0.)

        scene = _scene([0], 1, treatment(.65))
        lively = treatment(.2)

        def attacks(offsets, strings):
            return tuple(Note(f"n{i}-{j}", round((i*spacing_ms+t)*RATE/1000), 120,
                              55, .5, f"string-{voice}") for i in range(5)
                         for j, (t, voice) in enumerate(zip(offsets, strings, strict=True)))

        notes = attacks(offsets_ms, voices)
        target = self.original.resolve(scene, attacks([0], [1]), lively)
        baseline = self.original.resolve(scene, notes, lively)
        candidate = self.grouped.resolve(scene, reversed(notes), lively)
        control, raw, grouped = [self._arrivals(room)[0] for room in (target, baseline, candidate)]

        def error(capture):
            return max(abs(a-b) for actual, expected in zip(capture.field.path_bands,
                       control.field.path_bands, strict=True) for a, b in zip(actual, expected, strict=True))

        return dict(baseline_error=error(raw), grouped_error=error(grouped), paths=len(grouped.paths),
                    grouped_absorption=round(candidate.acoustics.surface_bands[0][0], 9),
                    direct_error_frames=abs(grouped.paths[0].delay_frames - RATE/343),
                    delay_drift=max(abs(a.delay_frames-b.delay_frames)
                                    for a,b in zip(control.paths, grouped.paths, strict=True)))

    def patch_response(self, *, center_m: float, half_span_m: float, sign: int, frequencies_hz: list):
        offsets = (center_m-half_span_m, center_m+half_span_m)
        first, second, center = [a.paths[0] for a in self._arrivals(_scene((*offsets, center_m), 0))]
        distances = [hypot(1, y) for y in offsets]
        errors, improvements = [], []
        for hz in frequencies_hz:
            def wave(path):
                return path.amplitude(MicrophonePattern.OMNI)*exp(-1j*tau*hz*path.delay_frames/RATE)

            expected = sum(s*exp(-1j*tau*hz*r/343)/r for s,r in zip((1, sign), distances))
            measured = wave(first)+sign*wave(second)
            collapsed = (1+sign)*wave(center)
            error = abs(measured-expected)*distances[0]
            errors.append(error)
            improvements.append(abs(collapsed-expected)*distances[0]-error)
        return dict(worst_error=max(errors), least_improvement=min(improvements),
                    level_ratio=round(abs(measured)*distances[0], 10),
                    delay_error=max(abs(p.delay_frames-r*RATE/343)
                                    for p,r in zip((first, second), distances)))
