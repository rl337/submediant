"""Measure and compare RE09 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class HissStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'hiss-study'

    @classmethod
    def get_description(cls):
        return 'Predict short-edge timing from paired direct hiss and cross terms'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE09 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_hiss_study import HissMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(HissMeasurement).baseline()
        else:
            from submediant.luthier_hiss_trial import HissTrial
            report = self.injector.inject(HissTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
