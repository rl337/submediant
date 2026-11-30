# Retained-performance implementation review

Baseline: `acdecb3`. Review input was the uncommitted retained-performance change,
not the drafting conversation. A fresh read-only reviewer received these files:

- Requirements/story/guide: `retained-performances.md`, `reuse-a-performance.md`.
- Source: `source_take_model.py`, `source_takes.py`, `source_capture_model.py`,
  `source_capture.py`, `master_mix_source.py`, `mastering.py`,
  `performance_spool.py`, `production.py`.
- Validation: `test_source_takes.py`, `test_retained_capture.py`,
  `test_master_mix_source.py`, `check_retained_performance.py`.
- Follow-up: `room_illustration.py`, `room_capture.py`, `test_room_illustration.py`.

No external sources were needed. Architecture advice was obtained separately;
the fresh reviewer did not inherit the author conversation or prior advice.

## Findings and resolutions

1. **P2, view recovery outside lock — accepted/fixed.** Metadata recovery could
   delete an active publication's stage before the view acquired its lock.
   Metadata/alias validation now acquires the lock. The regression holds an active
   publication and verifies that a busy view preserves its journal/work file.
2. **P2, spool-volume free space — accepted/fixed.** Only package storage was
   checked. Preflight now checks configured view and actual renderer spool
   locations as well as package storage before source execution.
3. **P2, frame-zero metadata — accepted/fixed.** Stems and captured tracks now
   strictly serialize `origin_frame: 0`; nonzero origins are unsupported.
4. **P2, mix lineage and extent — accepted with explicit legacy scope.** The
   selected extent is now derived from capture/strip tails. New recaptures
   recompute settings/implementation parents. Production-v1 never persisted the
   implementation IDs needed to recompute its opaque final checksum. The reader
   preserves that digest and reports `recorded_only` in import provenance.
   Recomputing today's default IDs or banning a zero digest would not establish
   historical correctness; those approaches were rejected. TAKE-05 and the skill
   now specify the actual two guarantees.
5. **Internal executor test imports — fixed during full regression.** Shared
   block test support now imports the extracted `BlockGraphExecutor`; the
   executor's arithmetic and lifecycle are unchanged.

## Independent follow-up

The reviewer reran all 13 focused tests after resolution and found no remaining
actionable issue. Earlier legacy checks covered six production and 12 mastering
station tests. The reviewer also generated and visually inspected the Rickshaw
schematic: readable physical axes, symbols, heights and boundary legend, with no
invented geometry. The reviewer made no edits.

Readiness is limited to retained performances, independent recapture/master input,
and the initial physical-coordinate schematic. It does not claim native48k,
frequency-dependent/late room response, realistic room props, multichannel final
mastering or target-platform playback.


## Authored kit-study follow-up

The same read-only reviewer independently checked the separate drum-only score,
binding, equipment, both translated scene files, generator and acceptance test.
Eight individual emitters exclude aggregate out; each of four model-2 cardioid
mics receives every emitter exactly once and feeds one console strip. Geometry
translation preserves source/mic offsets and axes. Intercepted generator writes
reproduced every authored JSON file, and both-room recapture passed. Original
ensemble assets were unchanged. No actionable defect remained. The excerpt has
no ride strike: its retained ride endpoint is silent, so the proof does not claim
an audible eight-piece performance. The arrangement guide records that limit.

Final validation:996tests passed (4skipped), documentation checks passed, both fresh-
process proof profiles passed, and both ensemble master inventories verified.
