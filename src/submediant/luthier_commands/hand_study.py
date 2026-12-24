"""STR01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class HandStudyCommand(CLICommand):
    """Save a new stationary pluck position measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'hand-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR01 stationary pluck position'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_hand_study import HandMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(HandMeasurement).baseline()
        else:
            from submediant.luthier_hand_trial import HandTrial
            report = self.injector.inject(HandTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
