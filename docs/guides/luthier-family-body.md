# Detailed viola and cello body fitting

`luthier family-body` transfers the detailed violin mechanics to family-specific
viola and cello hypotheses. It uses the same cut-plate, back-mode, soundpost,
cavity, aperture and spatial-radiation equations. It does not transpose a violin
waveform, copy its fitted coefficients or transfer its reference-derived EQ.

Run each stage in order through `python3 scripts/instrument_study.py luthier`.
The example v1 directory must be unused; choose a fresh name if it exists:

```sh
python3 scripts/instrument_study.py luthier family-body register build/bowed-performance-matched-v1 build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body qualify build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body prepare build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body fit build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body freeze build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body evaluate build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body trio build/luthier-family-body-v1
python3 scripts/instrument_study.py luthier family-body audit build/luthier-family-body-v1
```

Use a new directory for another experiment. No stage promotes production objects.
Registration archives implementation and pins original recordings, geometry
hypotheses, source models and frozen performance controls. Failed numerical
qualification stops fitting; preserve its results when revising the experiment.

The existing family descriptions supply assumed length, width, depth, thickness
and material. Equivalent rectangular width is 80% of maximum width; back
thickness equals top thickness. F-hole contours and bridge footprints scale with
body length from the nominal violin. These are explicitly authored assumptions,
not recovered specimen measurements. The back remains a single mode and the top
is flat, not a complete carved shell. Aperture conductance is recalculated from
each actual contour and wall thickness. Radiation opening separation follows
the new geometry rather than retaining the violin's fixed separation.

The initial numerical option retains 144/256/384 modes from a 416-vector solve,
with static-port enrichment. Its qualification failed before fitting: weak-post,
lightly damped cases showed mesh discrepancies up to 12.25%, and a cello case
showed 6.60% modal discrepancy. This evidence remains under the v1 directory.
The v2 revision keeps the physical space and 5% gate, checks frequency resolution
at 0.5 Hz, and uses factors three/four under a new opt-in 900,000-DOF limit.
Viola retains its 416-vector inventory; cello uses 384/512 comparisons from 560
vectors. A single-worker cello pilot precedes the rest of qualification.
The original 48/96/144 option and 500,000-DOF default are unchanged.
The cello factor-three solve in v2 reached the end of its 560-vector inventory
before closing the requested cluster. V3 expands only that eigensolve buffer to
640 and reuses the completed factor-four cello and factor-three viola artifacts
with their manifest hashes. The retained target remains 512: cluster completion
retains 571 modes at factor three and 535 at factor four. The difficult cello
pilot cases pass at 4.48% and 1.64% worst complex-transfer discrepancy. The full
v3 set passes for cello; viola's zero-post/minimum-damping corner remains at
5.223%, above the unchanged 5% gate. These are numerical results, not acoustic-fit
scores. V4 therefore registers individual numerical eligibility before every
actual candidate's acoustic score, using factor-four audio throughout. It does
not claim the whole continuous parameter box is qualified. Failed candidates
are numerically unresolved, not poor acoustic fits; any actual candidate failure
stops the run before final selection for a targeted-refinement review.
The v4 acoustic aggregation attempt exposed a list/array interface mismatch
before any aggregate scores were saved. V5 fixes and tests hierarchical weighting,
reusing only hash-verified, identical geometry and prepared controls. All 84
actual candidates pass numerical qualification. Both independent training minima
reach the registered limits of 300,000 N/m and damping ratio 0.15; these are
bounded experimental fits, not identified optimal physical properties. Increased
damping may compensate for missing body or excitation physics. A separate
nonzero, unequal-weight regression protects the aggregation, alongside the
identity-kernel and no-score-before-qualification tests.
Complex transfer error is checked independently per
receiver and frequency interval through 3600 Hz. Mesh and modal comparisons
change one discretization at a time. Stiffness/damping corners are checked
before fitting; finalists receive the same gates and independent full FE solves.
An inventory cap alone does not prove convergence or acoustic accuracy.

Only inherited Iowa training keys select coefficients. The fixed source is that
family's previously fitted Iowa source-response law. Reference timing, pitch and
amplitude controls are frozen before body fitting. Original channels retain
their separate powers. Thirty-four initial coefficient candidates include the
baseline and zero-post control; eight local candidates refine the training
minimum. Every coarse and local candidate must qualify before its objective is
opened. Selection uses harmonic-envelope shape over 30–3600 Hz. A separate
single full-band training gain per family is frozen after selection; it does
not influence the shape objective or change per note, receiver or dataset.

Evaluation preserves matched and flat counterfactuals, older fitted-model
comparisons, full-band reference-percentile reports, magnitude and excess/missing
energy. TinySOL is a transfer diagnostic, not a second tuning target. Previously
examined recordings are not a fresh validation set. The inherited licensing and
unknown recording-chain/specimen qualifications remain in the protocol.

The final Thread of Dusk audition keeps the saved provisional violin waveform
exactly, replaces viola/cello with the newly fitted bodies and frozen sources,
and preserves resolved score expression, levels, room and master routing. Only
a common playback headroom factor may change. New source rendering must replay
exactly at a second block size. No reference-conditioned correction or Gaussian
contact-noise signal is added to these new bodies. Hollow/bite fidelity remains
an acoustic question, not a consequence of passing numerical tests.

## Completed v5 audition

`build/luthier-family-body-v5/trio/thread-of-dusk.wav` is the 66.79-second
audition. The violin stem is bit-identical to the prior trio, and both new
sources replay exactly at block size 137. The original score and routing are
preserved, with a common playback headroom gain of 0.883517. Independent full
finite-element checks have worst relative transfer discrepancies of 0.00102%
for viola and 0.01548% for cello.

Acoustic results are mixed. On the previously examined Iowa evaluation split,
fine spectral-shape error changes from 31.73 to 31.82 for viola and 28.30 to
27.06 for cello (lower is better). Viola magnitude error improves, while cello
magnitude error worsens. TinySOL transfer shape and magnitude errors worsen for
both instruments. The Iowa-derived gain is kept fixed for this diagnostic;
recording-level and source differences remain confounded with model error.
These candidates are therefore experimental auditions, not established
replacements across sources. Both selected coefficients lie at the registered
upper bounds; neither is a demonstrated physical optimum.

The supplementary `scripts/luthier_family_body_report.py` module consumes the
sealed run and writes per-record attack, decay, energy-percentile and temporal
emphasis diagnostics without changing selection or the frozen candidates.
