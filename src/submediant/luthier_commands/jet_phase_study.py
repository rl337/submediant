"""RE18 and RE19. Compare dry forecasts with phase-sensitive jet measurements."""
from pathlib import Path
from pyiv.command import CLICommand

from .compare import publish_report


class JetPhaseStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'jet-phase-study'

    @classmethod
    def get_description(cls):
        return 'Predict dry jet crossings from 1310 Hz amplitude and quadrature'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen RE14 and RE15 forecast controls')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_jet_phase_config import JetPhaseConfig
        return JetPhaseConfig()

    def run(self):
        if self.args.baseline is None:
            from submediant.luthier_jet_phase_study import JetPhaseMeasurement
            report = self.injector.inject(JetPhaseMeasurement).baseline()
        else:
            from submediant.luthier_jet_phase_trial import JetPhaseTrial
            report = self.injector.inject(JetPhaseTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
