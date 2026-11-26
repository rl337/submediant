# Reduced violin body-response experiment

Luthier can compare the existing violin response, an optimized body-strength
control, and a bounded richer acoustic response with identical frozen performance
controls. This is an experimental unparented response, not an accepted instrument
or an identified mechanical model. Production defaults are unchanged.

## Commands

```sh
python3 scripts/instrument_study.py luthier body-response --help
python3 scripts/instrument_study.py luthier body-response register build/bowed-texture-v1 build/luthier-body-response-new
python3 scripts/instrument_study.py luthier body-response run build/luthier-body-response-new
python3 scripts/instrument_study.py luthier body-response audit build/luthier-body-response-new
python3 scripts/instrument_study.py luthier body-response-report build/luthier-body-response-new build/luthier-body-response-report-new
python3 scripts/instrument_study.py luthier body-response probe build/luthier-body-response-new/rich-candidate.json build/luthier-body-response-probe-new
```

Use new output directories. `fit` and `evaluate` are separately available;
`run` performs both and audits completion. Source/input hashes, controls, splits,
bounded search and selection policy are registered before fitting. Completed
studies audit their archived implementation, even after current tooling evolves.
The standalone `probe` loads the candidate without a corpus or optimizer and
demonstrates stationary and vibrato input through its response. It does not claim
to recover the original violin.

## Physical interpretation and implementation

The maker research motivates instrument-specific fixed-frequency responses whose
harmonic amplitudes change as pitch moves through them. See
[Schleske on vibrato](https://www.schleske.de/en/research/handbook-violinacoustics/vibrato-of-the-musician.html),
[Curtin on bridge tuning](https://josephcurtinstudios.com/wp-content/uploads/2017/06/bridge_tuning.pdf),
and [Woodhouse on coupled bridge response](https://euphonics.org/wp-content/uploads/2022/03/BridgeHill.pdf).
These are motivation, not numerical specifications for this recording.

The native graph feeds the pitched string stem into the body. Contact noise has
its own unchanged direct path. `ReducedBowedBody` preserves the old body/feed and
adds at most three signed resonator contributions driven by that same pitched
stem. The complete pitched path includes direct sound, old body and corrections;
their phases and cancellations matter. This is an effective acoustic correction,
not a mechanically passive system or a string-loading feedback simulation.

`BodyResponseOptions`, `ResponseMode`, `BodyResponseFactory`, and
`BodyResponseRuntimeConfig` provide immutable validated options and opt-in injected
playback. With default options, output is exactly the existing output. Candidate
JSON stores the complete source model, response options, `parent: null`, and
factory identity. It remains a research bundle, not a portable accepted equipment
hierarchy leaf. A later native promotion requires its own review.

The initial search considers body multipliers 1, 0, 0.5, 2, 4 and 8. From each
feasible multiplier it greedily adds up to three distinct modes from twelve
log-spaced frequencies between 250 and 2400 Hz, each with hypothesized amplitude
T60 of 40 or 120 ms. Signed center residues are ±0.125, ±0.25 and ±0.5. No bridge
hill extension, room model or physical geometry is fitted in this experiment.

The objective is equal-note mean squared Hellinger distance of full DC–Nyquist
mean spectra, plus 0.0005 per added mode on that raw squared-loss scale. The zero-
mode candidate remains eligible. All objective calls are counted and retained;
the cap is 3000. A trial with no `peak` field was not improving and therefore
not cap-tested; `peak` plus `rejected` means a failed cap; `peak` without rejection
identifies a feasible contender, not necessarily the winner of its stage.

The complete pitched transfer magnitude is bounded by four, using a dense grid,
mode centers, bandwidth neighbors and local peak refinement. This bound excludes
common output gain and does not bound the mixed pitched-plus-contact waveform.
The unchanged baseline is retained even if it exceeds the cap; its actual peak
is reported. All selected peaks in this run were below the cap.

## Observation protocol

The initial study uses one previously examined URMP violin recording. Fourteen
inherited fitting note IDs and ten disjoint evaluation IDs are analyzed over their
whole supported notes. All modes are rendered continuously over the phrase before
selecting note-contained FFT windows. Pitch, amplitude, contact tagging, source
parameters and the common model gain stay frozen. Evaluation is conditional on
the reference performance and is not fresh independent validation.

Fitting uses 2048-sample symmetric Hann windows, 240-sample hop, full contained
windows, no padding/demeaning, and one-sided powers. Cached **complex** spectra
are combined before power computation. Selected full-phrase native waveforms are
checked against the cache and exact studio playback using 137-frame blocks.

Primary reporting uses the shared reference-percentile analyzer, retaining
within-band magnitude discrepancy, power ratios and model-only energy. Its
centered padded/demeaned framing differs from the fitting objective and is
reported separately. Every candidate shares each note's reference-only schema.
The requested eleven bands resolve to 4–9 bands in this recording; quantile
merging is not omitted or disguised as eleven independently resolved bands.

Harmonic movement is an additional diagnostic, not an optimized objective.
It estimates H1–H12 amplitude shares at frozen reference F0 in each 2048-sample
window, then compares their time-centered trajectories. Bands have halfwidth
max(two FFT bins, 0.025 F0), must remain separated and below Nyquist. Interpolation
uses positive F0 brackets inside the note with gaps at most 30 ms. Coverage and
quiet gating depend on the reference alone. At least eight valid frames and a
200 ms center-time span are required. Center-time pitch is an approximation within
an 85 ms window; this measurement cannot identify bow force or a vibrato law.

The shared amplitude envelope already contains some body/room effects. We do not
claim to recover independent bow effort by adding another body response. Shared
timbre diagnostics and a flat-performance baseline are retained. Auditions use
one reported evaluation-note RMS scalar per arm and common headroom; scoring uses
the original fixed gains. RMS matching is not perceptual loudness equality.

## Results from the initial run

Completed artifacts: `build/luthier-body-response-v2`. Percentile-first sidecar:
`build/luthier-body-response-report-v1`. Scores below use the same ten evaluation
notes and frozen controls; lower is better.

- Reference-percentile magnitude error: existing **47.4199%**, body gain
  **46.5739%**, richer response **46.2613%**. This is a level-sensitive discrepancy
  relative to reference magnitude, not a percent of perceptual incorrectness.
- Full-spectrum normalized shape distance (0–100): **32.2805**, **31.9177**,
  **30.6812**, respectively. Eight of ten notes improve versus existing; two
  regress. This is about 5% relative distance reduction, not five percentage points.
- Harmonic-motion RMSE: **0.032701**, **0.032503**, **0.032559**. Only three notes
  satisfy support. The richer response does not improve this diagnostic over
  gain-only, so the missing moving texture is not explained.
- The flat performance counterfactual has full-spectrum distance **41.9865**.
  Performance matching remains essential.

The selected response uses body multiplier four and three 40 ms modes: positive
residues at approximately 463 and 1954 Hz and a negative residue at 699 Hz, all
with absolute gain 0.5. These are fitted corrections, not measured physical modes.
All three gains and mode count hit the registered bounds; no grid expansion or
evaluation-driven retuning was performed. The 40 ms settings do not support an
inference that a longer reverb tail was missing.

The primary percentile sidecar shows substantial local improvements around
650–674 Hz on notes 35 and 59, and regressions around 510–533 Hz on notes 8 and 9.
Report every note and band rather than treating the mean as universal improvement.
The richer transfer peak is 2.312 (baseline 1.233; gain-only 1.958). Native/cache
maximum difference is below 2e-16; all three native studio block replays are exact.

This is evidence for a modest tonal-balance improvement, not an identified body
geometry or a solution to the missing harmonic motion. Keep the candidate
experimental. A next investigation can use longer sustained performances and
inspect harmonic movement and control-tracking coverage before adding more modes.

## Validation, provenance and limitations

The first run (`v1`) completed fitting and evaluation but failed while constructing
the standalone probe's Config. It remains preserved, including its log. The `v2`
run changed only that probe construction; frozen selections and losses match
exactly. A regression test now covers standalone replay.

Tests cover exact neutral output, signed multi-mode state and block parity,
impulse stability/decay, native/cache equivalence, synthetic known-response
recovery, zero-mode selection, a synthetic held-out counterexample, harmonic
gain invariance, strict options, and standalone replay. The full suite ran 820
tests with four skips before the final diagnostic hardening. Targeted Luthier
tests cover the added replay/denominator tests and routes afterward.

After completion, current tooling gained explicit finite/nonnegative spectrum
checks and a count of silent predicted harmonic frames; existing zero-power
guards and denominator floors were already present. These guards leave valid
calculations unchanged. Archived results/source were not rewritten.

Dataset rights/provenance are inherited in the protocol: user-supplied URMP archive
layout is consistent with published metadata but not byte-verified against the
published archive. Licensing, instrument dimensions, specimen, room, microphone
and bow conditions remain qualified; no source recordings are packaged into the
instrument. Stable filtered rendering and a quiet synthetic tail do not measure
actual instrument decay. No commit, hierarchy promotion or accepted-instrument
replacement occurs through these commands.
