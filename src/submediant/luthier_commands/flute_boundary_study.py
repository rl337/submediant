"""Measure separate jet and bore controls with a fixed 6 ms input window."""
from pathlib import Path
from pyiv.command import CLICommand

from .compare import publish_report


class FluteBoundaryStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'flute-boundary-study'

    @classmethod
    def get_description(cls):
        return 'Check jet quadrature, cork loading, foot correction and tilt'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen flute control report')
        parser.add_argument('--output', required=True, type=Path, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_flute_boundary_config import FluteBoundaryConfig
        return FluteBoundaryConfig()

    def run(self):
        if self.args.baseline is None:
            from submediant.luthier_flute_boundary_study import FluteBoundaryMeasurement
            report = self.injector.inject(FluteBoundaryMeasurement).baseline()
        else:
            from submediant.luthier_flute_boundary_trial import FluteBoundaryTrial
            report = self.injector.inject(FluteBoundaryTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
