"""Measure and compare MOVE13 and MOVE14 hand and strum controls."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class StrumStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'strum-study'

    @classmethod
    def get_description(cls):
        return 'Measure pick travel and successive course impulses'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen MOVE13 and MOVE14 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_strum_study import StrumMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(StrumMeasurement).baseline()
        else:
            from submediant.luthier_strum_trial import StrumTrial
            report = self.injector.inject(StrumTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
