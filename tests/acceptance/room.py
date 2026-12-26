"""Measure selected room treatments and free-field paths independently of playback."""
from cmath import exp
from dataclasses import replace
from math import sqrt, tau

import numpy as np

from submediant.component_model import RATE, require
from submediant.equipment_model import Endpoint
from submediant.luthier_equipment import PerformanceRoom
from submediant.luthier_room import GroupedRoom
from submediant.microphone_model import MicrophoneArrival, MicrophoneDefinition, MicrophonePattern
from submediant.performance_model import Note
from submediant.room_acoustics import RoomAcoustics
from submediant.room_capture import (MicrophonePosition, Point3, RoomCaptureCompiler, RoomScene,
                                     RoomSurface, ShoeboxRoom, SourcePosition)
from submediant.room_field_dsp import RoomFieldArrivalAudio


OBSERVATIONS = {
    "early_capture": ("error", "baseline_basis_points", "reduced", "delay", "directional", "distinct"),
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

    def patch_response(self, *, center_m: float, half_span_m: float, sign: int, frequencies_hz: list,
                       velocity_m_s: float = 0.):
        offsets = (center_m-half_span_m, center_m+half_span_m)
        beta = velocity_m_s/343
        def radius(y):
            return (sqrt(1-beta**2+y*y)-beta*y)/(1-beta**2)

        distances = [radius(y) for y in offsets]
        # Freeze the collapsed control at the analytical emission point.
        scene = _scene((*offsets, center_m-beta*radius(center_m)), 0)
        mic = scene.microphones[0].position
        velocity = Point3(0, velocity_m_s, 0)
        moving = tuple(replace(s, position=self.compiler.emission_position(s.position, mic, velocity))
                       for s in scene.sources[:2])
        paths = self._arrivals(replace(scene, sources=moving+scene.sources[2:]))
        first, second, center = [a.paths[0] for a in paths]
        errors, improvements = [], []
        for hz in frequencies_hz:
            def wave(path):
                return path.amplitude(MicrophonePattern.OMNI)*exp(-1j*tau*hz*path.delay_frames/RATE)

            expected = sum(s*exp(-1j*tau*hz*r/343)/r for s,r in zip((1, sign), distances))
            measured = wave(first)+sign*wave(second)
            r = radius(center_m)
            require(abs(wave(center)-exp(-1j*tau*hz*r/343)/r) < 1e-10, "Wrong center path")
            collapsed = (1+sign)*wave(center)
            error = abs(measured-expected)*distances[0]
            errors.append(error)
            improvements.append(abs(collapsed-expected)*distances[0]-error)
        return dict(worst_error=np.max(errors), least_improvement=np.min(improvements),
                    level_ratio=round(abs(measured)*distances[0], 10),
                    delay_error=max(abs(p.delay_frames-r*RATE/343)
                                    for p,r in zip((first, second), distances)))

    def early_capture(self, *, spacing_ms: int, offsets_ms: list):
        endpoint = Endpoint("probe", "out")
        source = SourcePosition(endpoint, Point3(2, 3, 2), Point3(1, 0, 0), (.2, .5, .8))
        poses = tuple(MicrophonePosition(name, Point3(3, 3, 2), Point3(sign, 0, 0))
                      for name, sign in (("front", -1), ("rear", 1)))
        mics = tuple(MicrophoneDefinition(p.id, p.id, arrivals=(MicrophoneArrival("feed", endpoint, 1, 0),))
                     for p in poses)
        dry = RoomAcoustics(((.65, .7, .8),)*6, (.1,)*6, 0., (0.,)*3, .1, 0.)
        lively = replace(dry, surface_bands=((.18, .14, .1),)*6)
        box = ShoeboxRoom(Point3(8, 12, 6), (RoomSurface("Boundary", .2),)*6)
        scene = RoomScene("studio", box, (source,), poses, 1, "Opposing cardioids", dry)
        impulse = np.zeros(960)
        impulse[0] = 1.

        def capture(selector, spacing, offsets):
            notes = tuple(Note(f"n{i}-{j}", round((i*spacing+t)*RATE/1000), 120, 55, .5, f"string-{j+1}")
                          for i in range(5) for j, t in enumerate(offsets))
            selected = selector.resolve(scene, notes, lively)
            fields, paths, delays = [], [], []
            for mic in self.compiler.compile_microphones(mics, selected):
                arrival = mic.arrivals[0]
                samples = impulse.copy()
                audio = RoomFieldArrivalAudio(arrival, mic.pattern)
                fields.append(audio.process((), {"in": samples}, len(samples)).outputs["out"])
                require(samples.tobytes() == impulse.tobytes(), "Changed dry impulse")
                paths.append((mic.id, tuple(p.angle_degrees for p in arrival.paths),
                              arrival.field.path_bands[0]))
                delays.extend(p.delay_frames for p in arrival.paths)
            data = np.asarray(fields)
            require(data.shape == (2, 960) and np.isfinite(data).all() and np.linalg.norm(data) > 0
                    and len(delays) == 14, "Invalid early capture")
            return data, paths, np.array(delays)

        target, paths, delays = capture(self.original, spacing_ms, [0])
        before = capture(self.original, spacing_ms, offsets_ms)[0]
        after, direction, arrival = capture(self.grouped, spacing_ms, offsets_ms)
        baseline = np.linalg.norm(before-target)/np.linalg.norm(target)
        error = np.linalg.norm(after-target)/np.linalg.norm(target)
        return dict(error=error, baseline_basis_points=round(baseline*10000),
                    reduced=bool(error <= .1*baseline), delay=np.max(abs(delays-arrival)),
                    directional=paths == direction,
                    distinct=not np.array_equal(capture(self.grouped, 100, [0])[0],
                                                capture(self.grouped, 1000, [0, 12, 28])[0]))
