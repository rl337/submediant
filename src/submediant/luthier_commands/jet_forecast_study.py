"""Measure and compare RE14 and RE15 dry onset forecasts."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class JetForecastStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'jet-forecast-study'

    @classmethod
    def get_description(cls):
        return 'Forecast dry onset from independent jet prefixes'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Compare against frozen RE14 and RE15 evidence')
        parser.add_argument('--output', type=Path, required=True, help='New JSON report')

    def run(self):
        from submediant.luthier_jet_forecast_study import JetForecastMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(JetForecastMeasurement).baseline()
        else:
            from submediant.luthier_jet_forecast_trial import JetForecastTrial
            report = self.injector.inject(JetForecastTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
