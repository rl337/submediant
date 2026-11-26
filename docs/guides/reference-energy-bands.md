# Reference-energy bands

Paired timbre reports now include `staticEnergy`: a reference-derived energy
percentile view. Eleven target bands are fitted from the reference mean power
spectrum. Boundaries snap to actual FFT cells; duplicate boundaries and bands
narrower than two bins merge. Full DC–Nyquist coverage preserves excess energy
outside the reference's strong frequencies. Actual bands need not contain equal
energy after snapping/merging. The minimum width is not statistical independence.

`ReferenceBandAnalyzer` is injected by `ReferenceBandConfig` and inherited by
`TimbreAnalysisConfig`. Existing absolute eleven-band analysis and optimizer
objectives are unchanged. Static comparison preserves absolute power ratios,
within-band mean-power-spectrum magnitude discrepancy and current shares.
Neither matching shares nor matching mean spectra proves temporal agreement.

Schemas serialize source identity, observation, protocol, requested and achieved
quantiles, resolved bin edges and unresolved targets. Pass `reference_band_schema`
to `InstrumentTimbreAnalyzer.compare` / `compare_steady` to use a frozen recording
schema on snippets. Reports distinguish the schema's origin from the observations
currently compared. Different FFT/framing protocols require separate schemas.
Silent references cannot define quantiles; silent predictions remain valid.

## Reproduce the bowed recording analysis

```sh
python3 scripts/instrument_study.py reference-bands run build/frequency-residual-v1 build/reference-energy-bands-v1
python3 scripts/instrument_study.py reference-bands audit build/reference-energy-bands-v1
python3 scripts/instrument_study.py reference-bands summary build/reference-energy-bands-v1
python3 scripts/instrument_study.py reference-bands bridge build/reference-energy-bands-v1 build/reference-energy-bands-bridge-v1.json
```

Use a new output directory for each run. This study reads the audited prior
reference/original/selected common-gain PCM24 auditions, pins those files and the
source snapshot, and does not rerender or fit instruments. PCM quantization differs
from earlier native-double measurements. The original is the frozen pre-grid model;
selected is the stronger pulse-copy candidate selected by the earlier objective.
These previously examined, expression-conditioned phrases are not new validation.

The study's STFT uses a periodic Hann, 2048 frames, 256-frame hop, no demeaning,
zero-padded boundaries and one-sided energy weights at 24 kHz. It fits a schema
under that exact protocol and measures full-domain framewise magnitude discrepancy.
This differs from the shared static analyzer's symmetric Hann/de-meaning protocol
and the previous frequency-residual study's 80–10000 Hz scoring range. Scores from
these protocols are not interchangeable.

Bands are ranked by the selected candidate's framewise discrepancy divided by
reference energy. Bands below 1% reference energy are ranked last and receive no
unstable within-band percentage, but retain their full-reference-normalized excess
and missing error. The same order applies to both candidates. Every removal reports
remaining reference energy, original squared discrepancy, missing/excess components
and remaining normalized error; the unfiltered score always remains visible.

Auditions `drop-0/1/3-comparison.wav` play reference, original, selected, separated
by half-second gaps. Identical hard-bin masks and common headroom apply throughout.
Hard masking can ring; inverse-STFT waveform energy is not exactly the spectral
accounting quantity. These are diagnostic filtered performances, not isolated
physical model errors. Removal does not modify synthesis, training or saved inputs.

## First observed results

`build/reference-energy-bands-v1` resolves 9 violin, 8 viola and 6 cello bands.
Removing the three relatively best-matched bands leaves:

- Violin: 62.1% reference energy and 88.0% squared discrepancy.
- Viola: 64.5% reference energy and 95.8% squared discrepancy.
- Cello: 28.0% reference energy and 77.4% squared discrepancy.

The selected violin above roughly 2 kHz has nearly equal reference/model shares
(9.2%/9.3%), yet contributes 18.0% of total discrepancy. Its distribution in time
and/or within that broad band still differs. Equal band shares do not clear a band.
The viola's outer bands below 205 Hz and above 404 Hz contain 18.5% of reference
energy but 77.0% of discrepancy. The cello above 486 Hz contains 9.9% reference
energy but 46.6% of discrepancy, dominated by excess rather than missing magnitude.

Full-domain framewise NRMSE increases from original to selected: violin
50.40% to 54.24%, viola 68.28% to 69.93%, cello 56.83% to 58.41%. These fixed-gain
numbers do not establish perceptual quality or a unique physical explanation.
Pitch, expression, level, body response and recording chain remain confounded.
The next useful diagnostic is subdivision of the broad high-error tails, retaining
this frozen primary view and its accounting, followed by controlled source/body
contrasts. More pulse intensity alone is not supported by this metric.


The bridge check re-scores the pinned PCM inputs with the previous 80–10000 Hz
bandwidth. All six comparisons reproduce the native-double results within
0.00000043 percentage points, confirming that the primary score shift comes from
full-domain inclusion, not a meaningful PCM or gain change. It verifies mono
24 kHz PCM24, equal supports and originating common-gain provenance explicitly.

For cross-recording persistence, annotation-edge comparisons and matched
Iowa–TinySOL variability, see [bowed resonance diagnostics](bowed-resonance-diagnostics.md).
