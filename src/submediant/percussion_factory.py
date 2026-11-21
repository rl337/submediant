"""Injected kit composition with an explicit serialized-v1 compatibility path."""
from .equipment_model import PercussionKitDefinition
from .percussion_acoustics import AcousticVoiceFactory

class PercussionKitFactory:
    implementation_id='submediant-calibrated-percussion-v3'
    def __init__(self,voices: AcousticVoiceFactory): self.voices=voices
    def implementation_identity(self):
        import scipy
        ids=(self.implementation_id,self.voices.implementation_id,self.voices.preparation.implementation_id)
        from .component_model import require
        require(all(isinstance(i,str) and i.strip() for i in ids),'Acoustic algorithms need explicit identities')
        return (*ids,('scipy',scipy.__version__))
    def create(self,definition: PercussionKitDefinition):
        from .percussion_models import RockDrumKitDefinition
        if not isinstance(definition,RockDrumKitDefinition):
            from .percussion_dsp import create_kit_audio
            return create_kit_audio(definition)
        from .equipment_dsp import CompositeAudioComponent
        from .percussion_dsp import KitBus
        children={p.id:self.voices.create(p,definition.seed,next(c for c in definition.component.children if c.id==p.id)) for p in definition.pieces}
        bank=next(c for c in definition.component.children if c.id=='outputs')
        children['outputs']=CompositeAudioComponent(bank,{id_:KitBus(definition.level) for id_ in ('aggregate',*(f'piece-{i+1}' for i in range(len(definition.pieces))))})
        return CompositeAudioComponent(definition.component,children)
