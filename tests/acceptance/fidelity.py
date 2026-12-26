"""Observe complete studio edits and replay the original machine-specific timings."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_performance import BowedNote, BowTechnique
from submediant.component_model import RATE, SignalRef, identity, require
from submediant.equipment_model import (EquipmentDefinition, FourStringCedarBassDefinition,
                                        SixStringCedarElectricDefinition, decode_device)
from submediant.equipment_studio import EquipmentStudioConfig
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.luthier_bridge import Soundboard
from submediant.luthier_compact_playback import CompactBarsConfig, ShortPlateConfig
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_strings import GuitarAssembly
from submediant.percussion_events import CymbalStrike, DrumStrike
from submediant.percussion_models import AcousticControls, KickDefinition, RideDefinition, RockDrumKitDefinition
from submediant.performance_model import MusicalPart, Note
from submediant.piano_equipment import PianoDefinition
from submediant.reference_energy_bands import ReferenceBandAnalyzer
from submediant.xylophone_equipment import XylophoneDefinition

from .playback import PlaybackSessions


REPORTS = {
    "budget": "73266fc6d5ebfe5623faeb628becfbe68901b3a4cc0aa682a714517e51ae849a",
    "fidelity": "625ae0432a889d21cabe66325e899695b361618e8d33c195cc6c1b7adc9d5905",
}


def report(name):
    raw = (Path(__file__).resolve().parents[1]/"fixtures/playback"/(name+".json")).read_bytes()
    require(sha256(raw).hexdigest() == REPORTS[name], "Changed paired playback report")
    data = json.loads(raw)
    require(identity(data["timings"]) == data["timing_sha256"], "Changed playback clocks")
    return data


def paired_times(archive, index, values, expected, repeats, budgets):
    """Check the new Linux clocks against the same four archived WAVs."""
    raw = (Path(__file__).resolve().parents[1]/"fixtures/playback/session-times.json").read_bytes()
    require(sha256(raw).hexdigest() == "2d4d9e298673e5fcfc651b0ff2afab87316c7b62b0ad8086a786a2ae8e1c5ffc",
            "Changed session measurements")
    data = json.loads(raw)
    require(data["environment"] == ["Linux", "x86_64", "3.13.18", "2.5.5", "1"], "Changed timing host")
    [row] = [r for r in data["rows"] if r["args"]["archive"] == archive and r["args"]["index"] == index]
    require(row["args"]["values"] == values and row["wav"] == [c["wav"] for c in expected]
            and row["observed"] == budgets, "Mismatched playback evidence")
    before, after = row["timings"][:2], row["timings"][2:]
    totals(before, repeats)
    return totals(after, repeats)


def totals(settings, repeats):
    require(len(settings) == 2 and all(len(row) == repeats for row in settings), "Missing repetitions")
    times = []
    for row in settings:
        for run in row:
            build, render = run["build_ns"], run["render_ns"]
            require(type(build) is int and type(render) is int and min(build, render) > 0 and
                    run.get("total_ns", build+render) == build+render, "Invalid session clock")
            times.append(build+render)
    return times


@dataclass(frozen=True)
class Capture:
    budget: int | None
    gesture: str
    definition: EquipmentDefinition
    render: str
    wav: str
    signals: dict[str, np.ndarray]


def _instrument(kind, value, count, taps, observed, decoded):
    name = ("source", "Probe")
    if decoded:
        data = dict(id=name[0], label=name[1], kind=kind)
        if kind == "rock-drum-kit":
            data.update(modelVersion="2", pieces=[dict(id="kick", label="Kick", role="kick",
                                                       controls=dict(pitch=value))])
        else:
            data[{"cello": "bodyGain", "cedar-bass": "neckTone"}[kind]] = value
        return decode_device(json.loads(json.dumps(data))), EquipmentStudioConfig

    if kind == "guitar":
        assembly = GuitarAssembly(board=Soundboard(rib_height_m=value), preview_modes=count)

        class Guitar(FamilyEquipmentConfig):
            def get_guitar_assembly(self):
                return assembly

            def get_bridge_solver_class(self):
                class Solver(super().get_bridge_solver_class()):
                    def compile(self, system):
                        observed.add(len(system.mass))
                        return super().compile(system)
                return Solver

            def get_guitar_bridge_class(self):
                class Bridge(super().get_guitar_bridge_class()):
                    def response(self, *args, **kwargs):
                        signal = super().response(*args, **kwargs)
                        taps["bridge"] = signal.copy()
                        return signal
                return Bridge

        return SixStringCedarElectricDefinition(*name), Guitar

    if kind == "body":
        cello = CelloDefinition(*name)
        modes = list(cello.profile.modes[:count])
        modes[2] = replace(modes[2], frequency=value)

        class Cello(FamilyEquipmentConfig):
            def get_bowed_body_factory_class(self):
                class Factory(super().get_bowed_body_factory_class()):
                    def create(self, definition):
                        body = super().create(definition)
                        observed.add(len(body.filters))
                        return body
                return Factory
        return replace(cello, profile=replace(cello.profile, modes=tuple(modes))), Cello

    if kind == "piano":
        piano = PianoDefinition(*name)
        profile = replace(piano.profile, partial_damping=value, partials=count or piano.profile.partials)

        class Piano(EquipmentStudioConfig):
            def get_piano_factory_class(self):
                class Factory(super().get_piano_factory_class()):
                    def create(self, definition):
                        audio = super().create(definition)
                        observed.add(audio.profile.partials)
                        return audio
                return Factory
        return replace(piano, profile=profile), Piano
    if kind == "bars":
        return XylophoneDefinition(*name, mallet=value), CompactBarsConfig if count else EquipmentStudioConfig
    if kind == "kit":
        pieces = (KickDefinition("kick", "Kick"),
                  RideDefinition("ride", "Ride", controls=AcousticControls(damping=value)))
        return RockDrumKitDefinition(*name, piece_definitions=pieces), ShortPlateConfig if count else EquipmentStudioConfig
    if kind == "cello":
        return CelloDefinition(*name, body_gain=value), EquipmentStudioConfig
    if kind == "cedar-bass":
        return FourStringCedarBassDefinition(*name, neck_tone=value), EquipmentStudioConfig
    require(kind == "rock-drum-kit", "Unknown instrument")
    kick = KickDefinition("kick", "Kick", controls=AcousticControls(pitch=value))
    return RockDrumKitDefinition(*name, piece_definitions=(kick,)), EquipmentStudioConfig


def _part(device, pitch, velocity, frames):
    attack = ("pulse", 0, frames, pitch, velocity)
    notes, events = (), ()
    if isinstance(device, RockDrumKitDefinition):
        events = (DrumStrike("first", 0, "kick", velocity),)
        if len(device.pieces) > 1:
            events += (CymbalStrike("second", 1200, "ride", velocity),)
    elif isinstance(device, CelloDefinition):
        notes = (BowedNote(*attack, "voice", bow=BowTechnique(string="string-4", pressure=.6)),)
    else:
        voice = (f"key-{pitch}" if isinstance(device, PianoDefinition) else
                 f"bar-{pitch}" if isinstance(device, XylophoneDefinition) else "string-1")
        notes = (Note(*attack, voice),)
    return MusicalPart("part", device.family, notes, events)


class StudioBench:
    """One fresh plan per invocation. Stop the clock before reading the signals."""
    def __init__(self, sessions: PlaybackSessions):
        self.sessions = sessions

    def now(self):
        return perf_counter_ns()

    def capture(self, kind, pitch, velocity, value, count, decoded):
        taps, observed = {}, set()
        start = self.now()
        device, config = _instrument(kind, value, count, taps, observed, decoded)
        part = _part(device, pitch, velocity, 4800)
        session = self.sessions.plan(config, device, part, 4800, observed)
        built = self.now()
        with session.render() as result:
            end = self.now()
            require(start < built < end, "Invalid playback clock")
            for label, source in (("device", "source"), ("master", "mix")):
                taps[label] = result.signals[SignalRef((source,), "out")].copy()
            for bits in (16, 20, 24):
                taps[f"pcm{bits}"] = np.rint(taps["master"]*((1 << (bits-1))-1))
            require(np.array_equal(result.pcm, taps["pcm16"]), "Unexpected master conversion")
            require(all(x.shape[-1] == result.frames and np.isfinite(x).all() and x.any()
                        for x in taps.values()), "Invalid playback tap")
            if kind == "guitar":
                require(taps["bridge"].shape == (6, result.frames), "Incomplete bridge observation")
            require(len(observed) <= 1, "Inconsistent preparation settings")
            notes = next(d.notes for d in session.plan.devices if d.definition.id == "source")
            row = Capture(next(iter(observed), None), identity(notes), device,
                          result.render_id, result.wav_sha256, taps)
        return row, dict(build_ns=built-start, render_ns=end-built)


def _same(a, b):
    return ((a.budget, a.gesture, a.definition, a.render, a.wav) ==
            (b.budget, b.gesture, b.definition, b.render, b.wav)
            and a.signals.keys() == b.signals.keys()
            and all(np.array_equal(signal, b.signals[k]) for k, signal in a.signals.items()))


def _errors(rows, tap):
    a, b, c, d = (r.signals[tap] for r in rows)
    require(a.shape == b.shape == c.shape == d.shape, "Mismatched tap support")
    norm = np.linalg.norm
    scale = norm(b-a)
    return (float(max(norm(c-a)/norm(a), norm(d-b)/norm(b))),
            float(norm((d-c)-(b-a))/scale) if scale else None)


OBSERVATIONS = {
    "compare_sessions": ("full", "reduced", "frames", "runs", "recorded_slow", "recorded_fast",
                         "valid_clock_pair", "same_replay", "changed_render", "full_change",
                         "preview_change", "signal_error", "edit_error", "bridge_signal",
                         "bridge_edit", "device_signal", "device_edit", "pcm20_edit", "pcm24_edit",
                         "pcm20_millipercent", "pcm24_millipercent", "floating_difference",
                         "linux_slow", "band_percent", "device_changes", "diagnostics", "quantization_loss"),
}


class FidelityActions:
    def __init__(self, bench: StudioBench, bands: ReferenceBandAnalyzer, timbre: InstrumentTimbreAnalyzer):
        self.bench, self.bands, self.timbre = bench, bands, timbre
        self.measurements = []

    def compare_sessions(self, *, archive: str, index: int, instrument: str, pitch: int,
                         velocity: float, values: list, retained: int, decode: bool):
        data = report(archive)
        source, trial = data["groups"][index], data["paired"][index]
        detailed = source["cases"]
        if archive == "budget":
            full = detailed[0]["count"]
            require((instrument, pitch, velocity) == (("guitar", 45, .45) if index == 0 else ("body", 57, .45)),
                    "Changed construction control")
            repeats = 3
        else:
            probe = source["probe"]
            full = probe["budget"]
            require((instrument, pitch, velocity) == (probe["device"], probe["pitch"], probe["velocity"]),
                    "Changed playback control")
            repeats = 2
        require(values == [c["value"] for c in detailed] == [c["value"] for c in trial["cases"]]
                and retained == trial["retained"] and (full == retained if decode else full > retained),
                "Changed edit or budget")
        baseline = totals(data["timings"][index], repeats)
        recorded = totals(trial["timings"], repeats)
        require(trial["delta_ns"] == [b-a for a, b in zip(baseline, recorded, strict=True)],
                "Unpaired timing delta")
        # Original kit runs exercised the same block size twice. Exclude those times.
        distinct = all(a["render"] != b["render"] for a, b in zip(detailed, trial["cases"], strict=True))
        valid = distinct and not decode
        linux = paired_times(archive, index, values, detailed+trial["cases"], repeats,
                             [] if decode else [full, retained])
        results, clocks = [], []
        for preview in (False, True):
            for value in values:
                samples = []
                for i in range(repeats):
                    row, elapsed = self.bench.capture(instrument, pitch, velocity, value,
                                                      retained if preview and not decode else None,
                                                      preview and decode)
                    if i:
                        require(_same(first, row), "Nonrepeatable studio session")
                    else:
                        first = row
                    samples.append(elapsed)
                results.append(first)
                clocks.append(samples)
        self.measurements.append(dict(instrument=instrument, pitch=pitch, velocity=velocity,
                                      values=values, timings=clocks, wav=[r.wav for r in results]))
        a, b, c, d = results
        require(all(r.gesture == a.gesture for r in results), "Resolved gestures changed")
        if not decode:
            require(a.budget == b.budget == full and c.budget == d.budget == retained,
                    "Unobserved reduction")
            require(a.render != c.render and b.render != d.render, "Unchanged reduction identity")
        require(all(len(r.signals["pcm16"]) == detailed[0]["frames"] for r in results),
                "Incomplete playback support")
        errors = {tap: _errors(results, tap) for tap in a.signals}
        self.measurements[-1]["errors"] = errors
        diagnostics = []
        if archive == "budget":
            for r in results:
                detail = self.timbre.analyze(r.signals["pcm16"]/32768, sample_rate=RATE,
                                            fundamental_hz=440*2**((pitch-69)/12),
                                            partial_ratios=(1, 2, 3, 4), anchor_source="Nominal score pitch").report()
                require(detail["frames"] == detailed[0]["frames"], "Incomplete timbre analysis")
                diagnostics.append(detail)
        bands = []
        for x, y in ((a, c), (b, d)):
            comparison = self.bands.compare_samples(x.signals["pcm16"]/32768, y.signals["pcm16"]/32768,
                                                    sample_rate=RATE)
            require(comparison["status"] == "ok", "Missing energy bands")
            bands.extend(item["staticMagnitudeErrorPercent"] for item in comparison["bands"]
                         if item["staticMagnitudeErrorPercent"] is not None)
        require(bands and np.isfinite(bands).all(), "Invalid band measurement")

        self.measurements[-1].update(timbre=diagnostics, band_errors_percent=bands)

        def changes(left, right, tap):
            return int(np.count_nonzero(left.signals[tap] != right.signals[tap]))

        signal, edit = errors["pcm16"]
        result = dict(full=full, reduced=retained, runs=sum(map(len, clocks)), valid_clock_pair=valid,
                      frames=len(a.signals["pcm16"]), changed_render=a.render != b.render and c.render != d.render,
                      full_change=changes(a, b, "pcm16"), preview_change=changes(c, d, "pcm16"),
                      same_replay=_same(a, c) and _same(b, d),
                      signal_error=signal, edit_error="unobservable" if edit is None else edit,
                      band_percent=max(bands), diagnostics=len(diagnostics),
                      device_changes=changes(a, b, "device"))
        if not decode:
            result["linux_slow"] = sum(t > 2_000_000_000 for t in linux)
        if valid:
            result.update(recorded_slow=sum(t > 2_000_000_000 for t in recorded),
                          recorded_fast=sum(t < 1_000_000_000 for t in recorded))
        for tap in ("device", "bridge", "pcm20", "pcm24"):
            if tap in errors:
                whole, delta = errors[tap]
                if tap in ("device", "bridge"):
                    result[tap+"_signal"] = whole
                result[tap+"_edit"] = delta if delta is not None else "unobservable"
        result["floating_difference"] = errors["device"][1] is not None and errors["device"][1] > 0
        for tap in ("pcm20", "pcm24"):
            if errors[tap][1] is not None:
                result[tap+"_millipercent"] = round(100000*errors[tap][1])
        if edit is not None and errors["device"][1] is not None:
            result["quantization_loss"] = edit > errors["device"][1]
        return result
