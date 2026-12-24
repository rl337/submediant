"""L2-G01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ScaleStudyCommand(CLICommand):
    """Save a new string dispersion and pickup aperture measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'scale-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-G01 string dispersion and pickup aperture'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native G01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_scale_study import ScaleMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ScaleMeasurement).baseline()
        else:
            from submediant.luthier_scale_trial import ScaleTrial
            report = self.injector.inject(ScaleTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
