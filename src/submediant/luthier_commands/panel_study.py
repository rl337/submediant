"""L2-P01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class PanelStudyCommand(CLICommand):
    """Save a new reinforced panel mobility measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'panel-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-P01 reinforced panel mobility'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native P01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_panel_study import PanelMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PanelMeasurement).baseline()
        else:
            from submediant.luthier_panel_trial import PanelTrial
            report = self.injector.inject(PanelTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
