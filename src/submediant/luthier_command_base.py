"""Compatibility boundary for checkout-only historical research commands."""
from pathlib import Path
import importlib
import sys
from pyiv.command import CLICommand


def checkout_root():
    root = Path(__file__).resolve().parents[2]
    return root if (root/'scripts/instrument_study.py').is_file() and (root/'pyproject.toml').is_file() else None


class LegacyStudyCommand(CLICommand):
    """Forward one historical parser through a pyiv CLICommand lifecycle.

    Concrete subclasses declare names and lazy ``invoke(arguments)`` adapters.
    Tokens are passed unchanged. Missing source checkouts return exit 2; cached
    scripts from another checkout are rejected. Scientific algorithms remain in
    the legacy module until explicitly migrated behind an injected service.
    """
    needs_injector = False
    checkout_only = True
    migration_status = 'legacy-adapter'
    name = ''
    description = ''

    @classmethod
    def get_name(cls):
        if not cls.name: raise ValueError('Abstract study adapter')
        return cls.name

    @classmethod
    def get_description(cls): return cls.description+' [checkout-only legacy adapter]'

    def run(self):
        root=checkout_root()
        if root is None:
            print(f'{self.get_name()} requires a Submediant source checkout and its research dependencies; this command is not a packaged modeling service.',file=sys.stderr)
            self._exit_code=2
            return
        # Resolve the owning checkout, not a similarly named installed scripts package.
        added=str(root) not in sys.path
        if added: sys.path.insert(0,str(root))
        try:
            package=importlib.import_module('scripts')
            expected=(root/'scripts').resolve()
            if any(Path(p).resolve()!=expected for p in package.__path__):
                raise ValueError('Research scripts namespace belongs to another checkout; use a fresh process')
            for name,module in tuple(sys.modules.items()):
                if name.startswith('scripts.') and getattr(module,'__file__',None):
                    if not Path(module.__file__).resolve().is_relative_to(expected):
                        raise ValueError('Cached research module belongs to another checkout: '+name)
            code=self.invoke(self.args.arguments)
            self._exit_code=0 if code is None else code
        finally:
            if added: sys.path.remove(str(root))
