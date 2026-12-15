.. _luthier-configuration:

Dependency injection and Config extension
=========================================

Config subclasses own bindings and immutable option providers. Services receive
typed constructor dependencies. Create a fresh Config for each independent run;
reuse the class, not configured singleton caches. Overrides belong on the owning
``get_*`` hook. Additional ``configure`` logic calls ``super().configure()``.

An override that changes executed analysis
------------------------------------------

.. doctest::

   >>> from pyiv import get_injector
   >>> from submediant.luthier_comparison import LuthierConfig, LuthierComparison
   >>> from submediant.reference_energy_bands import ReferenceBandOptions
   >>> class SixteenBands(LuthierConfig):
   ...     def get_reference_band_options(self):
   ...         return ReferenceBandOptions(target_bands=16)
   >>> comparison = get_injector(SixteenBands()).inject(LuthierComparison)
   >>> comparison.analyzer.options.target_bands
   16
   >>> import numpy as np
   >>> samples = np.random.default_rng(337).normal(0, .05, 24000)
   >>> measured = comparison.analyzer.energy.analyze_samples(samples, sample_rate=24000)
   >>> schema = comparison.analyzer.fit(measured)
   >>> schema.options.target_bands
   16
   >>> default = get_injector(LuthierConfig()).inject(LuthierComparison)
   >>> default.analyzer.options.target_bands
   11

Sixteen changes the requested reporting resolution; it does not change an
optimizer objective or promise exactly sixteen resolvable energy regions.

Replacing an implementation
---------------------------

.. doctest::

   >>> class AuditedComparison(LuthierComparison):
   ...     """Example extension retaining the original constructor contract."""
   ...     def protocol_label(self):
   ...         return 'audited'
   >>> class AuditedConfig(LuthierConfig):
   ...     def get_comparison_class(self):
   ...         return AuditedComparison
   >>> get_injector(AuditedConfig()).inject(LuthierComparison).protocol_label()
   'audited'

The command objects are composition boundaries and may resolve a service from
their supplied injector. Scientific services must not use injectors as service
locators. Option objects must not become bags of service instances or callbacks.

Config families
---------------

* :class:`~submediant.studio.StudioConfig` composes imported sequence playback.
* :class:`~submediant.equipment_studio.EquipmentStudioConfig` composes typed
  musical performances, native instrument factories, interpretation and effects.
* :class:`~submediant.physical_modeler.PhysicalModelerConfig` composes supported
  compilation/fitting/diagnostics paths. Family adapters remain explicitly bounded.
* :class:`~submediant.instrument_candidate.CandidateConfig` composes standalone
  candidate playback, independently of fitting and corpus access.
* :class:`~submediant.reference_energy_bands.ReferenceBandConfig` and
  :class:`~submediant.instrument_timbre.TimbreAnalysisConfig` own measurements.
* :class:`~submediant.luthier_violin_candidate.ViolinCandidateConfig` extends
  the numerical-body hierarchy; higher-resolution options require qualification,
  not merely a successful injection.

Each Config's pydoc lists its own hooks and concrete default providers. Inherited
hooks remain available from its documented bases. Do not widen registered numeric
protocol bounds simply to make an override construct successfully.
