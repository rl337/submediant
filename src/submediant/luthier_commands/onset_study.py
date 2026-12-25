"""Measure and compare WIND02 wind onset and register."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class OnsetStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'onset-study'

    @classmethod
    def get_description(cls):
        return 'Measure lip and reed instability and wrong registers'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen WIND02 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_onset_study import OnsetMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(OnsetMeasurement).baseline()
        else:
            from submediant.luthier_onset_trial import OnsetTrial
            report = self.injector.inject(OnsetTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
