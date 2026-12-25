# User story narratives

## STORY-05 — Explain the motivation in every story

Every user story in every suite MUST make sense to someone unfamiliar with
Submediant who reads only its narrative. This includes executable, planned
and historical stories. Use the story's own Description, narrative paragraph
or equivalent field. Preserve each suite's implementation and validation format.

The narrative MUST explain in plain language

- who the person is in this situation and what they are trying to accomplish,
- what problem or opportunity brought them here, including any background
  needed to understand it,
- why the outcome matters to that person, such as the decision it informs or
  what goes wrong if they cannot rely on it, and
- what they do, what they can observe and how that helps them decide.

Introduce unfamiliar terms where they matter. A persona name, role label or
list of actions alone cannot explain the motivation. Readers MUST NOT need
another story, a persona biography, a shared introduction, an experiment ID,
implementation notes or acceptance criteria to supply missing context.
Repeat background wherever needed. Similar or identical passages across
stories are welcome. Keep the decision and outcome specific to each story.

## Review in isolation

Authors and reviewers MUST read each narrative by itself. Can a newcomer
explain whose problem this is, why it matters, what the person tries and
what the result would tell them? Rewrite the narrative if any answer relies
on material outside it. Keep planned behavior conditional, failures visible
and unverified outcomes open. A passing automated test establishes the
tested behavior. Narrative clarity requires a reader's judgment.

### Example

“Taloneth raises a guitar rib and compares two previews” describes an action
but leaves the reader guessing why it matters.

“Taloneth is deciding whether guitar builders can use a simplified sound
preview to choose how tall to make a reinforcing strip inside the guitar.
Two previews can sound almost identical even when the simplified one hides
the small change a builder needs to hear. He raises the strip, plucks the
same note in the full and simplified models and compares how much each sound
changes. If the preview loses that difference, he needs the full model for
this decision.”

See the [authoring workflow](../../.cursor/skills/user-stories/SKILL.md),
[acceptance workflow](../../.cursor/skills/acceptance-tests/SKILL.md) and
[Luthier2 executable story requirements](executable-stories.md).
