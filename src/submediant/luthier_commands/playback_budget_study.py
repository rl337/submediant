"""CORE08 and CORE09. Time physical edits in the native equipment studio."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class PlaybackBudgetStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'playback-budget-study'

    @classmethod
    def get_description(cls):
        return 'Compare full and reduced guitar and cello studio playback'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Detailed session report')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    @staticmethod
    def default_config():
        from submediant.luthier_playback_budget_trial import PlaybackBudgetTrialConfig
        return PlaybackBudgetTrialConfig()

    def run(self):
        from submediant.luthier_playback_budget_study import PlaybackBudgetMeasurement
        if self.args.baseline is None:
            report, _ = self.injector.inject(PlaybackBudgetMeasurement).baseline()
        else:
            from submediant.luthier_playback_budget_trial import PlaybackBudgetTrial
            report = self.injector.inject(PlaybackBudgetTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
