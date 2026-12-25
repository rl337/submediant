"""Bind the XA24 meter alongside existing jet forecasts."""
from .luthier_comparison import LuthierConfig
from .luthier_flute_boundary_trial import JetQuadrature
from .luthier_jet_phase_study import JetPhaseMeasurement


class JetPhaseConfig(LuthierConfig):
    def get_jet_quadrature_class(self): return JetQuadrature
    def get_jet_phase_measurement_class(self): return JetPhaseMeasurement

    def configure(self):
        super().configure()
        self.register(JetQuadrature,self.get_jet_quadrature_class(),singleton=True)
        self.register(JetPhaseMeasurement,self.get_jet_phase_measurement_class(),singleton=True)
        from .luthier_jet_phase_trial import JetPhaseSolver, JetPhaseTrial
        self.register(JetPhaseSolver,self.get_jet_phase_solver_class(),singleton=True)
        self.register(JetPhaseTrial,self.get_jet_phase_trial_class(),singleton=True)

    def get_jet_phase_solver_class(self):
        from .luthier_jet_phase_trial import JetPhaseSolver
        return JetPhaseSolver

    def get_jet_phase_trial_class(self):
        from .luthier_jet_phase_trial import JetPhaseTrial
        return JetPhaseTrial
