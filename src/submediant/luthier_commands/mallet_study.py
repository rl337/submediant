"""Measure and compare HIT02 mallet contacts."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class MalletStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'mallet-study'

    @classmethod
    def get_description(cls):
        return 'Compare moving mallet contact with a fitted exponential pulse'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen HIT02 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_mallet_study import MalletMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(MalletMeasurement).baseline()
        else:
            from submediant.luthier_mallet_trial import MalletTrial
            report = self.injector.inject(MalletTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
