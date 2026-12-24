"""L2-A01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class RoomStudyCommand(CLICommand):
    """Save a new room selection and directional arrivals measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'room-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-A01 room selection and directional arrivals'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native A01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_room_study import RoomMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(RoomMeasurement).baseline()
        else:
            from submediant.luthier_room_trial import RoomTrial
            report = self.injector.inject(RoomTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
