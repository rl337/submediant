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
of unit sines. WIND02 retained all eight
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

## REF05 verified within the identified derivation

[Chen's constants](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/sheng_constants.m#L20-L38)
and [Tamburlin's report](https://github.com/fedetamburlin/Dynamical-System-Clarinet/blob/2f3501b1d0d1080cf18d94e6a4fa381641d4d6d7/Tamburlin%20Federico_DS_project.pdf)
matched both registered digests. Treat the sheng values by provenance.

* Chen attributes blade length 10 mm, width 2 mm, thickness 0.3 mm,
  clearance 0.01 mm, frequency 470 Hz and pipe radius 3.5 mm to
  Hikichi et al. Table II. These are literature inputs. Neither the
  source file nor this study independently verifies a measured specimen.
* Q = 35 is described as a fit. Rest offset zero is assumed. The
  353 Hz peak is a tuning target. Air temperature and rate are settings.
* The finger hole 20 mm from the reed with radius and wall 1.5 mm,
  slot 24 × 5 mm with 1.5 mm wall and extension 50 mm above its
  centre are assumptions. Preserve them as separate from reed data.

For positive drop b−p the normalized flow is ξ(1−b+p)√(b−p).
At p = 0 its derivative is A = ξ(3b−1)/(2√b) as in equation 27.
Substituting the time derivative of this flow into equation 31 gives
p″ + F₁(Yₘ₁−A)p′ + ω₁²p = 0 to first order. Positive F₁ makes
A > Yₘ₁ the instability condition of equation 32. The listing after
equation 40 instead uses 2b−1 in the numerator. These expressions
disagree even on the sign at b = 0.45. Use the differentiated form
for the [eight checks](../../tests/fixtures/acceptance/reeds/inward_stability.json).
No fitted physical threshold follows from this result.

## P71a refuted on effect size

[5aola's flow balance](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_reed_models/Chatziioannou/calc_chatziioannou.m#L96-L117)
inspired subtraction of swept flow using the opening convention.
File SHA-256 was `63ee423b048fd01ce3f5850fac7e465b3259a002869e4370138481a0e5922572`.
Our tongue is an ideal hold, with no reconstruction of their contact solver.

The [release test](../../tests/fixtures/acceptance/reeds/tongue_release.json)
gave these results relative to release. The held prefix stayed silent,
and both crossings moved exactly 5 ms at constant supply.

| Samples per period | Swept | Opening periods | Pressure periods | Peak |
|---:|---:|---:|---:|---:|
| 128 | 0 | 0.015625 | 0.0390625 | 0.16163688 |
| 128 | 0.02 | 0.015625 | 0.0546875 | 0.15829853 |
| 256 | 0 | 0.01171875 | 0.0390625 | 0.16163561 |
| 256 | 0.02 | 0.01171875 | 0.0546875 | 0.15840297 |

The signed flow residual was below 7e−17. The 0.00323 to 0.00334
peak change missed 0.005 even though the pressure crossing moved.
An independently identified swept area and opening trajectory would
justify a new test. Keep timing and peak as separate observations.

## XA05 refuted on register jumps

The PMS reed source had SHA-256
`cf31c7f513d81abea24397ef36890e1ee44285a4412e3792c9254d1498449ed1`
(MIT or Apache-2.0). Use its control distinction only. The
[breath test](../../tests/fixtures/acceptance/reeds/reed_wander.json)
matched the RMS level changes within 4e−14 dB. Gain preserved both
blade histories and bore pressure exactly. Pressure modulation changed
the opening by at least 0.0855 of rest in every comparison. Across
72 windows per resolution there were no quiet or unstable windows
and zero register flips in either arm. This is insufficient evidence
that choosing gain avoids register changes. A retry needs fingerings
with independently demonstrated competing registers.

## XA19 verified for isolated impacts

[Oscilla's opening model](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/physical/doublereed.ts#L512)
(Apache-2.0) motivates the distinction between closure and blade
motion. Our [collision test](../../tests/fixtures/acceptance/reeds/blade_impact.json)
uses a separate local contact law. RK4 integrates force and dissipated
power with the mechanics, bisecting the separation event. Worst relative
error over the three observables and speeds fell from 4.82e−5 to
3.49e−6 to 2.34e−7 or less. Minimum duration was 0.222 ms. Bypass
flow reproduced the frozen static values. Mechanical parity under
leak is structural because the pressure is fixed and no air load
acts on the blades during contact. Live pressure feedback remains open.

[Pre-intervention controls](https://github.com/rl337/submediant/tree/746794fb92ed25137d36b8d6acde1eebafaf1b37/tests/acceptance/reed.py)
and test_reed_motion retain the analytical references and adverse
provider checks. No third-party code or recordings are included.
Rights for the MATLAB projects and report remain unconfirmed.
