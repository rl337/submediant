"""BODY03 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class DefectStudyCommand(CLICommand):
    """Save a new moving surface defects measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'defect-study'

    @classmethod
    def get_description(cls):
        return 'Measure BODY03 moving surface defects'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native BODY03 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_defect_study import DefectMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(DefectMeasurement).baseline()
        else:
            from submediant.luthier_defect_trial import DefectTrial
            report = self.injector.inject(DefectTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
