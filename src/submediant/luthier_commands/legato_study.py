"""MOVE16 and XS05 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class LegatoStudyCommand(CLICommand):
    """Save a new legato and geometric stretching measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'legato-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE16 and XS05 legato and geometric stretching'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE16 and XS05 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_legato_study import LegatoMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LegatoMeasurement).baseline()
        else:
            from submediant.luthier_legato_trial import LegatoTrial
            report = self.injector.inject(LegatoTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
