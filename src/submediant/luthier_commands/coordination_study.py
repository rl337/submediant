"""MOVE25 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class CoordinationStudyCommand(CLICommand):
    """Save a new hand and foot coordination measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'coordination-study'

    @classmethod
    def get_description(cls):
        return 'Measure MOVE25 hand and foot coordination'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native MOVE25 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_coordination_study import CoordinationMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(CoordinationMeasurement).baseline()
        else:
            from submediant.luthier_coordination_trial import CoordinationTrial
            report = self.injector.inject(CoordinationTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
