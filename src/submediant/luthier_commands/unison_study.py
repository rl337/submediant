"""HIT04 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class UnisonStudyCommand(CLICommand):
    """Save a new two-wire bridge work and decay measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'unison-study'

    @classmethod
    def get_description(cls):
        return 'Measure HIT04 two-wire bridge work and decay'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native HIT04 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_unison_study import UnisonMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(UnisonMeasurement).baseline()
        else:
            from submediant.luthier_unison_trial import UnisonTrial
            report = self.injector.inject(UnisonTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
