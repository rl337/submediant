"""L2-B01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class PinStudyCommand(CLICommand):
    """Save a new bridge measurement at off-grid string stations."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'pin-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-B01 sparse physical bridge phase and transfer error'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native B01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_pin_study import PinMeasurement
        from submediant.luthier_sparse_bridge import PinTrial
        if self.args.baseline is None:
            report = self.injector.inject(PinMeasurement).baseline()
        else:
            report = self.injector.inject(PinTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
