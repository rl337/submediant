# Batch 17 · Tongue, breath and colliding reeds

## Design before observation

Base 3f4f4af. These are dimensionless agreement and mechanism tests
on synthetic instruments. Fail a gate to refute that hypothesis, keep
unresolved references separate, and make no playback change.

### REF05 · Source and derivation check

Verify both SHA-256 pins in the
[woodwind register](luthier2-sources.md#woodwind-geometry-controls-and-reed-references).
Tag assumed geometry, fit and provenance individually. Starting at the
time-domain pressure equation, recover the incremental-flow instability
and check against both signs of the [existing inward solver](luthier2-onset.md)
at 1350 and 1500 Pa, 24 and 48 kHz, using 10 and 100 µPa seeds.
Fit log pressure maxima from 100 through 160 ms. Require growth within
0.02 per second and all signs. This is a local equilibrium claim only.

### P71a and XA05 · Separate the controls

Credit [ClarinetModelling](luthier2-sources.md#clarinetmodelling) for
tongue and swept flow, and
[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/reed.rs#L899-L1040)
for keeping level wander outside the bore. Preserve the normalized
AIR03 flow scale, smoothing 0.01, zero bypass. Use time in inverse
angular frequencies of a 200 Hz bore, pressure relative to 3000 Pa
and opening x relative to rest. Sum two mode pressures to get p.
With d = mouth − p, use

    x″ = 64 (1 − d − x) − 3.2 x′
    u = 0.4 max(0,x) d / (d² + 0.0001)^0.25 − swept x′
    pⱼ′ = u − j qⱼ − lossⱼ pⱼ, qⱼ′ = j pⱼ

Use j = 1, 3 and losses 1/22, 0.08. Ideal tongue holds x and x′
at zero until release. Negative opening represents travel into a
closed lay without a contact correction. Compare uniform RK4 at
128 and 256 samples per period against independently integrated
adaptive DOP853 at relative tolerance 1e−10 and absolute 1e−12 for
the release trials.

* P71a. Supply 0.45 from the start. Compare release at 5 or 10 ms
  with swept coefficient 0 or 0.02 over 25 ms. Require exact
  silence until release, first opening above 0.05 and
  a bore rise (first |p| above 0.03 after release,
  either order). Both events must shift 5 ms within one coarse
  tick for each swept coefficient. Require the swept term to change
  peak absolute pressure in the first period by >0.005 at both
  times. Match each event within a coarse tick and peak within
  0.001 of adaptive values at both resolutions. Confirm net flow
  difference from slit equals the signed velocity contribution
  within 1e−12. Use a never-released control.
* XA05. Test mouth fractions 0.36, 0.40 and 0.44 near the
  quasi-static incremental threshold. Start with open tongue and
  zero bore state at release. After 20 flat periods, sample 120
  periods with a 5 Hz sine either added to supply (depth 0.04)
  or applied as gain in dB. Match RMS changes of window levels in
  dB relative to the same flat trace within 0.01 dB by scaling
  the gain depth. Use twelve 50 ms windows. At each resolution
  require unchanged blade and pressure under gain, blade difference
  above 0.01 under pressure, and matching register counts across
  resolutions. Count direct flips between intended, octave and
  twelfth with WindRegister at 0.8 correlation and 1e−5 level
  floor on centered bore samples. Report quiet and unstable windows.
  Verify detector on a known intended to twelfth transition.
  Test whether pressure causes more flips than gain in aggregate.
  Equal counts refute this prediction even if blade motion changes.

### XA19 · Dynamic stop

Extend [P74b](luthier2-reed-resolution.md) with two identical moving
blades. During a short normal impact ignore external forces. Use
reduced mass μ = 10 mg, relative inward speed 0.2, 0.6 or 1 m/s,
Hunt–Crossley force k δ (1 + a δ′) on positive compression δ,
k = 2000 N/m and a = 0.6 s/m. Hold the bypass at 0 or 0.015 with
normalized drop 1.30 throughout. Compare RK4 contact steps at 16,
32 and 64 steps per undamped half-cycle to an independent phase
integral for separation speed. Require decreasing aggregate error,
each finest impulse, rebound speed and energy loss within 0.1%
relative, no tensile force or energy gain, leak flow within 1e−12 of
the P74b parallel contribution and unchanged impact for both leaks.
The comparison targets one collision, without a coupled bore.

## Frozen controls before introducing motion

The [protocol](https://github.com/rl337/submediant/tree/6d2a4f4ad35b0d099c3d249251670bc2edeecb9a)
preceded these observations. Reading time on the first sample
meeting each crossing, DOP853 over four periods at 2048 samples
per period gave the following local references. Times are relative
to release in periods with quantization 1/2048.

| Swept coefficient | Opening | Pressure | First-period peak |
|---|---:|---:|---:|
| 0 | 0.00927734 | 0.03857422 | 0.16163551 |
| 0.02 | 0.00927734 | 0.05175781 | 0.15840352 |

The reference peak shift is already smaller than the P71a prediction.
Keep the original gate. The previous register classifier recognized
one intended to twelfth flip at both resolutions on 10 periods each
of unit cosines or sines (sines used). WIND02 retained all eight
growth signs with worst error 1.88e−5 per second. P74b normalized flow
was 0 sealed and 0.00684095136 with bypass. Integrating v/(1+a v)
from incoming speed to negative rebound gives zero at separation,
since compression starts and finishes at zero. Solving this scalar
relation by bracketing gave the independent targets below.

| Speed m/s | Impulse N s | Rebound m/s | Loss J |
|---|---:|---:|---:|
| 0.2 | 3.85177054e−6 | 0.185177054 | 2.85472941e−8 |
| 0.6 | 1.08343529e−5 | 0.483435294 | 6.31451582e−7 |
| 1.0 | 1.71195018e−5 | 0.711950180 | 2.46563471e−6 |
