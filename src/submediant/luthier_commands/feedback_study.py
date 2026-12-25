"""AIR09 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class FeedbackStudyCommand(CLICommand):
    """Save a new feedback history and gain cadence measurement."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'feedback-study'

    @classmethod
    def get_description(cls):
        return 'Measure AIR09 feedback history and gain cadence'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native AIR09 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_feedback_study import FeedbackMeasurement
        if self.args.baseline is None:
            report = self.injector.inject(FeedbackMeasurement).baseline()
        else:
            from submediant.luthier_feedback_trial import FeedbackTrial
            report = self.injector.inject(FeedbackTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
