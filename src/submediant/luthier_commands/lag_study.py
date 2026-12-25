"""Measure and compare XA20 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class LagStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'lag-study'

    @classmethod
    def get_description(cls):
        return 'Resolve pressure and output crossings under paired hiss'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen XA20 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_lag_study import LagMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LagMeasurement).baseline()
        else:
            from submediant.luthier_lag_trial import LagTrial
            report = self.injector.inject(LagTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
