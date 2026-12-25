"""MOVE04, MOVE06 and MOVE07 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class StrokeStudyCommand(CLICommand):
    """Save a new stick geometry and repeated contacts measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'stroke-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE04, MOVE06 and MOVE07 stick geometry and repeated contacts'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE04, MOVE06 and MOVE07 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_stroke_study import StrokeMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(StrokeMeasurement).baseline()
        else:
            from submediant.luthier_stroke_trial import StrokeTrial
            report = self.injector.inject(StrokeTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
