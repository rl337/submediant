"""A matching slot or candidate metadata alone cannot establish successful replay."""
from dataclasses import replace
import unittest

from pyiv import get_injector

from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig, new_runner
from acceptance.export import ExportSessions
from submediant.instrument_candidate import CandidateFactory
from submediant.physical_modeler import PhysicalModeler, PhysicalModelerConfig
from submediant.ukulele_selection import UkuleleSelectionGuard


class SelectionTests(unittest.TestCase):
    def test_slot_only_guard_is_rejected(self):
        class SlotOnly(UkuleleSelectionGuard):
            def matches(self, selection, request, candidate, equipment):
                return selection.slot == equipment.id

        class Broken(AcceptanceConfig):
            def get_ukulele_selection_guard_class(self): return SlotOnly

        stage = next(s for s in read_stories() if s.id == "taloneth_ukulele_selection")
        with self.assertRaisesRegex(AssertionError, "candidates"):
            new_runner(Broken).run(stage)

    def test_changed_playback_after_correct_snapshot_is_detected(self):
        class WrongPick(CandidateFactory):
            def create_audio_component(self, candidate, **options):
                altered = replace(candidate.model, pluck_fraction=.125)
                return super().create_audio_component(replace(candidate, model=altered), **options)

        class WrongPlayback(PhysicalModelerConfig):
            def get_candidate_factory_class(self): return WrongPick

        class Sessions(ExportSessions):
            def open(self): return get_injector(WrongPlayback()).inject(PhysicalModeler)

        class Broken(AcceptanceConfig):
            def get_export_sessions_class(self): return Sessions

        stage = next(s for s in read_stories() if s.id == "taloneth_course_export")
        with self.assertRaisesRegex(AssertionError, "same_modes"):
            new_runner(Broken).run(stage)
