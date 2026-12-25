"""Composition root for dry reference voices. Sessions own all rendering state."""
from .bowed_dsp import BowedInstrumentFactory, HarmonicSourceFactory, ContactNoiseFactory, BowedBodyFactory
from .bowed_performance import BowedInterpretationOptions, BowedPerformer
from .instrument_playback import CandidatePlaybackOptions
from .luthier_family_config import FamilyCandidateConfig
from .luthier_reference_voices import GrooveProbe, ReferenceVoices
from .piano_equipment import PianoFactory


class ReferenceVoiceConfig(FamilyCandidateConfig):
    def get_candidate_playback_options(self):
        return CandidatePlaybackOptions(max_events=4096, max_strike_work=384000000, max_frames=24000*244)

    def get_reference_voices_class(self): return ReferenceVoices
    def get_groove_probe_class(self): return GrooveProbe
    def get_piano_factory_class(self): return PianoFactory
    def get_bowed_factory_class(self): return BowedInstrumentFactory
    def get_bowed_harmonic_factory_class(self): return HarmonicSourceFactory
    def get_bowed_contact_factory_class(self): return ContactNoiseFactory
    def get_bowed_body_factory_class(self): return BowedBodyFactory
    def get_bowed_performer_class(self): return BowedPerformer
    def get_bowed_interpretation_options(self): return BowedInterpretationOptions()

    def configure(self):
        super().configure()
        self.register_instance(BowedInterpretationOptions, self.get_bowed_interpretation_options())
        self.register(HarmonicSourceFactory, self.get_bowed_harmonic_factory_class(), singleton=True)
        self.register(ContactNoiseFactory, self.get_bowed_contact_factory_class(), singleton=True)
        self.register(BowedBodyFactory, self.get_bowed_body_factory_class(), singleton=True)
        self.register(BowedPerformer, self.get_bowed_performer_class(), singleton=True)
        self.register(PianoFactory, self.get_piano_factory_class(), singleton=True)
        self.register(BowedInstrumentFactory, self.get_bowed_factory_class(), singleton=True)
        self.register(GrooveProbe, self.get_groove_probe_class(), singleton=True)
        self.register(ReferenceVoices, self.get_reference_voices_class(), singleton=True)
