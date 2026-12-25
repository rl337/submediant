"""Measure and compare XA21 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ResidualStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'residual-study'

    @classmethod
    def get_description(cls):
        return 'Recover direct edge hiss and cross energy on two grids'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen XA21 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_residual_study import ResidualMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ResidualMeasurement).baseline()
        else:
            from submediant.luthier_residual_trial import ResidualTrial
            report = self.injector.inject(ResidualTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
