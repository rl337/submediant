# Array and strike measurement controls

## Frozen design from 441a7f0

Two synthetic calibrations prepare [P83a and P87a](luthier2-plan.md).
Do not use physical observations until their geometry, clocks and
rights qualify. No recorded angles, sessions or measurements enter
these controls. All observations and parameters are dimensionless
except where units are stated. No playback or earlier retry.

### Angular coverage

At a single frequency, a directional source can change phase as well
as amplitude with observation angle. Predict that a quadratic fit on
the unit sphere recovers the missing complex pressures of a second
order source. Use a synthetic 32-point array formed from normalized
icosahedron and dodecahedron vertices. Withhold every point with
direction cosine above .4 along x, then z as the reserved sector.
Use the same source and radius for every point. Freeze an omnidirectional
constant equal to the mean of the training pressures. Require relative
complex L2 error below 1e−10 in both sectors with the quadratic fit,
and above 10% with the constant. Reject rank loss. This is a test of
geometry and phase bookkeeping on a band-limited field only.

### Force alignment

Predict recovery of prescribed late to attack power ratios using one
force clock and three synchronized responses. Use 50 kHz and 500-frame
windows starting at the force peak and 1000 frames later. The synthetic
accelerometer supplies interval-average acceleration in m/s² from
rest. Integrate over each interval to obtain velocity at its end.
Give each response a 1000 Hz sinusoid with distinct initial silence
inside each window, so attack detection per channel would move the
windows. Compare mean squared velocity and each ear's mean squared
pressure separately. Inject velocity and pressure amplitude ratios
(.5, .25, .75) and reserved (.3, .6, .9) with force landmarks at 100
and 250 frames. Require signed ratio errors below 1e−9 dB and exact
landmarks, and over 1 dB error for a learner that uses only velocity
to predict both ears. Reject tied landmarks and missing support. No
calibration drift, arbitrary sensor offset or unobserved initial motion.
