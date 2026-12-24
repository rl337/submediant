"""Measure and compare HIT01 wire crossing cases."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class RestrikeStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'restrike-study'

    @classmethod
    def get_description(cls):
        return 'Measure second hammer impulse with residual wire motion'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen HIT01 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_restrike_study import RestrikeMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(RestrikeMeasurement).baseline()
        else:
            from submediant.luthier_restrike_trial import RestrikeTrial
            report = self.injector.inject(RestrikeTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
