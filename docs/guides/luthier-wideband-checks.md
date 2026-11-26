# Fixed-model wideband numerical checks

This study tests numerical support for higher-frequency body modeling without
refitting any instrument or changing accepted instrument definitions. It retains
the nominal body and frozen Iowa, TinySOL and pooled winners from the broad study.
Their actual damping, geometry, soundpost coupling and cavity parameters stay fixed.

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier wideband-checks register build/luthier-broad-search-v2 build/luthier-wideband-checks-v1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 scripts/instrument_study.py luthier wideband-checks run build/luthier-wideband-checks-v1
python3 scripts/instrument_study.py luthier wideband-checks audit build/luthier-wideband-checks-v1
```

Choose a new output directory for a new registration. Redirect live logs outside
the artifact directory. Code and parent inputs are pinned before execution;
completed groups are sealed, while interrupted unsealed groups fail explicitly.
The standalone report additionally checks archived code hashes and group protocol
identities. Historical studies retain their original source archives; live-code
identity checks intentionally distinguish later implementations.

## What changes numerically

- The existing static reduction is compared with nested frequency-targeted bases.
  The smaller basis includes static three-port compliance plus real/imaginary
  snapshots at 600, 1,200, 2,400 and 3,600 Hz (at most 27 vectors). The larger basis
  adds 900, 1,800 and 3,000 Hz (at most 45 vectors). A fixed reference damping law
  constructs the bases; each model's own damping is used for its actual response.
- Mesh spacing is 1.8, 1.35 and 1.0 mm. The ordinary solver retains its 120,000-DOF
  limit. Only the injected offline subclass uses the registered 300,000-DOF budget.
- Top and back radiation quadrature uses 4, 8, 12 and 16 divisions per side. Tests
  compare actual retarded pressure at four observers, not merely conserved patch
  totals. Sparse patch integration preserves the original element loads.

The real projected mass and stiffness remain positive. Tests check mass
orthonormality and preservation of the full static three-port compliance matrix.
The existing 48-state snapshot/50-mode compiled-body limits are unchanged.

## Independent references

The direct reference solves the unreduced top finite-element dynamic system with
three right-hand sides, then couples the back, soundpost and cavity through an exact
rank-two solve. It reconstructs full nodal top displacement, back displacement and
aperture volume before calculating pressure. A separately assembled dense coupled
matrix tests this formulation; another test checks the existing digital compiler.

Nine fixed checkpoints are separate from the interpolation shifts. Additional
checks use the strongest response in each upper band and its ±1% neighborhood,
with the rule frozen before execution. Checkpoints do not prove accuracy everywhere;
dense two-Hz response comparisons provide complementary evidence.

The prewarped reference uses the same bilinear frequency mapping and 129-tap
fractional-delay filters as the renderer. A separate unwarped continuous solve
uses analytic propagation. The supplementary report applies both FIR and ideal
propagation to that same unwarped solution to separate mechanical warping from
delay approximation. Neither comparison changes fitted parameters.

## Reading the metrics

The initial results cover cumulative bands through 900, 1,800 and 3,600 Hz.
The supplementary report also covers nonoverlapping intervals 30–900,
900–1,800 and 1,800–3,600 Hz, with equal frequency-sample weights. Direct checks
use equal checkpoint weights, with fixed-only and complete checkpoint results
reported separately.

Gates are 5% for reduction, quadrature and direct-reference comparisons, and 10%
for mesh convergence, separately at each observer. The report retains peak-normalized
maximum discrepancy, common-reference normalization and weak-response flags, so
small denominators are visible. Frequency warping is reported independently.

Passing these checks supports the numerical approximation at the tested observers
and frequencies. It does not validate absent arching, multiple back modes, bridge
dynamics, acoustic scattering/loading, or recording conditions. No reference
recordings are fitted or redistributed in this numerical study.

The independent report is generated using the numerical Python environment:

```sh
OPENBLAS_NUM_THREADS=1 /Users/richard/dev/submediant/.venv/bin/python scripts/luthier_wideband_report.py run build/luthier-wideband-checks-v1 build/luthier-wideband-report-v1
```

## Completed findings

`build/luthier-wideband-checks-v1` completed four frozen hypotheses on nine meshes.
Its 58 distinct direct checkpoints were evaluated both prewarped and unwarped;
the supplementary audit repeated 58 unwarped solves to separate FIR propagation.
The measured pilot peak was 8.59 GB, followed by two mechanical workers. The
archived original responses were reproduced within 6.29e-15 maximum absolute
error. No direction triggered the declared weak-response flag.

The important results differ by configuration:

- TinySOL's fine reduction agrees with direct FE to 0.0121% in 900–1,800 Hz and
  1.314% in 1,800–3,600 Hz over the complete checkpoints. Pooled-body values are
  0.229% and 4.231%; its fixed off-shift high-band error is 4.813%.
- Nominal remains poorly reduced: 71.88% complete-checkpoint error in 900–1,800 Hz,
  or 107.19% on the independent fixed checkpoints alone; high-band error is 15.22%.
- Iowa's high-band reduction error is 32.44%. More importantly, its next mesh
  refinement changes low-band response by 18.44%, superseding the earlier apparent
  coarse/fine convergence of that frozen configuration. This is a numerical
  robustness failure, not evidence that a real Iowa instrument has those dimensions.
- The 27-vector reduction differs substantially from the 45-vector version in all
  upper-band cases. Direct agreement of the fine TinySOL/pooled models does not make
  that coarse model accurate, and coarse/fine disagreement alone does not prove the
  fine model inaccurate. The full declared convergence matrix is not passed.
- The 12-to-16 radiation-grid changes are below 3.8% in every disjoint interval and
  case. Fractional-delay FIR discrepancies are below 0.00036% at the checkpoints.
  Those filters are not the dominant discrepancy in these tests.

All percentages here are complex numerical-response discrepancies, not recording
fit errors or percentages of audible timbre error. Passing finite checkpoints
does not establish accuracy between them, nor validate the omitted physics.

The combined report is `build/luthier-wideband-report-v1/report.html`. Its separate
`case` commands can audit sealed groups while other groups compute; `combine`
requires a completed parent and verifies all case protocols and result hashes.

## Isolated mechanical discretization rates

```sh
OPENBLAS_NUM_THREADS=1 /Users/richard/dev/submediant/.venv/bin/python scripts/luthier_discretization_study.py run build/luthier-broad-search-v2 build/luthier-discretization-rates-v1
OPENBLAS_NUM_THREADS=1 /Users/richard/dev/submediant/.venv/bin/python scripts/luthier_discretization_study.py audit build/luthier-discretization-rates-v1
```

This separate test holds each archived reduced model fixed and uses ideal spatial
propagation for all rates. It inverts the acceleration biquads into squared natural
frequencies, damping coefficients and modal residues, rejects ill-conditioned sums
or unsupported numerators, preserves zero residues, and verifies a 24 kHz roundtrip.
Known-analog synthetic fixtures supplement that check; the archived body payloads
do not contain their original analog modal matrices.

Minimum tested rates keeping same-model discretization L2 error under 5% in every
interval and observer were 48 kHz for TinySOL/pooled, 96 kHz for nominal and 192 kHz
for Iowa. At 192 kHz the worst errors were 0.222%, 0.262%, 0.654% and 1.708%,
respectively. These are transfer-function counterfactuals: no oversampled renderer,
resampler, or accepted instrument change was implemented. The archived reduced-body
and dense-grid comparison differs from the full-FE checkpoint experiment, so its
percentages should not be substituted into the earlier full-FE results.

The next repairs are a richer/hybrid or numerically adaptive reduction for the
nominal model, further mesh investigation for the sharp Iowa configuration, and
a separately validated higher-rate or improved-discretization rendering path.
Numerical enrichment must use numerical residuals and independent checkpoints,
not recording-fit error. Higher rates cannot repair missing modes or mesh errors.

Final validation: 875 tests ran successfully with four skips. Both study audits
passed; the independent review found no remaining scope blocker. Accepted
instruments and renderer behavior remain unchanged.
