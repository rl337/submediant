"""BODY04 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class DirectionStudyCommand(CLICommand):
    """Save a new signed patch radiation measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'direction-study'

    @classmethod
    def get_description(cls):
        return 'Measure BODY04 signed patch radiation'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native BODY04 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_direction_study import DirectionMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(DirectionMeasurement).baseline()
        else:
            from submediant.luthier_direction_trial import DirectionTrial
            report = self.injector.inject(DirectionTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
