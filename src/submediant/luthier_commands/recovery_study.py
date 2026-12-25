"""MOVE12 and MOVE26 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class RecoveryStudyCommand(CLICommand):
    """Save a new hand recovery and hat timing measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'recovery-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE12 and MOVE26 hand recovery and hat timing'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE12 and MOVE26 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_recovery_study import RecoveryMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(RecoveryMeasurement).baseline()
        else:
            from submediant.luthier_recovery_trial import RecoveryTrial
            report = self.injector.inject(RecoveryTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
