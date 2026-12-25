"""CORE05 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class FadeStudyCommand(CLICommand):
    """Save a new fault transitions across switch phases measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'fade-study'

    @classmethod
    def get_description(cls):
        return 'Measure CORE05 fault transitions across switch phases'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native CORE05 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_fade_study import FadeMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(FadeMeasurement).baseline()
        else:
            from submediant.luthier_fade_trial import FadeTrial
            report = self.injector.inject(FadeTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
