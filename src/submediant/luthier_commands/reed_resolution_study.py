"""RE02 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ReedResolutionStudyCommand(CLICommand):
    """Save a new progressive reed contact measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'reed-resolution-study'

    @classmethod
    def get_description(cls):
        return 'Measure RE02 progressive reed contact'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native RE02 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_reed_resolution_study import ReedResolutionMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ReedResolutionMeasurement).baseline()
        else:
            from submediant.luthier_reed_resolution_trial import ReedResolutionTrial
            report = self.injector.inject(ReedResolutionTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
