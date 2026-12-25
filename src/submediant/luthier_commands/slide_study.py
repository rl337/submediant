"""P30 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class SlideStudyCommand(CLICommand):
    """Save a new slide crossings and modal damping measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'slide-study'

    @classmethod
    def get_description(cls):
        return 'Measure P30 slide crossings and modal damping'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native P30 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_slide_study import SlideMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(SlideMeasurement).baseline()
        else:
            from submediant.luthier_slide_trial import SlideTrial
            report = self.injector.inject(SlideTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
