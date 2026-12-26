---
name: acceptance-tests
description: >-
  Author, run and validate executable persona acceptance tests, Luthier2
  fixtures, DI action adapters, negative controls and generated story guides.
---

# Acceptance tests

Enforce [STORY-01 through STORY-04](../../../docs/requirements/executable-stories.md).
Use [user stories](../user-stories/SKILL.md) for behavior changes. Skip for
unrelated internal comments. Keep unit tests for edge cases and archive
integrity checks separate from executable acceptance.

## Exercise behavior

[STORY-05 · Self-contained persona motivation and review in isolation for every story](../../../docs/requirements/story-narratives.md)

1. Freeze the comparison and thresholds under [LUT-10](../../../docs/requirements/luthier.md#lut-10--luthier2-experiments).
   Preserve refuted results. Missing private inputs leave a comparison unverified.
2. Author `tests/fixtures/acceptance/<suite>/<slug>.json` with nonempty `steps`.
   Link active implementation files in the `sources` array under `src/submediant/`.
   For example, a ride control links `src/submediant/percussion_preparation.py`.
   Check that each file belongs to the executed operation.
   Describe the independent or negative check in `control`. Verify it against the steps.
   Each step has `do` (an exposed verb), `with` (keyword arguments), and
   `expect` (observations with one comparator each, `eq`, `lt`, `lte`, `gt` or `gte`).
   All steps must pass. Use independent expected values. Never generate a
   control from the candidate under test.
3. Drive the real product through [typed actions](../../../tests/acceptance/).
   Declare each verb and its metric names in the adapter’s `OBSERVATIONS` mapping.
   Run `python -m acceptance check` before rendering to reject unknown metrics.
   Extend shared verbs only for new operations. Inject collaborators via
   AcceptanceConfig hooks. Keep IDs, thresholds and per-case programs out of
   production. Start each stage with fresh state.
4. Verify the effective settings during execution. For a block reduction,
   check both observed block sizes and nonzero audio equality. Exercise the
   default twice as an invalid comparison. Demonstrate that dropping the
   override fails the positive case even when audio matches.

## Verify from the checkout

```sh
export PYTHONPATH=src:tests
python -m acceptance run taloneth_ride_blocks
python -m acceptance sync
python -m acceptance check
python -m acceptance run
python -m unittest test_acceptance
```

Sync writes [the generated guide](../../../docs/guides/luthier2-acceptance.md).
Check validates bindings and guide freshness. Run executes behavior. Reject
unknown IDs and flags, including `sync --force`. Report IDs, controls, failures
and gaps independently of the historical verdict.

See the [adverse substitution tests](../../../tests/test_acceptance.py),
[third migration review](../../../docs/inspiration/luthier2-story-acceptance.md#third-migration-and-skill-review),
[fourth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#fourth-migration-and-skill-review),
[fifth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#fifth-migration-and-skill-review),
[sixth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#sixth-migration-and-skill-review),
[seventh migration review](../../../docs/inspiration/luthier2-story-acceptance.md#seventh-migration-and-skill-review),
[eighth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#eighth-migration-and-skill-review),
[ninth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#ninth-migration-and-skill-review),
[tenth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#tenth-migration-and-skill-review),
[eleventh migration review](../../../docs/inspiration/luthier2-story-acceptance.md#eleventh-migration-and-skill-review),
[twelfth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#twelfth-migration-and-skill-review),
[thirteenth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#thirteenth-migration-and-skill-review) and
[fourteenth migration review](../../../docs/inspiration/luthier2-story-acceptance.md#fourteenth-migration-and-skill-review)
for worked examples of independent controls, missing measurements and disconnected paths.

[Luthier2 partial migration checklist](../../../docs/guides/luthier2-partial-migrations.md)
