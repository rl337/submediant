# Moving contact and spatial checks

## Frozen comparisons

Base 804211a. Each bound applies on every designated case. Preserve failures.
No calibration against a physical instrument or change to performance defaults.

* **IR08**. Predict the first 384 samples at 24 kHz from the original
  [NESS](luthier2-sources.md#ness) GuitarString pair coupled by a 500 N/m
  ConnectionZero. Use identical 0.65 m steel wires, 0.3 mm radius,
  70 N tension, 200 GPa, 7850 kg/m³, loss off. Start a 5 g finger at rest
  against the first string with 1 N force and linear unilateral stiffness
  20 kN/m. Compare fixed 0.32 against travel to 0.56, holding out travel
  to 0.18. Require both wires and fingertip within 1% relative L2 at
  fixed receivers on all runs. Holding the contact still must cost over
  5% relative on each moving first wire. Disconnecting must silence the
  otherwise nonzero secondary wire.
* **P08a**. Require the IR08 obstacle comparison plus two independent
  spatial checks. Predict both axes of a pinned wire driven by normal
  and frictional bow forces. Predict a simply supported stretching
  plate compressing sealed air at two launch speeds (1 and 2 m/s).
  Compare modal evolution with independent finite differences at the
  same resolution over 512 samples at 48 kHz. Require relative L2 under
  1e-7 per trace. Suppress friction, stretching or air individually and
  require over 0.001 relative change on the affected output. Restrict
  the plate claim to uniform pressure, excluding full air-grid parity.
* **XS13**. For two equal 4 kN/m supports under 1 N, compare RB01
  equilibrium with a 5 g damped stick crossing both strings and returning
  to level. Apply a single sinusoidal tilt cycle with ±1.5 mm gap per side,
  at 40 and 60 Hz. Require lift and recontact on both strings, a change
  of at least one 24 kHz frame in at least one transition per rate,
  nonnegative loads and RMS total force deviation above 0.001 N over
  the first 5 ms after leveling versus zero to 1e-10 N statically.
  Doubling integration resolution from two to four substeps must change
  dynamic loads by under 0.5% relative L2.
* **P29a**. At 48 kHz, 200 and 600 Hz, sweep bridge fractions 0.003,
  0.024 and 0.127 in the reduced [violino](luthier2-sources.md#violino)
  loop. Compare phase closure against independent exact fractional-tap
  transfer including two register delays and a 0.6 pole. Require pitch
  within 0.01 cent, more than 5 cents flattening relative to unclamped
  at the shortest position and under 0.01 cent difference at 0.127.
  This tests the linear return path without nonlinear pitch locking.
