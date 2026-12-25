"""Measure and compare RE13 flute onset clocks."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class DryReplicationStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'dry-replication-study'

    @classmethod
    def get_description(cls):
        return 'Replicate affine dry onset on disjoint and pooled grids'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE13 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_dry_replication_study import DryReplicationMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(DryReplicationMeasurement).baseline()
        else:
            from submediant.luthier_dry_replication_trial import DryReplicationTrial
            report = self.injector.inject(DryReplicationTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
