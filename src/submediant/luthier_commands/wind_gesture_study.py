"""Measure wind gestures against frozen passive bore and envelope references."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class WindGestureStudyCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'wind-gesture-study'

    @classmethod
    def get_description(cls):
        return 'MOVE23, MOVE24 and P43 wind gesture clocks'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--baseline', type=Path, help='Frozen instantaneous gesture baseline')
        parser.add_argument('--output', required=True, type=Path, help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_wind_gesture_study import WindGestureMeasurement
        from submediant.luthier_wind_gesture_trial import WindGestureTrial
        if self.args.baseline is None:
            report = self.injector.inject(WindGestureMeasurement).baseline()
        else:
            report = self.injector.inject(WindGestureTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output, report)
        print(self.args.output)
