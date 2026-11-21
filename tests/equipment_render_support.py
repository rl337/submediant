"""Small explicit composition root for direct painter/layout unit tests."""
from submediant.equipment_skins import EquipmentSkinFactory,AtomcoreSkin,LedCitySkin,GuitarSkin,DiagnosticSkin,AmpSkin,MixerSkin,DrumMachineSkin,BassSkin

def skin_factory(): return EquipmentSkinFactory(AtomcoreSkin(),LedCitySkin(),GuitarSkin(),DiagnosticSkin(),AmpSkin(),MixerSkin(),DrumMachineSkin(),BassSkin())
