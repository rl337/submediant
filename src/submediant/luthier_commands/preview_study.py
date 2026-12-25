"""Measure and compare CORE01 shared preview continuity."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PreviewStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'preview-study'

    @classmethod
    def get_description(cls):
        return 'Measure shared preview continuity'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen CORE01 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_preview_study import PreviewMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PreviewMeasurement).baseline()
        else:
            from submediant.luthier_preview_trial import PreviewTrial
            report = self.injector.inject(PreviewTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
