"""Frozen Luthier2 component comparisons."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class FamilyStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'family-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-F01 pickup, loss and mechanical bridge hypotheses'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline", type=Path, help="Saved native F01 report for paired evaluation")
        parser.add_argument('--output', required=True, type=Path)

    def run(self):
        from submediant.luthier_family_measurement import FamilyMeasurement
        from submediant.luthier_family_trial import FamilyTrial
        if self.args.baseline is None:
            report = self.injector.inject(FamilyMeasurement).baseline()
        else:
            report = self.injector.inject(FamilyTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
