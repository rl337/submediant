"""Measure and compare BODY02 cavity neck length and split poles."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ApertureStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'aperture-study'

    @classmethod
    def get_description(cls):
        return 'Measure cavity neck length and split poles'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen BODY02 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_aperture_study import ApertureMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ApertureMeasurement).baseline()
        else:
            from submediant.luthier_aperture_trial import ApertureTrial
            report = self.injector.inject(ApertureTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
