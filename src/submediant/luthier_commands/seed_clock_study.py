"""Measure and compare RE12 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class SeedClockStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'seed-clock-study'

    @classmethod
    def get_description(cls):
        return 'Check seed-balanced dry attack calibration against matched output'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE12 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_seed_clock_study import SeedClockMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(SeedClockMeasurement).baseline()
        else:
            from submediant.luthier_seed_clock_trial import SeedClockTrial
            report = self.injector.inject(SeedClockTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
