"""XS06, XS07 and XS10 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class PolarizationStudyCommand(CLICommand):
    """Save a new polarization and observation nulls measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'polarization-study'

    @classmethod
    def get_description(cls):
        return 'Measure XS06, XS07 and XS10 polarization and observation nulls'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native XS06, XS07 and XS10 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_polarization_study import PolarizationMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PolarizationMeasurement).baseline()
        else:
            from submediant.luthier_polarization_trial import PolarizationTrial
            report = self.injector.inject(PolarizationTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
