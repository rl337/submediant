---
name: fresh-context-review
description: >-
  Independent specification review with no author-context leakage. Use when
  preparing a significant design or user-story change, reviewing inspiration
  dossiers, requesting fresh-context or EGM-style critique, independent design
  review, or when the user mentions PT-REVIEW-01 or fresh reviewer context.
---

# Fresh-context review

An independent reviewer evaluates a self-contained specification from **only**
the document, cited sources, and repository state — not the author’s drafting
chat — so unstated assumptions and hidden dependencies surface before
implementation.

Story: **PT-REVIEW-01**. Research:
`docs/inspiration/trouble-skill-evals-and-review-2026-10-29.md`.

Stay agent-neutral: do not require any one plugin. Patterns from Elephant-Goldfish
Model (separated draft/review/resolve) are useful; this skill owns the quality
bar for development-agent instructions.

## When to use

- Significant design, architecture, or user-story changes.
- Inspiration PR / story dossiers that claim source fidelity.
- Any review where same-context self-critique would hide author assumptions.

## Workflow

```text
Fresh-context review:
- [ ] 1. Author finishes a self-contained spec (acceptance, touchpoints, source map)
- [ ] 2. Build a reviewer input manifest: exact files, commit SHA, permitted URLs
- [ ] 3. Spawn a fresh reviewer context with ONLY that package — no author chat,
        draft CoT, or prior reviewer verdicts
- [ ] 4. Reviewer emits typed findings (location, severity/impact, evidence,
        reproducible question or counterexample)
- [ ] 5. Author resolves each finding: accept / reject / defer + rationale
- [ ] 6. For important revisions, a second fresh reviewer checks the final doc
- [ ] 7. Readiness: a new implementation agent can locate sources and judge
        acceptance without the author’s chat
```

## Acceptance rules

1. The reviewer input manifest enumerates everything provided (code commit +
   source URLs). No implicit author-history access.
2. “Looks good” without checks is insufficient. Findings are typed and evidence-
   backed.
3. The resolution log keeps accepted **and** rejected findings with reasons.
   Reviewers must not silently rewrite normative requirements.
4. When fresh-context execution is unavailable, record a **blocked** independent-
   review stage — do not relabel same-context self-review as independent.
5. A seeded spec missing a required failure scenario must yield a finding; a
   control that explicitly scopes something out must not be penalised for that
   omission.
6. Final readiness includes whether a cold implementation agent can proceed from
   the package alone.

## Finding shape (minimal)

| Field | Purpose |
|-------|---------|
| `location` | Section / claim / path |
| `severity` | Impact if wrong |
| `evidence` | Cite spec line, source, or repo fact |
| `question_or_counterexample` | Reproducible challenge |
| `resolution` | accept / reject / defer + why (author) |

## Do not

- Feed the reviewer the author’s private conversation or prior verdicts.
- Treat blocked fresh review as passed.
- Require Google EGM or any single host plugin.
- Promote inspiration notes to `docs/requirements/` authority without an explicit
  requirements revision (REQ-04).
