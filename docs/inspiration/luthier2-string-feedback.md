# Loaded strings and nonlinear feedback

## Frozen comparisons on d3d0d09

Each test requires finite values, the same initial state and every bound
on the cases below. No alignment search. Agreement with independent
simulations is the target. No instrument or listening calibration.

### XS19 · membrane loading

Will tuning a circular head past an open string produce greater decay
near coincidence? Use the [PMS world string comparison](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_plucked.rs#L1-L31).
Model one 220 Hz, 2 g mode decaying at 1/s, launched at 0.7 m/s.
Keep a 180 N/m bridge spring to ground or to a resting 4 g fundamental
head mode decaying at 25/s. Change only head tension to place the
isolated pole at 170, 220 and 280 Hz (0.16 m radius, 0.3 kg/m²).
At 150 ms require the donor's intrinsic energy at 220 Hz head tuning
below half that with either other head or the rigid load. Require
signed donor displacement within 0.1% relative L2 of a matrix
exponential at 24 kHz, and final energy within 1% relative for each.

### XS20 · asymmetric grazing

Following the same PMS lead, apply a 1400 N/m unilateral bridge spring
above 0.18 mm to the same launched string without the banjo spring.
Compare against adding that force as an output correction alone,
both subtracting the contact force divided by string modal stiffness
from the observed displacement. Match full-record RMS within 1e-10
relative. Over 50 ms require over 10% relative L2 difference after
matching. Start with no receivers, then separately attach resting 2 g
receivers at 220 and 440 Hz, each decaying at 2/s with a 50 N/m
transfer spring. Integrate positive work delivered back to the donor
by the receiver end's displacement term, separately from the spring's
self term. Require zero return muted and over 1e-10 J with each course.
Against adaptive integration require every donor displacement within
0.2% relative L2 and each nonzero return within 1% relative at 24 kHz.

### IR52 · discrete cubic feedback

[GutterSynth](luthier2-sources.md#guttersynth) is a driven Duffing
oscillator, not a physical string. Test its isolated original C++ update
with an external unit pulse train (every 17 ticks, alternating sign),
unit-rate clipping, one active band at a quarter of 48 kHz, Q=1.
Supply the ideal bilinear coefficients. Fix drive gain 0.35, damping
0.25 and smoothing divisor 3. Cross bank feedback gains 0.5 and 1.5
with held-out 1.1. Compare post-distortion state and filter output
before DC rejection for 256 ticks. Require each trace within 1e-5
relative L2 and no resets. Substituting the lower endpoint for held
feedback must miss by over 5% relative on the filtered signal.

### P52a · hysteresis

Test the GutterSynth feedback question separately with a normalized
continuous-time double well. Set x'' = x − x³ − x' + drive + g z,
where z' = 2(x − z). Compare g=0.5 against g=0 with the same filtered
output z. Start x=z=−1, x'=0. Step drive from −1 to 1 by 0.05 and
back, dwelling 50 time units per level. Record pre-filter position and
filter output after each dwell. Require different settled wells at zero
drive in both directions (separation over 1.8), with sign changes
within one drive step of each static fold and a shift outward of at
least 0.2 on each side with feedback. Require unchanged switch indices
on halving the time step from 0.1 to 0.05, maximum absolute state
error below 0.001 against independent adaptive integration, no resets
or clipping and peak displacement below 3 throughout. This does not
validate continuous-time convergence of the plugin's discrete map.

## Findings and scope

The [frozen protocol](https://github.com/rl337/submediant/commit/deb0b961119e69dab8faf5adc1ca68d06d06c476)
and [controls](https://github.com/rl337/submediant/commit/2e4ff0d71ecbc9410bce026142719194ff7fd329)
precede all three providers registered by StringFeedbackConfig.
The numerical comparisons below use the first sample after each update
at its original index. The [stories](../../tests/fixtures/acceptance/grazing)
reject a grounded receiver, fixed feedback or output-only alternative.

### XS19 verified · taloneth_banjo_decay

GrazingSupport evolves donor and head displacements by fourth-order
Runge–Kutta. A fixed anchor keeps the donor's bridge stiffness but
removes the second degree of freedom. The circular membrane frequency
uses the first zero of the order-zero Bessel function times the square
root of tension over areal density, divided by the circumference.
At coincidence 8.13% of the smallest competing energy remained.
Maximum relative energy error was 2.69e-6. This one-mode comparison
does not describe the off-center shape, rim or radiation.

| Support | Tension N/m | Matrix energy µJ | Native energy µJ | Displacement relative L2 |
|---|---:|---:|---:|---:|
| Fixed | — | 346.94395 | 346.94319 | 1.19e-5 |
| 170 Hz | 1515.14 | 329.86487 | 329.86399 | 1.19e-5 |
| 220 Hz | 2537.46 | 26.80296 | 26.80295 | 7.26e-6 |
| 280 Hz | 4110.27 | 337.59514 | 337.59453 | 1.18e-5 |

### XS20 verified · taloneth_sitar_graze

The output-only correction differed by 1.398 relative L2 at equal
RMS with no receivers. Restoring each course produced positive return
with maximum relative work error 0.000167. Work integrates only the
positive part of k times receiver displacement times donor velocity.
It counts repeated exchanges, so it cannot be used as net energy or
an upper bound on input. This is a single unilateral obstacle and one
receiver at a time. A curved contact patch remains untested.

| Feedback | Adaptive return µJ | Native return µJ | Displacement relative L2 |
|---|---:|---:|---:|
| Output correction only | 0 | 0 | 3.62e-6 |
| Grazing only | 0 | 0 | 2.99e-5 |
| Grazing + 220 Hz | 7.535782 | 7.534530 | 9.16e-5 |
| Grazing + 440 Hz | 0.645626 | 0.645567 | 2.29e-5 |

### IR52 verified for the actual oscillator · taloneth_cubic_bank

The original IR52 label “nonlinear string” was incorrect. The
[GutterSynth source by Mads Kjeldgaard and Scott Carver](https://github.com/madskjeldgaard/guttersynth-sc/blob/fb481d47336cdf45c1c19ca8392d982657a8c136/plugins/GutterSynth/GutterSynth.cpp#L237-L305)
provides a discrete cubic oscillator. It has no string to validate.
The direct C++ run used the original filter recurrence, oscillator
update, clipping branch and scaled output. The local host provided
fixed coefficients, a one-sample float buffer, near-zero cleanup and
a pulse driver. Only one band contributed. The ideal bilinear numerator
was (1/3, 0, −1/3), denominator (1, 0, 1/3). No SuperCollider
smoothing ramps, tangent approximation, oversampling filters, or DC
removal are compared. Native CubicFeedback uses a transposed section.

| Bank gain | Post-clip relative L2 | Scaled filter relative L2 |
|---|---:|---:|
| 0.5 | 0 | 3.02e-8 |
| 1.5 | 0 | 3.03e-8 |
| 1.1 held | 0 | 3.71e-8 |

The wrong gain missed by 59.96%. There were no resets. Peak absolute
state was 0.117 or less. Clipping never engaged, so these observations
cannot establish agreement at saturation. The host converts its output
to float, accounting for a small difference from the native double.

### P52a verified for the continuous model · taloneth_well_switch

The static folds occur at ±2((1+g)/3)^(3/2). Without feedback both
fixed steps and the adaptive reference switched at +0.40 and −0.40
(indices 28 and 68). With half-strength feedback all three switched
at +0.75 and −0.75 (35 and 75). Both shifts were 0.35. The largest
distance to the analytic fold was 0.0429. At zero forcing the two
branches remained at least 1.99999 apart. Maximum absolute position
or filter error was 1.70e-11, peak magnitude below 1.649 and reset
and clip counts zero. This establishes coexistence on the tested
double well under a controlled sweep. In GutterSynth the dt control
advances the forcing phase and does not scale both state increments.
It cannot directly serve as this step-refinement control.

## Replay and credit

Run `PYTHONPATH=src:tests python -m acceptance run` followed by an
ID above at the [integrated revision](../requirements/stories/luthier2-experiments.md).
The [fixture](../../tests/fixtures/grazing/targets.npz) SHA-256 is
`961bae208aa2a95bf340668829e37484da04edf8b11c84143fc366b5737fc2a4`.
Only numerical observations are stored. The PMS source (MIT or
Apache-2.0) supplied design questions. The [GutterSynth GPLv3
source](https://github.com/madskjeldgaard/guttersynth-sc/tree/fb481d47336cdf45c1c19ca8392d982657a8c136)
is a separate local build input. No plugin code or binary is embedded.

For a fresh capture, use the [archived controls](https://github.com/rl337/submediant/tree/2e4ff0d71ecbc9410bce026142719194ff7fd329/scripts/grazing)
in a separate checkout. From an empty temporary directory run
`bash /absolute/path/to/scripts/grazing/host.sh /absolute/path/to/guttersynth-sc/plugins/GutterSynth`
with GCC and G++ available. The host verifies both upstream source
hashes before extracting the specified blocks for local compilation.
Run `python /absolute/path/to/scripts/grazing/control.py` there with
NumPy and SciPy. It reads probe.txt and writes targets.npz. Compare
unpacked arrays by the bounds above across numerical environments.
The archived simulations use a matrix exponential and DOP853 with
relative tolerance 1e-10. Numerical resolution and omitted physics
limit these comparisons. They do not justify playing preset changes.
