"""Measure crash mechanics."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class CrashStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'crash-study'

    @classmethod
    def get_description(cls):
        return 'HIT09 crash study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen HIT09 numeric baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_crash_study import CrashMeasurement
        from submediant.luthier_crash_trial import CrashTrial
        if self.args.baseline is None:
            report = self.injector.inject(CrashMeasurement).baseline()
        else:
            report = self.injector.inject(CrashTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
