.. _luthier-cli:

Luthier commands
================

One entry point discovers separate pyiv command objects. The installed ``luthier``
command and ``python -m submediant.luthier_cli`` share it. From a checkout,
``python3 scripts/instrument_study.py luthier`` preserves environment bootstrapping.

.. code-block:: console

   luthier --help
   luthier list --json
   luthier compare reference.wav candidate.wav --output build/report.json --performance matched
   luthier family-body --help
   luthier docs check

.. doctest::

   >>> from submediant.luthier_cli import discover_commands
   >>> commands = discover_commands()
   >>> sorted(name for name in ('compare', 'list', 'docs') if name in commands)
   ['compare', 'docs', 'list']
   >>> commands['compare'].migration_status
   'native'
   >>> commands['family-body'].checkout_only
   True

``compare`` accepts equal-length mono PCM16 WAVs at 24 kHz, at most ten seconds
by default. It writes exclusive-create JSON and does not align, normalize, fit
or promote anything. Preparation labels are caller declarations, not audited
performance provenance. Existing outputs fail rather than being replaced.

Historical research commands are explicitly labeled checkout-only adapters.
Their parsers own stage-specific arguments and help. They require the source
checkout, optional research dependencies and any registered study artifacts;
discovery establishes none of those data prerequisites.

Adding a command
----------------

Implement a lightweight ``CLICommand`` subclass with ``get_name``,
``get_description``, ``add_args`` and ``run`` in ``submediant.luthier_commands``.
Scientific work belongs in a constructor-injected service. Do not override
``execute``: pyiv owns cleanup and exit handling. Discovery must not fit models,
read recordings or initialize solvers. Duplicate names fail explicitly.

See :mod:`submediant.luthier_commands.compare` for a native command and
:mod:`submediant.luthier_command_base` for historical adaptation semantics.

For API contracts and extension examples, see :doc:`luthier-api`,
:doc:`luthier-configurations`, :doc:`luthier-parameters` and
:doc:`luthier-performances`. :doc:`luthier-inventory` covers package declarations.
Native comparison also preflights input-file bytes and candidate-count limits.
The default file bound is 2 MB and at most 32 candidates.
