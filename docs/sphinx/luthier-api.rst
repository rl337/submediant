.. _luthier-native-api:

Luthier comparison API
======================

These native APIs work in an installed wheel without research scripts or corpora.
Reports compare explicitly prepared mono PCM16 24 kHz WAVs; they do not fit,
align or normalize clips. Preparation labels are caller declarations.
Implementation hashes identify concrete classes without claiming a complete
dependency archive. Legacy studies remain checkout-only adapters.

.. testsetup::

   from submediant.luthier_comparison import ComparisonOptions, ComparisonRequest, LuthierConfig
   from submediant.luthier_cli import discover_commands
   from submediant.luthier_commands.compare import CompareCommand
   from submediant.luthier_commands.list_commands import ListCommand

.. automodule:: submediant.luthier_comparison
   :members:
   :undoc-members:
   :show-inheritance:

.. automodule:: submediant.luthier_cli
   :members:

.. automodule:: submediant.luthier_command_base
   :members:

.. automodule:: submediant.luthier_commands.compare
   :members:

.. automodule:: submediant.luthier_commands.list_commands
   :members:
