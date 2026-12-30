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
