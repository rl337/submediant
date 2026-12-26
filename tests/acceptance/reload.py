"""Replay portable instruments and legacy equipment across complete stream boundaries."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from submediant.cedar_native import PhysicalCedarFactory
from submediant.component_model import InstrumentFamily, require
from submediant.equipment_binding_resolution import resolve_equipment
from submediant.equipment_dsp import DrumKitFactory, GuitarFactory
from submediant.equipment_model import decode_device
from submediant.guitar_candidate import CedarGuitarModel, GuitarPhysicsModel
from submediant.instrument_candidate import InstrumentCandidate
from submediant.parameter_bindings import ParameterResolver
from submediant.percussion_events import CymbalStrike, HatPosition, HatState
from submediant.percussion_factory import PercussionKitFactory
from submediant.performance_model import MusicalPart, Note
from submediant.sonic_model import SonicModel, SonicNote
from submediant.struck_bar_response import EffectiveMode, StruckBarResponse
from submediant.struck_string_keyboard import (KeyboardMechanics, KeyboardRegister, PianoAction,
                                                 SoundboardMode, piano_profile)
from submediant.ukulele_profile import UkuleleProfile

from .export import ExportActions, reload_candidate, waveform


OBSERVATIONS = {
    "compare_reload": ("change", "scale_error", "same_snapshot", "same_streams", "replay",
                       "prefix", "order", "frames", "component", "partition_error", "pcm",
                       "strict", "released", "preserved"),
    "snapshot_playback": ("controls",),
    "audit_streams": ("cases", "interventions", "preserved", "failures", "cleanup", "refined"),
}


def _digest(samples):
    return sha256(samples.astype("<f8").tobytes()).hexdigest()


def _board(mix):
    mechanics = KeyboardMechanics(
        (KeyboardRegister(21, 0., 1., 1., .12), KeyboardRegister(108, 0., 2., .5, .1)),
        .0007, .22, 2.4, .065, 91, (SoundboardMode(240., .04, .8),), mix, .004, .065)
    return replace(piano_profile(), mechanics=mechanics)


def _bar(mass, pickup):
    response = StruckBarResponse((EffectiveMode(440., pickup/mass, .06),), .0002, "Local bar control")
    return SonicModel("bar", (SonicNote(69, response),), sha256(repr(response).encode()).hexdigest(),
                      "Synthetic")


@dataclass(frozen=True)
class Playback:
    snapshot: str
    component: str
    order: str
    streams: tuple[str, ...]
    error: float
    pcm: bool
    released: bool


class ReloadActions:
    def __init__(self, exports: ExportActions, strings: GuitarFactory, cedar: PhysicalCedarFactory,
                 pocket: DrumKitFactory, rock: PercussionKitFactory, resolver: ParameterResolver):
        self.exports, self.strings, self.cedar = exports, strings, cedar
        self.pocket, self.rock, self.resolver = pocket, rock, resolver
        self.controls = {}

    def snapshot_playback(self, *, controls: list):
        require(not self.controls, "Controls already recorded")
        for control in controls:
            name = control["family"]
            require(name not in self.controls, "Duplicate playback control")
            self.compare_reload(**control, remember=True)
        return dict(controls=len(self.controls))

    def _portable(self, family, pitch, value, pickup):
        voice = "string-1"
        if family == "physical":
            model = GuitarPhysicsModel(pluck_fraction=value)
        elif family == "ukulele":
            model = UkuleleProfile(pluck_fraction=value)
        elif family == "cedar-recipe":
            model = CedarGuitarModel.seed()
        elif family == "bar":
            model, voice = _bar(value, pickup), "bar-69"
        elif family in ("keyboard", "basic", "pedals"):
            model, voice = _board(value), "key-60"
            if family == "basic":
                model = piano_profile()
            elif family == "pedals":
                model = replace(model, action=PianoAction())
        else:
            raise ValueError("Unknown portable instrument")

        factory = self.exports.sessions.open().factory
        candidate = reload_candidate(InstrumentCandidate(
            family, model, sha256(repr(model).encode()).hexdigest(), factory.runtime_identity(model), "Synthetic"))

        def create():
            return factory.create_audio_component(candidate)

        frames = 480+create().tail_frames(pitch) if voice == "key-60" else 5000
        return create, (Note("n", 0, 480, pitch, .3, voice),), frames, candidate.identity

    def _equipment(self, device, pitch, boundary, delay, reversed_pair):
        raw = json.dumps(dict(id="probe", label="Probe", **device), sort_keys=True)
        definition = resolve_equipment(decode_device(json.loads(raw)), self.resolver)
        if pitch:
            factory = self.cedar if device["kind"] == "cedar-electric-guitar" else self.strings
            events = (Note("n", 0, 480, pitch, .3, "string-1"),)
            frames = 480+definition.tail_frames
        elif device["kind"] == "pocket-drum-kit":
            factory = self.pocket
            events = tuple(Note(f"n{i}", 200*i, 120, v.note.as_int(), .3, v.id)
                           for i, v in enumerate(definition.voices))
            frames = events[-1].end_frame+definition.tail_frames
        else:
            factory = self.rock
            opening = HatPosition("open", 0, "hi-hat", HatState.OPEN)
            first = CymbalStrike("first", 0, "hi-hat", .3)
            closing = HatPosition("close", boundary+delay, "hi-hat", HatState.CLOSED)
            second = CymbalStrike("second", boundary, "hi-hat", .3)
            pair = (second, closing) if reversed_pair else (closing, second)
            events = MusicalPart("kit", InstrumentFamily.PERCUSSION, (), (opening, first, *pair)).events
            definition.validate_events(events)
            hat = next(p for p in definition.pieces if p.id == "hi-hat")
            frames = boundary+1+hat.tail_frames
        return lambda: factory.create(definition), events, frames, sha256(raw.encode()).hexdigest()

    def compare_reload(self, *, family: str, pitch: int, blocks: list, first: float = .2,
                       second: float = .2, pickup: float = .2, device=None, delay: int = 0,
                       reverse: bool = False, remember: bool = False):
        require(blocks == [1021, 509], "Expected both playback partitions")
        instances = []

        def render(changed):
            if device:
                route = self._equipment(device, pitch, blocks[0], delay if changed else 0, reverse and changed)
            else:
                route = self._portable(family, pitch, second if changed else first, pickup if changed else .2)
            create, events, frames, snapshot = route

            def fresh():
                audio = create()
                require(all(audio is not prior for prior in instances), "Reused component")
                instances.append(audio)
                return audio

            component = fresh()
            whole = waveform(component, events, frames)
            streams = [_digest(whole)]
            peak, pcm = 0., True
            for size in blocks:
                part = self.exports._stream(fresh(), events, frames, size)
                require(part.shape == whole.shape and np.isfinite(part).all() and part.any(), "Invalid stream")
                streams.append(_digest(part))
                peak = max(peak, float(np.max(abs(part-whole))))
                pcm &= np.array_equal(np.rint(whole*32767), np.rint(part*32767))
            released = False
            if family in ("keyboard", "basic", "pedals"):
                state = component.block_state(events, frames)
                require(bool(state), "Empty initial keyboard state")
                component.release_block_state(state)
                released = not state
            ids = ",".join(e.id for e in events)
            return Playback(snapshot, type(component).__name__, ids, tuple(streams), peak, pcm, released), whole

        base, original = render(False)
        if remember:
            require(family not in self.controls, "Control already recorded")
            self.controls[family] = base
            return dict(preserved=True)
        edit, changed = render(True)
        replay, _ = render(False)
        require(base.component == edit.component and original.shape == changed.shape, "Unpaired components")
        observations = (base, edit, replay)
        return dict(change=np.max(abs(changed-original)), scale_error=np.max(abs(changed-.5*original)),
                    same_snapshot=base.snapshot == edit.snapshot, same_streams=base.streams == edit.streams,
                    preserved=base == self.controls.get(family),
                    replay=base == replay, frames=len(original), component=edit.component, order=edit.order,
                    prefix=np.array_equal(original[:blocks[0]], changed[:blocks[0]]),
                    partition_error=max(row.error for row in observations), pcm=all(row.pcm for row in observations),
                    strict=all(row.streams[0] == row.streams[1] for row in observations),
                    released=all(row.released for row in observations))

    def audit_streams(self):
        def read(name, expected):
            raw = (Path(__file__).resolve().parents[1]/"fixtures/playback"/(name+".json")).read_bytes()
            require(sha256(raw).hexdigest() == expected, "Changed historical playback observations")
            report = json.loads(raw)
            require(report["fresh_replay"], "Historical snapshot drift")
            return report["cases"]+[p["after"] for p in report["paired"]]

        old = read("strict", "067a8c52d70973f20264149ade92439f71d287481bd8f991dc18ec827003ee8f")
        new = read("refined", "0185cda743c1ea0642beac2d048d889f35011873bb67a0077ed3f9c045c1b355")
        failures, preserved, cleanup, refined = set(), 0, 0, 0
        for before, after in zip(old, new, strict=True):
            require(all(before[k] == after[k] for k in ("name", "identity", "events", "frames")),
                    "Unpaired historical playback")
            large, small = after["partitions"]
            require([large["size"], small["size"]] == [1021, 509], "Missing partition")
            if before["whole"] != before["blocks"] or before["release_error"]:
                failures.add(before["name"])
            if before["release_error"]:
                require(before["name"] == "keyboard", "Unexpected cleanup failure")
                cleanup += 1
            preserved += before["whole"] == after["whole"] and before["blocks"] == large["digest"]
            refined += all(p["maximum_error"] <= 1e-12 and p["same_pcm16"] for p in (large, small))
        return dict(cases=len({r["name"] for r in old}), interventions=len(old)-len({r["name"] for r in old}),
                    preserved=preserved, failures=",".join(sorted(failures)), cleanup=cleanup, refined=refined)
