"""STR05 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class CollisionStudyCommand(CLICommand):
    """Save a new bass board collision and decay measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'collision-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR05 bass board collision and decay'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR05 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_collision_study import CollisionMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(CollisionMeasurement).baseline()
        else:
            from submediant.luthier_collision_trial import CollisionTrial
            report = self.injector.inject(CollisionTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
