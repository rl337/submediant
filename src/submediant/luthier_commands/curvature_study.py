"""Measure and compare RE05 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class CurvatureStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'curvature-study'

    @classmethod
    def get_description(cls):
        return 'Compare nonlinear pressure and output clocks per edge'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE05 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_curvature_study import CurvatureMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(CurvatureMeasurement).baseline()
        else:
            from submediant.luthier_curvature_trial import CurvatureTrial
            report = self.injector.inject(CurvatureTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
