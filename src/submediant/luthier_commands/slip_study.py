"""STR04 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class SlipStudyCommand(CLICommand):
    """Measure stick and slip under a constant bow drive."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'slip-study'

    @classmethod
    def get_description(cls):
        return 'Measure STR04 bow slip regimes'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native STR04 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_slip_study import SlipMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(SlipMeasurement).baseline()
        else:
            from submediant.luthier_slip_trial import SlipTrial
            report = self.injector.inject(SlipTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
