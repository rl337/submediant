# Reusable performances and microphone recapture

## Scope and ownership

A source take preserves one emitted performance for new microphone arrangements.
A retained-capture package owns a recording pass and its immutable mix revisions.
The take service owns synthesis and observation retention; the capture processor
owns microphone/room execution over saved signals. The master-source reader owns
selected-mix import. Existing production-v1 and mastering-v1 records remain valid.

## Requirements

### TAKE-01: Explicit source identities and clocks

A source take MUST contain versioned recipe and manifest documents, hashed authored
and resolved input snapshots, implementation identities, and explicit emitter/DI
roles. Every stem MUST identify its actual signal, clock, frame-zero origin,
extent, finite tail and algorithmic latency. One signal retained under multiple
roles MUST have identical timing and bytes. Acoustic travel delay MUST remain
separate from algorithmic alignment. Sources containing capture-room or microphone
feedback MUST fail before synthesis. Unsupported source profiles MUST fail.
A declared 48 kHz field MUST NOT qualify a 24 kHz execution as native 48 kHz.

### TAKE-02: Exact observation replay and lifetime

The take MUST retain full floating-point samples for every visible signal,
including both references of stereo widgets, with a bounded, nonoverlapping slice
inventory. Reopening the original view MUST execute no synthesis and MUST preserve
its original render identity and samples. Layout-only changes MAY reuse these
observations. Changed capture/mixer audio MUST NOT be presented using historical
microphone/console observations. Reopened readers MUST own temporary storage,
remain usable after the package lock closes, expire when their result closes,
and release partial copies on failure. Close MUST be idempotent.

### TAKE-03: Independent microphone arrangements and mixes

A new recording pass MUST bind the exact take identity, source manifest identity
and stem hashes to its own authored/resolved arrangement. Changed instruments,
source processors or electrical routing MUST require a new take. Recapture MUST
use saved emissions and the existing microphone/room block processors without
executing source factories. Explicit DI tracks MUST be padded only for algorithmic
alignment; physical propagation MUST be preserved. Every captured track MUST have
an explicit common timeline. Mix revision IDs MUST be immutable, and remixing valid
saved captures MUST execute no synthesis or microphone capture.

### TAKE-04: Bounded and recoverable artifacts

Take retention MUST preflight retained and temporary disk budgets before synthesis.
Mapped arrays MUST use bounded reads, exact dtype/shape checks and finite samples,
without pickle loading. Access MUST serialize with package locks. Publication MUST
use immutable paths and switch the manifest last; failed publication MUST recover
only owned pending files. Clean MUST delete only listed outputs and retain expected
hashes for reproduction. Capture cleanup MUST NOT delete the source take. Rebuilding
missing captures MUST require an explicitly supplied, verified take locator.

### TAKE-05: Mastering consumes a selected mix

Mastering MUST import a verified published float mix while the source package is
locked, rehash its private copied snapshot and preserve source provenance. The
reader MUST validate package metadata and recorded source-parent consistency, clock, ordered
channels, dtype, extent and finite samples. It MUST NOT require upstream audio,
unrelated generated mixes or the source rendering runtime to remain available.
Retained-capture settings/implementation lineage MUST be recomputed from persisted
fingerprints. Production-v1 lacks the implementation IDs needed to recompute its
last settings-parent digest; imports MUST preserve that digest and explicitly mark
its verification as `recorded_only`, never imply fully recomputed lineage.
Ambiguous entry documents, unsupported versions, inconsistent timing and corrupt
selected PCM MUST fail. Mastering MUST remain independently rebuildable after its
source directory is removed.

## Acceptance

`tests/test_source_takes.py`, `tests/test_retained_capture.py` and
`tests/test_master_mix_source.py` cover exact observations, lifecycle, corruption,
budgets, direct/geometric parity, explicit DI alignment and independent mastering.
`scripts/check_retained_performance.py` synthesizes the ensemble once, then invokes
a fresh process with source rendering/factories blocked to record both room presets,
reopen its original component image, and check clean/rebuild and source hashes.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
Guide: [retained performances](../architecture/retained-performances.md).
Stories: [reuse a performance](stories/reuse-a-performance.md).

Native48k, new capture-specific observation banks, late reverberation, surround
mastering and YouTube360 playback qualification remain subsequent increments.


The reusable recorded Performance value and multi-room composition contract is
specified in [PERF-01–08](recorded-performance-composition.md). Source takes remain
pre-capture emissions; a selected recorded bus remains distinct from editable
tracks. The new typed resolver/compositor is planned rather than implied by the
existing take/capture APIs.
