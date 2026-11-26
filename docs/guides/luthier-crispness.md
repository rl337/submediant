# Violin crispness diagnostics

This diagnostic follows the spectral-balance experiment: the listener described its result as closer, but muffled relative to the recordings. It tests broad sustained brightness separately from onset detail. It does not change accepted instruments or identify a physical cause.

## Reproduce

```sh
python3 scripts/instrument_study.py luthier crispness register build/luthier-spectral-balance-v1 build/luthier-crispness-v1
python3 scripts/instrument_study.py luthier crispness run build/luthier-crispness-v1
python3 scripts/instrument_study.py luthier crispness audit build/luthier-crispness-v1
```

Use a new output directory for a new experiment. Registration pins inputs and archives implementation source. Training selects coefficients separately for Iowa and TinySOL using the same algorithm, then freezes them before evaluation. Previously inspected evaluation recordings are not fresh validation.

The baseline is the preceding balance-corrected candidate; the original candidate remains a control. Geometry, performance matching, body response and recording gain remain frozen. Shelf candidates use pole corners 1500, 2500 and 4000 Hz with boosts 3, 6, 9 and 12 dB, plus an exact null. Attack candidates add a 2500 Hz high-pass copy through a smooth sin-squared gate, varying duration 20–120 ms and amount 0.5–2, plus null. Independent selections are also combined without further fitting.

One scalar preserves baseline energy across all four receivers. Uncompensated results, broadband onset accents, flat-performance controls and zero-state filter controls remain available. Steady filter initialization assumes constant first-sample prehistory; it cannot reconstruct a missing attack. Inherited acoustic onset alignment may truncate attacks.

## Measurement and findings

The objective equally weights attack and sustained spectral shape over the full DC–Nyquist range. Attack uses eight complete 1024-sample Hann windows, individually scored and weighted by reference energy. Sustain uses the inherited 8192-sample Hann analysis. Channel powers are averaged for stereo references, avoiding phase cancellation. Reported distances are 100 times the square root of aggregated squared Hellinger losses. Reference-percentile diagnostics and the previous harmonic score are retained; attack-energy timing is reported separately.

Both sources selected **zero shelf boost** and a **20 ms attack accent with amount 2**. Evaluation distance changed from 41.1355 to 41.1203 for Iowa and from 46.2018 to 46.1903 for TinySOL. These improvements below 0.02 points are too small to call a meaningful fix. Best nonzero shelf challengers (4000 Hz, +3 dB) worsened the new objective for both sources. TinySOL's old harmonic metric improved with that shelf, illustrating a metric tradeoff rather than universal improvement.

This result does not explain the missing crispness. It limits the tested broad-shelf and simple onset-accent hypotheses; targeted upper-partial structure or time-varying excitation remain hypotheses. No candidate was promoted. Corpus licensing and unknown recording/instrument geometry remain inherited limitations.

## Listening and artifacts

`build/luthier-crispness-v1/report.html` contains numerical results, percentile plots and three-note comparisons. Each comparison orders reference, balanced baseline, nonzero shelf challenger, attack challenger and combined challengers. Both original-level and playback-only RMS-matched versions are supplied; playback gains never affect fitting.

`scripts/luthier_crispness_listening.py` produces a separately sealed supplementary report from the completed study. Run it as a module with the project interpreter and `PYTHONPATH=src`, passing the study directory and a new output directory. The first predeclared audition note supplies two RMS-matched ladders per source: reference/baseline/+3/+6/+9/+12 dB at a fixed 2500 Hz shelf pole, and reference/baseline/20/40/80/120 ms attack duration at amount 2. Playback factors and provenance are recorded. This is listening material, not a second selection pass.

Validation: study audit passed; the full suite ran 887 tests successfully with 4 skips. Focused tests cover exact nulls, filter stability and response, gate support, energy conservation, stereo power handling, window-sensitive scoring and invalid inputs.
