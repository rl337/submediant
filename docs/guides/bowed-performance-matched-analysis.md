# Performance-matched bowed analysis

`bowed-matched-analysis` reruns the current bowed source-coupling, dynamic-response, independent dynamic-layer and residual studies with frozen reference-derived performance controls. It fits and scores native renders with the recorded amplitude/pitch movement, rather than adding expression only to the final listening examples.

The scope is the current 771 qualified Iowa/TinySOL bowed observations. It does not restart earlier geometry searches or unrelated instrument families. Existing instruments and completed historical reports remain unchanged. New fitted snapshots remain experimental, unparented models.

## Reproducible stages

```sh
python3 scripts/instrument_study.py bowed-matched-analysis register build/bowed-dynamic-layers-v1 build/bowed-source-response-v1 build/bowed-performance-matched-new
python3 scripts/instrument_study.py bowed-matched-analysis controls build/bowed-performance-matched-new
python3 scripts/instrument_study.py bowed-matched-analysis fit build/bowed-performance-matched-new
python3 scripts/instrument_study.py bowed-matched-analysis analyze build/bowed-performance-matched-new
python3 scripts/instrument_study.py bowed-matched-analysis report build/bowed-performance-matched-new
python3 scripts/instrument_study.py bowed-matched-analysis audit build/bowed-performance-matched-new
```

Use a fresh directory. Registration snapshots the exact grids, old selections, input hashes, implementation, environment, control policy and bounded work. Each phase freezes its inputs before later phases. All model selections finish before nontraining model evaluation. A completed run retains the source archive even when later tool versions change.

## Controls and populations

Reference-only controls are extracted once for all 771 clips and frozen before fitting. The unchanged [movement workflow](bowed-reference-movement.md) supplies 16-point native amplitude curves and up to 64 pitch bend points. Pitch uses a 40–80 ms window and 10 ms hop, ±100-cent search, correlation at least 0.8, coverage at least 80%, and no gap exceeding 40 ms. Unsupported full-note tracks retain the original median pitch correction. All eligible clips stay in the objective; successful tracking does not select a more favorable population.

The current run contains 590 pitch-tracked clips and 181 pitch fallbacks. All have amplitude controls. Reference-derived evaluation controls make this target-conditioned performance reconstruction, not prediction of an unseen performance. The observations are historically examined; no fresh-holdout claim is made. Amplitude controls reproduce level movement, not pressure-dependent spectral changes, friction or bite. Unknown bow force, speed, position, geometry and recording-chain effects remain unresolved.

Selection uses the same 231 recordings as before: 75 Iowa ff clips and 156 TinySOL clips (52 complete unprocessed pp/mf/ff triplets). The 436 nontraining clips remain separate; the other 104 training-role clips receive diagnostics but do not select models. Shared source grids and independent-layer grids retain separate eligibility and results. Their deduplicated union reduces repeated rendering without adding candidates to either experiment. The registered training cap is 9,027 native renders.

## Separate performance and parameter effects

Every old and new selected model is scored with both flat and matched performance on the same clips:

1. Old parameters, flat performance.
2. Old parameters, matched performance.
3. Newly fitted parameters, flat performance.
4. Newly fitted parameters, matched performance.

The primary objective retains the original reference-only harmonic windows, FFT support, full-domain complementary energy and weights: RMS harmonic-share Hellinger distance on a 0–100 scale, lower better. This is neither percent physical inaccuracy nor a perceptual score. Matching moves energy between FFT cells, so raw historical scores are not silently reinterpreted; the four conditions are rendered and scored under one frozen protocol.

An additional trajectory-mask sensitivity diagnostic uses the accepted reference F0 range over the sustained interval. Its masks are reference-only and shared across candidates; unsupported/overlapping harmonic windows become complementary energy. It is unavailable for pitch fallbacks and cannot select models or replace the primary objective. Its reported median per-clip score is not the weighted RMS aggregate used by the primary objective.

## Residual diagnostics

All 771 observations receive baseline-flat, baseline-matched and relevant old/new matched diagnostics. TinySOL representative diagnostics use independent dynamic layers; Iowa uses its source-only coupling fit. Every selected arm still receives primary scores, fine-spectrum scores and trajectory-mask sensitivity.

Detailed reports retain reference-energy percentile bands, full-domain excess energy, narrow sustained FFT spectra, absolute bands, persistent harmonic deficits, attack versus interior errors, shared attack/decay and energy diagnostics, amplitude/pitch reconstruction error, and implemented-body subtraction. Body subtraction is a diagnostic of the current graph, not a test of every possible body resonance.

Summaries separate family, library, training/nontraining role, digital-retuning status and full pitch tracking versus amplitude-only fallback. Dynamic contrasts use exact unprocessed nontraining pp/mf/ff triplets; a fully tracked triplet requires all three notes to pass. Correlated takes are not independent specimens. Missing bands and weak/unresolved partials remain explicit.

Original fixed-mask reference-versus-reference Iowa/TinySOL evidence remains unchanged: neither reference recording changed. No new cross-corpus variability claim is made using trajectory-derived masks.

## Auditions and evidence

Auditions retain the parent experiment's low/middle/high groups. Each track plays reference, baseline with movement, old independent layers with movement, then refitted independent layers with movement; each group plays pp/mf/ff. Sustained RMS matching applies one scalar per full clip followed by common headroom. Reference observations last one second; native clips retain an additional half-second release. Each track records pitch fallback status.

The analysis verifies historical flat-baseline spectral parity, model-independent resolved performance controls, full-domain sensitivity-mask partitioning, and exact native 137-frame studio export/JSON replay on middle-register audition models. Source and artifact audits prevent drift. Preserve corpus licensing statements and do not redistribute raw recordings without their applicable permissions.

## Completed rerun findings

`build/bowed-performance-matched-v1` completed 9,027 fitting renders and 7,280 corpus-analysis renders, plus audition/replay checks. The full suite passed 800 tests with four skips. Native baseline, resolved-control identity, body-stem sum, block replay, JSON replay and artifact audits passed. The maximum normalized native audition endpoint was about 1.32e-9 amplitude. No production instrument was replaced.

### Performance matching supplies the largest improvement

On the expanded unprocessed TinySOL nontraining population (91 violin, 94 viola, 98 cello clips), independent-layer scores were:

- Violin: old-flat 43.3659, old-matched 34.6841, refit-flat 43.761, refit-matched 34.735.
- Viola: old-flat 39.1947, old-matched 28.6984, refit-flat 40.376, refit-matched 29.218.
- Cello: old-flat 38.7712, old-matched 31.7796, refit-flat 38.708, refit-matched 30.988.

Matching alone reduces distance by approximately 8.7, 10.5 and 7.0 points. Refit benefits are much smaller: negligible/slightly adverse for violin, adverse for viola, favorable for cello. These are spectral distances, not percentages of physical or perceptual accuracy.

The exact original 234-clip layer cohort was also checked (75/75/84 clips). Its old-flat scores exactly reproduce the previous study. Old-flat → old-matched → refit-matched is 43.2057 → 34.8331 → 34.6935 for violin, 38.9824 → 29.0560 → 29.6358 for viola and 38.4574 → 31.8482 → 31.0638 for cello. Violin's tiny refit effect changes sign between cohorts; it is not a robust improvement. The expanded cohort adds 49 unprocessed nontraining clips that lack complete dynamic triplets. Both old and new models use identical rows within each comparison.

Benefits are concentrated among successfully pitch-tracked clips. Expanded-cohort old-flat → old-matched scores are 42.941 → 33.133 for violin, 39.342 → 28.099 for viola and 37.364 → 26.361 for cello in the tracked strata. Fallback strata change much less: 42.961 → 42.090, 35.161 → 34.538 and 40.464 → 40.008. Because tracking quality selects different populations and both controls change together, this association does not independently attribute the entire gain to pitch.

Iowa gains are smaller and source-dependent. Its existing source-only selections retain their parameters; matched scores change from 40.769 to 36.117 for violin, 31.466 to 30.617 for viola, and 27.077 to 27.012 for the previously selected cello coupling variant. The raw reference-versus-reference variability evidence remains unchanged.

### Residual model problems remain

The original baseline source law still produces deep harmonic deficits after matching. With resolved windows and reference harmonic energy at least 0.1%, violin H8 median deficits are approximately -16.4 dB on Iowa (20 qualifying clips) and -17.3 dB on TinySOL (58). Viola H8 remains about -34.0 dB (19) and -36.2 dB (46); cello H9 remains about -17.36 dB (19) and -17.35 dB (55). All these qualifying baseline observations remain more than 3 dB deficient. These statements concern the original baseline; coupling/layer candidates can reduce the deficits and must not be conflated with it.

Matching improves attack and interior comparisons, but attack errors generally remain larger. Implemented-body subtraction has small median effects in these strata; per-record effects are retained and this does not rule out important body resonances or a missing alternative body response.

### Dynamic contrast is still a distinct target

On the 78 complete unprocessed nontraining triplets, old-matched → refit-matched independent-layer median absolute ff-minus-pp upper-energy contrast errors are violin 5.933 → 7.027 points (worse), viola 6.873 → 5.802 (better), cello 5.320 → 4.272 (better). Refitted median contrast still overshoots the reference: approximately 15.90 versus 8.93, 12.79 versus 7.72 and 8.63 versus 7.30 percentage points. This reinforces the distinction between matching total spectral shape and matching dynamic contrast.

The old conclusion that pp and mf necessarily share one rolloff is not stable: matched fits choose lower mf rolloff with higher damping. Several near-best grid candidates remain available, so these coefficients do not establish a unique physical law. Source-grid coupling selections remain unchanged; violin's selected dynamic slope rises from 0.5 to 1.0 but slightly worsens its nontraining global score. Viola/cello source-grid dynamic selections remain unchanged.

### Evidence and next baseline

Use performance-matched analysis as the comparison baseline. Retain older violin/viola experimental candidates; the refitted cello is a candidate for further listening. These preferences are development-informed, not fresh validation or automatic promotion. Pressure-dependent timbre and localized source-law defects remain distinct next hypotheses; no additional fit was run after evaluation.

`summary.json` contains all score, quality, processing and role strata; `analysis/` retains per-record percentile-band, harmonic, body, attack/decay and movement evidence. `models/` contains flattened fitted snapshots. `performance-factorial.png` displays the expanded-cohort comparison. `auditions/` contains all nine preselected reference/baseline/old/refit matched tracks.

Supplemental population and exact-original-cohort audits are sealed in `build/bowed-performance-matched-review-v1`. They verify 231 selection clips, 436 evaluation clips and 104 descriptive-only training clips. The 590 trajectory sensitivity partitions retain 4–16 harmonic windows each, with no all-complement case; their reference ranges cover 0.2–0.9 seconds, conservatively encompassing the FFT union of 0.2–0.882667 seconds. Interpret sensitivity scores only within a common partition, not against a different partition's absolute score.
