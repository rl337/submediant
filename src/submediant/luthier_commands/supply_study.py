"""AIR05 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class SupplyStudyCommand(CLICommand):
    """Save a new shared wind demand measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'supply-study'

    @classmethod
    def get_description(cls):
        return 'Measure AIR05 shared wind demand'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native AIR05 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_supply_study import SupplyMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(SupplyMeasurement).baseline()
        else:
            from submediant.luthier_supply_trial import SupplyTrial
            report = self.injector.inject(SupplyTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
