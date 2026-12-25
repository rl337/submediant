"""Measure and compare CORE07 candidate and equipment provenance."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class LineageStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'lineage-study'

    @classmethod
    def get_description(cls):
        return 'Measure candidate and equipment provenance'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen CORE07 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_lineage_trial import LineageConfig
        return LineageConfig()

    def run(self):
        from submediant.luthier_lineage_study import LineageMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LineageMeasurement).baseline()
        else:
            from submediant.luthier_lineage_trial import LineageTrial
            report = self.injector.inject(LineageTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
