.. _luthier-parameter-contracts:

Parameters, units and qualification
===================================

Physical parameters, numerical controls, measurement protocols and performance
controls have different owners. Similar names do not make them interchangeable.
Model properties are not inferred from display labels or descriptive prose.

Physical hypotheses
-------------------

Metres, seconds, hertz, pascals and N/m must remain explicit in physical types.
Normalized positions such as pluck/pickup fractions are fractions of a declared
speaking length; they are not fixed instrument coordinates unless the model says
so. Effective damping or gain may be fitted compensation rather than a recovered
material property. Unknown string length, tension and density remain ``None`` in
the initial ukulele probe, not guessed measurements.

.. doctest::

   >>> from submediant.plucked_string_model import OpenString
   >>> string = OpenString('string-1', 67)
   >>> string.length_m is None and string.tension_n is None
   True
   >>> from submediant.luthier_fholes import FHoleShape
   >>> round(FHoleShape().length_m * 1000)
   70

Numerical options
-----------------

Mesh factors, DOF budgets, eigenvector inventory, retained modal tiers and
oversampling are numerical controls. They must not be optimized as if they were
instrument dimensions. Cluster completion may retain more modes than a requested
tier; an inventory cap does not establish convergence.

.. doctest::

   >>> from submediant.luthier_fixed_boundary import FixedBoundaryOptions
   >>> from submediant.luthier_numerical_refinement import NumericalRefinementOptions
   >>> FixedBoundaryOptions(900000, (1, 2, 3, 4)).factors
   (1, 2, 3, 4)
   >>> NumericalRefinementOptions((256, 384, 512), 640).eigenvectors
   640

Changing registered settings requires a new protocol and new qualification.
Do not interpret these examples as an instruction to launch a large solve.

Measurement and fitting
-----------------------

Reference-energy bands are derived from the reference only. Candidate-only energy
remains part of the error over the full frequency domain. Historical eleven-band
objectives remain reproducible; new partitions cannot retroactively improve old
scores. Performance matching is required for supported reference-conditioned
comparisons, while authored auditions preserve their own musical controls.

Modeling budgets count actual residual evaluations. Corpus roles and previous
exposure are evidence, not tunable parameters. Freeze a candidate before opening
nontraining evaluation and report boundary minima as bounded results.

Performance parameters
----------------------

Velocity, bow pressure, shaped amplitude, color, contact, pedal state and future
vocal gestures must retain family-specific meanings. A shared musical intention
does not imply one physical law. In the existing bowed implementation, a shaped
stroke envelope follows a shared absolute stroke clock across linked notes and
does not attenuate already-stored body/room energy.

Full constructor signatures and defaults are in the API reference. Explicit
runtime validation is authoritative for bounds; versioned protocols may accept
only enumerated combinations rather than every intermediate numeric value.
