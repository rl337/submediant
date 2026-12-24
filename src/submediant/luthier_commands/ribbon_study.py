"""L2-RB01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class RibbonStudyCommand(CLICommand):
    """Save a new ribbon load sharing and lift measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'ribbon-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-RB01 ribbon load sharing and lift'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native RB01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_ribbon_study import RibbonMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(RibbonMeasurement).baseline()
        else:
            from submediant.luthier_ribbon_trial import RibbonTrial
            report = self.injector.inject(RibbonTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
