"""Read-only private R01 verification."""
from pathlib import Path

from pyiv.command import CLICommand

from .compare import publish_report


class ReferenceAuditCommand(CLICommand):
    migration_status = 'native'

    @classmethod
    def get_name(cls):
        return 'reference-audit'

    @classmethod
    def get_description(cls):
        return 'Verify R01 archive identity, preparation and optional recapture hashes'

    @classmethod
    def add_args(cls, parser):
        parser.add_argument('--archive', type=Path, required=True, help='Original private R01 ZIP')
        parser.add_argument('--captures', type=Path, help='Separate directory with four rebuilt sources')
        parser.add_argument('--output', type=Path, required=True, help='New metadata-only report')

    def run(self):
        from submediant.luthier_reference_archive import ReferenceArchiveAudit
        audit = self.injector.inject(ReferenceArchiveAudit)
        publish_report(self.args.output, audit.inspect(self.args.archive, self.args.captures))
        print(self.args.output)
