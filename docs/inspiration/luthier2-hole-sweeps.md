# XA32 · Resolution of peaks in an interacting tone-hole sweep

## Registration at 5cf6bce

Two tone holes radiate into the same space. Their interaction can move
a resonance by a fraction of a hertz, hidden if we report only which
sample was highest. Test measurement resolution alone. Do not compare
retuned or disconnected networks, reopen P70b or inspect forecast data.

Keep the [P70a cylinder, gas and directed end convention](luthier2-hole-network.md#p70a--exterior-pressures).
Compute fresh [Scavone ACMT tmmi](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m)
normalized complex inlet impedances from 40.25 to 2450.25 Hz inclusive at
0.125 Hz. Retain junction factors for later use. Use 30, 120 and 70 mm
gaps and reserve an unseen 95 mm gap for validation after freezing the
estimator. Use the first strict peak below 500 Hz and first two strict
peaks from 500 through 2450 Hz per gap. Preserve peak order.

For each peak rerun the complex solver over ±0.125 Hz about the
highest local sample with 1/512 Hz steps, then ±1/512 Hz about that
local maximum with 1/65536 Hz steps. Require unique strict interior
maxima on both local sweeps. Treat the neighbors of the final maximum
as a frequency bracket conditional on a smooth isolated peak. Add a full
final step to each absolute error for the reference uncertainty.
This empirical bound excludes host model bias and floating point error.

At both 0.25 and 0.125 Hz compare the nearest peak bin and the existing
[XA34](luthier2-extrema.md) inverse-power quadratic with a five-sample
inverse-power quartic. Interpolating the reciprocal smooths the peak.
The extra samples should reduce the bias from an asymmetric neighborhood.
For every gap and grid predict a worst bracketed error below 0.001 Hz
and below one tenth of the worst unadjusted bin error. Also require the
worst bracketed error no more than the quadratic's plus 0.00005 Hz.
A missing or ambiguous bracket leaves the test unresolved. Any failed
limit refutes the claim. No real-instrument accuracy inference.

## Baseline

Two independent Octave runs produced identical archives with SHA-256
`d8c483384edcc78b31b2c650cbfc2c58f263a07ec70edefc51b4cfd87c01fcec`.
The held spacing stays unread by the estimator until the comparison
is fixed. Worst bin and bracketed quadratic errors in Hz on development
geometries follow. Each row uses all three peaks.

| Gap mm | Step Hz | Bin | Quadratic |
|---:|---:|---:|---:|
| 30 | .25 | .0467682 | .00024390 |
| 30 | .125 | .0467682 | .00006819 |
| 120 | .25 | .1032562 | .00009347 |
| 120 | .125 | .0448608 | .00003243 |
| 70 | .25 | .1192017 | .00012228 |
| 70 | .125 | .0304108 | .00005324 |
