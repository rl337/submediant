"""Isolated flute measurement and trial bindings."""
from pyiv import Config

from .luthier_bell_load_trial import BellLoadSolver
from .luthier_flute_boundary_study import FluteBoundaryMeasurement, TiltMeter
from .luthier_holes_trial import HolesSolver
from .luthier_turbulence_study import TurbulenceMeasurement
from .luthier_turbulence_trial import TurbulenceMeter


class FluteBoundaryConfig(Config):
    def get_holes_solver_class(self): return HolesSolver
    def get_bell_load_solver_class(self): return BellLoadSolver
    def get_turbulence_meter_class(self): return TurbulenceMeter
    def get_turbulence_measurement_class(self): return TurbulenceMeasurement
    def get_tilt_meter_class(self): return TiltMeter
    def get_flute_boundary_measurement_class(self): return FluteBoundaryMeasurement

    def configure(self):
        super().configure()
        self.register(HolesSolver,self.get_holes_solver_class(),singleton=True)
        self.register(BellLoadSolver,self.get_bell_load_solver_class(),singleton=True)
        self.register(TurbulenceMeter,self.get_turbulence_meter_class(),singleton=True)
        self.register(TurbulenceMeasurement,self.get_turbulence_measurement_class(),singleton=True)
        self.register(TiltMeter,self.get_tilt_meter_class(),singleton=True)
        self.register(FluteBoundaryMeasurement,self.get_flute_boundary_measurement_class(),singleton=True)
        from .luthier_flute_boundary_trial import FluteBoundarySolver, FluteBoundaryTrial, JetQuadrature
        self.register(JetQuadrature,self.get_jet_quadrature_class(),singleton=True)
        self.register(FluteBoundarySolver,self.get_flute_boundary_solver_class(),singleton=True)
        self.register(FluteBoundaryTrial,self.get_flute_boundary_trial_class(),singleton=True)

    def get_jet_quadrature_class(self):
        from .luthier_flute_boundary_trial import JetQuadrature
        return JetQuadrature

    def get_flute_boundary_solver_class(self):
        from .luthier_flute_boundary_trial import FluteBoundarySolver
        return FluteBoundarySolver

    def get_flute_boundary_trial_class(self):
        from .luthier_flute_boundary_trial import FluteBoundaryTrial
        return FluteBoundaryTrial
