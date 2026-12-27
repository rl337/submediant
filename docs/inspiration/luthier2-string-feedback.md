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
