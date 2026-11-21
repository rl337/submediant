"""Injected percussion composition root; primitives receive typed piece data."""
from .equipment_model import PercussionKitDefinition
class PercussionKitFactory:
    implementation_id='submediant.tuned-rock-percussion-v2'
    def create(self,definition: PercussionKitDefinition):
        from .percussion_dsp import create_kit_audio
        return create_kit_audio(definition)
