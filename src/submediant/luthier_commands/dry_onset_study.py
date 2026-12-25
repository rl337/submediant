"""Measure and compare XA22 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class DryOnsetStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'dry-onset-study'

    @classmethod
    def get_description(cls):
        return 'Test dry pressure and lag trends on fresh short-edge attacks'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen XA22 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_dry_onset_study import DryOnsetMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(DryOnsetMeasurement).baseline()
        else:
            from submediant.luthier_dry_onset_trial import DryOnsetTrial
            report = self.injector.inject(DryOnsetTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
