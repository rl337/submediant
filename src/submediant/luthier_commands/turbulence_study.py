"""Measure and compare XA23 early jet turbulence."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class TurbulenceStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'turbulence-study'

    @classmethod
    def get_description(cls):
        return 'Check pre-onset jet velocity signatures against shuffled seeds'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen XA23 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_turbulence_study import TurbulenceMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(TurbulenceMeasurement).baseline()
        else:
            from submediant.luthier_turbulence_trial import TurbulenceTrial
            report = self.injector.inject(TurbulenceTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
