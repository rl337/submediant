# Loop phase, loss and remote propagation

## Frozen protocol

Base d3d0d09. These are agreement tests on isolated models at 24 kHz.
Every condition applies to the worst case unless specified. No playback settings change.

* **XS21**. Cross a first-order allpass (off or pole 0.5) with a two-tap
  loss filter (second weight 0 or 0.5). Each enabled stage should detune a
  nominal 1000 Hz loop by over 10 cents if its delay is ignored.
  Shorten ideal propagation to restore the fundamental within 0.01 cent.
  Predict resonances 1–4 within 0.01 cent of an independent impulse
  response and phase-closure search, including the uncorrected loop.
  The corrected fourth must retain over 20 cents of stretch with dispersion
  and stay within 0.01 cent of harmonic without it. Bypass must stay in tune.
* **P06a**. Require the XS21 phase result plus three separate controls.
  A unit pulse split at 1/8, 1/4 and 3/8 of a 48-sample period must
  return from each fixed end inverted at exactly the two complementary
  delays. A subtractive pickup with a 12-sample gap must null harmonic
  four below 1e-10 amplitude while passing the fundamental above unity.
  A 12 by 8 interval fixed rectangular grid at axial Courant number
  1/√2 must predict the first 64 center traces for modes (1,1),
  (5,3) and (9,5) within 1e-9 absolute of direct grid evolution.
  A nondispersive continuum prediction must miss at least one mode
  by over 1% in frequency.
* **P31b**. Set three otherwise identical MovingString loops at 250,
  500 and 1000 Hz to 0.24 s T60. Include the half-sample cubic
  interpolator, two-tap average, gain and 0.9996 return. Launch a single
  sine cycle per string. Measure the fundamental by complex projection
  per period then regress amplitude in dB from 20 to 200 ms. Require
  within 5% of target at every pitch after correcting total loss.
  Gain from nominal period alone must miss over 5% on at least one
  string. Keep the same excitation and other parameters.
* **P32b**. A distributed spring with bending stiffness should return
  energy from a remote radiator that a one-way overlay cannot. Use
  seven internal masses joining a donor and receiver, retaining adjacent
  stretch and second-difference bending. Compare damping rates 4 and
  90/s at the receiver after one donor velocity impulse. Across 1200
  frames require relative velocity-trace error below 1e-4 on both
  endpoints against independent matrix evolution, no relative energy
  gain above 1e-6, donor difference above 1% relative under remote
  damping and receiver difference above 1% when bending is removed.
  Remote damping must leave the one-way donor unchanged within 1e-12.

## Independent controls before the intervention

Use the [acceptance measurements](../../tests/acceptance/loops.py).
The impulse comparator unwraps the Fourier phase of a 128-frame impulse
with the allpass and moving average applied as separate recurrences.
Zero-pad to 16384, interpolate crossings of full turns on the resulting
grid. Use 24 samples of propagation before correction. The raw and
phase-compensated frequencies are below in Hz.

| Pole | Mix | Raw modes | Corrected modes |
|---|---|---|---|
| Off | 0 | 1000, 2000, 3000, 4000 | 1000, 2000, 3000, 4000 |
| Off | 0.5 | 979.592, 1959.184, 2938.776, 3918.367 | 1000, 2000, 3000, 4000 |
| 0.5 | 0 | 892.268, 1801.212, 2731.861, 3680.647 | 1000, 2024.907, 3079.924, 4158.094 |
| 0.5 | 0.5 | 875.872, 1767.355, 2679.384, 3608.806 | 1000, 2024.907, 3079.924, 4158.094 |

Split controls use 6/42, 12/36 and 18/30 samples. With a 48-sample
sine period the subtractive pickup should yield √2 at the fundamental
and zero at harmonic four. The second samples at the grid center from
a two-level equal initial displacement were 0.88980536, 0.35849752,
−2.08979021. Use the full, unshifted center traces.

The unchanged MovingString (PluckTransferConfig) at constant delays
95.5, 47.5 and 23.5, with gain 0.001 raised to period/(0.24 × 24000),
gave 0.238064, 0.229817 and 0.182336 seconds. Keep the full sequence
of one-period projections from 20 ms through the last complete cycle.

Nine equal unit masses have stretch and bending coefficients 2250000
and 350000 per second squared. Pin the endpoints elastically at 170
and 220 Hz. Set velocity damping to 2/s except the receiver. Initialize
donor velocity at 1 m/s and all else at rest. Exponentiate the first-order
state matrix at one sample. Changing receiver damping gave relative
donor difference 0.192776 against the light case, falling below 2e-13
when the donor equation ignored branch forces. Removing bending changed
the light receiver by 1.317913 relative. Use all samples from time zero.

## Findings and credit

The [protocol](https://github.com/rl337/submediant/commit/0ab9af2a40fe08515be780000d6fc54ab9bf7b81)
and [controls](https://github.com/rl337/submediant/commit/dcdb51fc84d5ba9b99da0dbf13c808f9c9a6b0c4)
precede the intervention. External projects contributed ideas only.
All numerical targets use the native baseline, analytic limits or
independent simulations above, without third-party recordings or code.

### XS21 verified · taloneth_tuned_loop

Cook and Scavone's [STK Twang](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Twang.cpp#L70)
motivated compensating phase rather than subtracting a nominal tap.
[StifKarp](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/StifKarp.cpp#L74)
suggested separating the dispersion filter and pickup. LoopTuning
solves phase closure with ideal propagation, one optional first-order
allpass and a two-tap filter. All eight rows reproduced the four
control frequencies above to the printed precision. Maximum difference
was 0.0000104 cent. Active raw paths missed the fundamental by at least
35.696 cents. After compensation the fundamental error stayed below
2e-9 cent. The fourth retained 67.107 cents of stretch with dispersion
and zero without. Bypass produced no pitch error. This test does not
include propagation interpolation or a fitted stiffness curve.

### P06a verified · taloneth_separate_returns and taloneth_tuned_loop

STK's [Bowed](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Bowed.cpp#L103)
and [Mesh2D](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Mesh2D.cpp)
motivate distinct path and grid tests. WaveObservation returned the
three impulse pairs exactly. The pickup passed 1.414214 amplitude at
the fundamental and under 1.51e-15 at harmonic four. The rectangular
grid dispersion relation predicted the direct center traces within
3.65e-14. The continuum approximation missed by up to 1.0103%.
These comparisons cover the stated fixed boundaries and the phase law
above. They do not replicate STK's complete instrument or edge filters.

### P31b verified · taloneth_string_tails

David Hilowitz's [GayageumSynth gain calculation](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L110-L132)
and [feedback path](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L221-L232)
distinguish a pitch-dependent gain and a separate feedback loss.
Our experiment uses the [existing delay](../../src/submediant/pluck_transfer.py)
and 0.9996 return rather than the upstream 0.9995. Divide nominal gain
by the product of return gain, cosine of π/period and half-sample
cubic magnitude (9 cos x − cos 3x)/8 at x = π/period. Reject settings
requiring active gain.

| Hz | Before (s) | Applied gain | After (s) |
|---:|---:|---:|---:|
| 250 | 0.238064 | 0.89208560 | 0.23999985 |
| 500 | 0.229817 | 0.94647161 | 0.23999919 |
| 1000 | 0.182336 | 0.98051159 | 0.23999731 |

Worst relative miss fell from 24.027% to 0.00112%. The correction
covers fixed pitch and fundamental decay. Upper partials and a moving
bridge require separate controls.

### P32b verified · taloneth_remote_spring

PelleJuul's [Yaybahar](https://github.com/PelleJuul/yaybahar/blob/53cb71b465509732add3e04f9575c194203d4641/source/Yaybahar.cpp#L23-L100)
and [distributed spring](https://github.com/PelleJuul/yaybahar/blob/53cb71b465509732add3e04f9575c194203d4641/source/Spring.cpp#L30-L50)
motivated a reduced single branch with resonant endpoint masses.
SpringPath computes equal, opposing stretch forces and local curvature
forces, then steps twice per sample with fourth-order Runge–Kutta.
Worst relative endpoint error was 3.74e-6 or less, including the
one-way cases. No coupled run exceeded its initial energy. Changing
receiver damping changed the coupled donor by 0.192776 relative and
the one-way donor by zero. Suppressing bending changed the light
receiver by 1.317912 relative. These tests establish reactive loading
for the chosen coarse chain. No membrane geometry or calibrated
propagation speed is inferred.

## Replay

Use the [integrated revision](../requirements/stories/luthier2-experiments.md)
with `PYTHONPATH=src:tests python -m acceptance run` and one ID above.
LoopPhaseConfig owns [the three new providers](../../src/submediant/loop_phase.py).
PluckTransferConfig supplies MovingString in both T60 runs.
[Boundary and substitution checks](../../tests/test_loop_phase.py)
reject uncorrected tuning, a single-point pickup, nominal gain and
a detached donor.
