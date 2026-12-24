"""Command boundary for the L2-H01 experiment."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class HammerStudyCommand(CLICommand):
    """Capture a new L2-H01 report without overwriting prior evidence."""

    @classmethod
    def get_name(cls):
        return 'hammer-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-H01 hammer force error against integrated contact'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline", type=Path, help="Compare midpoint against this frozen report. Omit to capture native baseline.")
        parser.add_argument('--output', required=True, type=Path)

    def run(self):
        from submediant.luthier_hammer_study import HammerStudy
        from submediant.luthier_hammer_trial import HammerTrial
        if self.args.baseline is None:
            report = self.injector.inject(HammerStudy).baseline()
        else:
            trial = self.injector.inject(HammerTrial)
            report = trial.compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
