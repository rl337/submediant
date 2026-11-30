# Durable captures, mix revisions and master-input measurements

## Scope and ownership

A local production package retains reproducible equipment-recording inputs and
floating-point microphone captures after the original performance session closes.
It supports saved mix revisions, named-channel master-input buses and measurement.
This is a fixed capture → mix → measurement/listening pipeline, not a general build
system. Production services own publication; immutable models own the interchange;
existing equipment services own synthesis/capture and mono strip arithmetic.

## Requirements

### PRD-01: Explicit identity and portable recipe

The package MUST contain a versioned `production.json` recipe, input snapshots,
and a versioned `manifest.json` artifact inventory. IDs, roles, relative paths,
SHA-256, parents, sample rate, frame origin/extent, dtype and ordered channel names
MUST be explicit; consumers MUST NOT infer semantics from filenames. Capture inputs,
resolved studio provenance, software identity and implementation identities MUST be
recorded. Unsupported external dependencies MUST fail rather than produce an
incomplete snapshot. Reproduction is conditional on the recorded implementation
and environment; a mismatch MUST fail explicitly.

### PRD-02: Independent immutable revisions

The capture recipe MUST be immutable within a package. Multiple immutable mix
revisions MAY share its captures. Reusing a revision ID with different settings
MUST fail. Mix settings MUST declare every input strip, its existing mono DSP
settings, named output sends and master levels. A remix with valid saved captures
MUST execute no synthesis or microphone/room capture. Capture and mix PCM MUST
remain floating point until an explicitly labeled listening derivative is made.
Every track starts at common frame zero and retains its declared finite tail.

### PRD-03: Channel-aware, bounded mix execution

The bus MUST declare a supported ordered mono, stereo or 5.1-side layout. Every
send MUST name a real channel; no automatic surround expansion or LFE/bass routing
is implied. Existing mono strip DSP MUST be reused with bounded histories and
block reads. The unchanged stereo settings MUST reproduce existing console
arithmetic within 2e-12 absolute float error and exact fixture listening PCM.
Unbounded allocations, nonfinite samples, pickle loading and unsupported shapes,
clock rates or layouts MUST fail. The bypass master-input bus adds no processor.

### PRD-04: Safe artifact lifecycle

Build, verify and clean MUST serialize access with a package lock. Publication
MUST use fresh immutable artifact locations and replace the manifest atomically
last, preserving the previously published manifest/artifacts on failure. An owned
journal MUST permit recovery of interrupted pending publication without scanning
or deleting unrelated files. Input changes and existing artifact hash mismatches
MUST fail; corrupt artifacts MUST NOT be silently replaced. Verification MUST
separate valid, missing and corrupt files. Clean MUST delete only inventory-listed
outputs under the generated-artifact root, reject path traversal/symlinks, retain
inputs/recipes/expected hashes and support deterministic rebuilding after deletion.

### PRD-05: Explicit master-input measurements

Injected measurement MUST report per-channel peak/RMS and named-pair correlation,
with undefined values represented explicitly. Loudness MUST use a versioned,
preflighted backend with explicit input layout, tool identity/options and precision.
Integrated loudness, maximum short-term loudness, loudness range and oversampled
true peak MUST have independent analytic/reference checks, including silence,
short material, gain changes, intersample peaks and LFE weighting. Unavailable
measurements MUST NOT become zero or nonstandard JSON NaN/Infinity. Measurements
MUST NOT normalize the retained mix or constitute artistic approval. No universal
loudness target is imposed.

## Acceptance and workflow

`tests/test_production_packages.py` verifies capture lifetime, zero-capture remix,
console parity, immutable revisions, format/path validation, delete/rebuild hashes,
locking, corruption, failed publication and recovery. `tests/test_master_meter.py`
checks analytic/reference signals with declared tolerances. A full-score demo
retains both room packages and original source bytes under ignored build paths.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
Guide: [production packages](../architecture/production-packages.md).
Stories: [durable production](stories/durable-production.md).

Native 48 kHz, final 24-bit/dithered masters, mastering EQ/dynamics/limiting, durable
visual observations and Dolby delivery remain separate increments.
