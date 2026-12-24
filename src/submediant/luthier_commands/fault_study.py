"""L2-W01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class FaultStudyCommand(CLICommand):
    """Save a new component fault transitions measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'fault-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-W01 component fault transitions'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native W01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_fault_study import FaultMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(FaultMeasurement).baseline()
        else:
            from submediant.luthier_fault_trial import FaultTrial
            report = self.injector.inject(FaultTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
