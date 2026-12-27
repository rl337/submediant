# Gong strain and steelpan energy transfer

## Frozen protocol on a4ece8c

Numerical agreement only. Use all cases and no realignment. Require
finite traces. P15a was already verified in the [port study](luthier2-ports.md)
and is outside these comparisons.

* **NF21**. With no direct force on the high transverse mode, increasing
  launch energy should increase the fraction converted to that mode.
  Use the original VKGong strike and Verlet functions on two unit-mass
  coordinates at 100 and 300 Hz and one quasistatic Airy stress field.
  Set the curvature offset and damping to zero. Set the symmetric
  interaction matrix to 100000 times [[1, 0.35], [0.35, 0.75]], with
  dimensionless stiffness parameter 2. Inject a 1 ms raised cosine into
  the low mode at 48 kHz, sweeping total impulse 0.5, 1.0 and 1.5 in
  mass-normalized units. Compare signed displacements and centered
  velocities every 0.5 ms from 5 to 40 ms. Require each nonzero channel
  within 1e-6 relative L2 of the direct host and peak upper energy
  fraction within 1e-6 absolute. Require strictly increasing post-hit
  energy and peak fractions, with the largest over four times the
  smallest. No fitted parameters or claim of measured gong geometry.
* **P21a**. Cross that stress field on and off with full strike durations
  1 and 3 ms and rates 24 and 48 kHz at fixed 1.5 impulse. Hold duration
  in seconds. Apply the same trace bounds, require the disconnected
  upper mode silent to 1e-12 and peak upper fraction above 1e-5 only with
  coupling. Require nonzero strain energy with the field, total energy
  drift below 1% after the hit, and under 5% relative change in peak
  upper fraction on doubling rate at either duration. Measure both
  durations independently. The stress potential is part of stored
  energy and is not a third vibrating oscillator.
* **XK17**. A phase-locked second harmonic should be able to grow from a
  steelpan fundamental while charging the source for the transfer.
  Use real, energy-normalized rotating amplitudes with quadratic
  injection into the second mode, gain 15/s and initial fundamental
  amplitudes 0.5 and 1. Compare reciprocal, one-way and disconnected
  cases every millisecond through 80 ms against analytic envelopes.
  Require errors below 1e-7 in amplitude, relative total energy drift
  below 1e-8 in the passive cases, at least 10% transfer when connected,
  at least 10% artificial growth one-way and zero disconnected transfer.
  This tests a reduced resonant pair after launch, excluding radiation.

## Independent references

[VK-Gong](https://github.com/rodrigodzf/VKGong/tree/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3)
is an unofficial mirror published by rodrigodzf under
[CC BY-SA 4.0](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/LICENSE).
Used its original [raised cosine](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/matlab/VK-Gong/Code/Excitation%20and%20damping%20functions/Common/StrikeExcitation.m)
and [time integrator](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/matlab/VK-Gong/Code/Time%20integration%20functions/Common/ftime_imperfect_verlet.m)
unchanged under Octave 9.4. Inputs are synthetic. No bundled example
data, original source, instrument geometry or fitted coefficients are
redistributed. The [trace](../../tests/fixtures/gongs/state.npy) comprises
downsampled numerical output, with centered velocity and four metadata
columns added. It is available under the same CC BY-SA 4.0 terms.

Time zero labels the first output of the update, corresponding to
force sample zero. The two samples on each side of a reporting instant
supply the centered derivative. First sampled energy, peak upper fraction,
peak strain fraction and maximum relative total drift after release follow.

| kHz | ms | Field | Impulse | Energy | Upper | Strain | Drift |
|---:|---:|---|---:|---:|---:|---:|---:|
| 24 | 1 | off | 1.5 | 1.110588 | 0 | 0 | 0.000158 |
| 24 | 1 | on | 1.5 | 1.110556 | 0.008916 | 0.063668 | 0.000183 |
| 24 | 3 | off | 1.5 | 1.001121 | 0 | 0 | 0.000108 |
| 24 | 3 | on | 1.5 | 0.999818 | 0.008643 | 0.057846 | 0.000104 |
| 48 | 1 | off | 1.5 | 1.110577 | 0 | 0 | 0.000039 |
| 48 | 1 | on | 0.5 | 0.123397 | 0.000312 | 0.007759 | 0.000040 |
| 48 | 1 | on | 1.0 | 0.493585 | 0.003927 | 0.029804 | 0.000042 |
| 48 | 1 | on | 1.5 | 1.110554 | 0.008843 | 0.063793 | 0.000046 |
| 48 | 3 | off | 1.5 | 1.001046 | 0 | 0 | 0.000027 |
| 48 | 3 | on | 1.5 | 0.999762 | 0.008581 | 0.057651 | 0.000025 |

For XK17 the [PMS mallet](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1361-L1375)
uses a product of two fundamental quadratures to excite upper modes.
PMS inspired the one-way control. Here the phase-locked envelopes obey
dy/dt = g x². Reciprocal feedback adds dx/dt = −g x y.
Then x² + y² is constant. From x(0) = A and y(0) = 0 the solution
is A times sech and tanh of A g t. Without feedback x stays constant
and y grows linearly. This is a mechanism check, excluding the PMS
oscillator phases, decay, noise and radiation.

## Results

The [protocol](https://github.com/rl337/submediant/commit/60439826d6cf873271c4f9bc2c6af97bac45ebf0)
and [controls](https://github.com/rl337/submediant/commit/293520d53117b3e8265ca1027c3472fe0d0822b1)
precede the new [GongMotionConfig providers](../../src/submediant/gong_motion.py).
StressModes takes real symmetric stress fields and updates staggered
velocities. HarmonicExchange integrates normalized amplitudes with
fourth-order Runge–Kutta. Both are offline. [Substitution checks](../../tests/test_gong_motion.py)
reject a weakened field and a one-way pair.

* **NF21 verified** · `taloneth_gong_launch`. The signed channels
  matched within 2.34e-12 relative error. At 48 kHz the first sampled
  energy increased by at least 0.3701 normalized units per step.
  Peak upper fraction increased from 0.0312% through 0.3927% to
  0.8843%, a factor of 28.315. Maximum absolute fraction error was
  below 2.34e-14. This is the original integration kernel with a
  synthetic tensor, excluding prediction of a particular gong's modes.
* **P21a verified** · `taloneth_gong_duration`. Across eight settings
  the signed channels matched within 2.10e-12 relative error, fraction
  error was below 2.91e-14 and the impulse matched within 1e-12.
  Without stress coupling the upper mode remained silent. With it the
  peak upper share was at least 0.858% and peak strain share at least
  5.76%. Peak upper share changed by at most 0.823% across rates.
  Total drift stayed below 0.0183%. The longer strike reduced injected
  energy at fixed impulse. Keep that difference separate from stress
  transfer when comparing strike durations.
* **XK17 verified** · `taloneth_pan_budget`. Maximum absolute amplitude
  error was below 5.11e-10, passive relative energy drift below
  2.76e-10. With input amplitudes 0.5 and 1 the second mode received
  28.84% and 69.50% of initial energy. With no return the total grew
  by 36% and 144%. Disconnecting left the upper mode silent. This
  does not establish a physical gain for a steelpan.

## Replay

Run `PYTHONPATH=src:tests python -m acceptance run` and a story ID at
the [integrated revision](../requirements/stories/luthier2-experiments.md).
To regenerate the original fixture, check out the [archived controls](https://github.com/rl337/submediant/tree/293520d53117b3e8265ca1027c3472fe0d0822b1/scripts/gong22)
separately. Place the two upstream functions linked above in a directory
named `originals` in that checkout and run from its root.

```sh
OPENBLAS_NUM_THREADS=1 octave-cli -qf --eval "addpath('scripts/gong22');addpath('originals');capture('capture.txt');"
PYTHONPATH=src:tests python scripts/gong22/measure.py capture.txt
```

SHA-256 checks follow. The two original Octave runs produced identical
numerical files. Keep the committed checksum for the acceptance runner.
For a new math library compare the arrays under the numerical gates
before considering any changed bytes.

| File | SHA-256 |
|---|---|
| StrikeExcitation.m | `828af3f7acdd784e260121a4d0f3e0b2133009bcc43bda6407a9c4e84477040e` |
| ftime_imperfect_verlet.m | `9521ae31bde6ed5e750bdfd75c5cd62bc2c0277c02c8b6c790336cff7257a41c` |
| state.npy | `040c8c2f64189c052e48bfd6f8b4d6ff5b35f8dc948c23e6d9ae98b2c4792db3` |
| PMS mallet.rs, MIT or Apache 2.0, inspection only | `b6917b7170a4b2c3eaef8f906083f93b0b6004b39a792a44912f9c7782b67b91` |
