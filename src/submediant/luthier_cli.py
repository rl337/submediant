"""Single pyiv command entry point; injector resolution stays at this boundary."""
import argparse
import importlib
import inspect
import pkgutil
import sys
from pyiv import get_injector
from pyiv.command import CommandRunner, CLICommand


def discover_commands():
    """Return command names/aliases mapped to lightweight pyiv command classes.

    Only the trusted ``submediant.luthier_commands`` package is searched. Import
    errors, duplicate names and incomplete pyiv discovery fail visibly. Discovery
    does not prove corpus availability or create an injector.

    >>> discover_commands()['compare'].get_name()
    'compare'
    """
    # pyiv handles discovery. Validate names here instead of accepting ambiguity.
    commands=CommandRunner().discover_commands('submediant.luthier_commands')
    if not commands: raise RuntimeError('No Luthier commands discovered')
    # pyiv 1.1.1 silently skips import failures and overwrites duplicate names.
    # Fail closed for our own bounded, trusted command package.
    package=importlib.import_module('submediant.luthier_commands')
    declared={}
    modules=[package]+[importlib.import_module(m.name) for m in pkgutil.iter_modules(package.__path__,package.__name__+'.')]
    for module in modules:
        for _,cls in inspect.getmembers(module,inspect.isclass):
            if cls.__module__!=module.__name__ or not issubclass(cls,CLICommand) or inspect.isabstract(cls): continue
            for name in (cls.get_name(),*cls.get_aliases()):
                if name in declared: raise ValueError('Duplicate Luthier command: '+name)
                declared[name]=cls
    if commands!=declared: raise RuntimeError('Incomplete Luthier command discovery')
    return commands


def main(arguments=None, *, config=None):
    """Dispatch CLI tokens, optionally using a caller-supplied fresh Config.

    ``arguments=None`` reads ``sys.argv[1:]``; a sequence permits programmatic
    invocation. Native commands receive one injector from ``config`` or a fresh
    default LuthierConfig. Checkout-only adapters retain their own historical
    parsing and lifecycle. ``--help`` exits with status zero through argparse.
    Operational failures propagate rather than being presented as success.

    Use a new Config instance per invocation so cached bindings cannot leak
    between experiments. Scientific services receive constructor dependencies;
    this entry point is the composition boundary.
    """
    argv=list(sys.argv[1:] if arguments is None else arguments)
    commands=discover_commands()
    parser=argparse.ArgumentParser(prog='luthier',description='Submediant modeling and analysis commands')
    sub=parser.add_subparsers(dest='command',required=True)
    for name,cls in sorted(commands.items()):
        legacy=getattr(cls,'checkout_only',False)
        child=sub.add_parser(name,help=cls.get_description(),description=cls.get_description(),add_help=not legacy)
        if legacy: child.add_argument('arguments',nargs=argparse.REMAINDER)
        else: cls.add_args(child)
    # The legacy parser owns ALL tokens after its command, including --help.
    if argv and argv[0] in commands and getattr(commands[argv[0]],'checkout_only',False):
        parsed=argparse.Namespace(command=argv[0],arguments=argv[1:])
    else:
        parsed=parser.parse_args(argv)
    cls=commands[parsed.command]
    injector=None
    if getattr(cls,'needs_injector',True):
        from .luthier_comparison import LuthierConfig
        injector=get_injector(config if config is not None else getattr(cls, 'default_config', LuthierConfig)())
    # CLICommand.execute owns lifecycle and cleanup exactly once. pyiv 1.1.1's
    # runner also cleans up and suppresses configuration errors, so do not use run().
    return cls(parsed,injector=injector).execute()


if __name__=='__main__':
    raise SystemExit(main())
