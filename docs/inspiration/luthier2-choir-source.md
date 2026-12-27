# Choir control and operator history

## Protocol frozen before the interventions

Agreement experiments at 66cdc32. All gates must pass in each study.
No fitting or post-alignment. Synthetic isolated inputs only. No playback
or singer calibration claims. No instrument presets or performances.

* XA14. At fixed jaw, a flow observer should separate timing, gain and
  aspiration. At 24 kHz use six cycles of 120 samples, with the first
  60 open on a raised cosine and a silent remainder. Independently
  alternate lengths by ±4 samples or gains by ±0.08, or introduce
  0.04 fractional breath amplitude using random signs opposed across
  the symmetric open pulse (seeds 11 and 17). Include dry and combined
  cases. Expect exact cycle spacing, gain and normalized residual per
  pulse within 1e−9. The analytic reference uses symmetry to cancel
  breath in the pulse projection. No true timing marks go to the observer.
* XA15. A bounded change of front area should bring the first resonance
  closer to a nearby section target without moving every vowel. Use equal
  half-length tubes at 343 m/s with a closed inlet and open lips. Front
  to rear area ratios 0.30 and 0.50 represent rounded and open controls.
  Bass, tenor, alto, soprano lengths in cm are 17.8, 16.8, 15.5, 14.5
  and test fundamentals in Hz are (150,190), (165,200), (370,440),
  (410,500). For lower parts seek twice the fundamental only within
  ±20% area. Upper parts open toward 1.03 times fundamental with up to
  50% added area. Compare fixed and adjusted poles with transfer matrix
  zeros within 1e−6 Hz, record R1/f0, require at least one improvement
  over 1 Hz per section, no regression and one unchanged case. No dispersion.
* IR27 and IR28. Compare the same synthetic pair with both related
  scalar FM engines at 24 kHz. On each of eight 64-frame windows measure
  normalized RMS and complex means at 187.5, 562.5 and 937.5 Hz. Require
  each vector's relative error below 0.0001 at two host partitions
  (512 and 37+90+385), with identical partition outputs and repeated
  upstream captures. Carrier step 1/128, modulator step 1/64, 3/16 cycle
  depth, both initially zero phase, two-sample mean feedback scaled by
  2^−shift. Carrier gain ramps from zero to 0.5 then holds. Baseline shift
  4, attack 128 frames. Reserve shift 2 for Dexed and attack 256 frames
  for Android. Require using the baseline on each reserve to miss at
  least one window by over 1%. Q24 table rounding and interpolation make
  this a bounded observation comparison, not a bit match.
