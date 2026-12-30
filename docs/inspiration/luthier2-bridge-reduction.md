# Batch 35 · Bridge quadrature and a pressure receiver

## Registration at 61827a2

A piano builder can distribute the bridge mass over fewer pins and can
represent the plate with fewer modes. A reduction that looks harmless
at one string may project quite differently into the air. Separately,
a builder changing bridge mass on every edit cannot rely on reusing
the previous board. Keep the measurements independent. No retuning or
preview default changes. The pin comparison is motivated by
[Resonant Grand](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d)
and uses the native [bridge model](../../src/submediant/luthier_bridge.py).

### XK35 · Analytic mass quadrature

On every [RE56](luthier2-edit-cost.md) layout compare the uncached
64-pin linear, nine-pin cubic and one-board prepared cubic controls.
Use both board dimensions and masses and both string sets in each
register. Freeze the four matrix and full complex response digests
and require the same RE56 measurements. Then replace the per-board
least-squares fit with the exact rational minimum-norm nine-node rule
matching the 64 discrete pin moments through degree six. Evaluate the
same rule on both axes with the same interpolator and accumulation
order. Keep the one-entry cache. Check all moments within 1e−13, the
same <2% dense relative L2 limit and **exact** uncached cubic matrices
and transfers. Report floating-point discrepancies even on failure.

For each register require lower median process CPU time and traced
peak than dense for both cold and alternating-board edits while retaining
the same advantages for warm calls. Report time against prepared cubic
too. Retain nine alternating windows of 100 calls per comparison, both
boards for cold and warm, and separate allocation tracing with retained
bytes and returned system. Keep injector creation outside timing.
No wall-clock gate in CI. A faster but numerically different estimator
cannot qualify as a drop-in replacement.

### XK34 · Receiver dependence

Reproduce [RE57](luthier2-piano-boundaries.md) for linear 64 and nine
pins and ten-mode truncation, every pitch grid and third-string position.
Freeze all three old selectors and require agreement within 1e−10 absolute
relative-error units. For the new observation use the greedy basis fixed
by third-string mobility, including its original every-fourth-bin training
grid. Retain the same two drives (1 N and i N). No selection by pressure.

Predict the dominant error switches from thinning pins to pruning modes
in at least one position in each register at each reserved direction.
Require both inequalities there. Pruning alone must exceed thinning
alone, and pruning after thinning must cost more than thinning after
pruning. Use complex L2 distances divided by the 64-pin unpruned norm.
Keep all integer bins and report the unused-bin check separately.

Test a baffled flat plate in the far field, 10 m, 1.2 kg/m³, 343 m/s,
with the six retained plate sine coordinates. Use the corner as phase
origin, positive harmonic time convention. Measure on-axis first and
reserve horizontal direction cosines (.3, −.4) and (−.65, .15).
Calibrate each pressure row in Pa per m/s against independent 48-point
Gauss–Legendre surface integration on each axis. Require relative L2
below 1e−10 for the row and for pressure of each projected solution.
Also check the on-axis uniform modal integrals against parity. Silent
references or failed calibration leave the claim unresolved. This tests
a numerical receiver with a declared transfer, without cavity opening
radiation or an absolute microphone recording.

## XK35 · Refuted on matrix identity

The new rule passed the registered performance and dense-transfer gates.
**The mass matrix changed by up to 1.39e−17 kg.** Exact cubic parity
failed in all 12 distinct layouts. Relative complex L2 against ordinary
cubic was at most 2.83e−15. The other three matrices (stiffness,
damping and ports) were identical. Against dense the worst error was
1.233%. This result leaves the analytic estimator in the replay commit.
The existing prepared assembler and defaults are unchanged.

Let A contain rows of powers 0 through 6 at nine equally spaced nodes
from −1 to 1. Let t be the averages of the same powers over 64 equally
spaced nodes including both endpoints. Compute the minimum-norm rule
Aᵀ(AAᵀ)⁻¹t in rational arithmetic. Symmetry removes odd powers from the
solve. Verify positivity and all seven moments exactly, then round to
float64 once before multiplying by board mass. This integrates the
**discrete moments** of the original pins. A continuous uniform line
mass has different moments. The ordinary least-squares solution rounds
differently. A future parity test could instead retain the original
host-computed weights across board changes.

Assembly costs below are median process CPU microseconds per call.
A is the standard board. B changes mass and width. Switch alternates
boards every call. Both string sets recur. Dense I and Prepared were
paired before the change. Dense II and Rational were paired in the new
run. Memory columns give Dense II / Rational in bytes. Peak includes the
returned system. Retained excludes the class-level nine fixed coefficients
already resident before tracing. Construction of the fixed rule is
outside the measured path, so these are assembly costs after module load.

| First Hz | Start | Board | Dense I | Prepared | Dense II | Rational | Peak | Retained |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 82 | cold | A | 731.6 | 774.6 | 753.2 | 619.5 | 33129 / 22111 | 0 / 0 |
| 82 | warm | A | 674.9 | 473.7 | 652.5 | 419.4 | 33277 / 22607 | 368 / 3170 |
| 82 | cold | B | 744.4 | 810.4 | 672.9 | 593.7 | 33261 / 22159 | 0 / 0 |
| 82 | warm | B | 745.2 | 489.8 | 682.5 | 466.8 | 33233 / 22651 | 324 / 3170 |
| 82 | miss | Switch | 741.0 | 804.2 | 663.6 | 513.9 | 33365 / 22827 | 456 / 3170 |
| 330 | cold | A | 744.8 | 740.8 | 660.3 | 554.3 | 33129 / 22203 | 0 / 0 |
| 330 | warm | A | 972.4 | 539.0 | 777.7 | 441.5 | 33233 / 22563 | 324 / 3126 |
| 330 | cold | B | 742.0 | 836.7 | 700.3 | 612.4 | 33173 / 22287 | 0 / 0 |
| 330 | warm | B | 900.0 | 590.7 | 772.2 | 461.5 | 33497 / 22695 | 544 / 3258 |
| 330 | miss | Switch | 684.3 | 829.5 | 655.6 | 577.5 | 33277 / 22607 | 368 / 3170 |
| 1320 | cold | A | 739.8 | 844.3 | 697.9 | 538.7 | 33261 / 22287 | 0 / 0 |
| 1320 | warm | A | 816.3 | 482.2 | 743.9 | 495.5 | 33277 / 22651 | 368 / 3170 |
| 1320 | cold | B | 640.9 | 716.4 | 661.1 | 528.0 | 33173 / 22155 | 0 / 0 |
| 1320 | warm | B | 653.5 | 400.2 | 634.9 | 513.8 | 33233 / 22607 | 324 / 3170 |
| 1320 | miss | Switch | 649.1 | 745.6 | 636.1 | 546.4 | 33277 / 22563 | 368 / 3126 |

Prepared windows ranged from 345 to 3,023 µs and analytic windows from
335 to 1,528 µs. The shared cgroup throttled 320 of 324 periods in the
baseline session and 281 of 283 in the analytic one. The independent
dense controls shifted too. Keep these comparisons local to this host.
Separate mean mobility sweep times in ms for dense / uncached cubic /
analytic were 3.01 / 2.49 / 2.44 at 82 Hz, 9.96 / 15.72 / 11.96 at 330
and 49.83 / 43.03 / 48.13 at 1320. No outliers were removed.

## XK34 · Refuted across registers

**At the third string, pruning never dominated. At the pressure receiver
it dominated in 11 of 45 cases, all in the bass.** Both held directions
showed the reversal at .91, .79 and .84, but neither showed it anywhere
in the middle or high groups. The unused-bin classification agreed in
every case. Thus an error budget inferred only from string motion can
underestimate audible-path changes. No listener or physical microphone
was tested.

For each frequency reconstruct the full velocity from the projected
eigenvectors, then take the six leading panel coordinates. The
[injected receiver](../../src/submediant/modal_ports.py) uses the
[existing sine integral](../../src/submediant/piano_panel_radiation.py)
along both axes. The modal area integral of exp(i k u·x) times the
shape multiplies i ρ f exp(−i k r) / r to give Pa per m/s.
The [assembly order](../../src/submediant/luthier_bridge.py) is shared
with the receiver. Other coordinates influence the response through
the mechanical solution. They do not radiate directly in this model.

Both calibration errors were below 8.85e−15. All three archived RE57
selector streams matched their digests. Backprojection changed the old
greedy port errors by at most 1.39e−16 absolute. The analytic pressure
scores differed from independent integration by at most 3.61e−16.
The [story](../../tests/fixtures/acceptance/ports/panel_pressure.json)
checks both distances, a directional null and an adverse axial-only probe.

Each cell lists pruning alone / thinning alone / extra pruning penalty
after thinning minus extra thinning penalty after pruning. Values use
the same dense norm for each receiver and are percentages, with the last
difference in percentage points. A reversal needs the first number above
the second and the third positive.

| First Hz | Position | Third string | On axis | (.3, −.4) | (−.65, .15) |
|---:|---:|---:|---:|---:|---:|
| 82 | 0.91 | 0.649 / 10.560 / -9.917 | 23.558 / 2.803 / 21.058 | 21.002 / 7.358 / 13.405 | 21.008 / 6.326 / 15.401 |
| 82 | 0.58 | 1.226 / 13.097 / -11.876 | 4.460 / 2.635 / 2.176 | 4.036 / 7.076 / -2.793 | 3.922 / 6.096 / -1.913 |
| 82 | 0.79 | 0.924 / 10.861 / -9.937 | 23.570 / 2.797 / 21.073 | 21.029 / 7.307 / 13.485 | 21.041 / 6.274 / 15.482 |
| 82 | 0.46 | 2.331 / 14.405 / -12.234 | 4.269 / 2.538 / 1.741 | 3.827 / 6.978 / -3.138 | 3.817 / 6.030 / -2.215 |
| 82 | 0.84 | 0.779 / 10.598 / -9.819 | 23.583 / 2.806 / 21.078 | 21.029 / 7.334 / 13.457 | 21.040 / 6.300 / 15.458 |
| 330 | 0.91 | 0.910 / 8.969 / -8.180 | 0.160 / 9.961 / -9.813 | 0.424 / 10.860 / -10.506 | 0.701 / 9.479 / -8.814 |
| 330 | 0.58 | 0.569 / 14.403 / -13.884 | 0.074 / 9.967 / -9.780 | 1.207 / 10.866 / -9.842 | 2.346 / 9.483 / -7.227 |
| 330 | 0.79 | 0.519 / 17.200 / -16.709 | 0.160 / 9.963 / -9.815 | 0.425 / 10.862 / -10.508 | 0.702 / 9.480 / -8.815 |
| 330 | 0.46 | 0.422 / 7.065 / -6.765 | 0.160 / 9.963 / -4.954 | 0.419 / 10.862 / -6.030 | 0.692 / 9.481 / -4.012 |
| 330 | 0.84 | 0.637 / 13.440 / -12.886 | 0.160 / 9.962 / -9.814 | 0.425 / 10.861 / -10.506 | 0.702 / 9.479 / -8.814 |
| 1320 | 0.91 | 0.314 / 15.507 / -15.195 | 0.546 / 3.916 / -3.374 | 0.170 / 3.158 / -2.989 | 0.876 / 1.480 / -0.617 |
| 1320 | 0.58 | 0.282 / 21.025 / -20.809 | 0.546 / 3.916 / -2.779 | 0.170 / 3.158 / -2.663 | 0.876 / 1.480 / -0.705 |
| 1320 | 0.79 | 0.323 / 32.659 / -32.352 | 0.044 / 3.916 / -3.875 | 0.191 / 3.158 / -2.984 | 0.255 / 1.480 / -1.247 |
| 1320 | 0.46 | 0.127 / 6.685 / -6.604 | 1.916 / 3.916 / -2.155 | 0.770 / 3.158 / -2.408 | 0.914 / 1.480 / -0.621 |
| 1320 | 0.84 | 0.352 / 24.369 / -24.061 | 0.044 / 3.916 / -3.875 | 0.191 / 3.158 / -2.984 | 0.255 / 1.480 / -1.247 |

## Replay

[Registration](https://github.com/rl337/submediant/tree/6cd14f4)
and [frozen controls](https://github.com/rl337/submediant/tree/7ea01c3/scripts)
preceded the [paired implementation](https://github.com/rl337/submediant/tree/ead6013/scripts).
Use a full history checkout at `ead6013` with the CI Python dependencies
on Linux x86-64. Select an available CPU. The replay driver reads the
two earlier drivers and RE56 control hashes from Git. It checks exact
host digests before scoring. A different numerical environment may need
separate qualification. The outputs include every timing window and
every paired receiver error, including the unused bins.

```sh
d=build/luthier2/bridge35
mkdir -p "$d"
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
taskset -c 4 python scripts/b35_bridge.py baseline > "$d/base.jsonl"
taskset -c 4 python scripts/b35_bridge.py timing > "$d/base.cpu"
taskset -c 4 python scripts/b35_bridge.py analytic > "$d/analytic.jsonl"
taskset -c 3 python scripts/b35_bridge.py pressure > "$d/pressure.jsonl"
python -m unittest test_modal_ports test_luthier_sparse_bridge test_piano_panel_radiation
```

SHA-256 for the deterministic baseline was
`d66a3f00aea0eb86ee59adccd91e89fc317ef3ed2185bd0138d0dfa881f53e2e`
and for pressure
`fbb4a44ed807c319ce1172ef2c88c18308fa3abc0cf7d331cc2eb3930d16fb8e`.
All ten focused tests passed.
