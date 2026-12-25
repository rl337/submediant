"""Score the R01 stationary-filter retests."""
from pathlib import Path
from pyiv.command import CLICommand

from .compare import publish_report


class SmoothTransferStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'smooth-transfer-study'

    @classmethod
    def get_description(cls):
        return 'Test stationary response on fresh piano keys and stopped guitar courses'

    @staticmethod
    def default_config():
        from submediant.luthier_smooth_transfer_trial import SmoothTransferConfig
        return SmoothTransferConfig()

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--archive',type=Path,required=True,help='Private R01 ZIP')
        parser.add_argument('--captures',type=Path,required=True,help='Paired RE21 and RE22 captures')
        parser.add_argument('--baseline',type=Path,help='Frozen dry and R01 report')
        parser.add_argument('--output',type=Path,required=True,help='New JSON report')

    def run(self):
        from submediant.luthier_smooth_transfer_study import TransferMeasurement
        args = self.args
        if args.baseline is None:
            report, _, _ = self.injector.inject(TransferMeasurement).baseline(args.archive,args.captures)
        else:
            from submediant.luthier_smooth_transfer_trial import TransferTrial
            report = self.injector.inject(TransferTrial).compare(
                args.archive,args.captures,args.baseline.read_bytes())
        publish_report(args.output,report)
        print(args.output)
