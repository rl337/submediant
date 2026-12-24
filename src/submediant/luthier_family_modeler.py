"""Composition root for calibration with the same physical guitar as playback."""
from .luthier_family_config import FamilyBindings
from .luthier_strings import FamilyGuitarFactory
from .physical_modeler import PhysicalModelerConfig


class FamilyModelerConfig(FamilyBindings, PhysicalModelerConfig):
    """Bind native guitar fitting and candidate creation to the family factory."""
    def get_guitar_candidate_factory_class(self):
        return FamilyGuitarFactory
