"""Measure and compare RE06 fault transitions."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class MinimaxStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'minimax-study'

    @classmethod
    def get_description(cls):
        return 'Bound phase-aware fault switch steps over the CORE05 grid'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE06 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_minimax_study import MinimaxMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(MinimaxMeasurement).baseline()
        else:
            from submediant.luthier_minimax_trial import MinimaxTrial
            report = self.injector.inject(MinimaxTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
