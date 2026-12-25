"""MOVE20 and MOVE21 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class KeyboardStudyCommand(CLICommand):
    """Save a new keyboard motion measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'keyboard-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE20 and MOVE21 keyboard motion'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--refine',action='store_true',help='RE08. Supply the first paired report as baseline')
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE20 and MOVE21 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_keyboard_study import KeyboardMeasurement
        if self.args.refine:
            from submediant.luthier_keyboard_refinement import KeyboardRefinement
            if self.args.baseline is None:
                raise ValueError('RE08 requires the paired report as --baseline')
            report = self.injector.inject(KeyboardRefinement).compare(self.args.baseline.read_bytes())
        elif self.args.baseline is None:
            report = self.injector.inject(KeyboardMeasurement).baseline()
        else:
            from submediant.luthier_keyboard_trial import KeyboardTrial
            report = self.injector.inject(KeyboardTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
