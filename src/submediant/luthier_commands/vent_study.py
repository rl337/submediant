"""Measure vent and compliance effects against a frozen plane-wave reference."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class VentStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'vent-study'

    @classmethod
    def get_description(cls):
        return 'WIND04 passive side branch study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen WIND04 binary opening baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_vent_study import VentMeasurement
        from submediant.luthier_vent_trial import VentTrial
        if self.args.baseline is None:
            report = self.injector.inject(VentMeasurement).baseline()
        else:
            report = self.injector.inject(VentTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
