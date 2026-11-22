# Comparing spectral balance at matched registers

Compare the same candidate notes in two recordings, separating the early note
from its sustained body. This controls register and sample selection more closely
than whole-composition energy totals. It is an exploratory recording comparison,
not identification of a physical instrument or an automatic tuning target.

## Select and validate pairs before measuring differences

1. Use an authored or editorial note map only to propose corresponding intervals
   and pitches. Record its provenance and uncertainty. Start with notes lasting
   at least 400 ms and reject overlapping mapped notes.
2. Check sustained pitch in each source over a broad plausible range. Inspect
   competing octave/subharmonic candidates; a search restricted to the expected
   semitone is not independent validation. Record periodicity, pitch stability,
   and all exclusion reasons. Periodicity in a mix does not establish the
   identity of the instrument producing it.
3. Inspect spectrograms and pitch-conditioned energy around the proposed
   boundaries independently in each source. Record any onset adjustments and
   their rationale. Do not equate the nearest rise in mixture energy with a
   cello onset. Exclude uncertain pairs from the primary result. Report broad
   candidate results separately as a sensitivity check.
4. Freeze the accepted pair list before comparing spectral-share differences.
   The same note pairs must enter both phases and both recordings. Report their
   pitches, durations, locations, count, and exclusions. Repeated phrases from
   one recording are not independent performances or untouched test data.

## Measure early note and sustain

Use the same [eleven-band protocol](../requirements/spectral-analysis.md) in both
sources: 24 kHz PCM, centered 2,048-sample Hann windows and a 240-sample hop.
Keep every FFT window fully inside its independently checked note interval.

- **Early note:** window centers 45–125 ms after onset. Full windows span roughly
  2–168 ms, so this describes the attack region and developing tone rather than
  an isolated transient or the instant of bow contact.
- **Sustain:** centers from max(180 ms, 30% of duration) to 70% of duration.
- Require at least two usable windows per phase in both sources. Establish pitch
  identity from sustain; noisy attacks need not have stable pitch. Mark quiet
  phases unavailable rather than assigning fabricated percentages.

Within each note and phase, sum the eleven raw band powers and normalize once.
Then average those distributions with equal weight per paired note. This is an
**equal-note comparison**, deliberately different from the energy-weighted
whole-composition summary. It prevents long or loud passages dominating the
comparison. Preserve the composition-weighted summary as a separate diagnostic.

Report reference and rendition shares, paired differences in percentage points,
and each source's early-to-sustain change. Their difference shows whether the
spectral discrepancy persists or develops during a note. Include individual
pairs and pitch-stratified sensitivity results; single-note strata are descriptive
only. If uncertainty intervals are needed, resample whole phrase groups rather
than treating overlapping windows as independent observations.

## Interpretation and reproducibility

A sustained excess in a frequency band after pitch matching is evidence of a
spectral-balance difference in those selected recording passages. It does not
by itself identify body resonance, harmonic excitation, bow noise, microphone
response, accompaniment, or mastering as the cause. High-frequency energy is not
synonymous with bow noise. Narrow-bin harmonic ratios are especially vulnerable
to leakage, vibrato and other instruments; leave them out of the first pass.

Save source hashes, the original map hash, analysis options, exact accepted
intervals/onset corrections, pitch diagnostics, rejection reasons, raw powers,
per-note shares, aggregation policy, sensitivity checks, commands and tool
versions. Keep recording-specific scripts, maps and results in ignored `build/`
storage. The reusable method and synthetic verification need no named recording.
Do not adjust synthesis until this comparison and its limitations are reviewed.


### Avoid cancellation when comparing note phases

Similar mean early-note and sustain distributions do not establish that spectral
balance stays constant within notes. Opposing changes in different notes can
cancel in the signed mean. Inspect each selected note's full eleven-band timeline
and paired phase changes. Show both the mean signed change and typical absolute
per-note movement, preserving the same frozen selection. If using total variation
(half the sum of absolute share differences), distinguish the mean of individual
note distances from the distance between the mean distributions. Neither measure
isolates instrument motion from other sounds in a mixed recording.
