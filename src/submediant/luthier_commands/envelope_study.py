"""Measure and compare RE04 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class EnvelopeStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'envelope-study'

    @classmethod
    def get_description(cls):
        return 'Predict flute onset from calibrated window pressure growth'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE04 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_envelope_study import EnvelopeMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(EnvelopeMeasurement).baseline()
        else:
            from submediant.luthier_envelope_trial import EnvelopeTrial
            report = self.injector.inject(EnvelopeTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
