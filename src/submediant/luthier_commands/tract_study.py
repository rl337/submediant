"""AIR07 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class TractStudyCommand(CLICommand):
    """Save a new tract and nasal antiresonance measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'tract-study'

    @classmethod
    def get_description(cls):
        return 'Measure AIR07 tract and nasal antiresonance'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native AIR07 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_tract_study import TractMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(TractMeasurement).baseline()
        else:
            from submediant.luthier_tract_trial import TractTrial
            report = self.injector.inject(TractTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
