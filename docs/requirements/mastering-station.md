# Post-mix mastering station

## Scope and ownership

The station consumes verified retained floating-point mix buses. It does not
perform, record, re-pan or rebalance individual instruments. Immutable mastering
recipes own EQ/dynamics/goals/conversion policy; an injected backend owns execution;
the shared package primitives own locking, immutable publication and recovery.
This first profile qualifies mono/stereo and rate-converted 48 kHz PCM24 delivery
from existing sources. It does not claim native48k synthesis or Dolby delivery.

The new typed Performance input and pre-master composite resolution are specified
in [PERF-01–07](recorded-performance-composition.md). They are planned extensions;
current package/mix adapters remain supported without historical schema changes.

## Requirements

### MST-01: Frozen source and separate revisions

A mastering bundle MUST import and hash the selected retained mix and historical
provenance without requiring its capture runtime. It MUST retain an immutable
`mastering.json` recipe and a role-based `manifest.json`. Source/layout/rate/extent,
processing latency, settings, tool/runtime identities and textual environment
versions MUST be explicit. Existing productions MUST remain unchanged. A new
mastering revision MUST use a new package; no source/capture execution is allowed.

### MST-02: Observable optional processing

Tonal EQ MUST apply identical declared shelf filters to both channels. Linked
compression MUST use a maximum-channel peak detector and one common gain, with
explicit threshold, ratio, attack, release, knee, makeup, input level and mix.
Disabled processing at the same clock MUST be sample-transparent. Gain-reduction
observations MUST derive from actual aligned signals and distinguish silent/
near-zero unobservable samples; RMS/peak changes MUST NOT masquerade as envelope
traces. Measurements MUST retain input, after-EQ, after-compression, after-constant-
gain and final float/delivery stages. The actual constant gain MUST be recorded.

### MST-03: Qualified final true-peak safety

The limiter MUST process at an explicitly recorded oversampled clock and link all
qualified channels. Its own auto-normalization MUST be disabled. The complete
chain MUST verify both final float and decoded PCM24 against the authored true-peak
ceiling after final SRC. A backend sample limiter alone MUST NOT be described as a
standards-qualified true-peak limiter. A conservative internal margin and reporting-
precision allowance MUST be explicit. An independent oversampled reference and
known intersample-peak fixtures MUST complement the backend's loudness/peak scanner.
Unsafe outputs MUST fail before publication; a loudness goal MUST NOT override safety.

### MST-04: Timing and bounded finite exports

The backend MUST preserve source timeline and explicitly compensate scheduling
latency from lookahead/SRC, with impulse position, terminal flush and frame-count
fixtures. Acoustic and existing capture latency MUST remain preserved in time;
32 frames at24k becomes64 at48k. Any tail padding MUST be declared and shared by
processed/reference comparisons. Active shelf EQ MUST reserve500ms tail padding;
SRC/limiting MUST reserve at least100ms. Significant residual at the end of a
padded render MUST fail rather than be silently cut. Reads, mapped arrays, stream
length and temporary processing MUST have explicit bounds. Unqualified5.1 MUST
fail before processing pending LFE/link-group policy; no implicit downmix is allowed.

### MST-05: Delivery, measurements and listening

Loudness targets MUST be authored goals, not universal presets. Strict goals MAY
fail outside their declared tolerance; otherwise achieved loudness and error MUST
be reported without an automatic loudness-maximization loop. Output MUST retain
float audio and a24-bit lossless WAV after final rate conversion. Dither MUST be
final-only seeded non-subtractive TPDF: difference of two independent U[0,1) draws
in integer LSB units,2-LSB peak-to-peak support, ties-to-even rounding and explicit
signed24-bit saturation. Actual delivery MUST have no clipped samples and MUST
be decoded and remeasured. Repeated recipes in the pinned environment MUST produce
identical hashes. Reference/master listening copies MUST use the same clock and
extent with documented whole-track matching gains, separate from delivery masters.
Undefined measurements MUST be null. Numeric compliance MUST NOT imply listening
or artistic acceptance.

### MST-06: Shared safe package lifecycle

Mastering MUST reuse production path confinement, lock, immutable publication and
journal recovery primitives. It MUST NOT overwrite existing artifacts, silently
replace corruption or delete unlisted files. Clean MUST retain source/recipe and
expected hashes. Rebuild MUST verify expected bytes and fail explicitly when its
recorded runtime/backend is unavailable. Failure at either side of the manifest
switch MUST leave the actual published manifest's referenced files intact.

## Acceptance and workflow

`tests/test_mastering_station.py`: bypass, shelf response, linked steady-state ratio,
attack/release, independent intersample peak, impulse timing/EOF, deterministic
PCM24/header/decoder checks, early layout/alias rejection, import without capture,
delete/rebuild and shared publication recovery. Existing master-meter tests preserve
24k behavior;48k reference fixtures qualify the added measurement clock.
`scripts/check_mastering_pass.py`: both full room mixes, delivered clocks/bit depth,
source preservation, stage observations, true-peak checks and listening pairs.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
Guide: [mastering station](../architecture/mastering-station.md).
Story: [master a retained mix](stories/master-a-retained-mix.md).

### MST-07: Documented compression vocabulary and live mastering projection

The API MUST provide documented common finite compression-ratio presets and MAY
accept custom finite ratios within the backend's supported1..20 range. Presets
MUST normalize to the existing numeric recipe representation. Conceptual infinity
MUST NOT serialize as a nonfinite number or silently become a finite ratio; callers
MUST use the separate limiter. Unity MUST NOT claim bit-transparent bypass.

The existing full-detail technical mastering projection MUST preserve the original
equipment layout and reserve a bottom row for EQ, linked compression, constant gain, limiting, final
conversion/dither and output observations. It MUST connect the actual console L/R
outputs separately through the displayed stages. These MUST be rendering-only
components, not extra synthesis equipment. Insufficient canvas space MUST fail.
The displayed mixer output MUST be the exact float input consumed by mastering.
The export MUST synthesize once and master once, retaining temporary source
observations through painting. Historical retained-mix packages MUST NOT imply
instrument observations are available without retained data or verified replay.

In this technical projection, live stereo envelope observations MUST derive from
actual stage buffers with explicit native clocks, extents and bin resolution. Window queries MUST use time,
including limiter compensation, preserved capture timing and declared end padding.
Gain-reduction displays MUST use actual measured gain, with unavailable samples
explicit. Fixed whole-track statistics MUST be labeled separately. Video audio
MUST decode to the delivered PCM24 samples exactly before publication. Temporary
storage MUST remain available until encoding completes and close on failure.

Story: [See the mastering signal path](stories/see-mastering-signal-path.md).

The six-panel row above is the existing technical projection contract. New standard
recording presentations follow [RPF-01–10](rendering-profiles.md) for selected-stage
coverage and resolution-specific composition; they MUST preserve the existing full
technical view where its actual stage observations are available, and inherit its
actual-signal guarantees. Unused mastering MUST NOT be invented; independent
mastering views require the observations for their selected actual stages. This does not relax the technical
projection's six-stage tests or silently change existing exports. New standard
presentations inherit the actual-signal, timing and provenance guarantees, not the
technical projection's fixed row/card geometry or lossless PCM24 movie profile;
their selected delivery codecs follow RPF's explicit branch/codec checks.

The technical mastering projection MUST give each processing stage its own readout:
tonal settings/status for EQ, measured shared gain reduction for compression/limiting,
applied constant gain and whole-track loudness change for the gain stage, and
rate/quantization/dither policy for conversion. Repeated generic level and waveform
plots MUST NOT substitute for those observations. General split L/R levels and
fixed delivery loudness/true-peak/LRA/correlation belong on the final output panel.

Its mastering cards MUST place settings/statistics and their live readout in two
nonoverlapping columns to reduce vertical space. Text MUST wrap using selected
font measurements, preserving values and readable sizes without clipping.
The output meter MUST retain its measured stereo footprint and actual readings.
