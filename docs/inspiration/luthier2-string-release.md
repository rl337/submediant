# Separating contact from string identity

## Frozen comparisons

These are absolute agreement tests on isolated components. Every row must
pass. None measures improvement, listening quality or a production preset.
Use double precision except for the external Rust host. Treat analytic controls
as exact to roundoff. All indices start at zero.

* **IR30**. On [GuitarPhys](luthier2-sources.md#guitarphys) steel string 6 at
  48 kHz, prescribe a one-semitone slide from MIDI 42 at 1/512 semitone per
  sample. Release at entry with normalized speed 0.2 or 0.9. Predict both
  pre-gain decay caps within 1 µs, both high-frequency loss commands within
  0.00001 and exact first and exclusive last crown samples across 512 ticks.
  Compare directly to the instrumented single-precision Rust string with
  fixed pick, no sympathetic input or vibrato. Expect faster release to
  shorten both caps by over 20 ms without shifting the crown.
* **P09a**. Reproduce [Faust](luthier2-sources.md#faustlibraries) normalized
  pluck forces for unit distance scale, stiffness 2, viscous coefficient
  0.1 per sample. Travel from rest through ±(0.09, 0.10, 0.11, 0.8, 1)
  with either endpoint moving. Check both signed outputs and zero net
  reaction within 1e-12 against hand arithmetic. Separately partition
  120 propagation samples at bow positions 0.2, 0.5 and 0.875. First
  returns from both ends must agree exactly with hand-counted paths,
  and a complete transit and return must stay at 240 samples. Exclude
  chain overhead, interpolation and bow friction.
* **P03c**. Following [PMS](luthier2-review-strings.md), recover eight modal
  weights 1/n from quarter and fifth length plucks, rejecting geometry
  magnitudes below 0.05. Resynthesize at 0.31 length on 110 and 147 Hz
  courses with pedal shifts of 0 and 1 semitone. Compare every weight
  with an independent triangular-string sine projection (normalized
  to 1/n envelope) within 1e-7 and mode frequencies within 1e-8 Hz.
  Landing applies 20/s amplitude damping for 30 ms at midspan,
  proportional to squared modal displacement there. Require odd-mode
  energy ratio exp(-1.2) and even ratio one within 1e-10 across identities.
  Board unloading is assessed independently below.
* **XS04**. For a fixed half-sine pull at 48 kHz (1 N, 96 ticks and held-out
  1.3 N, 144 ticks), apply a negative rectangular unloading impulse
  of 0.1 mN s over 24 ticks and/or positive nail impulse of 0.04 mN s
  over two ticks at separation. A 220 Hz underdamped 0.02 kg bridge
  mode with 25/s amplitude loss starts at rest. Compare signed input
  impulse and power centroid of bridge velocity (960 ticks from pull
  start, rectangular window including DC, sampled just after each
  kick) with independent Green function convolution. Require agreement
  within 1e-10 N s and 0.01 Hz for all four combinations per attack.
  Each isolated addition must move centroid by over 0.1 Hz at both
  speeds. These impulse sizes are hypotheses, not empirical estimates.
