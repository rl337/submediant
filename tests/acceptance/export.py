"""Portable model identity and playback across fresh component boundaries."""
from dataclasses import replace
from hashlib import sha256

import numpy as np
from pyiv import get_injector

from submediant.audio_component import BlockOptions
from submediant.equipment_dsp import CompositeAudioComponent
from submediant.performance_spool import BlockGraphExecutor
from submediant.signal_spool import SignalStoreBuilder, SpoolOptions
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.instrument_candidate import InstrumentCandidate
from submediant.performance_model import Note
from submediant.physical_modeler import ModelingRequest, PhysicalModeler, PhysicalModelerConfig
from submediant.sonic_model import SonicModel, SonicNote
from submediant.struck_bar_response import EffectiveMode, StruckBarResponse
from submediant.ukulele_equipment import UkuleleDefinition
from submediant.ukulele_profile import UkuleleProfile
from submediant.ukulele_selection import UkuleleSelection, UkuleleSelectionGuard

from .catalog import ROOT


OBSERVATIONS = {
    "stiff_export": ("same_model", "same_modes", "same_audio", "same_runtime"),
    "same_slot_selection": ("slot_matches", "candidates", "requests", "profiles", "swaps", "replays",
                            "description_only", "pluck_changed"),
    "trace_request": ("same_slot", "same_request", "same_candidate", "same_profile", "same_audio"),
    "play_exports": ("peak_delta", "pcm_changed", "scale_error", "partition_error", "same_pcm", "replayed"),
}


class ExportSessions:
    def open(self):
        return get_injector(PhysicalModelerConfig()).inject(PhysicalModeler)


def waveform(component, events, frames):
    audio = component.process(events, {}, frames).outputs["out"]
    if audio.shape != (frames,) or not np.isfinite(audio).all() or not 0 < np.max(abs(audio)) <= 1:
        raise ValueError("Invalid candidate output")
    return audio.copy()


def reload_candidate(candidate):
    restored = InstrumentCandidate.parse(candidate.to_json())
    if restored != candidate:
        raise ValueError("Export changed in transit")
    return restored


def checked_blocks(blocks, size, frames):
    remaining = frames
    for outputs in blocks:
        if not remaining or any(len(x) != min(size, remaining) for x in outputs.values()):
            raise ValueError("Unexpected playback block length")
        remaining -= min(size, remaining)
        yield outputs
    if remaining:
        raise ValueError("Incomplete playback")


class ExportActions:
    def __init__(self, sessions: ExportSessions, options: SpoolOptions, guard: UkuleleSelectionGuard):
        self.guard = guard
        self.options = options
        self.sessions = sessions

    def trace_request(self, *, position: float, description: str, pitch: int, frames: int):
        modeler = self.sessions.open()
        factory = modeler.factory
        events = (Note("probe", 0, 480, pitch, .4, "string-1"),)

        def trace(profile, label):
            request = ModelingRequest("instrument", label, profile, "Effective dimensions",
                                      "none", "identity", 40)
            restored = ModelingRequest.parse(request.to_json())
            candidate, _ = modeler.run(restored)
            exported = reload_candidate(candidate)
            device = factory.create_equipment_definition(exported, "slot", "Ukulele")
            if (device.id != "slot" or restored != request or exported.request_identity != request.identity
                    or not profile == exported.model == device.body_profile):
                raise ValueError("Request or profile lost during export")
            audio = waveform(factory.create_audio_component(exported), events, frames)
            reference = UkuleleDefinition("slot", "Ukulele", level=1, profile=profile)
            if device != reference:
                raise ValueError("Unexpected native equipment settings")
            native = waveform(factory.ukulele.create(reference), events, frames)
            if not np.array_equal(audio, native):
                raise ValueError("Equipment playback differs from portable candidate")
            return device.id, request.identity, exported.identity, device.body_profile.identity, audio

        a = trace(UkuleleProfile(), "Original")
        b = trace(UkuleleProfile(pluck_fraction=position), description)
        return dict(same_slot=a[0] == b[0], same_request=a[1] == b[1], same_candidate=a[2] == b[2],
                    same_profile=a[3] == b[3], same_audio=np.array_equal(a[4], b[4]))

    def _stream(self, component, events, frames, size):
        block = BlockOptions(size)
        if isinstance(component, CompositeAudioComponent):
            device = component.component

            class ObservedStore(SignalStoreBuilder):
                def add_blocks(self, keys, blocks, frames):
                    return super().add_blocks(keys, checked_blocks(blocks, size, frames), frames)

            with ObservedStore(self.options) as writer:
                executor = BlockGraphExecutor(writer, self.options, block)
                executor.validate(component, device, events)
                outputs = executor.run(component, device, (device.id,), events, {}, frames)
                return writer[outputs["out"]].read_slice(0, frames)
        parts = component.audio_blocks(events, {}, frames, block)
        outputs = checked_blocks((part.outputs for part in parts), size, frames)
        return np.concatenate([block["out"].copy() for block in outputs])

    def play_exports(self, *, family: str, pitch: int, first: float, second: float,
                     frames: int, blocks: list, scale: float = 1.):
        factory = self.sessions.open().factory
        voice = f"bar-{pitch}" if family == "bar" else "string-1"
        events = (Note("note", 0, 480, pitch, .3, voice),)

        def export(value):
            if family == "bar":
                response = StruckBarResponse((EffectiveMode(440., value, .06),), .0002, "Local bar")
                model = SonicModel("bar", (SonicNote(pitch, response),),
                                   sha256(repr(response).encode()).hexdigest(), "Synthetic")
            else:
                model = {"ukulele": UkuleleProfile, "guitar": GuitarPhysicsModel}[family](pluck_fraction=value)
            candidate = InstrumentCandidate(family, model, sha256(repr(model).encode()).hexdigest(),
                                            factory.runtime_identity(model), "Synthetic")
            return reload_candidate(candidate)

        errors, pcm, components = [], [], []

        def create(candidate):
            component = factory.create_audio_component(candidate)
            if any(component is prior for prior in components):
                raise ValueError("Shared playback component")
            components.append(component)
            return component

        def render(candidate):
            full = waveform(create(candidate), events, frames)
            for size in blocks:
                stream = self._stream(create(candidate), events, frames, size)
                if stream.shape != full.shape or not np.isfinite(stream).all():
                    raise ValueError("Invalid partition output")
                errors.append(np.max(abs(stream-full)))
                pcm.append(np.array_equal(np.rint(stream*32767), np.rint(full*32767)))
            return full

        a, b = render(export(first)), render(export(second))
        replay = waveform(create(export(first)), events, frames)
        return dict(peak_delta=np.max(abs(b-a)),
                    pcm_changed=not np.array_equal(np.rint(a*32767), np.rint(b*32767)),
                    scale_error=np.max(abs(b-scale*a)),
                    partition_error=max(errors), same_pcm=all(pcm), replayed=np.array_equal(a, replay))

    def stiff_export(self, *, course: int, fret: int):
        path = ROOT / "examples/instruments/modeler-stiff-guitar.json"
        source = ModelingRequest.parse(path.read_text(encoding="utf-8"))
        original = replace(source.hypothesis, bridge_load=None)
        request = replace(source, hypothesis=original)
        events = (Note("probe", 0, 480, original.tuning[course-1]+fret, .4, f"string-{course}"),)
        modeler = self.sessions.open()
        candidate, _ = modeler.run(ModelingRequest.parse(request.to_json()))
        restored = reload_candidate(candidate)
        factory = self.sessions.open().factory

        def render(component):
            state = component.block_state(events, 4096)
            try:
                modes = state["entries"][0][1]
            finally:
                component.release_block_state(state)
            return modes, waveform(component, events, 4096)

        before, direct = render(modeler.factory.guitars.create(original))
        after, replay = render(factory.create_audio_component(restored))
        return dict(same_model=restored.model == original and restored.request_identity == request.identity,
                    same_runtime=restored.runtime_identity == factory.runtime_identity(original),
                    same_modes=before == after, same_audio=direct.tobytes() == replay.tobytes())

    def same_slot_selection(self, *, position: float, pitch: int, frames: int):
        base = ModelingRequest("lineage-probe", "Local provenance control", UkuleleProfile(),
                               "Effective dimensions only", "none", "identity", 40)
        requests = (base, base.derive({"hypothesis": {"profile": {"pluck_fraction": position}}}),
                    replace(base, description="Same physical assembly, distinct request"))
        events = (Note("probe", 0, 480, pitch, .4, "string-1"),)

        def digest(component):
            return sha256(waveform(component, events, frames).astype("<f8").tobytes()).hexdigest()

        def build(request):
            service = self.sessions.open()
            restored = ModelingRequest.parse(request.to_json())
            candidate, _ = service.run(restored)
            exported = reload_candidate(candidate)
            device = service.factory.create_equipment_definition(exported, "same-slot", "Test")
            if (restored != request or exported.request_identity != request.identity
                    or not device.body_profile == exported.model == request.hypothesis
                    or exported.runtime_identity != service.factory.runtime_identity(request.hypothesis)):
                raise ValueError("Selection provenance lost")
            expected = digest(service.factory.create_audio_component(exported))
            if digest(service.factory.ukulele.create(device)) != expected:
                raise ValueError("Native adapter changed the response")
            return exported, device, expected

        records = [build(r) for r in requests]
        candidates, metadata, profiles = [], [], []
        swaps = slots = replays = 0
        for request, (candidate, device, expected) in zip(requests, records, strict=True):
            pin = UkuleleSelection(request.identity, candidate.identity, request.hypothesis.identity, "same-slot")

            def accepted(r=request, c=candidate, d=device):
                return self.guard.matches(pin, r, c, d)

            for other, (c, d, _) in zip(requests, records, strict=True):
                slots += int(pin.slot == d.id)
                candidates.append(int(accepted(c=c, d=d)))
                metadata.append(int(accepted(r=other)))
                profiles.append(int(accepted(d=d)))
            for alternative in (replace(device, body="bright"), replace(device, level=.5),
                                replace(device, id="other-slot")):
                swaps += int(accepted(d=alternative))
            swaps += int(accepted(c=replace(candidate, runtime_identity=("changed",))))
            if accepted() and digest(self.sessions.open().factory.ukulele.create(device)) == expected:
                replays += 1

        return dict(slot_matches=slots, candidates="".join(map(str, candidates)),
                    requests="".join(map(str, metadata)), profiles="".join(map(str, profiles)),
                    swaps=swaps, replays=replays, description_only=records[0][2] == records[2][2],
                    pluck_changed=records[0][2] != records[1][2])
