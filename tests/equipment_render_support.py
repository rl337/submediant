from submediant.equipment_pack_artwork import EquipmentPackArtwork
"""Small explicit composition root for direct painter/layout unit tests."""
from submediant.equipment_skins import EquipmentSkinFactory,AtomcoreSkin,LedCitySkin,GuitarSkin,DiagnosticSkin,AmpSkin,MixerSkin,DrumMachineSkin,BassSkin,ChromePedalSkin

def skin_factory(): return EquipmentSkinFactory(AtomcoreSkin(EquipmentPackArtwork()),LedCitySkin(EquipmentPackArtwork()),GuitarSkin(EquipmentPackArtwork()),DiagnosticSkin(EquipmentPackArtwork()),AmpSkin(EquipmentPackArtwork()),MixerSkin(EquipmentPackArtwork()),DrumMachineSkin(EquipmentPackArtwork()),BassSkin(EquipmentPackArtwork()),ChromePedalSkin(EquipmentPackArtwork()))
