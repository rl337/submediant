"""Measure and compare MOVE09 kick contacts."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class KickStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'kick-study'

    @classmethod
    def get_description(cls):
        return 'Measure heel recovery and beater restraint against head motion'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen MOVE09 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_kick_study import KickMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(KickMeasurement).baseline()
        else:
            from submediant.luthier_kick_trial import KickTrial
            report = self.injector.inject(KickTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
