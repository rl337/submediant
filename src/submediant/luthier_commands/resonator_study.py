"""Measure resonator mechanics."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ResonatorStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'resonator-study'

    @classmethod
    def get_description(cls):
        return 'HIT06 resonator study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen HIT06 numeric baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_resonator_study import ResonatorMeasurement
        from submediant.luthier_resonator_trial import ResonatorTrial
        if self.args.baseline is None:
            report = self.injector.inject(ResonatorMeasurement).baseline()
        else:
            report = self.injector.inject(ResonatorTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
