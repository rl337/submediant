"""Measure and compare MOVE03 accent preparation."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class StickingStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'sticking-study'

    @classmethod
    def get_description(cls):
        return 'Measure accent preparation'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen MOVE03 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_sticking_study import StickingMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(StickingMeasurement).baseline()
        else:
            from submediant.luthier_sticking_trial import StickingTrial
            report = self.injector.inject(StickingTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
