# Tine motion, pickup and feedback timing

## Frozen protocol

Use external numerical observations where no equivalent isolated stage exists at
[c5b915d](https://github.com/rl337/submediant/tree/c5b915d0dbf86f029cd52c6ef3107be2ff6bcb71).
No playback defaults change. Hold geometry, stroke, sample clock and readout fixed
within each comparison. Two identical captures must hash alike.

* XK08. A one-way tonebar should leave both intrinsic axes unchanged yet
  alter the apparent beat depth and decay seen by a pickup. Exercise isolated
  [Pajupilli rotations and bar drive](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tinepiano.cc#L715)
  at 220 and 440 Hz, second axis +2 Hz, bar −3 Hz, 24 kHz for two seconds.
  Project vertical + sideways + bar before any flux curve. Measure peak-to-trough
  50 ms RMS dB in the first half second and first vs last half-second RMS
  loss in dB. Disconnect drive as baseline. Require axis residual below 1e-9,
  both changes above 0.02 dB per case, and all four readings per case within
  1e-6 dB of the host.
* P36a. Given calibrated sinusoidal displacement, nonlinear flux geometry
  should predict held harmonics where a velocity pickup fails. Borrow the
  [global gain separation](luthier2-sources.md#jstolberg-rhodes) and use
  Pajupilli's isolated pickup on synthetic cycles with two geometries.
  Train on displacements 0.8 and 0.3 mm, reserve 0.5 mm. Fit log magnitudes
  H1–5 with a common gain. Require worst held error below 0.1 dB,
  linear control above 10 dB and geometry within 2 percent.
* P36b. A free key trim can conceal the wrong strike law. With calibrated
  pickup geometry and two unknown sensitivities, set each trim using only
  strength 0.6. Compare fundamental at 0.25 and 1 against a linear strike
  control, using the [hammer stage idea](luthier2-sources.md#jstolberg-rhodes).
  Both laws must fit the anchor within 1e-6 dB. Each held linear error must
  exceed 0.5 dB and each calibrated power-law error must stay below 0.05 dB.
* P37a. In a reduced [Tines-style feedback path](luthier2-sources.md#tines)
  adjacent taps have nonlinear phase and attenuation. Solving phase with
  the feedback pole included should improve on plain period tuning. At
  24 and 44.1 kHz, sweep periods 10 plus 0, 0.25, 0.5 and 0.75 samples,
  with and without a 0.55 pole. Independently project a settled tone after
  one pass. Require full-loop phase closure within 0.001 cent equivalent,
  uncompensated filtered error above 50 cents per case, and predictions
  within 1e-7 sample and 1e-7 dB of both measured stage responses.
  Report fractional loss separately from filter loss. This tests phase
  closure at the target frequency, excluding transient pole settling and
  any inference about a physical tine.

## Evidence and replay

[Protocol a62e68e](https://github.com/rl337/submediant/commit/a62e68e3cd195db4099bb7f49a5dec67c8d9c5de)
precedes [capture and baseline 138ba97](https://github.com/rl337/submediant/tree/138ba970f9f2fc490c136740ecc408f4655a4983/scripts/tine).
Use that revision in a separate checkout with GCC, NumPy and SciPy.
Run `python scripts/tine/capture.py /path/to/pajupilli build/tines > control.json`,
then `python scripts/tine/baseline.py control.json`. Use the pinned Apache 2.0
[Pajupilli source](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tinepiano.cc)
by jyrkialakuijala, SHA-256
`2d0c92b34cc8a21e97161dde92bd68e4fa4b4de65ecda50320e0c0f1dd0842dd`.
The host slices only lines 641–645, 695–696, 710–722 and 725–730.
It supplies free-mode initial conditions and substitutes standard double
precision power for fastPow. Two captures gave identical raw little-endian
double bytes (`4637588e48e2f72143c780fbdb32038b5f5c384560508504ca26850a32a04e1e`)
and [measurements](../../tests/fixtures/tines/control.json)
(`2c3b2b9397c91c23e6a6b5db2e190edb75234630b4dadc478960ce4a0b07b571`).
Hashes identify the original captures. Library roundoff can change fresh
bytes, so use the numerical limits above for independent agreement.
The [Rhodes](luthier2-sources.md#jstolberg-rhodes) and [Tines](luthier2-sources.md#tines)
projects inform the comparisons only. Neither supplies code or recordings.

Run `PYTHONPATH=src:tests python -m unittest test_tine_response` for the
[current stages](../../tests/fixtures/acceptance/tines), including substituted
providers. The [services](../../src/submediant/tine_response.py) operate
offline. These verification probes establish agreement with synthetic targets
and sensitivity to the named controls only.

## XK08 verified on one-way tonebar drive

Use first tick after launch, no hammer, felt, damper or additional modes.
Initial displacements are 1, 0.24 and 0 with zero quadrature, loss rates
1, 1.3 and 3 per second respectively. Switch the positive drive coefficient
from zero to 12 per second after dividing by mass and angular frequency.
Both host and native models retained exactly the same intrinsic motion across
the switch. Native beat depth and loss matched all host readings within
1.6e-11 dB. Apparent decay in a projected signal cannot identify mechanical
energy exchange. There is no reciprocal reaction here.

| Hz | Beat off → on (dB) | Change | Half-second window loss off → on (dB) | Change |
| --- | --- | --- | --- | --- |
| 220 | 5.93356 → 11.43787 | +5.50431 | 13.17617 → 13.98550 | +0.80933 |
| 440 | 5.92530 → 11.65902 | +5.73372 | 13.17617 → 14.02942 | +0.85325 |

## P36a and P36b verified on prescribed motion

Drive only the vertical axis at one radian per second, 1024 samples per
period, unit flux exponent. Read peak Fourier amplitudes in dB relative
to unit output. Pajupilli calculates instantaneous voltage. The native
sensor differentiates periodic flux in frequency space. The two test keys
use gap, positive offset in mm and sensitivity (1, 0.2, 2) and (1.4, 0.4, 0.7).
Starting at (1.2, 0.3), local fits removed one average log gain per key and
restored it before prediction. Both recovered each dimension within 2e-13
relative. Sign of offset is unidentifiable from levels alone.

| Key | Held H1 through H5 (dB) | Worst absent harmonic vs −120 dB floor | Worst fit error |
| --- | --- | --- | --- |
| 1 | −11.28, −9.52, −21.36, −31.43, −39.59 | 110.48 dB | <3e-12 dB |
| 2 | −19.53, −25.80, −36.13, −59.49, −61.44 | 94.20 dB | <3e-12 dB |

For P36b the prescribed excursion is strength raised to 1.4 times 1 mm.
Known geometry and independent anchor trims gave zero anchor error. Signed
target minus linear predictions at quiet and full strength were −3.702 and
+0.645 dB on key 1, −3.406 and +1.195 dB on key 2. All errors with the
calibrated exponent fell below 4e-15 dB. This isolates trim confounding.
It cannot identify a real hammer law or validate continuous decays.

## P37a verified for settled feedback phase

Drive complex unit carriers at rate divided by period. Average the last
100 sample ratios in a 10 ms run after actual adjacent-tap interpolation
and a normalized single-pole recurrence. Convert each angle to samples
with the integer delay counted separately. Convert summed phase delay
divided by requested period to absolute cents. The same normalized settings
at both rates gave the following uncorrected values to shown precision.

| Period | Tap error (samples) | Pole delay (samples) | Tap loss (dB) | Pole loss (dB) | Filtered error (equivalent cents) |
| --- | --- | --- | --- | --- | --- |
| 10 | 0 | 0.83940 | 0 | 3.09085 | 139.543 |
| 10.25 | −0.00601 | 0.85150 | 0.30713 | 2.98640 | 137.219 |
| 10.50 | 0 | 0.86310 | 0.39472 | 2.88671 | 136.761 |
| 10.75 | +0.00545 | 0.87423 | 0.27913 | 2.79151 | 136.170 |

Bypassing the pole removed its entire contribution. Solving for fractional
delay reduced all filtered errors to below 7e-11 equivalent cent, with the
same bound in bypass. Predicted stages matched the measured responses at
both delay settings within 5e-16 sample and 4e-15 dB. A full ring-down and
real-time cutoff scaling remain outside this test.
