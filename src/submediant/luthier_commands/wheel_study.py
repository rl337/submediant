"""AIR08 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class WheelStudyCommand(CLICommand):
    """Save a new coherent dry leakage measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'wheel-study'

    @classmethod
    def get_description(cls):
        return 'Measure AIR08 coherent dry leakage'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native AIR08 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_wheel_study import WheelMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(WheelMeasurement).baseline()
        else:
            from submediant.luthier_wheel_trial import WheelTrial
            report = self.injector.inject(WheelTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
