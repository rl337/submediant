"""Collect executable Python docstrings alongside the ordinary regression suite.

Only importable package modules are collected. ``>>>`` examples execute; plain
Markdown/code blocks do not. Imports failing due to missing dependencies fail
the suite rather than silently reducing coverage.
"""
import doctest
import importlib
from pathlib import Path
import unittest


def load_tests(loader, tests, pattern):
    root=Path(__file__).resolve().parents[1]/'src'
    for path in sorted((root/'submediant').rglob('*.py')):
        if path.name=='__main__.py': continue  # Executable launcher, not an importable API.
        name='.'.join(path.relative_to(root).with_suffix('').parts)
        if name.endswith('.__init__'): name=name[:-9]
        module=importlib.import_module(name)
        tests.addTests(doctest.DocTestSuite(module))
    return tests


class DocumentationHarnessTests(unittest.TestCase):
    def test_a_wrong_example_is_a_failure(self):
        parser=doctest.DocTestParser()
        example=parser.get_doctest('>>> 2 + 2\n5\n',{},'deliberately-wrong','fixture',0)
        runner=doctest.DocTestRunner()
        runner.run(example,out=lambda text:None)
        self.assertEqual(runner.failures,1)
