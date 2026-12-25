"""RE20, CORE10 and CORE11. Measure native edit and reconstruction fidelity."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PlaybackFidelityStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'playback-fidelity-study'

    @classmethod
    def get_description(cls):
        return 'Measure playback resolution and native equipment reconstruction'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Detailed session report')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_playback_fidelity_trial import FidelityTrialConfig
        return FidelityTrialConfig()

    def run(self):
        from submediant.luthier_playback_fidelity_study import PlaybackFidelityMeasurement
        if self.args.baseline is None:
            report, _ = self.injector.inject(PlaybackFidelityMeasurement).baseline()
        else:
            from submediant.luthier_playback_fidelity_trial import FidelityTrial
            report = self.injector.inject(FidelityTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
