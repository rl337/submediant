"""HIT08 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class HatsStudyCommand(CLICommand):
    """Save a new moving hi-hat rims measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'hats-study'

    @classmethod
    def get_description(cls):
        return 'Measure HIT08 moving hi-hat rims'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native HIT08 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_hats_study import HatsMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(HatsMeasurement).baseline()
        else:
            from submediant.luthier_hats_trial import HatsTrial
            report = self.injector.inject(HatsTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
