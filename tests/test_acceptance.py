"""Harness regressions, independent of the historical archive integrity test."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from acceptance.catalog import GUIDE, Step, guide, read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.playback import PlaybackActions, PlaybackSessions
from acceptance.runner import matches
from submediant.equipment_studio import EquipmentStudioConfig


class AcceptanceTests(unittest.TestCase):
    def test_generated_guide_and_real_operations(self):
        stories = read_stories()
        self.assertEqual(GUIDE.read_text(encoding="utf-8"), guide(stories))
        runner = new_runner()
        for story in stories:
            with self.subTest(story=story.id):
                for step in story.steps:
                    runner.operation(step)

    def test_invalid_stages_do_not_disappear(self):
        row = json.loads(read_stories()[0].path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "suite"
            folder.mkdir()
            path = folder / "stage.json"
            for changes in ({"steps": []}, {"persona": "missing"}, {"archive": "missing"},
                            {"implementation": " "}, {"control": " "}, {"sources": []},
                            {"sources": ["src/submediant/missing.py"]},
                            {"sources": ["src/submediant/../../tests/test_acceptance.py"]},
                            {"sources": row["sources"] * 2}, {"steps": [dict(row["steps"][0], expect={})]},
                            {"steps": [dict(row["steps"][0], expect={"x": {"approx": 0}})]}):
                with self.subTest(changes=changes):
                    path.write_text(json.dumps(row | changes), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        read_stories(Path(tmp))
            path.write_text(json.dumps(row), encoding="utf-8")
            (folder / "again.json").write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate story ID"):
                read_stories(Path(tmp))

    def test_misplaced_stage_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "loose.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "suite"):
                read_stories(folder)

    def test_unknown_observation_fails_before_render(self):
        story = next(s for s in read_stories() if s.id == "taloneth_ride_blocks")
        wrong = replace(story.steps[-1], expectations={"missing_metric": {"eq": 1}})
        with patch.object(PlaybackSessions, "render") as render:
            with self.assertRaisesRegex(ValueError, "unknown observation"):
                new_runner().run(replace(story, steps=(story.steps[0], wrong)))
            render.assert_not_called()

    def test_declared_but_missing_observation_fails(self):
        story = next(s for s in read_stories() if s.id == "taloneth_ride_blocks")
        with patch.object(PlaybackActions, "compare_plate", autospec=True, return_value={}):
            with self.assertRaisesRegex(AssertionError, "observed '<missing>'"):
                new_runner().run(story)

    def test_fail_closed(self):
        runner = new_runner()
        with self.assertRaises(ValueError):
            runner.operation(Step("__init__", {}, {"x": {"eq": 0}}))
        for value, op, expected in [(1, "eq", True), (True, "gte", 1),
                                    (float("nan"), "eq", 0), (float("inf"), "gt", 1)]:
            self.assertFalse(matches(value, op, expected))

    def test_ignored_override_fails_with_identical_audio(self):
        class DefaultOnly(PlaybackSessions):
            def render(self, config, instrument, part, frames):
                return super().render(EquipmentStudioConfig, instrument, part, frames)

        class Control(AcceptanceConfig):
            def get_playback_sessions_class(self): return DefaultOnly

        story = next(s for s in read_stories() if s.id == "taloneth_ride_blocks")
        with self.assertRaisesRegex(AssertionError, "candidate_block_frames|distinct_renders"):
            new_runner(Control).run(replace(story, steps=story.steps[:1]))

    def test_new_claim_has_one_current_owner_without_claiming_migration(self):
        sample = next(s for s in read_stories() if s.archive)
        row = json.loads(sample.path.read_text(encoding="utf-8"))
        row["requirement"] = "LUT-11"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "suite"
            folder.mkdir()
            path = folder / "stage.json"
            path.write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exactly one"):
                read_stories(Path(tmp))
            row.pop("archive")
            path.write_text(json.dumps(row), encoding="utf-8")
            [stage] = read_stories(Path(tmp))
            self.assertIsNone(stage.archive)
            rendered = guide([replace(stage, path=sample.path)])
            self.assertIn("New claims account for 1 stage. Historical comparisons account for 0 stages from 0 of", rendered)
            self.assertIn("luthier.md#lut-11--native-family-integration-and-attribution", rendered)
            row["requirement"] = "LUT-99999"
            path.write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown persona, archive or requirement"):
                read_stories(Path(tmp))

    def test_full_model_cannot_pass_as_reduced_preview(self):
        from submediant.luthier_bridge import BridgeSolver

        class Unlimited(BridgeSolver):
            def basis(self, system, centers_hz, count):
                if len(centers_hz) > 1:
                    count = len(system.mass)
                return super().basis(system, centers_hz, count)

        class Control(AcceptanceConfig):
            def get_bridge_solver_class(self): return Unlimited

        story = next(s for s in read_stories() if s.id == "taloneth_shared_preview")
        with self.assertRaisesRegex(AssertionError, "reduced dimension"):
            new_runner(Control).run(story)

    def test_kick_cannot_mask_a_missing_ride(self):
        import numpy as np
        from acceptance.playback import Playback
        from submediant.luthier_compact_playback import ShortPlateConfig

        class KickOnly(PlaybackSessions):
            def render(self, config, instrument, part, frames):
                budget = 1024 if config is ShortPlateConfig else 2048
                return Playback(budget, config.__name__, np.ones(frames))

        class Control(AcceptanceConfig):
            def get_playback_sessions_class(self): return KickOnly

        story = next(s for s in read_stories() if s.id == "taloneth_ride_blocks")
        with self.assertRaisesRegex(AssertionError, "ride_contributes"):
            new_runner(Control).run(story)

    def test_adverse_controls_catch_plausible_substitutions(self):
        import numpy as np
        from acceptance.hammer import HammerSessions
        from acceptance.reference import ReferenceSessions
        from submediant.luthier_equipment import PerformanceRoom
        from submediant.wind_acoustics import BoreSolver

        class IgnoreLead(BoreSolver):
            def impedance(self, sections, hz, load_pa_s_m3):
                return super().impedance(sections[-1:], hz, load_pa_s_m3)

        class WindowedOnly(HammerSessions):
            def resolve(self, factor, lowpass, equiripple):
                return super().resolve(factor, lowpass, False)

        class CountCalls:
            calls = 0

            def pluck(self, **kwargs):
                self.calls += 1
                return np.full(24000, float(self.calls))

        class OrderOnly(ReferenceSessions):
            def open(self): return CountCalls()

        class Control(AcceptanceConfig):
            def get_grouped_room_class(self): return PerformanceRoom
            def get_bore_solver_class(self): return IgnoreLead
            def get_hammer_sessions_class(self): return WindowedOnly
            def get_reference_sessions_class(self): return OrderOnly

        stories = {s.id: s for s in read_stories()}
        for key, metric in (("taloneth_contact_tail", "windowed_difference"),
                            ("taloneth_dry_unison", "repeatable"),
                            ("taloneth_air_area_step", "reflection_error"),
                            ("pete_attack_boundary", "grouped_absorption")):
            with self.subTest(story=key), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Control).run(stories[key])

    def test_ignored_pluck_edits_fail_before_and_after_export(self):
        from pyiv import get_injector
        from acceptance.export import ExportSessions
        from submediant.guitar_candidate import GuitarPhysicsCompiler
        from submediant.physical_modeler import PhysicalModeler, PhysicalModelerConfig

        class FixedPick(GuitarPhysicsCompiler):
            def modes(self, model, pitch):
                return super().modes(replace(model, pluck_fraction=.125), pitch)

            def string_modes(self, model, *args, **kwargs):
                return super().string_modes(replace(model, pluck_fraction=.125), *args, **kwargs)

        class FixedModeler(PhysicalModelerConfig):
            def get_guitar_physics_compiler_class(self): return FixedPick

        class FixedExports(ExportSessions):
            def open(self): return get_injector(FixedModeler()).inject(PhysicalModeler)

        class Control(AcceptanceConfig):
            def get_export_sessions_class(self): return FixedExports
            def get_guitar_physics_compiler_class(self): return FixedPick

        stories = {s.id: s for s in read_stories()}
        for key, metric in (("taloneth_moving_pick", "magnitude"), ("taloneth_guitar_export", "pcm_changed")):
            with self.subTest(story=key), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Control).run(stories[key])

    def test_ignored_block_sizes_cannot_pass_on_stream_length_alone(self):
        from acceptance.export import checked_blocks

        for sizes in ((5000,), (1021,) * 4, (1021,) * 4 + (915, 1)):
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                list(checked_blocks(({"out": range(n)} for n in sizes), 1021, 5000))

    def test_spatial_controls_reject_point_strikes_and_clocked_triggers(self):
        from submediant.luthier_acoustic_models import MembraneProjection, SurfaceTravel

        class PointOnly(MembraneProjection):
            def project(self, *, radius, **kwargs):
                return super().project(radius=0., **kwargs)

        class Clocked(SurfaceTravel):
            def crossings(self, mark, start_um, end_um):
                return super().crossings(mark, start_um, start_um+1)

        class Control(AcceptanceConfig):
            def get_membrane_projection_class(self): return PointOnly
            def get_surface_travel_class(self): return Clocked

        stories = {s.id: s for s in read_stories()}
        for key, metric in (("taloneth_drum_patch", "signed_error"), ("taloneth_surface_marks", "events")):
            with self.subTest(story=key), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Control).run(stories[key])

    def test_signed_jet_and_recording_controls(self):
        from hashlib import sha256
        from submediant.physical_modeler import CorpusReader
        from submediant.wind_acoustics import JetQuadrature

        class Magnitudes(JetQuadrature):
            def measure(self, *args):
                result = super().measure(*args)
                return replace(result, cosine_m_s=abs(result.cosine_m_s), sine_m_s=abs(result.sine_m_s))

        class Repin(CorpusReader):
            def read(self, entry, root, frames):
                digest = sha256((Path(root)/entry.path).read_bytes()).hexdigest()
                return super().read(replace(entry, sha256=digest), root, frames)

        class Control(AcceptanceConfig):
            def get_jet_quadrature_class(self): return Magnitudes
            def get_corpus_reader_class(self): return Repin

        stories = {s.id: s for s in read_stories()}
        for key, metric in (("taloneth_jet_features", "direction_error"), ("fangore_capture_identity", "outcome")):
            with self.subTest(story=key), self.assertRaisesRegex(AssertionError, metric):
                new_runner(Control).run(stories[key])

    def test_migration_checklist_tracks_every_represented_archive_once(self):
        import re
        from acceptance.catalog import ROOT, archive_entries

        stories = read_stories()
        entries = archive_entries()
        checklist = GUIDE.with_name("luthier2-partial-migrations.md").read_text(encoding="utf-8")
        section = None
        seen = []
        for line in checklist.splitlines():
            if line.startswith("## "):
                section = line[3:]
            if not line.startswith("- ["):
                continue
            self.assertIn(section, ("Partial", "Awaiting scope review", "Reviewed"))
            match = re.match(r"^- \[([ x])\] `(\w+)` · ", line)
            self.assertIsNotNone(match, line)
            state, key = match.groups()
            self.assertEqual(state == "x", section == "Reviewed", key)
            seen.append(key)
            title, protocol = entries[key]
            self.assertIn(f"[{title}]({protocol})", line)
            links = [f"[{s.id}](../../{s.path.relative_to(ROOT).as_posix()})"
                     for s in stories if s.archive == key]
            self.assertTrue(all(link in line for link in links), key)
            if section != "Awaiting scope review":
                self.assertIn(") — ", line, key)
        self.assertEqual(set(entries), {s.archive for s in stories if s.archive})
        self.assertCountEqual(seen, list(entries))
