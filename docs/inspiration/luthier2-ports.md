# Batch 15 · Bridge ports, impact width and delay loss

## Frozen design

Base [f0ed8de](https://github.com/rl337/submediant/commit/f0ed8de33425efe49520040ff61589cf2c5dc0dd).
Numerical controls only. No instrument defaults, real recording or fit.
Stop after these trials. A failed gate refutes its question. An unresolved
reference leaves it open. Use float64 and one BLAS thread.

### CORE02 and P02b

[Resonant Grand](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d)
motivates economical bridge transfer. Keep the native Soundboard and
three BridgeStrings at .07, .36, .91 with .24 rad rotation. Drive ports
0 and 3 with 1 N and i N simultaneously. Measure both axes at the
third string. Test fundamentals (82, 110, 147), (330, 440, 587) and
(1320, 1760, 2349) Hz. Sweep integer Hz from 70% of the lowest
through 110% of the highest. Compare complex relative L2 per register
to 64 linear pins, all 13 modes. Reject a silent reference.

CORE02 predicts nine cubic moment pins stay within 2% and reduce
both median assembly time and peak traced allocation. Benchmark full
assemblies separately from mobility, nine alternating pairs after warmup
per register, process CPU and separate tracemalloc peaks including the
returned system. Report one mobility sweep cost too. Performance
claims are host-specific. Never gate CI on wall time.

P02b predicts cutting modes to ten costs more than thinning pins in
each register. Cross 64 and nine linear pins with full and reduced
bases, round-robin targets at all fundamentals. Require pruning alone
to exceed thinning alone, and thinning under pruning to cost less
than pruning at nine pins, measured by the norm of each difference
over the full reference norm. Keep cubic results separate.

### XS09

Use all three pairs of rotated force ports on the same 13-mode 64-pin
body with frequencies 110, 440 and 1760 Hz. At 24 kHz apply signed
constant forces for 7, 11 and 17 frames at ports 0, 3 and 4 respectively
(1, −.7, .4 N), then coast to 768 frames. Measure work by force times
port displacement and bound maximum energy increase beyond work by
1e−10 J. Require exact state parity for blocks of 1 and 37. Compare
one midpoint step with four per frame and the exact held-force
transition. Predict four steps will reduce maximum pole drift and
maximum wrapped phase error at the three driven bins against exact
by at least 4× each. Require exact pole drift under 1e−6 Hz and
midpoint drift above 1 Hz. Record accumulated work, observed response
peak shifts (±5% around each fundamental, 0.25 Hz grid) and cost.
The exact independent pole control uses continuous generator eigenvalues.

### NF15 and P15a

Use the NumPy raised cosine from
[jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/jaxdiffmodal/excitations.py#L54)
(GPLv3), independent of its VKPlate and VKGong geometric coupling
references. Project a unit force on a 40 × 30 interval grid spaced
.01 m with fixed sine modes (1,1), (5,3), (8,6). Freeze the normalized
weights and centered x derivatives at 1e−6 m and half-step before the
local analytical derivative. Calibration center (.117,.133) m and unseen
(.273,.087) m, diameters .045 and .115 m. Require all projections
within 1e−11 and slopes within 1e−5/m, step disagreement below 1e−5/m
and an x-independent control missing at least one slope by over 1/m
at each contact. P15a predicts a wider contact will lower absolute
(8,6) response by at least 20% at each center, with fixed geometry and
no nonlinear mixing. Reject changes in total applied force above 1e−12 N.

### NF16 and P16a

Use [flamo](https://github.com/gdalsanto/flamo/blob/bf93df28b3aa22b43b1fc1acba146c3c9c7cbad2/flamo/auxiliary/scattering.py)
(MIT), one internal shift stage, identity input matrix, prescribed
output rotation 0 or .61 rad. At 24 kHz use two delays of (17,23)
and held-out (31,43) samples. Capture impulse matrices for unity
and −60 dB/s amplitude gain per sample. Close the loop with unit
feedback, initial vector (1,0), 1200 frames. Require independent
native echoes within 1e−10 per sample and passive energy after
each step within 1e−10 of the lossless total times the elapsed
squared attenuation. For external echoes above 1e−5 lossless
amplitude, require attenuation rate within 1e−6 dB/s at nonzero
lags. Reusing the 17-frame gain for every delay must miss by over
1 dB/s on the longer grid. This tests travel time, not room acoustics.

Require byte-identical captures from two clean processes for each
external tool. No recorded audio or third-party code is distributed.
