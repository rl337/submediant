"""MOVE17–19 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class BowTravelStudyCommand(CLICommand):
    """Save a new bow travel, coordination and lift measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'bow-travel-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE17–19 bow travel, coordination and lift'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE17–19 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_bow_travel_study import BowTravelMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(BowTravelMeasurement).baseline()
        else:
            from submediant.luthier_bow_travel_trial import BowTravelTrial
            report = self.injector.inject(BowTravelTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
