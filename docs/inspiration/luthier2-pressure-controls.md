# Batch 16 · Pressure, flow and the onset of oscillation

## Design frozen on 88c1144

These are independent mathematical controls, not measurements on
players. Preserve the [WIND02 outward lip](luthier2-onset.md) and
[NF56 synthetic doublets](luthier2-reference-controls.md).
Use double precision and the positive imaginary frequency convention.
No instrument defaults change. Fail any threshold to refute that study,
and reject unresolved or incomplete controls as inconclusive.

### P56a · Can we predict the notch without supplied poles?

Use both NF56 doublets. Frequencies 350–475 Hz by 1 Hz. Withhold
the central third between natural frequencies, inclusive, and predict
the entire interval. Fit no more than two conjugate pairs without
frequency or damping hints. Compare the poles and positive-frequency
residues with the exact quadratic factors and their derivatives.
Require maximum pole difference below 1e−4 rad/s and residue error
below 1e−5. Require real and imaginary holdout errors each below
1e−6 of peak measured modulus and a magnitude minimum at the correct
sample in the withheld band. A one-pair fit must miss by over 1%.
NF56 gives a known-pole comparator. This is a noiseless identification
test with known order. Credit [PeakPickingTools](luthier2-sources.md#peakpickingtools).

### P77a · Is the probe plane observable?

Independently synthesize three microphone channels mixing pressure
and characteristic impedance times volume flow. Calibrate at the
upstream plane with four known states (pressure, scaled flow) in Pa,
(1,0), (0,1), (1,1), (1,−i). Withhold a closed cylinder, length
0.43 m and radius 7 mm. Use 344 m/s, density 1.2 kg/m³, frequencies
110 through 710 Hz by 30. Repeat with a 15 mm extension. Inject
deterministic complex observation error of modulus 1e−7 Pa per channel.
Use exact calibration inputs. Propagate the norm bound through the
least singular value and the complex ratio including denominator
uncertainty. Require all exact ratios within 1e−11 relative, all
perturbed ratios within the propagated bound, and reject both repeated
calibration states and proportional microphones. Ignoring the extension
must change at least one normalized impedance by over 0.1. Detmold's
[ImpedanceCalculation](luthier2-sources.md#impedancecalculation)
motivates the plane check. No external code or data used here.

### XA07 · Which part of lip motion opens the aperture?

The 200 Hz bore and 160 Hz lip of WIND02 have pressure coordinates p, q,
x and v = x′/L, L = 2π × 160. Let w = 2π × 200, b = pressure / 3000,
and c = 1 + cup volume / 50 ml. Compare 0 and 10 ml. Replace the
aperture x by h = x cos θ + (L/w)v sin θ. Match sinusoidal amplitude
at 200 Hz, compare θ = 0 and −π/6. There is no additional swept flow.
Use c p′ = w q − 40p + 100 b h, q′ = −w p,
x′ = L v and v′ = −L(p + x + 0.24 v).
For an imposed unit pressure at 200 Hz, measure aperture flow phase
from the final 50 ms of 200 ms at 48 kHz using a positive-real
conductance scale. Require full aperture gain within 1e−5 relative
of the exact phasor and phase within 1e−5 rad. Predict that changing
θ moves the pressure threshold by over 20 Pa for each cup.
Locate instability by following the leading equilibrium eigenvalue
between 0 and 3000 Pa. Require agreement within 0.1 Pa and 0.01 Hz
with the imaginary-axis characteristic polynomial. Include unchanged
WIND02 as the zero-cup displacement control. Credit the [PMS trumpet](luthier2-review-air.md#brass-and-lip-driven-drones).

### P55a · Growth versus delayed attack

Use the unchanged WIND02 geometry and a local, explicitly synthetic
saturation −0.1 ‖state‖² state in all four equations (Pa and seconds).
This choice preserves the linear trajectories' directions. Continue
the equilibrium and a periodic branch. Predict a change of growth
sign across the continued threshold at ±100 Pa. Require 24 kHz
perturbation growth within 0.02/s of analytical roots over 160 ms.
Check periodic closure after one cycle at +100 and +200 Pa to 1e−5
relative and retain the oscillation frequency. Compare linear pressure
ramps from threshold minus 100 to threshold plus 500 over 0.1 and
0.4 s then hold for 1 s. Start on the unstable-mode continuation
with pressure amplitude 1e−4 or 1e−3 Pa. Define attack by the first
absolute pressure crossing of 0.01 Pa. Predict later attack than the
equilibrium crossing by at least 10 ms for every trial, and earlier
attack with the larger seed for each ramp. Retain missed crossings.
No hysteresis inference. This is motivated by [Margaret Hopkins](luthier2-sources.md#margaret-hopkins-trumpet-continuation-examples),
without using her code or data.

Before capture, the closed tube has exact pressure nulls at 200
and 600 Hz. Use characteristic impedance as the error scale at an
exact null, where relative error to the target is undefined. At
all other bins retain the stated relative tolerance. The P56a
minimum is the minimum over the withheld samples, endpoints included.

## Captures and decisions

The [design](https://github.com/rl337/submediant/tree/9c9f80f/docs/inspiration)
precedes the [unchanged capture and analytical controls](https://github.com/rl337/submediant/tree/5a442373067075cb14f00066aad478c59d0a4cf0/scripts/pressure).
At that revision run the baseline from the project root with src and
tests on PYTHONPATH and one OpenBLAS thread. Compare to before.json
numerically. The frozen file includes full tube states, predicted
thresholds and the final pressures from the existing time stepper.
See the [four executable stages](../../tests/fixtures/acceptance/pressure).
All are measurement studies. None licenses assigning these parameters
to a particular physical horn.

### P56a verified for noiseless data

The known-pole control recovered residues within 4.83e−15. The unknown
fit uses a real monic fourth-order denominator scaled to the mean
observed frequency, then delegates residue recovery to ModalSeparation.
Maximum pole and residue errors were 7.91e−10 rad/s and 3.62e−11.
The worst held component error was 5.45e−12 of peak. Both minima
were located exactly at 406 and 414 Hz. A single fitted pair missed
by at least 37.4% in complex modulus. This does not identify the
order from data or test noise robustness.

### P77a verified with exact calibration

Use microphone rows (1, 0.4i), (0.7i, 1), (0.5−0.1i, 0.6+0.2i).
Rotate the observation error by one radian per channel in row-major
order. For a smallest singular value σ, the recovered state error is
at most ε = √3 × 1e−7 / σ. For recovered scaled flow u and ratio r,
bound normalized impedance error by ε(1+|r|)/(|u|−ε), rejecting
unresolved denominators. Maximum scaled exact error was 3.19e−15
over 42 observations. Perturbations consumed at most 44.13% of the
bound. Both deficient calibrations were rejected. The largest
normalized change with the adapter was 12.548. This cannot fill
[REF08](luthier2-brass-evidence.md).

### XA07 verified for the reduced system

| Cup ml | Angle degrees | Threshold Pa | Frequency Hz |
|---:|---:|---:|---:|
| 0 | 0 | 892.553 | 201.6433 |
| 0 | −30 | 763.705 | 199.8967 |
| 10 | 0 | 676.794 | 184.7896 |
| 10 | −30 | 523.189 | 183.2155 |

Worst complex relative and phase errors were 1.07e−9 and 9.07e−10
rad. Onset differed from the polynomial by under 2e−11 Pa and
3e−13 Hz. Timing alone lowered onset by 128.848 and 153.605 Pa.

### P55a verified locally

After discarding eight initial pressure peaks for transient settling,
the existing linear solver tracked −2.076, +2.039 and +4.042 per
second within 0.00051/s. For the nonlinear orbit solve for periodic
inverse squared amplitude along each leading eigenvector, then
independently integrate the original four equations. Periodic
frequencies were 201.834 and 202.026 Hz and relative closure error
was at most 4.72e−12.

| Ramp ms | Equilibrium crossing ms | Small seed crossing ms | Large seed crossing ms |
|---:|---:|---:|---:|
| 100 | 16.67 | 528.28 | 293.86 |
| 400 | 66.67 | 706.82 | 472.39 |

All four crossed. The delay depends on the seed even at fixed ramp
time. The pressure criterion is a numerical marker, with no inference
about perceptual onset, complex bifurcations or a musician's lips.
