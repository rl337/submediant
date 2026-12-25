"""Measure and compare RE03 valve peak resolution."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PeakStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'peak-study'

    @classmethod
    def get_description(cls):
        return 'Measure valve peak resolution'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE03 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_peak_study import PeakMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PeakMeasurement).baseline()
        else:
            from submediant.luthier_peak_trial import PeakTrial
            report = self.injector.inject(PeakTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
