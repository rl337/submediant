---
name: user-stories
description: >-
  Write acceptance-oriented user stories that tie behavior to personas,
  implementation touchpoints, and validation. Use when adding user-facing
  behavior, acceptance criteria, or when the user mentions user stories or
  persona narratives.
---

# User stories

A story is a persona completing one observable task. Write the walk and its
acceptance steps together. Use [existing personas](../../../docs/personas.md).
Skip this workflow for internal edits with no behavior change.

## Authoring

[STORY-05 · Self-contained persona motivation and review in isolation for every story](../../../docs/requirements/story-narratives.md)

For Luthier2 follow [STORY-01 through STORY-04](../../../docs/requirements/executable-stories.md).
For each new or changed user-visible claim, edit one JSON stage under `tests/fixtures/acceptance/<suite>/`.
See [a studio example](../../../tests/fixtures/acceptance/playback/010_taloneth_ride_blocks.json).
Name a stable lowercase `id`, `persona` slug and a short outcome in `title`.
Use `archive` for the owning [historical ID](../../../docs/requirements/stories/luthier2-experiments.md).
One archive entry may need multiple independent stages. For new behavior
without an archive entry, use `requirement` with the applicable LUT ID from
[the Luthier requirements](../../../docs/requirements/luthier.md). Supply exactly one of the two fields.

- **Description** walks through the starting situation, action and observable
  outcome in plain language. Keep flags, code names and paths out of the narrative.
- **Implementation** identifies the current operations, modules, injected
  services and controls that fulfill the claim. Supply `sources` as a unique
  array of current product paths, for example `["src/submediant/player_reach.py"]`.
- **Validation** states the proof, units, tolerances, adverse cases and limits.
  Name any additional fixture or unit checks. Keep executable `steps` alongside it.
  In `control` explain which independent reference or negative case catches a false pass.

Use the [acceptance tests skill](../acceptance-tests/SKILL.md) to implement
and run the steps, regenerate the guide and detect drift. Never hand-edit the
generated guide. Preserve original revisions, attribution and refutations.
If private evidence is unavailable, mark that comparison unverified and track
the gap. A narrower executable claim may stand on its own.

Outside Luthier2 follow the owning suite's conventions. Keep stable IDs,
description, implementation and validation together. Link [requirements stories](../../../docs/requirements/stories/)
to actual checks and keep existing fixtures synchronized. Significant story or
design changes use [fresh review](../fresh-context-review/SKILL.md).
Material skill changes use the [evaluation gate](../skill-eval-gate/SKILL.md).

[Luthier2 partial migration checklist](../../../docs/guides/luthier2-partial-migrations.md)
