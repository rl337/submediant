"""L2-C01 native measurement command."""
from pathlib import Path
from pyiv.command import CLICommand
from .compare import publish_report


class ContactStudyCommand(CLICommand):
    """Save a new equal-delay decimation measurement at each supported contact rate."""
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'contact-study'

    @classmethod
    def get_description(cls):
        return 'Measure L2-C01 mechanical contact rejection, passband and impulse retention'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--baseline",type=Path,help="Compare to the frozen native C01 report")
        parser.add_argument('--output',required=True,type=Path,help='Exclusive-create JSON report')

    def run(self):
        from submediant.luthier_contact_study import ContactMeasurement
        from submediant.luthier_contact_trial import ContactTrial
        if self.args.baseline is None:
            report = self.injector.inject(ContactMeasurement).baseline()
        else:
            report = self.injector.inject(ContactTrial).compare(self.args.baseline.read_bytes())
        publish_report(self.args.output,report)
        print(self.args.output)
