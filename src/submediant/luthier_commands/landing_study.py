"""STR02 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class LandingStudyCommand(CLICommand):
    """Save a new finger landing and pick release measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'landing-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR02 finger landing and pick release'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR02 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_landing_study import LandingMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LandingMeasurement).baseline()
        else:
            from submediant.luthier_landing_trial import LandingTrial
            report = self.injector.inject(LandingTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
