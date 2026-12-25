"""Measure valve openings against a frozen plane-wave reference."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ValveStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'valve-study'

    @classmethod
    def get_description(cls):
        return 'AIR04 valve power and bore study'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen AIR04 crossfade baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_valve_study import ValveMeasurement
        from submediant.luthier_valve_trial import ValveTrial
        if self.args.baseline is None:
            report = self.injector.inject(ValveMeasurement).baseline()
        else:
            report = self.injector.inject(ValveTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
