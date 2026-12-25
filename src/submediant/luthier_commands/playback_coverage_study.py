"""Measure and compare XS01 and XK30 exported playback and block invariance."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PlaybackCoverageStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'playback-coverage-study'

    @classmethod
    def get_description(cls):
        return 'Measure exported playback and block invariance'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen XS01 and XK30 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_playback_coverage_trial import PlaybackTrialConfig
        return PlaybackTrialConfig()

    def run(self):
        from submediant.luthier_playback_coverage_study import PlaybackCoverageMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(PlaybackCoverageMeasurement).baseline()
        else:
            from submediant.luthier_playback_coverage_trial import PlaybackCoverageTrial
            report = self.injector.inject(PlaybackCoverageTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
