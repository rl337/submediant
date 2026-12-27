# Contact, release and moving bridges

## Frozen comparisons

Base d3d0d09. Each question uses absolute agreement with independent
controls, without fitting. Check every stated setting. Fail the question
if any gate misses. None of the comparisons establishes perceptual quality.

* **XS16**. A harp disc can graze intermittently while frequency changes
  do separate work. Start a 2 g, 200 Hz mode at rest at positive peak
  displacements 0.4, 0.5, 0.6 and 1 mm. Change stiffness instantly to
  raise pitch a semitone. Cross a disengaged disc with a 0.5 mm gap,
  2000 N/m unilateral spring. Compare 480 samples at 24 kHz against
  exact piecewise harmonic flight. Require zero reaction when disengaged
  or at and below clearance, repeated contacts otherwise, maximum reaction
  error below 0.001 N, relative energy drift below 0.001 and retuning work
  within 1e-10 J of the stiffness jump at unchanged displacement. Disc
  potential already stored at release is excluded from pedal work.
* **XS17**. At common partials, release offset should change cancellation
  independently of steady beating for unison and octave courses. Start a
  200 Hz string then a partner at 200, 201, 400 or 402 Hz, delayed by
  either 0 or 30 ticks at 24 kHz. Observe equal analytic partials at
  400 Hz on the first and the partner's closest harmonic. Compare complex
  sum magnitude at the second onset with 2 for simultaneous release
  and zero for delayed release to 1e-8. Measure modulation of squared
  magnitude over the following second. Require constant power to 1e-8
  for exact tuning and a 2 Hz peak within 0.01 Hz, span over 3.99 and
  offset-independent depth within 1e-8 for detuning.
* **XS18**. Afterlength pressure, bridge movement and a fretless stop
  can produce equal uncoupled pitch but different energy beyond the
  bridge. Start with 0.6 and 0.2 m segments, density 0.002 kg/m and
  tension 72 N. Raise pitch by one and two semitones via static tension
  from a centered transverse press (axial stiffness 4000 N/m), transferring
  speaking length to the afterlength, or shortening from the nut. Drive
  only the speaking mode by 1 N for 0.5 ms. Couple the two modal masses
  by 60 N/m. Over 480 ticks at 24 kHz require pitch within 0.001 cent,
  press geometry and force balance within 1e-8 N, each segment's energy
  within 1e-5 relative L2 of an independent state transition and the
  three afterlength energy traces to differ pairwise by over 2% relative
  L2 for each target. Check zero coupling silences the receiver.
* **P31a**. Two strings with separate bridge settings should reproduce
  the original GayageumSynth loops during both abrupt and smoothed
  retuning. Start both at 220 Hz with triangular excitation of peak 0.5
  and inspect 6144 ticks at 44100 Hz. String one changes from 0.60 to
  0.55 m at tick 1024, string two from 0.75 to 0.82 m at tick 2048,
  keeping individual frequency times length constants of 132 and
  165 m/s. Compare direct frequency commands with independent bridge
  commands on ringing strings. Require each relative L2 error under
  0.01 over its own changed suffix and under 0.001 before its change.
  The two host suffixes must differ by over 10% per string. Swapping
  the native order must only permute outputs within 1e-12.

## Evidence and scope

The [protocol](https://github.com/rl337/submediant/commit/edda1836b6431ccd4df84c7b21e5e331aad8d64d)
precedes the [controls](https://github.com/rl337/submediant/commit/c9478b0ae0ad70998dd3fabd4124c22f90cb300b).
[CourseMotionConfig](../../src/submediant/course_motion.py) owns the four
providers. The [acceptance actions](../../tests/acceptance/courses.py)
also use PluckTransferConfig's existing MovingString. Run
`PYTHONPATH=src:tests python -m acceptance run` with the individual
story ID from the [integrated revision](../requirements/stories/luthier2-experiments.md).
[Substitution tests](../../tests/test_course_motion.py) reject an absent
disc, synchronized releases, a weakened coupling and a shared bridge.
No playback presets changed.

### XS16 verified · taloneth_fork_disc

[PMS harp](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L1614-L1630)
(MIT or Apache 2.0, SHA256 `99af5ccb34e6aba2a9332ca982240cc4b2d10a9273eb1cfb2c20cee5d97407c0`)
motivated retuning a physical string. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/harp.cc#L469-L480)
(Apache 2.0, SHA256 `290e1546fe3d0dffc80a74a5bfb0d49f7499dbd3cd997d375b8e4cfcc921713a`)
motivated the engagement and amplitude conditions. Our unilateral
spring probes reaction, without Pajupilli's upper-mode redistribution.

DiscContact uses velocity Verlet. The independent solution joins two
sinusoidal arcs at the same position and velocity. All four disengaged
traces were silent. Work matched the analytic value exactly at the
reported precision with or without the spring. Maximum relative drift
was 3.08e-5 including spring potential.

| Peak mm | Work µJ | Engaged peak N | Contact ticks in both solutions | Peak absolute error N |
|---|---|---|---|---|
| 0.4 | 30.9415 | 0 | 0 | 0 |
| 0.5 | 48.3461 | 0 | 0 | 0 |
| 0.6 | 69.6184 | 0.2 | 94 | 6.08e-5 or less |
| 1 | 193.3843 | 1 | 152 | 1.81e-4 or less |

Both active cases returned to contact four times after release.

### XS17 verified · taloneth_course_beat

[PMS world strings](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_plucked.rs#L1-L31)
(MIT or Apache 2.0, SHA256 `ac40dd1934b69d74c44c2fcfe26b51870017992dd0c1923cabce48343778be80`)
suggested the paired-course and afterlength comparisons. Both use
original analytic or numerical references, without instrument samples.

PairedPartial adds unit complex oscillations at the shared harmonic.
The 30-tick offset is half a cycle at 400 Hz. In each of the four
pairings the simultaneous magnitude was 2 and delayed magnitude was
below 1.23e-16. At 200 and 400 Hz partner fundamentals the power span
stayed below 3.56e-15 at either offset. At 201 and 402 Hz the power
span was 4 and the peak was at 2 Hz in both cases, matching the
difference frequency. The one-second Fourier grid resolves integer Hz.
The cancellation result applies only to the selected partials.

### XS18 verified · taloneth_afterlength

SplitLength models the press as a static path extension, treating the
lengthened path as a single mode beyond the bridge. The shortened
fretless portion on the nut side is excluded. SegmentMotion integrates
in the coupled normal basis. An independent matrix exponential in
physical coordinates predicts both segment energies, excluding shared
spring potential. Coupling was disabled in a separate control, giving
zero receiver energy for all six settings.

| Rise | Peak afterlength energy in µJ, press / bridge / stop | Minimum pairwise relative difference | Worst energy error |
|---|---|---|---|
| 1 semitone | 1.075 / 1.969 / 1.388 | 0.553 | 1.53e-13 |
| 2 semitones | 0.878 / 2.629 / 1.470 | 0.645 | 7.09e-14 |

Maximum uncoupled pitch error was 3.85e-13 cent and tension imbalance
below 2.85e-14 N. No dynamic hand impedance, extra finger node or
instrument-specific bridge calibration was assumed.

### P31a verified · taloneth_bridge_bank

[David Hilowitz's GayageumSynth](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L50-L236)
provided two directly hosted strings under [MIT](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/LICENSE).
The cpp and header SHA256 values respectively were
`e08b57499103f863699e5f824425b52ea7259679373cbd32ba4f11e4944d8505`
and `475d51749d35525dbdf85533ea350ad20cd3855421aa2f0f9d2ee83344703fc5`.
BridgeBank retains a separate length and slope per string. Native
delay slew was 1 or 0.001 per tick. The two-tap mix was 1/3, loop gain
0.999 and return gain 0.9995. The original single-precision trace
and native double-precision trace are aligned at sample zero without
level fitting. All errors are relative L2.

| String | Prefix error both paths | Step suffix error | Smooth suffix error | Host path contrast |
|---|---|---|---|---|
| 1 | 1.99e-7 | 1.92e-7 | 2.51e-5 | 1.277 |
| 2 | 3.68e-7 | 7.28e-7 | 1.64e-5 | 1.166 |

Reordering produced identical per-string results. These probes exercise
isolated strings without plugin effects. For replay compile the
[archived host](https://github.com/rl337/submediant/blob/c9478b0ae0ad70998dd3fabd4124c22f90cb300b/scripts/course/host.cpp)
and upstream GayageumString.cpp with g++ 14.2.0, C++17, O2 and both
the original source directory and the [previous JUCE helper directory](https://github.com/rl337/submediant/tree/85f75c2efda76b523756784790ba9a9aa411bfbb/scripts/transfer)
on the include path. Only min, max and clamp use standard C++ substitutes.
Binary stdout is little-endian float32 in direct then gradual order,
two interleaved channels. Two captures reproduced the
[fixture](../../tests/fixtures/courses/bridges.f32) byte for byte with
SHA256 `70e61b08ce3532a88c703aaee981159de2a700f35f128e351804ffe5681e226e`.
