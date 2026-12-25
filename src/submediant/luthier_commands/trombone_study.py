"""Measure trombone travel against a frozen plane-wave reference."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class TromboneStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'trombone-study'

    @classmethod
    def get_description(cls):
        return 'WIND03 trombone valve and slide study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen WIND03 static baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_trombone_study import TromboneMeasurement
        from submediant.luthier_trombone_trial import TromboneTrial
        if self.args.baseline is None:
            report = self.injector.inject(TromboneMeasurement).baseline()
        else:
            report = self.injector.inject(TromboneTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
