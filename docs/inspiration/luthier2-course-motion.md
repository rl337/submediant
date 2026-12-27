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
