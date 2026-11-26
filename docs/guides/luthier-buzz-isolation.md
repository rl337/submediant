# Violin buzz and contact-static isolation

This report-only Luthier study separates pitched excitation, body response and
contact noise without changing accepted instruments or fitting another body.
It investigates the shared buzz in synthesized examples and the additional
static reported in the rejected coupled-cavity candidate.

```sh
python3 scripts/instrument_study.py luthier buzz-isolation --help
python3 scripts/instrument_study.py luthier buzz-isolation register build/luthier-hollow-body-v1 build/luthier-buzz-isolation-new
python3 scripts/instrument_study.py luthier buzz-isolation run build/luthier-buzz-isolation-new
python3 scripts/instrument_study.py luthier buzz-isolation audit build/luthier-buzz-isolation-new
```

Use new output directories. `calibrate` and `evaluate` are separately available.
Completed results: `build/luthier-buzz-isolation-v2`.

## What was isolated

The current comparison branch still uses `BowContactNoise`: seeded Gaussian
noise, bandpassed at 650–7300 Hz, multiplied by performance envelopes, an onset
boost and frozen contact tags. The later pulse-copy texture experiments were not
incorporated into these particular candidates. This is a concrete implementation
fact, not evidence that all audible buzz is Gaussian noise.

The pitched source is a deterministic harmonic stack with bow-position/contact-
width weights. Its inherited continuous renderer has an anti-alias taper; that
does not prove every modulation product is alias-free or explain its timbre.

The six comparison arms are pitched-only, baseline body without contact,
baseline full, coupled without contact, coupled full and coupled with contact
rebalanced. The coupled model remains the previously rejected experimental
candidate. Timing, pitch movement, amplitude movement, contact tags, source and
body parameters stay frozen. There is no new tone fit or winner selection.

Native captures establish `tonal = pitched + body` and `full = tonal + contact`.
Pitched and contact stems are exactly identical between baseline and coupled
models. Native contact-muted definitions verify the cached tonal signal. The
rebalanced definition is also replayed through the studio at 137-frame blocks.

## Training-only contact balance

Equal-note training mean powers are 0.000221158 for baseline tonal,
0.0000751000 for coupled tonal and 0.000000181701 for contact. Thus the coupled
model has about **2.945 times** the contact/tonal power ratio before rebalancing.
Overall playback gain does not change that ratio.

The ideal contact amplitude multiplier is sqrt(coupled tonal / baseline tonal),
or **0.582732**. The native bite parameter has a 0.001 grid: 0.018 becomes
**0.010**, giving an actual multiplier of **0.555556**. That reduces contact
amplitude by about 44% and contact power by about 69%.

The training contact/tonal power ratio changes from baseline 0.000821588 to
rebalanced 0.000746744. This is approximate restoration after native quantization,
not exact ratio preservation or perceptual noise calibration. Separately measured
stem powers are not fractions of coherent mixed energy.

## Listening files

All excerpts use the first six continuous seconds by position, containing both
fitting and evaluation notes. They are listening diagnostics, not fresh validation.

- `fixed-baseline-toggle.wav`: reference → baseline full → contact muted, with
  the same baseline gain on both generated versions.
- `fixed-coupled-toggle.wav`: reference → coupled full → rebalanced → muted,
  using the baseline gain throughout the generated versions.
- `original-coupled-level-coupled-toggle.wav`: same coupled sequence at the gain
  used in the previous coupled audition, held fixed across the three variants.
  This exposes the originally reported static without individually normalizing
  the muted or rebalanced versions.
- `rms-matched-source-isolation.wav`: reference → pitched only → baseline body
  without contact → baseline full. Individual RMS matching is supplementary,
  useful for comparing source timbre but not the primary noise-toggle evidence.

Contact-only files retain the actual baseline mix contribution. They are never
amplified to reference RMS. Full phrase FLOAT WAVs, gains, headroom and orders are
stored alongside the snippets.

## Spectral findings and limits

Ten disjoint, previously examined evaluation notes provide 2.463 seconds of
unique supported interior observation. Each entire 2048-sample Hann window lies
after the first 60 ms and before the last 40 ms; hops are 240 samples. Reference
F0 must bracket the window with no invalid gaps. Each harmonic mask spans the
window's minimum and maximum F0 times the harmonic number, plus two FFT bins on
each side. Union masks prevent double-counting; high-harmonic-region power
excludes overlap with H1–H5. The denominator is total full-band power.

Masks cover roughly 12–32% of FFT bins by note, with no overlapping harmonic bins
in this run. Broad masks could hide off-harmonic energy in other material, so
coverage and overlap remain explicit. Current tooling requires finite 50–2000 Hz
F0; the audit verifies that the retained archived windows satisfy this guard
(observed range 257.802–668.970 Hz).

The reference has **4.43%** power in the unambiguously high-harmonic region,
versus **1.70%** in the baseline full model and **1.76%** in pitched-only playback.
This does not support a simple excessive-upper-harmonic-energy explanation for
the shared buzz. It does not establish that the source sounds natural.

Full-band off-harmonic fractions are **9.75%** in the reference, **0.114%** in
baseline full and **0.063%** with baseline contact muted. These quantities are
not measured bow-noise fractions: recording contamination, pitch mismatch,
modulation and spectral leakage can contribute. Absolute/reference-relative
off-harmonic powers and the separate 650–7300 Hz band are also reported.

In that contact band, the off-harmonic fraction changes from **0.646%** for coupled
full to **0.241%** when rebalanced and **0.059%** when muted. This isolates a real
contribution of the known contact branch. Listening is still needed to establish
whether that contribution is the perceived static.

Aggregate errors barely move when contact is removed. Baseline percentile error
is 46.2613% full and 46.3161% muted; normalized shape distance is 30.6812 and
30.7107. Coupled shape distance changes from 31.4695 to 31.4522 when rebalanced.
Those small differences do not resolve the audible defect, so aggregate error
must not overrule the component listening comparison.

`contact-balance.png` shows the known synthetic contact/tonal ratio through the
listening excerpt. The relative contact peaks occur around note attacks, where
the noise envelope contains its programmed onset boost. Quiet display windows
are gaps, not zero noise. This plot does not estimate noise in the real recording.

## Validation and provenance

The initial analysis (`v1`) is preserved. `v2` corrects harmonic-mask bounds to
include both interpolated window endpoints. Contact calibration is byte-identical;
synthesis was unchanged. A regression test covers descending edge extrema.
After completion, finite/minimum/maximum F0 guards were hardened for future
corpora; auditing confirms every retained window in `v2` satisfies them.

All 29 Luthier tests passed, including clean/noisy harmonic fixtures, level
invariance, equal-note calibration, short/invalid F0 and endpoint coverage.
Native muted/rebalanced reconstruction and exact rebalanced block replay passed.
No DSP implementation, accepted instrument, corpus or hierarchy was changed.

Input hashes, source archives, inherited licensing and uncertainties remain in
the protocol. The recording is previously examined URMP material; physical
dimensions, room, microphone and bow conditions are not identified. The next
decision depends on whether buzz persists in pitched-only/contact-muted listening,
separately from whether the static responds to contact removal.
