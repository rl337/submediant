"""Machine-readable command inventory without initializing scientific services."""
import json
from pyiv.command import CLICommand


class ListCommand(CLICommand):
    """List discovered command objects without initializing scientific services.

    ``luthier list --json`` reports migration status, checkout availability and an
    explicitly unchecked prerequisite-readiness state. Availability does not imply
    recordings, fitted kernels or optional research packages are present.

    Examples:
        >>> ListCommand.needs_injector
        False
    """
    migration_status='native'
    needs_injector=False
    @classmethod
    def get_name(cls): return 'list'
    @classmethod
    def get_description(cls): return 'List commands, migration status and checkout availability'
    @classmethod
    def add_args(cls, parser): parser.add_argument('--json',action='store_true')
    def run(self):
        from submediant.luthier_cli import discover_commands
        from submediant.luthier_command_base import checkout_root
        rows=[dict(name=name,description=cls.get_description(),migration=getattr(cls,'migration_status','native'),checkoutOnly=getattr(cls,'checkout_only',False),available=not getattr(cls,'checkout_only',False) or checkout_root() is not None) for name,cls in sorted(discover_commands().items())]
        for row in rows:
            row['availabilityReason']='implementation_accessible' if row['available'] else 'checkout_required'
            row['prerequisiteReadiness']='unchecked'
        if self.args.json: print(json.dumps(rows,indent=2))
        else:
            for row in rows: print(f"{row['name']}: {row['description']} ({'available' if row['available'] else 'requires source checkout'})")
