"""Documentation commands exposed through the single Luthier entry point.

``luthier docs check`` generates the declaration inventory, builds HTML with warnings
as errors, and executes Sphinx doctests. Install the ``docs`` extra first. This
checkout-only adapter does not initialize physics solvers or read recordings.
"""
from submediant.luthier_command_base import LegacyStudyCommand


class DocumentationCommand(LegacyStudyCommand):
    """Build documentation, execute examples, or report static docstring coverage.

    Examples:
        >>> DocumentationCommand.get_name()
        'docs'
        >>> DocumentationCommand.checkout_only
        True
    """
    name='docs'
    description='Build Sphinx docs, run doctests and inspect API coverage (requires docs extra)'
    @staticmethod
    def invoke(arguments):
        from scripts.luthier_documentation import main
        return main(arguments)
