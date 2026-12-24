"""MOVE02 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ReachStudyCommand(CLICommand):
    """Save a new reach assignment measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'reach-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE02 reach assignment'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE02 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_reach_study import ReachMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ReachMeasurement).baseline()
        else:
            from submediant.luthier_reach_trial import ReachTrial
            report = self.injector.inject(ReachTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
