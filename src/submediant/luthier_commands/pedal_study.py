"""MOVE10 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class PedalStudyCommand(CLICommand):
    """Save a new hi-hat pedal motion measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'pedal-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE10 hi-hat pedal motion'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE10 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_pedal_study import PedalMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PedalMeasurement).baseline()
        else:
            from submediant.luthier_pedal_trial import PedalTrial
            report = self.injector.inject(PedalTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
