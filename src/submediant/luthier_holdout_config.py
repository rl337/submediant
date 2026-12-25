"""Local bindings for the private R01 comparison, isolated from production."""
from .bowed_dsp import BowedInstrumentFactory, HarmonicSourceFactory, ContactNoiseFactory, BowedBodyFactory
from .bowed_performance import BowedInterpretationOptions, BowedPerformer
from .instrument_playback import CandidatePlaybackOptions
from .luthier_comparison import ComparisonOptions, LuthierComparison
from .luthier_family_config import FamilyCandidateConfig
from .luthier_holdout_study import HoldoutMeasurement
from .luthier_reference_archive import ReferenceArchiveConfig
from .luthier_reference_voices import GrooveProbe, ReferenceVoices
from .piano_equipment import PianoFactory
from .reference_energy_bands import ReferenceBandConfig


class HoldoutConfig(ReferenceArchiveConfig, FamilyCandidateConfig, ReferenceBandConfig):
    def get_candidate_playback_options(self):
        return CandidatePlaybackOptions(max_events=4096, max_strike_work=384000000, max_frames=24000*244)

    def get_reference_voices_class(self):
        return ReferenceVoices

    def get_groove_probe_class(self):
        return GrooveProbe

    def get_holdout_measurement_class(self):
        return HoldoutMeasurement

    def get_comparison_class(self):
        return LuthierComparison

    def get_piano_factory_class(self):
        return PianoFactory

    def get_bowed_factory_class(self):
        return BowedInstrumentFactory

    def configure(self):
        super().configure()
        self.configure_reference_archive()
        self.register_instance(ComparisonOptions, ComparisonOptions())
        self.register_instance(BowedInterpretationOptions, BowedInterpretationOptions())
        self.register(LuthierComparison, self.get_comparison_class(), singleton=True)
        for factory in (HarmonicSourceFactory, ContactNoiseFactory, BowedBodyFactory, BowedPerformer):
            self.register(factory, factory, singleton=True)
        self.register(PianoFactory, self.get_piano_factory_class(), singleton=True)
        self.register(BowedInstrumentFactory, self.get_bowed_factory_class(), singleton=True)
        self.register(GrooveProbe, self.get_groove_probe_class(), singleton=True)
        self.register(ReferenceVoices, self.get_reference_voices_class(), singleton=True)
        self.register(HoldoutMeasurement, self.get_holdout_measurement_class(), singleton=True)
        from .luthier_holdout_trial import FrozenObservation, HoldoutTrial
        self.register(FrozenObservation, self.get_observation_class(), singleton=True)
        self.register(HoldoutTrial, self.get_holdout_trial_class(), singleton=True)

    def get_observation_class(self):
        from .luthier_holdout_trial import FrozenObservation
        return FrozenObservation

    def get_holdout_trial_class(self):
        from .luthier_holdout_trial import HoldoutTrial
        return HoldoutTrial
