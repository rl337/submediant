"""CORE04 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ColdStudyCommand(CLICommand):
    """Save a new subframe rosin onset measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'cold-study'

    @classmethod
    def get_description(cls):
        return 'Measure CORE04 subframe rosin onset'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native CORE04 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_cold_study import ColdMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ColdMeasurement).baseline()
        else:
            from submediant.luthier_cold_trial import ColdTrial
            report = self.injector.inject(ColdTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
