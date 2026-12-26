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

## Results

### Pin density and mode count

**CORE02 refuted for runtime.** Moment fitting with cubic interpolation
kept errors under 2% in all registers and saved about one third of traced
peak memory. It took more CPU time to assemble the two lower registers.
The transfer matrices still have the same dimensions after assembly.

| Hz range of strings | Dense norm | Nine linear | Nine cubic | 64 pins, ten modes | Nine linear, ten modes |
|---|---:|---:|---:|---:|---:|
| 82–147 | 0.094372 | 10.560% | 0.212% | 0.649% | 10.485% |
| 330–587 | 4.8314e−5 | 8.969% | 0.645% | 4.837% | 9.696% |
| 1320–2349 | 9.2530e−8 | 15.507% | 1.167% | 3.974% | 15.945% |

Dense norm is the Euclidean norm of the complex receiver velocities
in m/s across the sweep. Percentages are relative L2 differences.
The weakest receiver is six orders below the first, hence separate
denominators. These are synthetic strings on a shared board.

**P02b refuted.** Under linear interpolation, pin thinning alone
cost more than mode pruning alone in every register. At the opposite
corner, pruning at nine pins minus thinning at ten modes was also
negative (−9.917, −4.764 and −11.969 percentage points). The combined
column need not equal the sum of effects. The cubic trial simultaneously
changes mass quadrature and interpolation, so neither effect is isolated
there. A follow-up could select modes by their contribution to the
receiver, keeping the interpolation rule fixed.

| Register | Assembly µs | Peak bytes | Sweep ms |
|---|---:|---:|---:|
| Low | 391 → 405 | 33529 → 22325 | 2.06 → 1.62 |
| Middle | 377 → 391 | 33529 → 22281 | 6.79 → 6.88 |
| High | 378 → 374 | 33573 → 22325 | 26.02 → 25.54 |

Each pair goes from 64 linear to nine moment pins. Linux x86-64,
Xeon Platinum 8573C, Python 3.13.18, NumPy 2.5.5, garbage collector
disabled, single-threaded OpenBLAS. Assembly and traced memory use
separate medians of nine alternating trials after warmup. Memory is
Python-traced allocation, excluding any untraced native workspace.
Sweeps are single observations. Differences of a few microseconds
do not establish a portable speed ordering. Measure cached geometry
and mass weights separately before reconsidering the speed claim.

### Mixed-register stepping

**XS09 verified.** Four substeps cut maximum pole drift by 15.5× and
maximum driven phase error by 13.3×. The high peak remained 2 Hz low.
Maximum excess energy per frame was negative in every run. Work
includes energy later dissipated. Both block partitions agreed exactly.

| Method | Max drift Hz | Max phase error ° | Input work µJ | Velocity peaks Hz | Compile µs | µs/frame |
|---|---:|---:|---:|---|---:|---:|
| Exact | 3.44e−11 | 0 | 29.493 | 114.5, 442, 1760.25 | 130 | 3.53 |
| Midpoint | 30.375 | 144.945 | 29.404 | 114.5, 441.5, 1730 | 344 | 3.93 |
| Four steps | 1.955 | 10.880 | 29.487 | 114.5, 442, 1758.25 | 152 | 3.78 |

The phase comparison uses all 768 velocity samples. The peak scan
instead drives each port separately with a sampled sinusoid. Timings
are medians over nine warm runs with a 37-frame partition. Midpoint
timings include injector lookup at compile, whereas the exact solver
was already resolved. All methods apply one compiled matrix per frame.
These costs include Python history capture, excluding assembly and
energy diagnostics. The held-force assumption allows the subdivisions
to be composed offline. It would not resolve a nonlinear impact that
must update its force inside the frame.

### Contact footprint and propagation

**NF15 and P15a verified.** The normalized cosine patch with a
unit load reproduced reference modal forces within 4.45e−16 N and
horizontal derivatives within 1.88e−8 N/m. Halving the reference
step changed the derivative by at most 5.65e−8 N/m. Removing position
dependence missed by at least 3.25 N/m at every contact. Widening
the patch reduced (8,6) from 0.60619 to 0.12211 N at the first center
and 0.56648 to 0.11500 N at the unseen center, retaining at most
20.31%. The resultant remained 1 N. The external reference supplies
the sampled spatial weighting. Sine mode projection and finite
differences are host calculations. Neither the nonlinear plate
solver nor its VKPlate and VKGong references is validated here.

**NF16 and P16a verified.** Relative to external impulse matrices,
maximum absolute wave discrepancy was 1.56e−15, with stored energy
within 3.94e−14 of the unit-source energy law. Reference return
rates differed by at most 2.38e−10 dB/s from 60 dB/s. The fixed
17-frame loss missed by at least 27.09 dB/s on both longer routes.
The pinned mapping provides path weights and lags. A separate host
recurrence closes the loop. This checks two channels under orthogonal
scattering for 50 ms, without any observed room decay.

## Evidence and replay

The [archived host and measurements](https://github.com/rl337/submediant/tree/da629b2f6738da1569032db806c2a3d307603385/scripts/ports)
include the recipe, unchanged numerical baseline and candidate report.
Use that revision for capture and host-specific timing. Use the
[integrated acceptance stages](../../tests/fixtures/acceptance/ports)
for automated replay once their shared bindings are registered.
Run one stage per invocation of `PYTHONPATH=src:tests python -m acceptance run`
with `taloneth_register_supports`, `taloneth_held_bridge`,
`taloneth_plate_footprint` or `taloneth_wave_decay`. Replacing each
provider with linear pins, one step, a blind derivative or lossless
travel breaks the corresponding stage.

The [frozen design](https://github.com/rl337/submediant/blob/da629b2f6738da1569032db806c2a3d307603385/docs/inspiration/luthier2-ports.md)
had SHA-256 `e9168f858c06fa484a154e1a674edbbafa07bac1a6d0e18addbe4f4813a55843`.
The baseline SHA-256 was `3f782992299e77bccf2ce5cfa797d7e4c26b7f23f3dfdc896ab52d7823d17ca2`.
Both external numerical captures matched byte for byte in two processes.
The pinned [source register](luthier2-sources.md#jaxdiffmodal) records
rights and ancestry. Only numerical observations are retained.

| Input or observation | SHA-256 |
|---|---|
| jaxdiffmodal excitations.py | `60b8cce0477e3b6c0ce8f9dd5a7e0c4ca74945f8d4e4a1889270222337689035` |
| flamo scattering.py | `215f5982431f8045ad428dc878b26f8805c0763ad823f4e86fe1fff19bfca010` |
| flamo utils.py | `48327474f51562d9377404708ac9b07250838524aa515eaf50a436a742cb8fd6` |
| [Modal contacts](../../tests/fixtures/mechanics/modal_contacts.json) | `4b8948e26ce022affe17adb5e607506b3393e578467d017a2ec6b533485de9c1` |
| [Delay scattering](../../tests/fixtures/mechanics/delay_scattering.json) | `5baaf894d2baec080ae4837eb3f8e574eb1e5fd8280219fbbf166a7670488105` |
