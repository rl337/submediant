"""Measure and compare HIT03 circular head projections."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class HeadStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'head-study'

    @classmethod
    def get_description(cls):
        return 'Measure finite footprint projections on a circular head'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen HIT03 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_head_study import HeadMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(HeadMeasurement).baseline()
        else:
            from submediant.luthier_head_trial import HeadTrial
            report = self.injector.inject(HeadTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
