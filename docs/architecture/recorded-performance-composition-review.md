# Recorded performance input and booth review

Baseline: `0068dc66c356ccad7df7e1c055a1adfa5712d83e`.
Scope: planned Performance/resolver/compositor contract plus an actual authored
booth example using existing capture services. Typed Performance input and
cross-room composition are not claimed implemented.

## Independent input manifest

A fresh read-only reviewer received the following files and no author conversation
or earlier advisor findings:

- `docs/requirements/recorded-performance-composition.md`.
- `docs/architecture/recorded-performance-composition.md`.
- `docs/requirements/stories/compose-recorded-performances.md`.
- Affected rendering-profile, mastering-station and retained-performance requirements.
- Equipment/studio development skills' new PERF procedures.
- The padded-booth scene, guitar equipment, score and binding JSON files.
- `tests/test_padded_booth.py` and `scripts/check_padded_booth.py`.
- Supporting existing room/compiler, source/capture, selected-mix reader, mastering
  and musical-performance modules.

Public task context was the request for an isolated padded booth, a reusable
recorded Performance, typed mastering input and cross-room composites. No external
sources were needed for the authored model or contract review.

## Findings and resolution

The reviewer found no blocking issue. The selected-bus/editable-track distinction,
explicit composite timing/routing, preserved room sound, repeated-leaf/cycle
contrast, common clocks, deterministic summation, lineage grades and separate
rebuild guarantees were consistent. Current booth qualification actually captures
both controls from saved emissions with source execution blocked; it compares
paths and verifies parent hashes. Physical isolation claims remain out of scope.

One nonblocking observation was accepted: the first demo helper retained compiled
paths/scene identity without the authored geometry file. The helper now snapshots
both authored room scenes in the outer proof directory, verifies typed scene
identities and inventories room/compiled-recording hashes. The guide distinguishes
that outer-directory guarantee from existing capture-package contents. No package
schema or historical identity was retrofitted.

The reviewer rechecked this change and found no new issue. A related clarification
explicitly distinguishes an unresolved composite's immutable recipe identity from
the resolved PCM hash established by accepted materialization.

## Validation and readiness

The focused recording/capture/mix/booth suite passed25tests. Documentation checks
passed. The booth demo generated both captures, schematics and PCM16 previews,
verified unchanged emissions with source factories blocked, and reproduced both
capture/mix artifact inventories after deletion. Local documentation links are
checked separately. The full suite passed997tests (4skipped); the completion
ledger records the same outcome.

Ready for Performance resolver prototype planning, and for use of the authored
booth example within the existing broadband early-reflection model. No measured
soundproofing, native48k, completed composite engine or new standard-rendering
conformance is asserted.
