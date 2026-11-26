# Spectral energy-share diagnostics

## SPC-01: Shares across a composition

The standalone absolute diagnostic MUST resolve eleven analysis bands and report each band's
fraction of total analyzed spectral energy over time. Active-frame fractions
MUST sum to one; display percentages represent those same fractions. Averages
across the composition MUST sum band powers first and normalize once, rather
than averaging per-frame fractions. This is a window-energy-weighted estimate.

Silence MUST have an undefined distribution. Quiet-window display gating MUST
NOT remove energy from the composition summary. Changing gain MAY change the
quiet mask but MUST NOT change the composition distribution apart from input
quantization/numeric effects. Playback amplitudes and synthesis MUST NOT change.

## SPC-02: Analysis protocol

Comparisons MUST use a common sample rate/bandwidth, window and hop protocol.
The initial tool accepts signed 16-bit mono/stereo PCM WAV at 24 kHz; conversion
from other rates is an explicit preprocessing step. Stereo analysis MUST average
channel powers, not cancel opposing channels by averaging waveforms.

The FFT bank MUST partition nonnegative one-sided power with weights summing to
one at every bin. The standalone absolute view uses overlapping log-frequency triangular weights
and endpoint shoulders; support/centers MUST be reported. Windowing, per-window
mean removal, channel-power averaging, padding, hop and quiet threshold MUST be
recorded with source digest and implementation identity. Full mean power-spectrum
shares SHOULD remain available for diagnostics. Eleven bands MUST NOT be claimed
to identify instrument timbre independently of register, arrangement or recording.

Offline fitting MAY analyze already decoded normalized floating mono/stereo
arrays with the same protocol. This path MUST require an explicit 24 kHz sample
rate and preserve the WAV path's window centers, padding, demeaning, channel-power
averaging and normalization. Float-source digests MUST declare encoding, shape,
channel order and byte order separately from WAV-file digests. Validation and
hashing MUST use bounded tiles; invalid or oversized arrays MUST fail before
feature-record allocation. A change to an optimization objective MUST carry an
explicit version and temporal/spectral weighting; old scores MUST NOT be treated
as directly comparable to a different band/window protocol.

## SPC-03: Ownership and bounds

Analysis options MUST be validated immutable data owned by a constructor-injected
analyzer. Config MUST expose implementation/options hooks. Analysis hops MUST be no longer than half a window so final source samples
remain covered. Raw waveform reads and FFT scratch MUST be bounded by analysis read/window sizes. Retained time-feature
metadata MUST have a declared bound. Short clips, final partial reads and corrupt
or unsupported input MUST have deterministic handling. Returned arrays MUST be
immutable; changing read chunk size MUST NOT change features or analysis identity.

The analysis is post-render tooling. It MUST NOT alter the cello's harmonic
profile, cymbal synthesis bands or song execution. The existing amplitude
verification command MUST produce the new share diagnostics for original music.
Recording-specific source data and inspection results remain ignored artifacts;
the reusable analyzer and synthetic tests MUST work without a named performance.

## SPC-04: Verification

Tests MUST cover Parseval/band conservation, a spectral change at constant RMS,
shared gain invariance across display-gate changes, stereo phase cancellation,
short/silent input, boundary-localized energy, read partitions, actual Config
injection and a mismatched analysis rate. Quiet gaps MUST not become fabricated
zero-percent distributions in visualizations. Any time aggregation for display
MUST combine powers before normalizing and disclose its additional time scale.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).

## SPC-05: Instrument attack and decay diagnostics

Subsequent instrument-model comparison reports MUST include the shared report-only
attack-brightness and declared partial-band decay diagnostics alongside existing
band-energy metrics. Optimizer residuals and synthesis MUST remain unchanged unless
an explicitly versioned experiment changes them. Historical frozen reports MUST NOT
be rewritten; newly applied diagnostics MUST be separately identified sidecars.

The caller MUST supply onset-aligned, bounded mono observations at a common rate.
The analyzer MUST NOT independently realign or normalize the two signals. It MUST
report attack-window centroid in Hz, centroid relative to a supplied frequency
anchor, high-frequency energy share, attack RMS-peak timing, and declared-band
power trajectories with descriptive decay slopes where supported. Inharmonic
instruments MUST use declared ratios rather than an implicit integer-harmonic
assumption. Missing frequency/ratio information MUST leave the corresponding
diagnostics unavailable, with broadband analysis retained.

Reports MUST bind input hashes, analyzer identity, options, frequency provenance,
windowing, bandwidth/resolution and observation support. Silent, short, weak,
unresolved or Nyquist-limited measurements MUST remain explicitly unavailable.
Decay fits MUST use declared contiguous intervals and disclose support, fit quality
and secondary rises. Band energy MUST NOT be called an identified physical mode;
fit quality MUST NOT be called confidence or a physical damping measurement.
No uniquely identified pluck position, contact time or body response follows from
these diagnostics. Partial trajectories MUST have bounded output and immutable
stored results. Do not extrapolate T60 beyond the observed interval.

Acceptance: `tests/test_instrument_timbre.py`, automatic modeler/mallet/marimba
report integration, ukulele reporting and the shared `instrument_study.py timbre`
command. See [the guide](../guides/instrument-timbre-diagnostics.md).

## SPC-06: Local energy and performance context

Shared instrument comparison diagnostics MUST include short-window energy and its
relationship to a slower local energy baseline. PerformanceEnergyAnalyzer owns the
measurement options and MUST be constructor-injected through the shared analysis
Config. These measurements MUST remain outside optimizer objectives and synthesis.
They apply across instrument families, including non-percussion instruments; energy
alone MUST NOT identify deliberate human emphasis, bow pressure or playing technique.

Reports MUST distinguish unavailable annotations from explicitly empty activity,
weight the union of overlapping active spans once, separate contexts across declared
long rests, and disclose windowing, thresholds, boundary support and the centered
baseline's use of future context. Silence, insufficient signal and insufficient
phrase-length context MUST remain explicit. Overlapping notes MUST be flagged as
sharing observed energy rather than having separately identified contributions.
Default reports MUST be compact; dense trajectories require explicit selection.

Annotation-aware callers MAY describe local emphasis, rising/falling energy and
periodic modulation, with evidence and support. Note-edge transients MUST remain
separate from sustained-interior changes. Pitch, natural attack/decay, interference
and recording-chain effects MUST remain alternative explanations. Applying extracted
controls to the same reference is target-conditioned reconstruction, not independent
instrument validation. Such controls MUST retain source pins, quality gates,
normalization and compression limits. Historical frozen reports MUST remain intact.

Acceptance: `tests/test_performance_energy.py`, shared timbre Config integration,
`tests/test_urmp_expression.py`, and the
[energy/expression workflow](../guides/performance-energy-expression.md).

## SPC-07: Continuous bowed texture and bite observations

Bowed performance analysis MUST retain continuous absolute and pitch-relative
brightness, off-harmonic power where resolved, and normalized spectral change.
Optional bite-rise tags MUST remain navigation aids with declared thresholds and
feature contributions, not categorical playing techniques, inferred force or a
calibrated perceptual scale. Absolute note texture MUST remain visible alongside
within-note deviations; subtle measurements MUST NOT be discarded merely because
no event threshold is crossed.

The constructor-injected analyzer MUST own validated immutable options and bounded
mono observations. Frequency provenance, spectral support, pitch movement, masking
coverage, unavailable bandwidth, note edges, overlap and recording confounds MUST
be explicit. Pitch-conditioned attribution MUST NOT cross annotated note boundaries
or gaps without qualification. Sampled tag persistence MUST NOT be confused with
spectral time resolution. Short notes MUST NOT acquire invented interior baselines.

Reports MUST preserve frozen input/model/control artifacts, identify source times,
and separate observations from model controls. Comparisons of occurrence conditions
MUST include eligible exposure, not counts alone. Bow pressure, speed and position
MUST NOT be inferred uniquely from spectral features. Controlled existing-model
contrasts SHOULD include level-matched pressure as a negative control and independent
contact/tone changes. New physical force laws require a separate explicit experiment;
diagnostic tagging MUST NOT silently change instruments or optimizer objectives.

Acceptance: `tests/test_bow_bite.py`, `instrument_study.py bow-bite run/audit/summary`,
and [the bowed texture guide](../guides/bow-bite-analysis.md). Workflow:
[equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).

## SPC-08: Paired frequency ablation and audible spectral differences

A frequency-localized comparison MUST apply identical masks to aligned reference
and generated observations, preserving declared input levels and support. It MUST
report retained reference energy, retained original discrepancy, and error relative
to retained signal separately. Normalized magnitude RMSE MUST NOT be equated with
perceptual accuracy or an existing differently defined fitting objective. Low-energy
ratios MUST be qualified without hiding absolute/model-excess discrepancy.

The injected analyzer MUST own immutable validated options, use consistent
one-sided spectral weights, and declare windows, overlap, padding, frequency bounds
and aggregation. Full-phrase scope MUST remain distinct from note-contained scope;
fixed note weights MUST NOT change across masks. Complementary masks SHOULD verify
reference-energy and squared-discrepancy accounting. Moving-cutoff listening MUST
NOT be substituted for fixed-cutoff aggregate measurements.

Missing/excess spectral-difference auditions MAY use positive magnitude differences
with their respective source phases. They MUST retain both directions, disclose
inverse-STFT consistency limitations, and MUST NOT be described as isolated physical
model errors or additive reconstruction components. Primary auditions MUST retain
common gain; amplified residuals MUST be separately labeled with exact gain.
Phase, timing, pitch and recording confounds MUST remain explicit. Diagnostics MUST
NOT silently modify synthesis or optimizer objectives.

Acceptance: `tests/test_frequency_residual.py`, `frequency-residual run/audit`, and
[the frequency-residual guide](../guides/frequency-residual-analysis.md). Workflow:
[equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).


## SPC-09: Reference-energy percentile bands

Paired static instrument comparisons MUST use a primary reference-energy percentile
view targeting eleven bands. Edges MUST be fitted only to the reference observation,
frozen for candidates, snapped to FFT-cell boundaries and merged when unresolved.
Reports MUST disclose requested/effective counts, achieved quantiles, unresolved
targets, minimum bin width and full disjoint coverage from DC through Nyquist.
Model-only energy in quiet tails MUST remain part of excess error.

A schema MUST bind the source observation and exact analysis protocol. Explicit
whole-recording schemas MAY be applied to snippets under that protocol; original
achieved quantiles and current snippet shares MUST remain distinct. Cross-protocol
reuse MUST fail. Silence MUST NOT fabricate quantiles. Absolute level ratios and
within-band magnitude discrepancy MUST accompany shares; share equality alone MUST
NOT establish a match. Historical fixed-band objectives MUST remain unchanged.

Diagnostic removal MUST rank framewise discrepancy relative to reference energy,
retain a full-domain score, and account for removed/retained reference energy,
squared discrepancy, missing energy and excess energy. Weak-reference ratios MUST
remain unavailable while full-reference-normalized error remains visible. Multiple
models MUST share one declared removal order for like-for-like comparisons.
Removal MUST NOT silently change fitting, synthesis or stored evidence. Audible
inverse-STFT masks MUST disclose their reconstruction limitations; spectral retained
fractions MUST NOT be called exact post-reconstruction waveform-energy fractions.

Acceptance: `tests/test_reference_energy_bands.py`, shared timbre comparison,
`instrument_study.py reference-bands run/audit` and the
[reference-band guide](../guides/reference-energy-bands.md).


## SPC-10 — Luthier performance-conditioned comparisons

New target-conditioned studies MUST follow LUT-02: freeze supported observed
performance controls before candidate comparison, preserve the same controls
across candidates, disclose tracking fallbacks and retain flat counterfactuals.
Inferred physical quantities MUST remain hypotheses. Natural percussion decay
MUST NOT be replaced by an observed amplitude envelope. New paired reporting
MUST follow SPC-09 and LUT-03; earlier fixed-band requirements describe legacy
reproduction or supplementary diagnostics, not the primary Luthier report.

Acceptance: `tests/test_luthier.py`, `tests/test_bowed_matched_analysis.py`,
[Luthier requirements](luthier.md) and the
[Luthier skill](../../.cursor/skills/luthier-modeling/SKILL.md).
