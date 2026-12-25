"""STR06 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ShearStudyCommand(CLICommand):
    """Save a new bow hair band shear measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'shear-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR06 bow hair band shear'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR06 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_shear_study import ShearMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ShearMeasurement).baseline()
        else:
            from submediant.luthier_shear_trial import ShearTrial
            report = self.injector.inject(ShearTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
