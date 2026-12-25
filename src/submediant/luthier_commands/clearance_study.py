"""AIR06 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ClearanceStudyCommand(CLICommand):
    """Save a new free-reed clearance and bend measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'clearance-study'

    @classmethod
    def get_description(cls):
        return 'Measure AIR06 free-reed clearance and bend'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native AIR06 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_clearance_study import ClearanceMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ClearanceMeasurement).baseline()
        else:
            from submediant.luthier_clearance_trial import ClearanceTrial
            report = self.injector.inject(ClearanceTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
