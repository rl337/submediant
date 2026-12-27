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

## Measurement and replay

The [frozen protocol](https://github.com/rl337/submediant/commit/9461a7a273ca2553e57d8c594e92c953481726e5)
preceded the [host and controls](https://github.com/rl337/submediant/tree/70827e1d351aa46085cfc99f9d18a038ba248af9/scripts/returns).
In a separate checkout of that control revision, run
`bash scripts/returns/capture.sh /path/to/violino-core/src` with rustc
1.85.1. The host checks SHA-256 of the three modules, adds a Boolean
observation without altering the loop, and runs twice. Compare its printed
file with `tests/fixtures/returns/bridge.bin`. Both runs gave SHA-256
`29665aa4affdc8f14509b90915de07a6c18ea71d8a007e9f79f884e57f47b802`.
Each row is 1000 little-endian float32 and unsigned byte pairs (bridge,
stick), in ascending controller order. At that same revision run
`PYTHONPATH=src:tests python scripts/returns/control.py` for the original
values and displacement checks.

For the integrated comparison, follow the [executable revision](../requirements/stories/luthier2-experiments.md).
Use `PYTHONPATH=src:tests python -m acceptance run` with each ID below.
[ReturnsActions](../../tests/acceptance/returns.py) injects SurfaceBow
and PressureBow from [BowReturnConfig](../../src/submediant/bow_return.py)
alongside BowMotionConfig's ReturningBow and AcousticModelConfig's
SplitBow. [Substitution tests](../../tests/test_bow_return.py) remove the
nut, suppress twist returns and pin pressure at the middle setting.

## Physical string results

[xirtus's PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L625)
motivated the two returns and surface motion (MIT or Apache 2.0). All
numerical constants and grid measurements here are local. At the contact
node of each fixed-end grid, take the centered velocity from its next and
previous displacement. Solve for the force that makes the sum of those
velocities equal the bow speed, then clip to the friction bound. The
candidate instead schedules reflected velocity waves and adds the
mobility times force to both outgoing waves in each field.

**P03a verified** (`taloneth_bow_ends`). The grid launch was 0.08 N.
Maximum force discrepancy from the existing physical ReturningBow was
1.39e-17 N. Both positions had zero force throughout lift.

| Position | Force error (N) | Slip error (m/s) | Without bridge (N) | Without nut (N) |
|---|---|---|---|---|
| 10% | 1.63e-15 or less | 5.33e-15 or less | 0.1224 | 0.0690 |
| 20% | 4.00e-15 or less | 1.14e-14 or less | 0.0922 | 0.0800 |

**XS12 verified** (`taloneth_bow_twist`). First negative slip times in
24 kHz ticks after reversal began. For the instantaneous comparator,
add 0.4 m/(N s) at the contact with no stored twist. Its four times
matched the displacement control exactly.

| Position | Ramp ticks | 2× grid | 4× grid | Instantaneous | Returning |
|---|---|---|---|---|---|
| 10% | 80 | 49 | 49 | 51 | 49 |
| 10% | 40 | 28.5 | 28.5 | 30 | 29 |
| 20% | 80 | 55 | 54.75 | 60 | 55 |
| 20% | 40 | 33.5 | 33.5 | 37 | 34 |

Summed absolute timing error fell from 12.25 to 1.25 ticks, maximum
returning error 0.5 tick. The peak surface speed difference between the
two models exceeded 0.074 m/s on every case. This establishes numerical
agreement at a fixed friction cap. A physical prediction would require
measured torsional impedance, damping and surface temperature.

## Pressure and bridge results

[knoguchi's violino](https://github.com/knoguchi/violino/blob/50a2123c1191245e2bb04dddeb8737cb4f827052/violino-core/src/string.rs#L42-L57)
and its [fourth-power friction law](https://github.com/knoguchi/violino/blob/50a2123c1191245e2bb04dddeb8737cb4f827052/violino-core/src/bow.rs)
provided the direct Rust target (MIT or Apache 2.0). Use a 0.6 pole,
0.95 gain and delays of 12 and 84 ticks read on the next tick. The
flat region ends at absolute mismatch 0.25 divided by slope, where
slope is five minus four times normalized pressure. [Cook and Scavone's
STK control](luthier2-reference-controls.md) uses a different pole,
offset and limiting behavior at this clock.

**IR29 verified** (`taloneth_pressure_bridge`). Relative L2 for SplitBow
was 0.29592, 0.26836 and 0.18605 on 32, 64 and 96 respectively. Single
precision PressureBow matched each captured bridge sample exactly on
this host. This is a direct comparison at integral splits without
the body filter or calibrated bow force.

**P29b verified** (`taloneth_pressure_stick`). Counts and longest runs
matched the Rust observations exactly. All were interior and counts
rose monotonically here. Endpoint change was 18.89 percentage points.
This tests the coefficient reaching one, not a general slip detector.

| Controller | Sticking ticks of 900 | Longest run (ticks) |
|---|---|---|
| 16 | 171 | 12 |
| 32 | 191 | 13 |
| 48 | 213 | 14 |
| 64 | 236 | 17 |
| 80 | 269 | 21 |
| 96 | 295 | 24 |
| 112 | 322 | 26 |
| 128 | 341 | 35 |
