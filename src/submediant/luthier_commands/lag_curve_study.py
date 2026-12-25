"""Measure and compare RE07 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class LagCurveStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'lag-curve-study'

    @classmethod
    def get_description(cls):
        return 'Predict pressure and output lag over unseen ramps'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE07 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_lag_curve_study import LagCurveMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LagCurveMeasurement).baseline()
        else:
            from submediant.luthier_lag_curve_trial import LagCurveTrial
            report = self.injector.inject(LagCurveTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
