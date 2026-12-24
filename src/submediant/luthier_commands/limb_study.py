"""MOVE01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class LimbStudyCommand(CLICommand):
    """Save a new limb assignment measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'limb-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE01 limb assignment'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_limb_study import LimbMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LimbMeasurement).baseline()
        else:
            from submediant.luthier_limb_trial import LimbTrial
            report = self.injector.inject(LimbTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
