"""Typed constructor bindings for equipment skin renderers."""
from pyiv import Config
from .equipment_pack_artwork import EquipmentPackArtwork
from .equipment_skins import EquipmentSkinFactory,AtomcoreSkin,LedCitySkin,GuitarSkin,DiagnosticSkin,AmpSkin,MixerSkin,DrumMachineSkin,BassSkin,ChromePedalSkin


class EquipmentSkinConfig(Config):
    def get_atomcore_skin_class(self): return AtomcoreSkin
    def get_led_city_skin_class(self): return LedCitySkin
    def get_guitar_skin_class(self): return GuitarSkin
    def get_diagnostic_skin_class(self): return DiagnosticSkin
    def get_amp_skin_class(self): return AmpSkin
    def get_mixer_skin_class(self): return MixerSkin
    def get_drum_machine_skin_class(self): return DrumMachineSkin
    def get_bass_skin_class(self): return BassSkin
    def get_chrome_pedal_skin_class(self): return ChromePedalSkin
    def get_skin_factory_class(self): return EquipmentSkinFactory

    def get_equipment_pack_artwork_class(self):return EquipmentPackArtwork

    def configure(self):
        self.register(EquipmentPackArtwork,self.get_equipment_pack_artwork_class(),singleton=True)
        self.register(AtomcoreSkin,self.get_atomcore_skin_class(),singleton=True)
        self.register(LedCitySkin,self.get_led_city_skin_class(),singleton=True)
        self.register(GuitarSkin,self.get_guitar_skin_class(),singleton=True)
        self.register(DiagnosticSkin,self.get_diagnostic_skin_class(),singleton=True)
        for contract,implementation in ((AmpSkin,self.get_amp_skin_class()),(MixerSkin,self.get_mixer_skin_class()),(DrumMachineSkin,self.get_drum_machine_skin_class()),(BassSkin,self.get_bass_skin_class()),(ChromePedalSkin,self.get_chrome_pedal_skin_class())):
            self.register(contract,implementation,singleton=True)
        self.register(EquipmentSkinFactory,self.get_skin_factory_class(),singleton=True)
