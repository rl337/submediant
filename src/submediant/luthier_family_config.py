"""Opt-in family services shared by measurement and physical candidate configs."""
from .instrument_candidate import CandidateConfig
from .luthier_contact import ContactResolution, HammerContact
from .luthier_contact_study import ContactMeasurement
from .luthier_contact_trial import ContactTrial
from .luthier_decimation import ContactDesign
from .luthier_design import FamilyDesigner
from .luthier_bridge import BridgeAssembler, BridgeSolver
from .luthier_pin_study import PinMeasurement
from .luthier_sparse_bridge import MomentBridge, PinTrial
from .luthier_strings import FamilyGuitarFactory, HardwareModes, SaddlePickup, GuitarBridge, GuitarAssembly


class ContactBindings:
    def get_contact_trial_class(self): return ContactTrial
    def get_contact_design_class(self): return ContactDesign
    def get_contact_measurement_class(self): return ContactMeasurement
    def get_contact_resolution(self): return ContactResolution()
    def get_hammer_contact_class(self): return HammerContact

    def configure(self):
        super().configure()
        self.register_instance(ContactResolution, self.get_contact_resolution())
        self.register(ContactTrial,self.get_contact_trial_class(),singleton=True)
        self.register(ContactDesign,self.get_contact_design_class(),singleton=True)
        self.register(ContactMeasurement,self.get_contact_measurement_class(),singleton=True)
        self.register(HammerContact, self.get_hammer_contact_class(), singleton=True)


class FamilyBindings(ContactBindings):
    """Cooperative pyiv hooks. The host config provides GuitarPhysicsCompiler."""
    def get_family_designer_class(self): return FamilyDesigner
    def get_moment_bridge_class(self): return MomentBridge
    def get_pin_trial_class(self): return PinTrial
    def get_pin_measurement_class(self): return PinMeasurement
    def get_bridge_solver_class(self): return BridgeSolver
    def get_bridge_assembler_class(self): return BridgeAssembler
    def get_hardware_modes_class(self): return HardwareModes
    def get_saddle_pickup_class(self): return SaddlePickup
    def get_guitar_bridge_class(self): return GuitarBridge
    def get_guitar_assembly(self): return GuitarAssembly()

    def configure(self):
        super().configure()
        self.register(FamilyDesigner,self.get_family_designer_class(),singleton=True)
        self.register(MomentBridge,self.get_moment_bridge_class(),singleton=True)
        self.register(PinTrial,self.get_pin_trial_class(),singleton=True)
        self.register(PinMeasurement,self.get_pin_measurement_class(),singleton=True)
        self.register(BridgeSolver, self.get_bridge_solver_class(), singleton=True)
        self.register(BridgeAssembler, self.get_bridge_assembler_class(), singleton=True)
        self.register(HardwareModes, self.get_hardware_modes_class(), singleton=True)
        self.register(SaddlePickup, self.get_saddle_pickup_class(), singleton=True)
        self.register(GuitarBridge, self.get_guitar_bridge_class(), singleton=True)
        self.register_instance(GuitarAssembly, self.get_guitar_assembly())


class FamilyCandidateConfig(FamilyBindings, CandidateConfig):
    """Select the opt-in candidate via the existing GuitarCandidateFactory contract."""
    def get_guitar_candidate_factory_class(self): return FamilyGuitarFactory
