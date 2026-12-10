"""Run the examples attached to the pedal and splitter Python APIs."""
import doctest

from submediant import combination_splitter, pedal_model


def load_tests(loader, tests, pattern):
    for module in (pedal_model, combination_splitter):
        tests.addTests(doctest.DocTestSuite(module))
    return tests
