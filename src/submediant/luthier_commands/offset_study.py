"""Measure and compare P69 jet offsets and filters."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class OffsetStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'offset-study'

    @classmethod
    def get_description(cls):
        return 'Separate jet offset, transfer symmetry and filtered feedback'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen P69 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_offset_study import OffsetMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(OffsetMeasurement).baseline()
        else:
            from submediant.luthier_offset_trial import OffsetTrial
            report = self.injector.inject(OffsetTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
