"""Compare flow, loading and pressure observations in double-reed fixtures."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ReedGeometryStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'reed-geometry-study'

    @classmethod
    def get_description(cls):
        return 'Check synthetic double-reed pressure loss, geometry and loading'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline',type=Path,help='Compare with saved double-reed controls')
        parser.add_argument('--output',required=True,type=Path,help='New JSON report')

    def run(self):
        from submediant.luthier_reed_geometry_study import ReedGeometryMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(ReedGeometryMeasurement).baseline()
        else:
            from submediant.luthier_reed_geometry_trial import ReedGeometryTrial
            report = self.injector.inject(ReedGeometryTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
