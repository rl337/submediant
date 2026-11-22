# Mallet score interpretation and recipe compilation

## Scope and ownership

This is an opt-in offline authoring adapter for the
[modal recipe VM](wiggle-modal-extension.md). It does not add equipment streaming
or integrate the other worktree's complete performance backend. Shared passage
types own editorial intent; a constructor-injected mallet performer owns numeric
interpretation; the compiler owns pinned recipes and placements. The source score
owns every note, flourish, duration and musical attribution.

## Requirements

### MAL-01: Score authority

Borrowed musical material MUST identify the inspected source and measure range.
Newly authored turns, rolls and endings MUST remain explicit score data and MUST
be distinguishable from the historical work. A modern preview MUST NOT be
presented as a blanket open license or proof of an uninspected historical plate.
Downloaded scores, reference audio and generated media MUST remain in ignored
local storage. Physical-model and dataset licensing gaps MUST remain explicit.

### MAL-02: Interpretation before DSP

The adapter MUST reuse shared `PhraseDirection`, `DirectionProfile` and
`PerformanceMode` types. It MUST resolve interpretation through a typed
constructor-injected service into a separate immutable plan and trace. Source
notes and annotations MUST remain unchanged. DSP MUST receive numeric strengths
and modal coefficients, not editorial labels. Source pitch, onset, duration,
strike count and true rests MUST survive interpretation. New flourishes MUST NOT
be inserted implicitly because a section is GOAT or Awkward.

Normal MUST preserve unmarked controls. Non-expressive MUST suppress automatic
baseline and phrase interpretation while preserving authored velocities and
musical content. Global Awkward/GOAT modes MUST supply note-relative baselines;
local tags MUST blend from the baseline using scoped intensity. Zero intensity
MUST preserve baseline behavior. Renaming note IDs MUST NOT alter expression.

### MAL-03: Strike clock and scopes

Beat positions MUST use the shared constant-tempo clock and round once to frames
with half upward. Directions MUST use half-open frame spans and validate part
targets, score bounds, unique identities, ramp bounds and same-part overlap.
An extent that collapses to zero frames MUST fail. A ramp that rounds to zero
frames MUST use zero-ramp behavior without division. Ramp length MUST fit the
quantized span. Interpretation MUST be sampled at each strike and MUST NOT
recolor or re-excite an already ringing bar when a later direction begins.

The current arrangement adapter MUST allow at most two attack events per resolved
frame and MUST reject duplicate strikes on the same bar at that frame. This MUST
remain separate from the number of overlapping natural rings and MUST NOT be
described as a full two-mallet hand-motion model.

### MAL-04: Numeric controls and identities

Strike strength MUST be compiled to integer `amplitudeMilli` using nearest
half-up rounding. Upper-mode balance MUST be quantized to tenths of a dB using
nearest rounding with ties away from zero. Brightness MUST change modal numerator
gains while retaining pole frequencies and decay coefficients. Unsupported
strength/headroom or control ranges MUST fail instead of silently clipping.

Voice settings, performance mode, resolved controls and effective interpretation
implementation/options MUST participate in compiled identity. Resource limits
MUST NOT change sound identity. These authored dynamics and brightness controls
MUST NOT be described as measured mallet hardness, contact duration or physical
identification. Existing frozen fitting evidence MUST remain separate.

### MAL-05: Budget and headroom

Compilation MUST preflight aggregate unique-asset count, asset frames, recurrence
work and placements before synthesizing any asset. Per-recipe VM bounds MUST
also remain enforced. Owning injectable limits default to 384 unique assets,
8500000 aggregate asset frames, 35000000 work units and 2048 placements. Bundle
partitioning MUST preserve existing asset limits and ordinary Studio replay.
These are offline preparation bounds, not a streaming or total-memory claim.

Every rendered asset MUST be checked for saturation. The complete overlapping
mix MUST be checked for output headroom. Comparisons MUST use the same authored
master gain and MUST NOT independently normalize variants. Compilation MUST
produce pinned ordinary `SongData` and verify its WAV through the normal studio.

## Acceptance anchors

- `tests/test_mallet_performance.py`: source passage, ties, notation, preserved
  notes, intensity, scopes, modes, quantization, immutable controls and attacks.
- `tests/test_mallet_recipe_compiler.py`: real Config override, pole preservation,
  causality, asset partitioning, aggregate preflight, overlapping headroom, ID
  independence, deterministic playback and ordinary Studio verification.
- `python3 scripts/instrument_study.py log-cabin check`: full arrangement,
  unchanged source, two approved WAV pins and repeated normal replay.
- Existing suite and canonical single/album audio pins remain acceptance gates.

Example, credits and usage:
[Log Cabin Blues](../../examples/performance/log-cabin-blues/README.md).
Procedure: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
