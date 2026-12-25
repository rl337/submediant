"""Measure and compare RE01 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class JetGrowthStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'jet-growth-study'

    @classmethod
    def get_description(cls):
        return 'Separate passive bore, jet feedback and growth timing against Pajupilli'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE01 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_jet_growth_study import JetGrowthMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(JetGrowthMeasurement).baseline()
        else:
            from submediant.luthier_jet_growth_trial import JetGrowthTrial
            report = self.injector.inject(JetGrowthTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
