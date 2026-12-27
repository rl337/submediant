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
