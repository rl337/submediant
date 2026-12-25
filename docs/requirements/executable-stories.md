# Executable user stories

A story explains how a persona completes a task and proves the stated outcome.
[STORY-05](story-narratives.md) applies to every narrative in every suite.
STORY-01 through STORY-04 below add the Luthier2 execution contract.

## STORY-01 — One source per claim

New or changed user-visible behavior MUST have an owning executable stage.
An author MUST give each independently falsifiable claim a stable ID, an
[existing persona](../personas.md), title and exactly one provenance link.
Use the [archive ID](stories/luthier2-experiments.md) for a migration.
For new behavior with no historical entry, cite its existing [LUT requirement](luthier.md)
in `requirement` instead. This MUST NOT increase the archive migration count.
The JSON stage in [the suite directory](../../tests/fixtures/acceptance/)
owns the prose and runnable steps together. A single investigation can
support several stages. Unmigrated entries MUST remain visible in the backlog.

## STORY-02 — Description, Implementation and Validation

Description MUST explain the starting situation, the persona’s motivation,
the action and why the observable outcome matters. Apply the
[standalone reading check](story-narratives.md#review-in-isolation) to this field alone.
Implementation MUST identify current product operations
and link the files they exercise through a nonempty, unique list of repository
paths in `sources`. Validation MUST state the comparison, thresholds, units
where applicable and scope. The `control` field MUST explain a negative case
or independent reference capable of detecting a false pass. Reviewers MUST
check that the steps actually support the claim. File existence alone cannot
establish that a mechanism ran.

## STORY-03 — Execution and isolation

Each stage MUST start with a fresh Config. Test adapters MUST use typed
constructor injection and expose reusable operations with declared observations.
Production code MUST remain independent of story IDs, case grids and verdicts.
Each step MUST supply an operation, arguments and nonempty expectations.
The runner MUST reject unknown operations, unrecognized metrics, missing
observations and failed comparisons. A change in configuration MUST be
verified on the active execution path. The candidate MUST NOT supply its own
reference. Use [LUT-10](luthier.md#lut-10--luthier2-experiments) for new experiments.

## STORY-04 — Publication and evidence

CI MUST reject invalid stages, unresolved product links, misplaced fixtures
and drift in the [generated guide](../guides/luthier2-acceptance.md).
CI MUST execute the stages in addition to validating their structure.
The author MUST preserve historical revisions, credits and verdicts.
Missing inputs MUST remain unverified. A passing narrower claim MUST NOT
supersede a refuted or incomplete investigation.

## Acceptance anchors

[Catalog checks](../../tests/test_acceptance.py) cover STORY-01 through
STORY-04. [Stage execution](../../tests/test_acceptance_stages.py) covers
STORY-03 and STORY-04 including the studio negative control.
Use the [authoring skill](../../.cursor/skills/user-stories/SKILL.md)
and [acceptance workflow](../../.cursor/skills/acceptance-tests/SKILL.md).
