# Paired frequency filtering and spectral-difference auditions

Filter reference and generated performances identically to find where discrepancy
is concentrated. This diagnostic changes neither instruments nor fitting losses.
It compares the original model and the frozen pulse-grid selection independently
for violin, viola and cello, using their existing source-time alignment and gains.

```
python3 scripts/instrument_study.py frequency-residual run build/bowed-pulse-grid-v1 build/frequency-residual-v1
python3 scripts/instrument_study.py frequency-residual audit build/frequency-residual-v1
```

Use a new directory for each run. The protocol pins completed parent artifacts,
source ZIP, source hashes, settings, masks and interpretation limits. Outputs
include per-family reports, fixed-cutoff curves, missing/excess spectrograms,
paired sweep auditions and isolated spectral-difference auditions. Existing
completed experiments remain immutable.

## Measurement

A centered 2048-frame Hann STFT at24kHz uses256-frame hops. Excerpt boundaries are
zero padded for analysis/reconstruction. Both waveforms share the same length and
mask. The analysis bandwidth is80–10000Hz. Positive-frequency power weights are2,
with DC/Nyquist weights1. The magnitude metric ignores phase; it remains sensitive
to pitch, timing, expression, amplitude and recording differences.

For reference R, model M, fixed support weights w and frequency mask H:

- Original squared discrepancy: `E0 = sum(w * (abs(R)-abs(M))²)`.
- Filtered squared discrepancy: `Ef = sum(w * H² * (abs(R)-abs(M))²)`.
- Original/filtered reference energy: `S0 = sum(w*abs(R)²)`, `Sf = sum(w*H²*abs(R)²)`.
- Reference retained: `Sf/S0`.
- Discrepancy retained: `Ef/E0` (unavailable if original discrepancy is zero).
- Retained-signal magnitude RMSE: `100*sqrt(Ef/Sf)`.
- Full-reference magnitude RMSE: `100*sqrt(Ef/S0)`.

The normalized percentage is not a fraction of wrong notes, a perceptual accuracy
score or the prior compound texture objective. It can exceed100%. Removing a good
region can increase normalized error while reducing absolute discrepancy. Reports
therefore retain both denominators and the retained reference fraction. Below1%
reference energy retained, the retained-signal ratio is withheld; absolute and
model-excess discrepancy remain visible.

The primary scope is the full phrase, with equal frame weights normalized once to
its reference spectral energy. The secondary scope includes only full windows
inside single notes. Each eligible note contributes equal original-reference energy:
its frame weight is the reciprocal of its summed reference energy, divided by the
eligible-note count. Weights stay fixed across filters and both models. Overlapping
windows are not independent observations; unique support and omissions are explicit.

Low/high masks use cosine/sine transitions over1/6 octave, so their squared gains
sum to1. Band-pass masks multiply the corresponding high/low masks. Band removal
uses `sqrt(1-bandpass²)`, preserving the same power-complement identity. Each run
checks that retained reference energy and squared discrepancy sum to the original
for every pair. These are offline STFT analysis filters, not causal body filters.

## Listening

The moving cutoff goes logarithmically from10kHz to100Hz over the same performance.
Reference and selected model receive the identical schedule and play sequentially.
Moving sweeps are listening aids: different musical moments occur at different
cutoffs. Fixed-cutoff metrics apply each cutoff to the entire phrase separately.

The1.9–3.4kHz band-pass and complementary removal comparisons play reference,
original model, then selected pulse model. Individual files are retained.
All primary files use inherited levels plus one common peak-headroom gain, with no
per-band or per-arm normalization.

The missing audition is `max(abs(R)-abs(M),0)` with reference phase. The excess
audition reverses the difference and uses model phase. Their squared magnitudes
partition discrepancy before synthesis. Inverse STFT produces an audible
approximation: modified magnitude arrays need not be consistent with any waveform.
Reanalysis need not recover the requested magnitudes, and adding the auditions
to the model cannot reconstruct the reference. These are spectral-difference
sounds, not isolated physical errors or identified instrument layers.

`residual-comparison.wav` plays selected-model missing then excess at the common
primary gain. `residual-boosted-comparison.wav` provides a separately recorded boost
of at most4×, limited by headroom; its actual gain is in the report. Raw float
residual files remain at inherited levels.

## First run

Whole-phrase normalized magnitude error, original→selected pulse:

- Violin47.19%→51.45%.
- Viola65.87%→67.85%.
- Cello55.76%→57.50%.

The strong pulse improves the previous broad-band compound objective but worsens
this finer magnitude comparison. These measures have different resolution,
aggregation and support; neither alone establishes perceptual or physical success.
For violin, missing squared discrepancy decreases from .09476 to .08343 while
excess increases from .12794 to .18132 (full-reference energy normalized to1).

In the selected violin's full phrase, the1.9–3.4kHz band contains11.39% of reference
energy and18.39% of discrepancy. Retaining only it gives65.37% normalized error;
removing it gives49.38%, versus51.45% unfiltered. It is disproportionately mismatched
but does not explain the entire discrepancy. The earlier28.79% band-energy figure
used18 selected sustained notes with note-balanced weighting and a slightly
different band/window definition; it is not the same whole-phrase statistic.

The note-contained scope includes all70 violin notes with19.03 unique seconds and
1294 overlapping windows. Its original→selected error is44.53%→47.75%. Separate
per-family support is retained for viola and cello.

Tests cover STFT reconstruction, polarity-insensitive magnitude equality,
missing-partial localization, complementary energy/error accounting, low-reference
model-only excess, level scaling, deterministic replay, silent/short rejection,
note support and actual Config substitution. No synthesis behavior changes.

## Level sensitivity and completion

The separate `scripts/frequency_residual_level_check.py run SOURCE NEW-OUTPUT`
command applies one waveform-RMS matching gain per model over the whole excerpt,
then holds it fixed for every filter and residual. It preserves the primary
fixed-gain artifacts, verifies their metrics before normalization, and records
all gains and supplementary residuals. This is not a physical-model refit.

For `build/frequency-residual-level-v1`, whole-phrase original/selected scores after
this single-gain check are violin47.335/48.773%, viola66.228/66.081%, and
cello55.808/56.139%. The selected gains are .93015/.95829/.96041 respectively;
original gains are1.00525/1.00979/1.00171. Added level explains part of the raw
increase. Violin still has higher fine-magnitude discrepancy after matching;
viola is nearly tied and slightly lower with the pulse under this normalization.
Do not generalize a single raw-metric ranking into universal model quality.

In the selected violin, the complementary cutoff at1kHz retains71.41% reference
energy and45.03% discrepancy below the cutoff, versus28.59% reference energy and
54.97% discrepancy above it. Normalized errors are40.86% below and71.35% above,
compared with51.45% over the full analysis band. These are smooth-transition
STFT-weighted analysis-band measurements, not unqualified raw-waveform energies.

Near-silent individual notes are excluded before inverse-energy weighting, using
an explicit1e-10 fraction of total reference spectral energy plus an absolute
1e-18 floor. Optional boosted auditions were checked after gain application for
finite output and peak at most .9, including the prior exported PCM. Full suite:
764 tests passed, four skipped. The seven focused analyzer tests passed, both
studies completed, and primary artifacts passed their audit. Existing synthesis
and optimizer behavior remain unchanged.
