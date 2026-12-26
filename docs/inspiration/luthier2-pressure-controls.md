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
