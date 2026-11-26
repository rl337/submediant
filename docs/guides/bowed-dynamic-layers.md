# Independent bowed dynamic layers

Use `bowed-dynamic-layers` to compare independently fitted pp/mf/ff spectral models against a single pooled model. These are standalone experimental snapshots; they do not become selectable legacy instruments or change native defaults. Do not interpolate them until their relationships are established.

## What the experiment tests

The same deduplicated factorial grid supplies all four selections per family: pooled, pp, mf and ff. All candidates have dynamic slope zero, so there is no pre-imposed relationship between layers. Candidate parameters are harmonic rolloff (seed offsets -0.8,-0.4,0,0.4,0.8 clipped to 0.5–2), upper-harmonic damping (seed multipliers 0.5,1,2 clipped to 0–0.008), and coupling-notch fill (0,0.25,0.5). Body response, geometry, bow position, footprint, contact noise and automatic expression remain fixed.

These parameters describe effective spectra. Upper-harmonic damping is not measured decay time or a recovered material constant. Corpus dynamics are performance labels, not calibrated pressure, bow speed or output amplitude. Parameters can compensate for one another; the report includes profile scores, grid-edge flags and all candidates within 0.5 spectral-score points of the minimum. That neighborhood is descriptive, not statistical confidence.

The baseline is the first candidate and wins exact ties. Every candidate is natively rendered against the same training observations. Pooled and separate fits therefore have identical candidate availability. Independent models are a more flexible hypothesis; only their nontraining performance indicates whether that flexibility helps.

## Corpus and objective

Only complete unprocessed TinySOL pp/mf/ff triplets qualify. Iowa ff recordings cannot establish a dynamic relationship and are excluded from this fit. The historical starting models were fitted using Iowa; this is not an independent geometry recovery.

The registered run uses 156 training clips and 234 clips from previously examined development/evaluation pitches. Family/pitch groups do not cross training and evaluation. No reserved observations are opened. All selections are frozen before evaluation. Correlated takes are not independent specimens, and these are not fresh holdouts.

The inherited sustained 8,192-point FFT objective compares H1–H16 shares and all complementary energy, using the existing equal-stratum weighting and RMS Hellinger distance scaled 0–100. Gain cannot improve this objective. Matched ff-minus-pp upper-harmonic share above 4.5F0 is reported separately, as are per-dynamic scores and shared attack/decay diagnostics on audition examples. A better global score need not imply a better dynamic contrast.

## Listening without the gain cue

Before fitting, low/middle/high audition groups are selected by pitch/string metadata. Each track plays reference, baseline, pooled fit, then independent layers. Each group plays pp, mf, ff.

Each full clip receives one scalar based on its RMS over 0.15–0.9 seconds; release and silence do not influence matching. The target is 0.08 RMS before common final track headroom. This preserves envelopes and spectral shape while removing the sustained level difference. It is RMS level matching, not a claim of equal perceived loudness. Near-silent clips fail rather than receiving arbitrary amplification. Reports retain all gains and original sustained levels.

Native clips contain 1 second plus 0.5 seconds of release; reference clips contain the observed second. At the middle pitch, every model/dynamic is checked against native studio exports with 137-frame blocks and fresh JSON reloads for exact parity.

## Commands

```sh
python3 scripts/instrument_study.py bowed-dynamic-layers register build/bowed-resonance-many-v1 build/bowed-dynamic-layers-new
python3 scripts/instrument_study.py bowed-dynamic-layers fit build/bowed-dynamic-layers-new
python3 scripts/instrument_study.py bowed-dynamic-layers evaluate build/bowed-dynamic-layers-new
python3 scripts/instrument_study.py bowed-dynamic-layers audit build/bowed-dynamic-layers-new
python3 scripts/instrument_study.py bowed-dynamic-layers report build/bowed-dynamic-layers-new build/bowed-dynamic-layers-report-new
```

Use new directories. Registration pins the grid, source archive, corpus, objective and audition choices. Completion is written only after final input/source auditing. Later source edits require a new registration; the archive retains the completed run's exact implementation. Reports are separate derived artifacts and cannot retune frozen selections.

Physical dimensions, recording-chain details and actual bow force remain unknown. Existing corpus licensing restrictions remain in force; local analysis does not grant redistribution rights. See the [preceding source-response experiment](bowed-source-response-experiment.md).

## Completed first run

`build/bowed-dynamic-layers-v1` performed 6,075 training renders and 1,011 nontraining evaluation renders (audition/replay checks additional). The 234 evaluation clips form 78 matched triplets: 25 violin, 25 viola, 28 cello.

Nontraining overall spectral distances, baseline → pooled → independent:

- Violin: 45.5126 → 43.1518 → 43.2057. Independent is slightly worse than pooled.
- Viola: 40.7325 → 39.4653 → 38.9824.
- Cello: 41.1255 → 38.7396 → 38.4574.

Matched per-triplet median absolute soft-to-loud contrast errors, pooled → independent (percentage points of energy above 4.5F0): violin 10.359 → 5.955; viola 7.705 → 6.922; cello 7.373 → 5.315. However, the independent median changes overshoot the references: violin 13.341 versus 8.932, viola 13.808 versus 7.724, cello 10.166 versus 7.300. Lower per-triplet absolute error and an excessive median change are compatible; these results do not calibrate a dynamic law.

Selected pp/mf/ff rolloffs are violin 1.2/1.2/0.8, viola 1.215/1.215/0.815, cello 1.285/1.285/0.885. Each reduction is exactly one grid step, not an identified physical threshold or exact coefficient. Coarse resolution can explain identical pp/mf selections. The directional lead is reduced rolloff at ff, retaining more upper harmonics.

All three dynamics selected the same lower tested damping edge within each family. This points to a possible baseline-model adjustment, not an intensity-controlled damping law. Several near-best fits span the full damping range. Coupling selections vary without a consistent monotonic trend; do not interpolate them as identified mechanics. Independent fits have 2–6 candidates within 0.5 score points; parameter profiles are conditional on this model/grid.

Standalone flattened snapshots are in `build/bowed-dynamic-layers-report-v1/models/`, with nine independent layers and three pooled comparators. Plots, near-best ranges and parameter profile scores are in the same report directory. Nine audition tracks are in `build/bowed-dynamic-layers-v1/auditions/`, named by family and low/middle/high register.

The full suite passed 791 tests with four skips. Native baseline spectra, frozen-artifact audits, exact JSON and 137-frame block replay checks passed. Exported PCM sustained RMS matches the declared target times common headroom within 2e-7; no clipping occurred. Last-10-ms native tails were at most one 24-bit PCM step (approximately -138.47 dBFS). Independent per-dynamic training winners are no worse than the pooled winner on the same rows. Exact inherited baseline fields were separately verified. Independent architectural review found no blocking concern.

Existing instruments remain unchanged. A finer rolloff sweep with an explicit matched-contrast objective is the next proposed experiment; these sparse layers do not yet justify an interpolation law.

For listening comparisons that reproduce reference pitch and amplitude movement, use the [reference-conditioned movement sidecar](bowed-reference-movement.md). Original flat-performance scores remain a distinct experiment.
