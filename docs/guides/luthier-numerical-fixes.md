# Shared-model numerical refinement

The numerical-fixes study keeps one physical model for nominal, Iowa, TinySOL and
pooled configurations. Geometry, damping, post coupling, cavity depth and back
thickness are inputs to identical equations. Source names select archived parameter
records only; they do not select different physical implementations.

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier numerical-fixes register build/luthier-wideband-checks-v1 build/luthier-numerical-fixes-v1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 scripts/instrument_study.py luthier numerical-fixes run build/luthier-numerical-fixes-v1
python3 scripts/instrument_study.py luthier numerical-fixes audit build/luthier-numerical-fixes-v1
```

Choose a new directory for every registration. Code, archived source, inputs and
protocol are pinned before computation. Completed groups are sealed; an interrupted
unsealed group is preserved and cannot silently resume. Logs belong outside the
artifact directory. The audit checks archived sources independently of subsequent
live-code changes. No accepted instrument is changed or automatically promoted.

## Plate reduction and mesh sensitivity

`NumericalRefinement`, injected through `NumericalRefinementConfig`, computes 160
generalized plate eigenvectors. The 48, 96 and 144 requested-mode tiers retain
adjacent clusters with less than 0.5% frequency separation. Each basis also retains
the residualized exact static force, volume and soundpost-port solutions. Checks
cover modal residual, mass orthogonality, positive stiffness and the entire static
three-port compliance matrix. The larger representation stays offline; existing
48-state snapshots and 50-mode native body contracts remain unchanged.

Projected response uses the same direct coupling and pressure implementation as
the full finite-element reference. There is no separate Iowa or TinySOL solver.
Every configuration uses 1.8, 1.35, 1.0 and 0.8 mm meshes, plus the same damping-only
sweep of 0.01, 0.04 and 0.15. This distinguishes geometry-discretization sensitivity
from amplification of small pole shifts by narrow resonances. It does not refit
damping or infer an instrument's measured physical properties.

Reports preserve cut area, material area, actual spacing, mode frequencies and
mode-shape correspondence. Common active points on a 51×31 grid support transverse
mode MAC assignment; near-degenerate groups additionally have subspace comparisons.
These are transverse-displacement diagnostics, not full mechanical mass-weighted
mode correspondence. Sorted mode numbers alone do not establish identity, and the
32-mode display boundary does not establish completeness of a crossing cluster.

Nine fixed full-FE checkpoints test both fine meshes independently of enrichment.
The dense comparison grid is two Hz through 900 Hz and ten Hz above it, plus fixed
checkpoints. Metrics use separate 30–900, 900–1,800 and 1,800–3,600 Hz intervals,
with equal grid-sample weights inside each interval. Gates are 5% for reduction
and direct checks and 10% for mesh response, separately at every observer. Finite
checkpoints and sampled curves cannot prove behavior at every resonance.

## Opt-in finite-waveform higher-rate body renderer

`OversampledBodyRenderer`, injected through `OversampledBodyConfig`, defaults to
192 kHz internally and accepts factors 1, 2, 4 and 8 relative to 24 kHz. It retains
the same recovered continuous modal coefficients. The rate is a numerical setting,
not an instrument/source property. The existing default renderer is untouched.

For factors greater than one, explicit Kaiser FIR interpolation and decimation
filters each have `128 * factor + 1` taps. Interpolation has gain equal to the
factor, and decimation has unit DC gain. Spatial propagation uses scaled physical
delays and the same quadrature observations at the internal rate. The three FIR
stages contribute 192 base-rate frames of common latency, removed explicitly from
returned comparisons. Factor one bypasses both resampling filters and removes the
original 64-frame propagation latency.

`render(..., include_tail=False)` returns a length-matched finite comparison;
`include_tail=True` also retains the bounded modal ringdown and FIR flush. Inputs
are zero-extended. Delay compensation can imply a relative advance for nearer
patches; output before the supplied input's time origin is outside the returned
window. Use an interior impulse for complete transfer verification.

Resampling is whole-waveform. Modal IIR state is preserved across configurable
internal processing blocks, and tests check block partition invariance. This is
an opt-in research adapter, **not a realtime streaming resampler or VM integration**.
The exact transfer diagnostic includes every interpolation image and decimation
alias contribution, rather than checking only the desired-frequency branch.

The study measures actual impulse renders for four archived reduced bodies at
all four rates and four receivers. It compares them with the complete multirate
transfer and the continuous target, reports tail and block checks, and preserves
all rate results. Synthetic tests additionally verify DC, FIR passband/stopband,
latency, factor-one parity, invalid inputs and complete impulse decay.

## Interpreting results

All scores here are numerical complex-response discrepancies, not recording-fit
or perceptual timbre errors. Rate tests use archived reduced bodies; refined-plate
tests use newly enriched FE approximations. Their error percentages cannot be
combined as one budget. Higher internal rates cannot repair absent mechanical modes,
and better numerical convergence cannot validate omitted physics.

The flat top, single back mode, post, cavity and free-field patch radiation remain
the same physical approximation. Arching, richer back modes, bridge dynamics,
acoustic loading and recording-chain uncertainty remain unresolved. No recordings
are redistributed, no unknown specimen dimensions are treated as measurements,
and no previously examined reference is relabeled fresh validation.

See [the preceding wideband checks](luthier-wideband-checks.md) for the motivation.

## Validation

The implementation passed 878 repository tests with four skips. New fixtures cover
static-preserving spectral reduction against the full coupled solver at three
damping values, multirate image/alias response, block partitioning, factor-one
parity, FIR gain/rejection, explicit delay compensation and ringdown.

## Completed experiment

`build/luthier-numerical-fixes-v1` completed twelve meshes across three distinct
top geometries and four coefficient configurations, with 72 full-FE frequency
checks. The largest measured worker peak was 11.97 GB. Both the numerical study
and its attribution sidecar passed their artifact audits; targeted CLI checks
also passed after the sidecar command was added.

At the finest mesh, the 144-requested-mode tier's worst direct-check discrepancy
across intervals and receivers was 0.03764% nominal, 0.01498% Iowa, 0.00860% pooled
and 0.00565% TinySOL. Cluster completion retained 145 nominal plate modes, plus
three static residual vectors. The 96-mode tier also passed: its worst direct
discrepancy was 0.3461%, and its dense-grid difference from the larger tier was at
most 0.3071%. These numerical checks support the same spectral reduction policy
for every configuration; they do not recover physical dimensions.

Actual-coefficient mesh discrepancies from 1.0 to 0.8 mm were 1.74% nominal,
19.24% Iowa, 2.22% pooled and 2.30% TinySOL. Iowa remains outside the 10% mesh
criterion. Low damping is a shared sensitive regime: at damping 0.01, pooled and
TinySOL counterfactuals also reach approximately 20%; at 0.04 their values fall
below 7%. These are controlled coefficient changes, not fitted replacements.
Do not raise damping just to hide numerical sensitivity.

The actual finite-waveform renderer at a common 192 kHz had worst continuous-model
discrepancies of 0.6571% nominal, 1.7134% Iowa, 0.2632% pooled and 0.2230% TinySOL.
Measured impulse response agreed with the complete multirate transfer to about
1.01e-11 relative L2 or better. Modal block partitions produced identical results.
This validates the renderer on the archived smaller modal banks. **The combined
enriched-bank plus higher-rate path has not yet been validated or integrated into
the VM.** Keep those two numerical successes separate until that check is done.

The data-only attribution sidecar compares both reductions at identical meshes,
coefficients, quadrature, receivers and common frequencies:

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier numerical-attribution run build/luthier-numerical-fixes-v1 build/luthier-numerical-attribution-v1
python3 scripts/instrument_study.py luthier numerical-attribution audit build/luthier-numerical-attribution-v1
```

Iowa's original 1.35-to-1.0 mm low-band discrepancy is 18.4424881%; the enriched
reduction gives 18.4424889% on the same samples. Thus this discrepancy is not an
artifact of the old reduction. The finest shared Iowa/pooled cut area changes by
1.17%, and matched low-mode frequencies shift by up to 0.680%, while sampled mode
shapes remain closely matched (minimum MAC 0.999235). This is consistent with
resonance-amplified spatial-discretization sensitivity. It does not uniquely
attribute the error to cut area: local ligament geometry, stiffness, modal residues
and radiation cancellation can contribute.

The next geometry test should hold one represented cut boundary fixed while
refining the elements, then compare against a more faithful authored contour.
This separates FE approximation from changing represented hole geometry. Simple
material-fraction scaling of whole-element mass/stiffness is not an established
repair: it can preserve false connections and misrepresent free edges. Any new
cut-cell or conforming-mesh method needs topology, conditioning and element checks.
Compare tracked frequency shifts with modal linewidths and pressure convergence.

The final figures and detailed per-receiver metrics are in the two studies'
`report.html` files. No coefficients were promoted, no accepted instruments were
changed, and no source-specific physical implementation was introduced.
