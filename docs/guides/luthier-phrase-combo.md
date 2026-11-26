# Expressive violin reference versus combined harmonics

This audition extends the harmonic balance/movement experiment to the previously selected URMP Spring violin excerpt: 22.080 seconds and 70 notes. The player contains exactly two versions, reference and generated sound with both corrections. A sequential reference-then-combined WAV is also available.

```sh
python3 scripts/instrument_study.py luthier phrase-combo register build/urmp-expression-v2 build/luthier-violin-candidates-v1/candidates/iowa build/luthier-phrase-combo-v1
python3 scripts/instrument_study.py luthier phrase-combo run build/luthier-phrase-combo-v1
python3 scripts/instrument_study.py luthier phrase-combo audit build/luthier-phrase-combo-v1
```

Use a new directory for each run. Registration pins the expression controls, reference, annotation protocol, exported candidate and kernel, and archives code. The Iowa-derived physical candidate is selected before listening. Its pitched source is rendered continuously from time zero through the excerpt plus four seconds, using the frozen reference-derived pitch bends and amplitude curves. All 70 pitch curves are qualified as tracked. The exported physical body kernel supplies four receivers; fixed excerpt boundaries are applied after convolution. Native source output must match independent 137-frame processing exactly.

This is a new phrase baseline using the same exported physical candidate. It does not splice the earlier one-second, note-specific balance FIRs into the phrase. Baseline audio and all four receiver arrays remain available as diagnostic files, not extra players.

One continuous STFT/inverse pair applies the correction. The shared `HarmonicCombo.gain_field` retains the previous static/motion equations, reliable-cell normalization and ±24 dB bounds. Each note owns only windows fully inside its annotation; at least eight energy-qualified windows are required. Unsupported notes bypass both corrections. Eligible frame centers have a 25 ms gain taper. Gains are log values: zero is unity. Harmonic control values never interpolate across note ownership boundaries. A single whole-phrase scalar preserves four-receiver energy after reconstruction.

The first run supports both corrections for 61 of 70 notes; nine short notes bypass them. All 61 supported notes have nonzero edge-gate support. Neutral reconstruction maximum error is about 8.3e-17. Rest differences before global energy scaling are about 6.9e-18; global compensation is 1.02534 and therefore uniformly scales remaining baseline rest/tail energy. Continuous source block replay and repeated correction are exact. The full-prefix final 10 ms peak is about 4.2e-17.

Playback applies one constant active-RMS model gain (about 0.61131), common headroom based on a four-times-oversampled peak estimate, and identical 10 ms excerpt-edge fades. No limiter or per-note playback normalization is used. Whole-phrase reference-percentile diagnostics retain baseline and combined raw levels with one common analysis scale. These are cross-pitch descriptive distributions, not an isolated instrument-timbre score.

Spectral correction changes the local envelope despite global energy conservation: the first run has approximately 0.35 dB RMS envelope drift and 2.51 dB maximum local drift. This remains a listening confound. The short-note bypass and fully contained windows leave attacks less corrected than sustained interiors. Eight windows is an exploratory support rule, not proof of a stable physical estimate.

The reference supplies harmonic-amplitude targets; no recorded waveform or phase is mixed into the generated sound. This is same-reference reconstruction, not generalization or a promoted instrument. Actual bow pressure, direction, fingering, recording chain, body measurements and accuracy above 3.6 kHz remain unresolved. URMP attribution and pinned CC0 metadata are inherited from the source protocol; local archive authenticity remains unverified.
