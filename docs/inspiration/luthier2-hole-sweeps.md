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

## Result

**XA32 verified** · `taloneth_exterior_grid`. The [frozen estimator and
scoring](https://github.com/rl337/submediant/tree/b83a1b00db85d82c427ce8a8a2060b67c661d8bb)
preceded the first evaluation at 95 mm. [ResonancePeaks](../../src/submediant/wind_valve.py)
fits scaled reciprocal squared magnitude about each strict maximum,
requiring a unique simple minimum of the polynomial between the immediate
neighbors. The old quadratic remains available. A peak-bin substitution
fails the [story](../../tests/fixtures/acceptance/holesweeps).

Worst errors and paired changes of the row maxima are in millihertz.
The last column divides the adjusted quartic maximum by the raw bin
maximum. The two held rows use the same three reference brackets.

| Gap mm | Step Hz | Bin | Quadratic | Quartic | Change from quadratic | Ratio |
|---:|---:|---:|---:|---:|---:|---:|
| 30 | .25 | 46.768 | .24390 | .02082 | −.22308 | .000445 |
| 30 | .125 | 46.768 | .06819 | .02082 | −.04737 | .000445 |
| 120 | .25 | 103.256 | .09347 | .01811 | −.07536 | .000175 |
| 120 | .125 | 44.861 | .03243 | .01811 | −.01432 | .000404 |
| 70 | .25 | 119.202 | .12228 | .02121 | −.10106 | .000178 |
| 70 | .125 | 30.411 | .05324 | .02121 | −.03203 | .000698 |
| 95 held | .25 | 51.254 | .13343 | .02273 | −.11069 | .000444 |
| 95 held | .125 | 51.254 | .04519 | .02274 | −.02245 | .000444 |

Reference resolution dominates the remaining error. Do not infer an
advantage from differences smaller than one bracket step. The held peak
centers were 313.454437, 785.285126 and 1076.801254 Hz. These 95 mm
observations qualify measurement only. Keep another gap unseen for RE42.
P70b remains refuted and its retry waits for ARCH01.

## Replay

Run `PYTHONPATH=src:tests python -m acceptance run taloneth_exterior_grid`.
The [adapter](../../tests/acceptance/holesweeps.py) checks the
[archive](../../tests/fixtures/holesweeps/acmt.npz) hash and exact complex
alignment at the centers before locating the strict maxima.

To regenerate in an empty working directory, take both [capture
files](https://github.com/rl337/submediant/tree/5f16748630f229403f5a5aea76fda89540d46991/scripts/holesweeps)
and use GNU Octave 9.4.0 with the [pinned ACMT files](luthier2-hole-network.md#additional-source-hashes)
in an external directory. Set ACMT to that absolute path. Run
`octave-cli -qfH -p "$ACMT" direct.m`, then `python pack.py` in the
qualified Python environment. Compare decoded arrays if ZIP versions
differ. ACMT licensing remains unconfirmed. Only numerical observations
of our synthetic tube are retained.

The sweeps matrix has 19,281 columns ordered by increasing frequency.
Rows contain the normalized series element, reciprocal normalized shunt
admittance, upstream D, then responses at 30, 120, 70 and 95 mm. The
local array has the same four gaps, two rows per peak in increasing
peak order, and 129 complex values per refinement. The 0.25 Hz control
uses every other sample from the same origin.
