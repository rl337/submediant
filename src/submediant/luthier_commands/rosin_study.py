"""L2-S02 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class RosinStudyCommand(CLICommand):
    """Save a new bow slip onset measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'rosin-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-S02 bow slip onset, cooling and drive work'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native S02 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_rosin_study import RosinMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(RosinMeasurement).baseline()
        else:
            from submediant.luthier_rosin_trial import RosinTrial
            report = self.injector.inject(RosinTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
