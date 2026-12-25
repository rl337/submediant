"""HIT05 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class DamperStudyCommand(CLICommand):
    """Save a new partial decay during pedal release measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'damper-study'

    @classmethod
    def get_description(cls):
        return 'Measure HIT05 partial decay during pedal release'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native HIT05 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_damper_study import DamperMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(DamperMeasurement).baseline()
        else:
            from submediant.luthier_damper_trial import DamperTrial
            report = self.injector.inject(DamperTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
