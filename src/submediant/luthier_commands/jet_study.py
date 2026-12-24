"""Measure and compare AIR02 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class JetStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'jet-study'

    @classmethod
    def get_description(cls):
        return 'Measure flute attack timing against Pajupilli'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen AIR02 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_jet_study import JetMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(JetMeasurement).baseline()
        else:
            from submediant.luthier_jet_trial import JetTrial
            report = self.injector.inject(JetTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
