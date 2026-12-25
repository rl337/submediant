"""Compare physical and homogenized piano wire sections."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PianoWireStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'piano-wire-study'

    @classmethod
    def get_description(cls):
        return 'Test synthetic piano scale units, bending and winding placement'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Saved synthetic piano controls')
        parser.add_argument('--output', required=True, type=Path, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_piano_wire_trial import PianoWireTrialConfig
        return PianoWireTrialConfig()

    def run(self):
        from submediant.luthier_piano_wire_study import PianoWireMeasurement
        measurement = self.injector.inject(PianoWireMeasurement)
        if self.args.baseline is None:
            report = measurement.baseline()
        else:
            from submediant.luthier_piano_wire_trial import PianoWireTrial
            report = self.injector.inject(PianoWireTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
