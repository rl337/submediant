"""MOVE05 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ReboundStudyCommand(CLICommand):
    """Save a new free and checked rebound measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'rebound-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE05 free and checked rebound'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE05 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_rebound_study import ReboundMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ReboundMeasurement).baseline()
        else:
            from submediant.luthier_rebound_trial import ReboundTrial
            report = self.injector.inject(ReboundTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
