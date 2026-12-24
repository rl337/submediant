"""Measure passive side branches against a frozen plane-wave reference."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class HolesStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'holes-study'

    @classmethod
    def get_description(cls):
        return 'AIR01 passive side branch study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen AIR01 effective length baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_holes_study import HolesMeasurement
        from submediant.luthier_holes_trial import HolesTrial
        if self.args.baseline is None:
            report = self.injector.inject(HolesMeasurement).baseline()
        else:
            report = self.injector.inject(HolesTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
