# Bow contact after a reflected wave

## Protocol before capture

Start at 804211a. These are isolated velocity and force comparisons at
24 kHz. Require all cases finite and inside each gate. No alignment search.
Do not interpret numerical matches as measured friction or promote them
to playback. Keep the pressure controller separate from SI forces.

* **P03a**. On a single lossless transverse string, a velocity junction
  fed by both ends should reproduce the centered finite difference string
  over a change of direction. With either end suppressed the peak force
  discrepancy should exceed 0.005 N on each position. Require force and
  post-contact relative speed errors below 1e-7 in N and m/s, including
  the lift. Use the two positions and slower reversal below, omitting
  torsion. Check against the original ReturningBow too.
* **XS12**. Given a second string representing circumferential surface
  motion, propagating its return should predict the start of negative
  slip within one sample of an independent two-grid solution. With only
  instantaneous surface admittance, the summed absolute timing error
  should exceed the delayed model by at least two samples. Keep every
  case including the withheld faster reversal. Require the 2× and 4×
  refined references to agree within one sample on every crossing.
  A missing crossing or unstable reference leaves the trial inconclusive.

Use a 160-sample transverse period and 40-sample torsional period with
wave impedances 0.4 and 1.25 N s/m respectively, fixed ends and a
common point at 10% or 20% of length. Apply a shared force, limited
symmetrically to 0.8 × 0.16 N (static and sliding equal). Disable
heating throughout. From rest bow forward at 0.10 m/s for 320 ticks,
then linearly reverse to −0.36 m/s over 80 or 40 ticks. Hold to tick
480, then lift for 160 ticks. Record the first relative velocity below
−1e-8 m/s from tick 320 up to lift. Keep the continuous ramp on finer
clocks. Before inserting any returns the force needed for sticking at
0.10 m/s on the single string is 0.08 N.

* **IR29**. At the [STK comparison](luthier2-reference-controls.md)
  pose (240 Hz, bridge fraction 1/8, normalized speed 0.13, controller
  32, 64 and withheld 96 of 128), predict the first 1000 samples of
  violino's pre-body bridge wave. Compare the entire trace to an
  instrumented Rust run without rescaling. Require relative L2 below
  0.001 per case and peak across cases above 0.01 relative error with
  the original STK-specific SplitBow. This tests a port, not improvement
  in either source instrument.
* **P29b**. At the same pose, sweep controller 16 through 128 in
  steps of 16. Widening the flat region of the friction curve should
  increase the time sticking by over 10% of the observation window
  between endpoints, even after wave returns. Require the native count
  and longest consecutive run to match the Rust host within two samples
  per row. Count ticks 100–999 inclusive with friction coefficient
  exactly one. Without either return the constant mismatch predicts only
  zero or all ticks. Require at least one interior count. Report
  nonmonotonicity separately.
