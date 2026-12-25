"""Measure and compare BODY01 mode identity across crossings."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class TrackingStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'tracking-study'

    @classmethod
    def get_description(cls):
        return 'Measure mode identity across crossings'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen BODY01 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_tracking_study import TrackingMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(TrackingMeasurement).baseline()
        else:
            from submediant.luthier_tracking_trial import TrackingTrial
            report = self.injector.inject(TrackingTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
