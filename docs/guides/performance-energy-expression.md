# Energy context and reference-derived expression

The shared model-comparison tooling now measures spot energy relative to a moving
local baseline. It is useful for examining how real performances shape successive
notes, but it does not identify a player's physical actions or intent by itself.
This implements [SPC-06](../requirements/spectral-analysis.md).

## Shared measurements

`PerformanceEnergyAnalyzer` is injected into `InstrumentTimbreAnalyzer` through
`TimbreAnalysisConfig`. All standard onset and steady-window comparison reports
include an `energyContext` summary, including guitar, ukulele and bowed-string
modeling paths. Universal energy measurements are also available for percussion;
the analyzer does not assign human-performance interpretations based on family.
Existing spectral metrics, optimizer residuals and runtime audio are unchanged.
New timbre reports use schema version 2 and implementation v3; completed historical
reports are preserved.

Default observations use a 40 ms rectangular mean-square window every 10 ms.
Boundary windows divide by their actual sample support. RMS is the square root
of that power. The local baseline is a centered two-second arithmetic mean of
active-frame powers, requiring at least 100 ms active support. The residual is
`10 * log10(spot_power / local_mean_power)`, equivalent to subtracting power dB.
It is not an average of decibel values. The baseline is offline and acausal.

With typed `EnergySpan` annotations, active support is their union: overlapping
notes do not count twice. Gaps longer than 300 ms separate local contexts. Without
annotations (`None`), activity is estimated using the larger of a −60 dB relative
power threshold and −100 dBFS absolute power threshold. An explicitly empty span
set means no active notes. The absolute threshold refers to normalized waveform
power with full-scale amplitude 1; it is not a measured recording noise floor.

Reports retain activity coverage, effective baseline support, residual percentiles,
options and quality status. Note observations distinguish interior energy changes
from attack/release edges and flag overlapping annotations. Short clips provide
local measurements but cannot establish two-second phrase context. Silence or
insufficient signal does not become a fabricated emphasis event.

Dense trajectories are opt-in through `PerformanceEnergyAnalyzer.analyze(...,
include_series=True)` or `InstrumentTimbreAnalyzer.analyze(..., energy_spans=spans,
energy_series=True)`. The waveform bounds and hop bound output size. The URMP
extractor uses the same underlying measurement service, not a second formula.

## URMP expressive reconstruction

```sh
python3 scripts/instrument_study.py urmp-expression extract build/urmp-bowed-phrases-v3 build/urmp-expression-v2
python3 scripts/instrument_study.py urmp-expression render build/urmp-expression-v2
python3 scripts/instrument_study.py urmp-expression audit build/urmp-expression-v2
```

Extraction verifies the completed phrase benchmark, retains its exact excerpts,
notes, inferred strings and frozen instruments, and saves observable tags separately
from chosen playback controls. Extracted controls freeze before candidate rendering.
No instrument parameters are optimized. Once these recordings guide reconstruction,
the reconstruction errors are explicitly target-conditioned, not fresh validation.

The energy baseline and residual explain local context. Playback instead retains
the **full measured interior amplitude envelope**, preserving slow swells and fades.
One common piece scalar—the maximum measured note-interior RMS—maps it to 0–1.
Velocity stays 0.7, because changing velocity would scale pitched excitation and
contact noise differently. Explicit amplitude shapes scale both, including subsequent
linear body response; an actual-runtime test verifies exact half-amplitude scaling.

The first 60 ms and last 50 ms of each note (at most one quarter of a short note)
are excluded from inferred controls. The nearest interior control extends to each
edge, retaining the model's existing attack/release. This avoids directly copying
natural transients twice, but may omit genuine player activity near note boundaries.
It is an interior-dynamics approximation, not recovered bow pressure or speed.
Measured interiors, edge exclusions and applied curves remain in the controls file.

Amplitude curves use at most 16 existing ranged knots. Greedy maximum-error
compression targets 0.015 normalized amplitude error and records actual error,
quantized error, and original/reconstructed modulation depth when the budget runs
out. No extra runtime oscillator or guessed GOAT profile is introduced.

Observable tags include local energy emphasis (interior median at least 2 dB above
baseline), a rise or fall of at least 3 dB between early/late interior quarters,
and periodic amplitude-modulation candidates. AM screening requires contiguous
interior support, 3–10 Hz, at least 2.5 cycles, half the 90th–10th percentile range
above 0.5 dB, spectral concentration at least 0.65, and lag correlation at least
0.45 after removal of a linear trend. These are authored screening criteria, not
calibrated detection accuracy. Beating or vibrato moving through resonances can
pass; the tag does not establish bow tremolo. Compression may lose fast cycles.

Pitch reconstruction uses URMP's published frame-level F0, independently of the
amplitude observations. Invalid/nonpositive values or deviations over 100 cents
from that note's annotated mean are rejected first. Tracking requires at least
80% expected coverage and no gap over 40 ms, including both note boundaries.
Accepted observations become at most 64 bend knots, targeting 1 cent maximum
interpolation error and reporting actual error. Otherwise the original constant
mean-pitch bend remains. Octaves are never silently corrected; unobserved long
gaps are never bridged. Observed pitch motion is not claimed to be finger vibrato
on an inferred open string.

Each frozen model is rendered flat, with amplitude controls only, and with amplitude
plus accepted pitch controls. The controls are identical across models. Flat float
PCM must replay the preceding benchmark; all new renders must exactly match an
independent compiled-studio run using 137-frame blocks. Full-prefix tails and raw
clips are preserved. Listening files use one reported RMS gain per clip and common
headroom, with identical edge fades. Comparisons play reference → flat → expressive;
amplitude-only files permit a separate ablation.

The report's envelope dB RMSE uses one active-RMS alignment and the same reference
that supplied the controls. It measures reconstruction, not timbre quality or
independent performance prediction. Unknown slurs, actual fingering, articulation,
body response, microphone and room remain confounds.


## Completed three-phrase reconstruction

The v2 run passed its input/control/artifact audit. All 18 renders (three conditions,
two frozen models, three instruments) matched independent 137-frame compiled-studio
replay exactly. Flat PCM matched the preceding benchmark; instrument parameters,
excerpt selection and note timing remained unchanged. Full-prefix tails were below
`3e-60` in the last 10 ms, with no clipping. The full suite passed 717 tests with
four skips. Four synthetic comparisons against the actual archived timbre code
also preserved all previous diagnostic fields exactly, apart from version/identity
and the new energy field (`build/energy-diagnostic-replay/report.json`).

For the fitted model, active-level-aligned envelope dB RMSE changed from 6.001 to
3.178 for violin, 4.262 to 2.439 for viola, and 7.019 to 2.231 for cello. The
amplitude-only values are 3.171, 2.439 and 2.248 respectively: pitch reconstruction
is not expected to materially lower an amplitude-only error measure. Parent-model
results are nearly identical. These are descriptive same-reference reconstruction
errors, not independent model improvements or perceptual listening scores.

The observational tags include 31 above-local-energy note interiors, 59 falling
interiors, 15 rising interiors, three periodic-AM candidates and 17 periodic-pitch
candidates. Multiple tags can describe one note. Most falling interiors belong to
short violin notes; this does not establish deliberate player fade-out gestures.
All 114 notes passed the declared F0 tracking gates. Maximum pitch compression
errors were about 1.00, 2.14 and 3.60 cents for violin, viola and cello: the 64-knot
budget means the nominal 1-cent target is not always met. Maximum quantized
amplitude errors were 0.0149, 0.0170 and 0.0697 on the common normalized-amplitude
scale. Fast details on longer cello notes can exceed the 16-knot capacity; their
full measured/control curves and depth differences remain available.

`build/urmp-expression-v2/<family>/fitted-comparison.wav` plays reference → flat →
expressive, and `parent-comparison.wav` does the same for the parent. Individual
amplitude-only, expressive and raw clips are alongside them. The frozen per-note
tags, amplitude knots and pitch bends are in `<family>-controls.json`.
`energy-context.png` and `.pdf` plot spot energy, the local baseline and residuals;
`plot_energy.py` records the plotting method. The v1 attempt remains preserved
with its failure record: a floating timestamp could round onto the exclusive note
end. The corrected extractor uses integer-frame membership before quality gates,
and a regression test covers that case.

For continuous spectral texture beyond amplitude and pitch, see
[bow bite analysis](bow-bite-analysis.md). Its separate sidecar measures absolute
and pitch-relative brightness, off-harmonic share and texture changes, retaining
source-time tags without rewriting this expression experiment.
