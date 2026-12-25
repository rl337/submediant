"""Measure and compare piano wire stretch and axial exchange."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PianoScaleStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'piano-scale-study'

    @classmethod
    def get_description(cls):
        return 'Separate piano core rigidity, axial work and damper position'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen XK04 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_piano_scale_study import PianoScaleMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PianoScaleMeasurement).baseline()
        else:
            from submediant.luthier_piano_scale_trial import PianoScaleTrial
            report = self.injector.inject(PianoScaleTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
