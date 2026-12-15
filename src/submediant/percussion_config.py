"""Service-owned acoustic preparation options and constructor injection."""
from pyiv import Config
from .percussion_preparation import AcousticPreparation,PreparationOptions
from .percussion_acoustics import AcousticVoiceFactory
from .percussion_factory import PercussionKitFactory


class PercussionConfig(Config):
    """Compose service-owned acoustic preparation options and constructor injection.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_percussion_factory_class()``: ``PercussionKitFactory``.
        * ``get_acoustic_voice_factory_class()``: ``AcousticVoiceFactory``.
        * ``get_acoustic_preparation_class()``: ``AcousticPreparation``.
        * ``get_preparation_options()``: ``PreparationOptions()``.

    Examples:
        >>> config = PercussionConfig()
        >>> type(config.get_preparation_options()).__name__
        'PreparationOptions'"""
    def get_percussion_factory_class(self): return PercussionKitFactory
    def get_acoustic_voice_factory_class(self): return AcousticVoiceFactory
    def get_acoustic_preparation_class(self): return AcousticPreparation
    def get_preparation_options(self): return PreparationOptions()
    def configure(self):
        super().configure()
        self.register_instance(PreparationOptions,self.get_preparation_options())
        for base,concrete in ((AcousticPreparation,self.get_acoustic_preparation_class()),(AcousticVoiceFactory,self.get_acoustic_voice_factory_class()),(PercussionKitFactory,self.get_percussion_factory_class())):
            self.register(base,concrete,singleton=True)
