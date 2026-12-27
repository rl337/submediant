# Friction at reversal and cooling between strokes

## Frozen protocol on 804211a

**P07a**. Does a bounded, safeguarded Newton step recover the unique slip
root at reversal? Divide the [BowedStringJUCE](luthier2-sources.md#bowedstringjuce)
equation by its linear coefficient. Use q + g q exp(−100 q²) = d,
with g = 0.012, 1 and 2.1. The slope is at least 1 − 2g exp(−1.5),
so every case has exactly one root. Traverse 41 evenly spaced demands
from −0.4 to +0.4 m/s and back, then jump to +0.2 and −0.2.
Carry the previous root. Require zero sign errors, residual and absolute
error below 1e-10 m/s against independent bisection, and no failures in
32 iterations. A one-step cap must report a failure. Record the raw
Newton control with the source's 1e-4 step tolerance under the same cap.
No multiple-root or full plugin claims.

**XS11**. Does finite-layer diffusion improve restart force and slip timing
relative to the current single exponential on an independent spatial
cooling simulation? Drive the default RosinContact for 120 ms at 1 N
and 0.8 m/s. Copy the resulting normalized heat after that identical
stroke. Compare cooling only during lift. Use a uniformly hot layer,
insulated on one side and at ambient on the other. Choose thickness so
the slowest decay time is the existing 120 ms. Hold out 1, 4, 16, 64,
256 and 1024 ms rests without fitting. Restart at 1 N and −0.061 m/s,
report force magnitude at first slip and frames to slip at 24 kHz.
Use identical native contact during restart. Reference the mean of a
512-cell finite volume solve and require 256-cell agreement within
1e-4 normalized heat and one frame. A 64-mode approximation must
preserve first-stroke work and terminal heat within 1e-12, predict each
restart within 0.0002 N and one frame, and reduce both RMS errors by
at least 80%. Missing slip by 1000 frames rejects the case. No physical
rosin calibration or inference about sustained tone.

## Before the intervention

[Reversal and spatial controls](../../tests/acceptance/recovery.py)
use the existing BowSessions injector. For gains 0.012, 1 and 2.1,
unprotected Newton took no more than 32 iterations in all 83 cases per
gain. Its peak residuals were 2.32e-10, 7.67e-8 and 4.59e-8 m/s.
The 32-step cap is our safety stop. Upstream logs after 10000 iterations
and continues. Bisection uses absolute tolerance 1e-14 m/s.

At 24 kHz, submediant.rosin-contact-v1 accumulated 0.06231828676649161 J
of external work and 0.21904240987392545 normalized heat. Unload resets
bristle displacement. The two finite volume grids agreed within the gates.

| Rest ms | Single rate N | Single rate frame | Spatial N | Spatial frame |
|---:|---:|---:|---:|---:|
| 1 | 0.62117170 | 65 | 0.62498679 | 66 |
| 4 | 0.62278401 | 65 | 0.62944625 | 67 |
| 16 | 0.62901380 | 67 | 0.63869942 | 70 |
| 64 | 0.64989897 | 73 | 0.65849522 | 76 |
| 256 | 0.68895831 | 89 | 0.69101118 | 90 |
| 1024 | 0.69998124 | 96 | 0.69998479 | 96 |
