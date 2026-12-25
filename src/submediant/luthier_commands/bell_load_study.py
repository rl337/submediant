"""Measure passive cylinders against a frozen plane-wave reference."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class BellLoadStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'bell-load-study'

    @classmethod
    def get_description(cls):
        return 'WIND08 return pressure and downstream projection study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--refine',action='store_true',help='RE10 ideal reactance resolution')
        parser.add_argument('--baseline',type=Path,help='WIND08 baseline, or paired result for RE10')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_bell_load_study import BellLoadMeasurement
        from submediant.luthier_bell_load_trial import BellLoadTrial
        if self.args.refine:
            from submediant.luthier_bell_resolution import BellResolution
            if self.args.baseline is None:
                raise ValueError('RE10 requires the paired WIND08 report as --baseline')
            report = self.injector.inject(BellResolution).compare(self.args.baseline.read_bytes())
        elif self.args.baseline is None:
            report = self.injector.inject(BellLoadMeasurement).baseline()
        else:
            report = self.injector.inject(BellLoadTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
