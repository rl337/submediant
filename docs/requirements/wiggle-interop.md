# Wiggle interoperability

## Scope

Initial compatibility for the Python reboot. The Wiggle implementation and exact versioned fixtures are the reference; a matching feature name does not imply the same execution semantics.

## Requirements

### WIG-01: Versioned graph import

Submediant MUST accept declared supported canonical Wiggle asset, recipe, and sequence versions. It MUST preserve dependency pins and reject unsupported versions or invalid/tampered inputs explicitly. Content digests are integrity checks, not publisher signatures.

### WIG-02: Reproducible audio

The supported audio path MUST preserve graph operations, format semantics, event order, sample-frame timing, gain and mix behavior. It MUST check rendered output against pinned reference fixtures, including cross-boundary input such as room preroll, and report whether parity is bit-exact.

### WIG-03: Audio and video are distinct

Submediant MUST keep audio conformance separate from any audiovisual rendering support. Any video compatibility claim MUST name the supported Wiggle visual format and have reference tests for timing and output. The audio VM alone is not evidence of video support.

### WIG-04: Keep playback and authoring separate

A verified imported sequence MUST be playable without rewriting its authored timing or musical performance. New ChucK-inspired composition workflows SHOULD remain distinct from compatibility playback.

## Workflow

Use [wiggle-conformance](../../.cursor/skills/wiggle-conformance/SKILL.md) when implementing or revising this compatibility lane.
