"""Measure and compare P68 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ExcitationStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'excitation-study'

    @classmethod
    def get_description(cls):
        return 'Isolate pipe tuning and match noise across flute attacks'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen P68 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_excitation_study import ExcitationMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ExcitationMeasurement).baseline()
        else:
            from submediant.luthier_excitation_trial import ExcitationTrial
            report = self.injector.inject(ExcitationTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
