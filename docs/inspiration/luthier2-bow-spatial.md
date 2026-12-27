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

## Findings

The [frozen protocol](https://github.com/rl337/submediant/commit/386d3e1cc2a01f84912b5c10c60613d4161001b7)
and [independent measurements](https://github.com/rl337/submediant/tree/038f830ecf31764742dae262efe0d8af78bfcd43/scripts/spatial)
preceded the native changes. BowSpatialConfig owns the four providers in
[bow_spatial.py](../../src/submediant/bow_spatial.py). The
[executable stages](../../tests/fixtures/acceptance/spatial) use the
existing ribbon and phase providers from BowMotionConfig and TineResponseConfig.
[Unit tests](../../tests/test_bow_spatial.py) substitute a stationary finger,
an unclamped path, a static bow and a vented plate.

### IR08 verified · taloneth_sliding_network

Credit the University of Edinburgh's MIT-licensed
[GuitarString](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/GuitarString.cpp)
and [ConnectionZero](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/ConnectionZero.cpp).
The original host used 65 interior samples per wire and coupling
index 48. Its three displacement channels in metres are midpoint A,
midpoint B and the finger, sampled after coupling. For the two sweeps,
keeping the original finger fixed cost 31.87% and 37.69% relative to
the moving first wire. The receiver was nonzero in all three cases.

MovingStop uses second differences and a scalar discrete energy gradient
for repulsive contact. The contact weights move each step. The junction
exchanges equal and opposite forces after the stop update. Worst relative
errors were 7.52e-14, 1.54e-13 and 6.61e-14 respectively. Removing the
spring left the receiving wire exactly silent. This verifies a lossless
pair on the host's lattice, excluding frets, finger damping and audio output.

### P08a verified within reduced geometry · taloneth_spatial_modes and taloneth_sliding_network

The finger case above supplies the moving obstacle test. Inspired by NESS
[BowedString](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/BowedString.cpp)
and [PlateEmbedded](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/PlateEmbedded.cpp),
the next two comparisons use our **independent spatial equations**.
On 31 interior nodes a normal ramp and velocity-dependent friction drive
orthogonal displacement. A separate 9 by 9 interior plate uses global
tension proportional to summed squared edge differences, a biharmonic
bending term and uniform pressure proportional to mean displacement.
These are complete sine transforms of pinned grids. They test basis
change and interactions at fixed resolution. They do not establish
continuum convergence, parity with NESS bow friction, or equivalence to a
3D air solver.

Relative trace errors were below 7.49e-15 normal, 7.11e-15 tangential
and 2.34e-14 on the plate. Removing friction lost the entire transverse
signal. Removing stretching or venting the cavity cost at least 1.748
or 1.768 relative respectively.

### XS13 verified · taloneth_stick_crossing

StickCrossing splits compliance into symmetric and differential terms.
When one support lifts the other carries only its own unilateral load.
A 0.8 N s/m dashpot opposes normal stick velocity. RB01 preserves the
1 N applied load within 4.45e-16 N. Four substeps per frame give these
transition frames, counting from zero. Each sequence alternates lift
and recontact. Leveling starts after one cycle, at frame 600 or 400.

| Rate | Static A / B | Moving A / B | Residual RMS |
|---|---|---|---|
| 40 Hz | 18, 283 / 318, 583 | 18, 301, 468, 651 / 187, 302, 348, 651 | 1.327 N |
| 60 Hz | 12, 189 / 212, 389 | 12, 237, 374, 460 / 141, 460 | 0.933 N |

Both supports lifted and returned. No force went negative. Integration
refinement changed force by at most 0.266%. Residual here measures
oscillation of normal force. String audio after the crossing is untested.

### P29a verified · taloneth_clamped_return

Credit [violino's delay split](https://github.com/knoguchi/violino/blob/50a2123c1191245e2bb04dddeb8737cb4f827052/violino-core/src/string.rs#L42-L57).
The two-sample segment minimum applies after four samples of global
correction. At 200 Hz the independent phase root moved from 200.419
to 199.344 Hz at fraction 0.003, a drop of 9.314 cents. At 600 Hz
the drops were 38.188 and 3.829 cents at 0.003 and 0.024. Neither
ordinary position moved. Summing unwrapped phase delays with BowLoop
agreed within 3.08e-12 cent. These are linearized calculations. The
separate original Rust pressure study tests the driven junction.

## Replay

Use the [integrated revision](../requirements/stories/luthier2-experiments.md)
for the four story IDs above with `PYTHONPATH=src:tests python -m acceptance run`.
For original captures check out the independent measurement revision linked
above in a separate tree. Obtain NESS source at the linked SHA. In an empty
directory run `bash /absolute/path/to/scripts/spatial/build.sh /absolute/path/to/ness/src`
with GCC and G++. From that Submediant checkout run
`PYTHONPATH=src:tests python scripts/spatial/controls.py /absolute/path/to/pair.txt`.
The archived program writes the observation fixture there. Compare arrays
by the stated tolerances across numerical environments. The live stages
also check the digest of the committed capture.
