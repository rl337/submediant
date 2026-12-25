"""STR07 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class HarpStudyCommand(CLICommand):
    """Save a new paired courses and harp pedal measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'harp-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR07 paired courses and harp pedal'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR07 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_harp_study import HarpMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(HarpMeasurement).baseline()
        else:
            from submediant.luthier_harp_trial import HarpTrial
            report = self.injector.inject(HarpTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
