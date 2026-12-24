"""Measure passive cylinders against a frozen plane-wave reference."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class BoreStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'bore-study'

    @classmethod
    def get_description(cls):
        return 'WIND01 passive bore impedance and column convention study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen WIND01 analytic target')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_bore_study import BoreMeasurement
        from submediant.luthier_bore_trial import BoreTrial
        if self.args.baseline is None:
            report = self.injector.inject(BoreMeasurement).baseline()
        else:
            report = self.injector.inject(BoreTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
