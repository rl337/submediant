"""Measure snare mechanics."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class SnareStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'snare-study'

    @classmethod
    def get_description(cls):
        return 'HIT07 snare study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen HIT07 numeric baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_snare_study import SnareMeasurement
        from submediant.luthier_snare_trial import SnareTrial
        if self.args.baseline is None:
            report = self.injector.inject(SnareMeasurement).baseline()
        else:
            report = self.injector.inject(SnareTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
