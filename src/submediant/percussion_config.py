"""Service-owned acoustic preparation options and constructor injection."""
from pyiv import Config
from .percussion_preparation import AcousticPreparation,PreparationOptions
from .percussion_acoustics import AcousticVoiceFactory
from .percussion_factory import PercussionKitFactory


class PercussionConfig(Config):
    def get_percussion_factory_class(self): return PercussionKitFactory
    def get_acoustic_voice_factory_class(self): return AcousticVoiceFactory
    def get_acoustic_preparation_class(self): return AcousticPreparation
    def get_preparation_options(self): return PreparationOptions()
    def configure(self):
        super().configure()
        self.register_instance(PreparationOptions,self.get_preparation_options())
        for base,concrete in ((AcousticPreparation,self.get_acoustic_preparation_class()),(AcousticVoiceFactory,self.get_acoustic_voice_factory_class()),(PercussionKitFactory,self.get_percussion_factory_class())):
            self.register(base,concrete,singleton=True)
