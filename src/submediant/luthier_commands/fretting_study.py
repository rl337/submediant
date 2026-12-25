"""MOVE15 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class FrettingStudyCommand(CLICommand):
    """Save a new fretting occupancy, pressure and reach measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'fretting-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE15 fretting occupancy, pressure and reach'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE15 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_fretting_study import FrettingMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(FrettingMeasurement).baseline()
        else:
            from submediant.luthier_fretting_trial import FrettingTrial
            report = self.injector.inject(FrettingTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
