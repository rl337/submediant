# Procedural audio infrastructure

## Ownership

Submediant owns reusable synthesis, typed definitions, mixing and injectable
renderers. Local production projects own instantiated palettes, catalogs,
arrangements, scores, soundboards and delivery orchestration.

## FOL-01: Production-independent engines

The event-source and chip-music engines MUST operate on explicitly supplied typed
definitions without importing a production catalog, selecting a sound by game ID,
or reading private scores. Public tests MUST use small original fixtures and run
without `local-music/` or prior build output. Production regression tests and
complete instantiated sound kits MUST remain in the local music repository.

## FOL-02: Deterministic bounded event synthesis

Sound definitions MUST freeze their layer inventory and validate extent, envelope,
channel and work bounds before rendering. Explicit seeds MUST determine noise and
variation independently of previous executions. Mixing MUST preserve occurrence
timing and gains and reject truncation. Periodic beds MUST use their declared
period; spectral sound design MUST NOT be presented as calibrated physical behavior.
The current implementation is offline float synthesis at 24 kHz, not a realtime
or block-streaming contract.

## FOL-03: Typed note-driven electronic scores

Chip scores MUST retain exact sample clocks, explicit patch bindings, authored
expression and finite voice/release/delay support. Cyclic rendering MUST fold every
finite sample into the period without dropping wrapped tails. Pitched expression
MUST integrate frequency through time. Unsupported string articulation and pitched
percussion expression MUST fail explicitly. The palette is not hardware emulation.

## FOL-04: Configuration and retained identities

Owning Config hooks MUST permit actual renderer substitution without a parallel
registry. Production export provenance MUST identify the actual installed engine
implementation and private producer code. Package separation MUST preserve rendered
samples; changed provenance metadata does not justify changing audio or claiming
new acceptance. Generated output stays under `build/`; source media remains owned
by its production or reference corpus.

## Acceptance anchors

`tests/test_sound_effects.py` covers seeded overlapping events, phase, periodic
beds and injected substitution. `tests/test_chip_music_studio.py` covers typed
score round trips, expression, exact cyclic tails and actual substitution.
Ukulele bends remain governed by UKU-01 and `tests/test_ukulele_bends.py`.

Workflow: [procedural audio](../../.cursor/skills/procedural-audio/SKILL.md).
Guide: [production separation](../guides/procedural-audio.md).
