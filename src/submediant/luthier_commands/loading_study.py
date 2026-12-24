"""L2-G02 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class LoadingStudyCommand(CLICommand):
    """Save a new partial decay from bridge loading measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'loading-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-G02 partial decay from bridge loading'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native G02 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_loading_study import LoadingMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(LoadingMeasurement).baseline()
        else:
            from submediant.luthier_loading_trial import LoadingTrial
            report = self.injector.inject(LoadingTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
