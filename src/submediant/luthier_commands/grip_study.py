"""Study mallet grip and bar strike placement."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class GripStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'grip-study'

    @classmethod
    def get_description(cls):
        return 'Test mallet travel, grip span, torsional response and beam nodes'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline',type=Path,help='Compare with frozen MOVE22 evidence')
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_grip_study import GripMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(GripMeasurement).baseline()
        else:
            from submediant.luthier_grip_trial import GripTrial
            report = self.injector.inject(GripTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
