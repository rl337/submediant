"""Luthier: Submediant physical modeling and reference-conditioned analysis.

Run through: python3 scripts/instrument_study.py luthier --help
"""
import sys
from hashlib import sha256
from pathlib import Path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(reference, candidates, output, performance, legacy=False, *, config=None):
    """Compatibility API; callers may supply a fresh LuthierConfig subclass."""
    from pyiv import get_injector
    from submediant.luthier_comparison import ComparisonRequest, LuthierComparison, LuthierConfig
    from submediant.luthier_commands.compare import publish_report
    if output.exists():
        raise ValueError('Output exists; preserve prior evidence')
    service = get_injector(config if config is not None else LuthierConfig()).inject(LuthierComparison)
    result = service.run(ComparisonRequest(reference, tuple(candidates), performance, legacy))
    publish_report(output, result)
    print(output)


def main(arguments=None):
    from submediant.luthier_cli import main as run
    arguments=list(sys.argv[1:] if arguments is None else arguments)
    code = run(arguments)
    if code or any(arg in ('--help','-h') for arg in arguments):
        raise SystemExit(code)
    return code
