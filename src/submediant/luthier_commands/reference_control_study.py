"""REF20, IR06, NF56 and NF62 reference measurements."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ReferenceControlStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'reference-control-study'

    @classmethod
    def get_description(cls):
        return 'Check stationary envelopes, bow feedback, complex doublets and pipe boundaries'

    @staticmethod
    def default_config():
        from submediant.luthier_reference_control_trial import ControlTrialConfig
        return ControlTrialConfig()

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--captures',type=Path,required=True,help='Paired external fixture directory')
        parser.add_argument('--baseline',type=Path,help='Frozen reference controls')
        parser.add_argument('--output',type=Path,required=True,help='New JSON report')

    def run(self):
        from submediant.luthier_reference_controls import ReferenceControlMeasurement
        if self.args.baseline is None:
            report, _ = self.injector.inject(ReferenceControlMeasurement).baseline(self.args.captures)
        else:
            from submediant.luthier_reference_control_trial import ReferenceControlTrial
            report = self.injector.inject(ReferenceControlTrial).compare(
                self.args.captures,self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
