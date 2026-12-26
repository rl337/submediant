"""Prove that losing an edit fails even when every partition is reproducible."""
from dataclasses import replace
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.export import ExportSessions
from acceptance.reload import ReloadActions
from submediant.guitar_candidate import GuitarPhysicsModel
from submediant.instrument_candidate import CandidateFactory
from submediant.physical_modeler import PhysicalModeler, PhysicalModelerConfig
from submediant.struck_string_keyboard import StruckStringKeyboardProfile


class FixedSettings(CandidateFactory):
    def create_audio_component(self, candidate, *args, **kwargs):
        model = candidate.model
        if isinstance(model, GuitarPhysicsModel):
            model = replace(model, pluck_fraction=.2)
        if isinstance(model, StruckStringKeyboardProfile) and model.mechanics is not None:
            model = replace(model, mechanics=replace(model.mechanics, soundboard_mix=.2))
        return super().create_audio_component(replace(candidate, model=model), *args, **kwargs)


class FixedModeler(PhysicalModelerConfig):
    def get_candidate_factory_class(self): return FixedSettings


class FixedExports(ExportSessions):
    def open(self): return get_injector(FixedModeler()).inject(PhysicalModeler)


class FixedClosure(ReloadActions):
    def _equipment(self, device, pitch, boundary, delay, reversed_pair):
        return super()._equipment(device, pitch, boundary, 0, reversed_pair)


class FixedConfig(AcceptanceConfig):
    def get_export_sessions_class(self): return FixedExports
    def get_reload_actions_class(self): return FixedClosure


class ReloadTests(unittest.TestCase):
    def test_lost_interventions(self):
        stories = {s.id: s for s in read_stories()}
        for name in ("pluck_isolation", "board_reload", "hat_reload"):
            story = stories["taloneth_"+name]
            # Exercise just the affected step on a fresh runner.
            step = next(step for step in story.steps if step.expectations.get("change", {}).get("gt") is not None)
            with self.subTest(story=name), self.assertRaisesRegex(AssertionError, "expected change gt"):
                new_runner(FixedConfig).run(replace(story, steps=(step,)))

    def test_legacy_presets_are_measured_before_the_edit(self):
        class Contaminated(ReloadActions):
            altered = False

            def _portable(self, family, pitch, value, pickup):
                route = super()._portable(family, pitch, value, pickup)
                if family == "physical" and value != .2:
                    self.altered = True
                if self.altered and family == "cedar-recipe":
                    return (*route[:3], "changed")
                return route

        class Broken(AcceptanceConfig):
            def get_reload_actions_class(self): return Contaminated

        story = next(s for s in read_stories() if s.id == "taloneth_pluck_isolation")
        with self.assertRaisesRegex(AssertionError, "expected preserved"):
            new_runner(Broken).run(story)
