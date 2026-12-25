"""Measure and compare P64 pressure returns."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class LockingStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'locking-study'

    @classmethod
    def get_description(cls):
        return 'Test delayed bell feedback at the player independently of pitch'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen P64 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_locking_study import LockingMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LockingMeasurement).baseline()
        else:
            from submediant.luthier_locking_trial import LockingTrial
            report = self.injector.inject(LockingTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
