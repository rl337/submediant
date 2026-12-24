"""STR03 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class TransferStudyCommand(CLICommand):
    """Save a new signed bridge transfer measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'transfer-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR03 signed bridge transfer'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR03 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_transfer_study import TransferMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(TransferMeasurement).baseline()
        else:
            from submediant.luthier_transfer_trial import TransferTrial
            report = self.injector.inject(TransferTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
