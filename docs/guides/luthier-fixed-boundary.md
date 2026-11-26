# Fixed-boundary convergence and enriched rendering

## Conclusions achieved

The fixed-boundary test separates two effects that the earlier mesh sweep mixed
together. The worst actual-coefficient refinement discrepancy is now 4.945%,
and the worst common-low-damping counterfactual is 4.969%. Redrawing the holes on
the same grid produces much larger changes in the sensitive cases. This supports
changing represented boundaries as a major contributor to the earlier sensitivity;
it does not claim all FE error has vanished or validate the authored contour.

- nominal: fixed-boundary refinement 1.209%; same-grid boundary redrawing 3.728%; enriched 192 kHz rendering 0.379%.
- iowa: fixed-boundary refinement 4.945%; same-grid boundary redrawing 18.636%; enriched 192 kHz rendering 1.822%.
- tinysol: fixed-boundary refinement 0.456%; same-grid boundary redrawing 3.029%; enriched 192 kHz rendering 0.125%.
- pooled: fixed-boundary refinement 0.470%; same-grid boundary redrawing 1.945%; enriched 192 kHz rendering 0.142%.

These are maxima across the declared frequency intervals and receivers, not
recording-fit or perceptual-error percentages. The common mesh threshold is 10%;
the common direct/reduction/rendering threshold is 5%. All actual coefficient
configurations pass these tested gates. The worst dense 96/144-mode discrepancy is 0.3062%.

The resonance study identifies a concrete low-band mechanism for Iowa: a body
resonance near 394.99 Hz moves by 0.817 Hz when the boundary is
redrawn. Its cluster accounts for 92.9% of the signed
coherent low-band discrepancy allocation. The pole-package swap gives nearly the
same allocation, so this case is predominantly frequency/damping-pole sensitivity.
This is not a percentage of error against real violin recordings.

TinySOL's leading boundary-sensitive cluster is near 549 Hz. Its mode-strength
change is much more important than its pole shift. The same modal equations
therefore explain different sensitivities under different coefficients; no
source-specific solver or physical mechanism was introduced.

The enriched bank and 192 kHz renderer are now tested **together**. Worst direct-FE
checkpoint discrepancy is 0.0166%, and worst rendering discrepancy against
the continuous enriched bank is 1.8224%. All tested modal block partitions
give identical output. Finite direct checkpoints and dense reduced comparisons
provide complementary evidence; neither proves every untested frequency.

## Where this leaves the work

The frozen raster is a declared physical-geometry hypothesis with a tested
numerical realization. It is not a measured instrument or a converged representation
of the authored smooth contour. Do not reopen uncontrolled hole redrawing during
coefficient fitting and interpret those changes as instrument physics.

The next bounded experiment can use this shared offline model for
performance-matched, source-separated coefficient fitting while keeping represented
geometry fixed. Retain numerical checks on selected coefficients, especially if
damping becomes lower; verify promising results at both fine mesh resolutions.
Small candidate-ranking differences remain unresolved unless they survive those
numerical rechecks. Compare fitting stability across resolutions; do not directly
subtract these complex-response percentages from a differently defined recording
fit objective. Contour fidelity should remain a separate declared study and
uncertainty axis.
No accepted instrument or realtime VM integration follows automatically from these
numerical results.

The completed evidence is `build/luthier-fixed-boundary-v1/report.html`,
`summary.json`, `results.json` and `resonances.json`. The source and input audit
preserves the full protocol and per-task banks.

This study addresses three questions: whether changing the represented f-hole
boundary caused the earlier mesh sensitivity, which resonances carry the response
discrepancy, and whether the enriched modal model works through the 192 kHz renderer.
All source configurations use the same physical equations and numerical policy.

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier fixed-boundary register build/luthier-numerical-fixes-v1 build/luthier-fixed-boundary-v1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 scripts/instrument_study.py luthier fixed-boundary run build/luthier-fixed-boundary-v1
python3 scripts/instrument_study.py luthier fixed-boundary audit build/luthier-fixed-boundary-v1
```

The protocol, code archive, parent inputs, coefficients and selection rules are
frozen before computation. Outputs use a new directory. Interrupted unsealed mesh
tasks are preserved; sealed tasks can be checked and reused. Logs stay outside the
artifact directory. No accepted instruments or fitted coefficients are changed.

## Controlled geometry

For each of three top geometries, the 1.8 mm material raster defines a fixed
represented boundary. Every rectangle is subdivided into 2×2 and 3×3 rectangles.
Material ownership is inherited exactly from the original cells; there is no
fractional stiffness scaling, distorted element mapping or contour reevaluation.

The solver checks exact mask repetition, connectivity, constant removed area,
bridge-load resultants and first moments, patch-volume conservation, and constant
radiation positions. The 16×16 radiation partition is based on coarse-cell IDs;
its observation points remain the original material centroids at every resolution.
The ordinary solver retains its default grid and DOF bound. An offline subclass
uses the registered 500,000-DOF bound, with a preflight maximum of 478,380 DOFs.

A same-grid control reevaluates the authored contour on the 2× mesh. It retains
the identical grid, physical coefficients, patch partition and observation points.
Thus fixed-2 versus fixed-3 measures refinement of a fixed represented geometry;
fixed-2 versus recut-2 isolates changes to represented material at one resolution.
This does not establish that the frozen raster is an accurate authored contour.

The finest nominal case is computed first. Its measured peak RSS, with 40%
headroom, determines concurrency up to three workers under the registered memory
budget. The large mesh is not silently excluded because it exceeds native limits.

## Mechanical and rendering checks

The existing spectral reduction retains 96 and 144 requested modes with complete
near-degenerate clusters and residualized static ports. Full-FE checks at four
fixed frequencies and two selected strong-response frequencies test the finest
fixed mesh. Dense response comparisons use 0.5 Hz steps from 30 through 3,600 Hz,
four receivers, and separate 900/1,800/3,600 Hz intervals. Original coefficients
and a common damping-0.01 counterfactual are evaluated without refitting.

`EnrichedModalBank` is an independent immutable research artifact, bounded at 170
modes. It retains physical squared frequencies, damping, force coefficients,
radiation observations and a compiled-representation identity. Its 24 kHz filter coefficients
are checked against those physical quantities. Native 48-state snapshots and
50-mode bodies remain unchanged. Transfer and radiation methods are shared with
the existing body implementation. The bank field named `case_identity` includes
projected matrices and observations, so it changes with the mesh. The separate
frozen `cases` records in the protocol identify unchanged physical parameters.

At the finest fixed mesh, each actual coefficient configuration passes through
the finite-waveform 192 kHz renderer. Actual interior-impulse responses are compared
with the complete image/alias transfer and the continuous enriched bank, including
tail flush, 192-frame base-rate delay compensation and modal block sizes 257/4096.
The compiled bank is separately checked against projected and full mechanical
oracles. This is research rendering, not realtime streaming VM integration.

## Resonance attribution

Between-mesh modes are matched using distributed plate/back observation fields;
the two concentrated aperture entries are excluded from matching so they cannot
dominate its metric. A 10% frequency-proximity gate, MAC threshold 0.8, ambiguity
rejection and 0.5% cluster rule protect against unsupported individual identity.
Unmatched response remains explicit. The metric is not a full mass-weighted
mechanical-mode assurance measure.

For a cluster contribution `dP` and total difference `dT`, signed allocation is
`real(vdot(dP, dT)) / vdot(dT, dT).real`. All clusters and the unmatched residual
sum to one. Negative allocations are retained. Squared norms of individual
contributions are also reported, but are not additive because components interfere.
Near-zero total discrepancy is unavailable. Frequencies and receivers have equal
weights within the reported 30–900 Hz attribution interval.

Unambiguous singleton diagnostics swap either the pole package (frequency plus
its Rayleigh-linked damping), the residue, or both. Their interaction is retained;
the separate swaps need not add to the combined response change. These are
diagnostics, not physically fitted candidates. The linewidth `c/(2*pi)` is the
approximate full half-power width of an isolated weakly damped mode, not an observed
pressure-peak width. None of this allocates error against a real recording.

See [the previous numerical repairs](luthier-numerical-fixes.md) for baseline
results. Frozen raster convergence, authored-contour fidelity, recording-chain
uncertainty and real-instrument validation remain separate questions.

Validation: 881 repository tests passed with four skips. Additional independent
cluster accounting checks verify that every mode appears once in matched clusters
or the unmatched remainder and that their contributions reconstruct the actual
complex pressure difference.
