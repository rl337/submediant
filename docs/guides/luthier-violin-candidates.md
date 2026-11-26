# Offline reference violin candidates

Luthier can fit soundpost coupling and damping separately to the Iowa and TinySOL
violin references, then export self-contained experimental instruments. Both use
the same source equations, coupled mechanics, radiation and 192 kHz renderer.
The bundles are unparented research artifacts; they do not replace accepted
instruments or add a native Wiggle VM adapter.

## Completed first fit

`build/luthier-violin-candidates-v1` completed the 164-candidate search, numerical
gates, independent full finite-element checks, export and corpus-free auditions.
Its percentile-first listening report is
`build/luthier-violin-candidate-report-v1/report.html`.

Iowa selected approximately 295,264 N/m post stiffness and 0.14177 damping,
versus the reconstructed baseline's 300,000 N/m and 0.01. Harmonic-envelope
distance (100 times the square root of mean squared Hellinger loss) changed from
35.93 to 32.59 on training, 45.74 to 31.38 on development, and 43.33 to 29.47 on
evaluation. The corresponding evaluation reference-versus-reference distance is
35.68. This is evidence of a useful coefficient change, not perceptual equivalence
to a real violin or a universal acceptance floor.

TinySOL selected approximately 138,749 N/m and 0.15, versus 150,000 N/m and 0.15.
Its training change was negligible (33.849 to 33.843), and did not generalize:
development changed from 32.62 to 32.91 and evaluation from 39.09 to 39.31.
The frozen experimental bundle remains available for inspection, but this does
not justify promoting its tweak over the TinySOL baseline. No reselection used
the nontraining results.

Full-spectrum calibrated magnitude discrepancy on evaluation improved from
160.76 to 81.89 for Iowa, while TinySOL was essentially unchanged at 106.09 to
105.92. These unbounded magnitude ratios expose substantial remaining mismatches
that the restricted, gain-invariant objective cannot establish away. The
predeclared G3 example still overconcentrates energy around its second harmonic
and underrepresents upper partials, especially for TinySOL.

Both winners passed every 5% mesh/reduction gate. Worst checked discrepancy
against full finite elements was 0.00475% for Iowa and 0.00662% for TinySOL.
Cached versus direct finite rendering agreed within 2.2e-13 relative L2.
Both exported bundles produced bit-identical repeated new phrases, with body
tails below 1.1e-16 peak in their final 256 frames. The repository suite passed
883 tests with four skips; artifact audits passed. Numerical correctness does not
resolve the remaining physical simplifications or unknown recording chain.

The next useful investigation is the remaining register/upper-spectrum response,
with the source laws and body geometry treated as explicit hypotheses. Repeating
this same two-coefficient sweep is unlikely to help TinySOL substantially. Keep
the shared equations; neither these findings nor the exports establish measured
construction parameters or a named violin identity.

## Commands

Run numerical jobs with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
VECLIB_MAXIMUM_THREADS=1`. The normal CLI selects the project interpreter.

First prepare reusable fixed-boundary projections using the project interpreter
and `PYTHONPATH=src`:

```sh
python -m scripts.luthier_candidate_geometry build/luthier-fixed-boundary-v1 build/luthier-candidate-geometry-v1
```

Then register and execute the frozen study:

```sh
python3 scripts/instrument_study.py luthier violin-candidates register build/luthier-candidate-geometry-v1 build/luthier-broad-search-v2 build/luthier-violin-candidates-v1
python3 scripts/instrument_study.py luthier violin-candidates run build/luthier-violin-candidates-v1
python3 scripts/instrument_study.py luthier violin-candidates audit build/luthier-violin-candidates-v1
```

The `prepare`, `fit`, `gate`, `freeze`, `export` and `evaluate` subcommands expose
each stage. Use a new output directory for a changed protocol or implementation.
Completed candidate tasks are hash-verified before reuse; incomplete failures
remain visible rather than being silently overwritten.

An exported bundle can render a new eight-note authored phrase in a fresh process,
without reading any corpus or performance-control files:

```sh
python3 scripts/instrument_study.py luthier violin-candidates audition build/luthier-violin-candidates-v1/candidates/iowa build/iowa-candidate-phrase.wav
```

That proof uses a continuous pitched excitation stem and continuous body filtering.
The output is 24 kHz float WAV with the frozen training recording gain, no peak
normalization, and a sidecar describing notes, gain and hashes. It demonstrates an
offline playable hypothesis, not native hierarchy integration or real-time audio.
Replay assumes the study's pinned implementation; the candidate records its
source-archive hash. A portable native adapter remains separate work.

## What is fixed and fitted

Each source keeps its previously training-selected excitation coefficients,
geometry, represented aperture boundary, back thickness and cavity depth.
Only soundpost stiffness (0–300,000 N/m) and Rayleigh damping ratio (0.01–0.15)
vary. The same 64 two-dimensional Sobol points are used for both sources, alongside
the exact coefficient baseline and a zero-post control. Sixteen deterministic
local points follow the broad training minimum. No source receives special logic.

The primary fitting objective is explicitly versioned: squared Hellinger distance
between reference-defined harmonic-envelope powers plus residual energy within
30–3600 Hz. Up to 24 resolved harmonics use joint reference pitch support. Scoring
weights pitches equally, then their played strings/repetitions, then four fixed
receiver scenarios. All nine training pairs participate. Five complete 8192-point
Hann windows occupy 200–882.667 ms of the onset-aligned one-second observation.

Original stereo channels are resampled separately and their powers averaged.
Historical preparations downmixed waveforms; the new study deliberately changes
that preprocessing and expands the fitting bandwidth. Old objective numbers are
not comparable. Frozen pitch/amplitude controls still come from the historical
mono preparation; that limitation and all tracking fallbacks remain explicit.

## Selection and evidence

The best four training candidates and baseline are checked at fixed-boundary mesh
factors two and three, with 96/144-mode enriched reductions. Every frequency
interval and receiver must pass the declared 5% mesh and 5% reduction thresholds.
A proposed improvement must survive both meshes and exceed twice the change in
its measured training gain. Otherwise the baseline remains the selected candidate.
Full finite-element checkpoints precede freezing. Previously inspected nontraining
data is evaluation evidence, not a fresh holdout.

Measured finite-response kernels include pre-response support, complete bounded
tails and an explicit impulse-onset offset. Impulses at both clip boundaries,
broadband input and a matched training performance verify them against direct
192 kHz rendering. The cache is a linear rendering acceleration, not a stationary
spectral approximation.

After shape selection, one bounded recording-scale gain is calibrated per source
on training only. It is not inferred material density, bow force or per-note
loudness matching. Reports retain raw level errors. The full-band reference versus
reference benchmark is recomputed with the new preprocessing and objective.

Primary reports use per-reference energy-percentile bands covering DC through
Nyquist, with within-band magnitude discrepancy, missing/excess energy, fine
spectral shape and raw/calibrated levels. Common-excitation, pooled-body,
cross-source and flat-performance controls accompany the selected and baseline
models. Attack, partial-energy trajectories and local energy context are retained
per reference channel, separately from channel-averaged spectral fitting.

## Limits and future specimen models

Source names identify recording sets, not verified instruments or performers.
Current dimensions are effective hypotheses, not recovered construction
measurements. Flat plates, a simplified back/cavity, fixed raster contours and
unknown recording chains remain confounds. Numerical support to 3600 Hz does not
establish physical completeness; full-band auditions extrapolate above that range.

A named historical violin would need attributable recordings, documented playing
and recording conditions, and defensible geometry evidence. These bundles provide
an experimental path toward distinct instrument definitions, not evidence that
we have reconstructed a famous violin. Dataset licensing and attribution travel
with each bundle; reference recordings are not included in the instrument export.

See [fixed-boundary validation](luthier-fixed-boundary.md),
[Luthier requirements](../requirements/luthier.md), and
[the modeling workflow](../../.cursor/skills/luthier-modeling/SKILL.md).
