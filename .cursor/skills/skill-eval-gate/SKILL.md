---
name: skill-eval-gate
description: >-
  Prove a skill change before promoting it with before/after/no-skill isolated
  evals. Use when rewriting or dieting a skill, promoting a skill revision,
  comparing skill candidates, running skill-diet style checks, or when the user
  mentions eval-gated skills, skill evaluation, or PT-SKILL-01.
---

# Skill eval gate

Promote a shorter or updated `.cursor/skills/*/SKILL.md` only when representative
tasks still pass against a frozen baseline — including a **no-skill** condition.

Story: **PT-SKILL-01**. Research:
`docs/inspiration/trouble-skill-evals-and-review-2026-10-29.md`.

This skill is the workflow and quality bar. It does **not** ship a host eval
runner; adapters may live elsewhere (e.g. MechaHarness). If a fresh isolated
agent adapter or reproducible sandbox is unavailable, record the result as
**unverified** — never “passed”.

## When to use

- Editing an existing project skill in a material way (diet, rewrite, trigger
  change, safety-critical guidance).
- Claiming a candidate skill is better (tokens, clarity, currency) than the
  baseline.
- Investigating whether skill text is redundant with tool help/errors.

Skip for typo-only or link-only edits with no behavioural claim.

## Workflow

```text
Skill eval gate:
- [ ] 1. Freeze baseline revision + versioned tasks BEFORE editing the candidate
- [ ] 2. Include hard cases, wrong flags, a should-not-invoke task, and one
        failure the baseline already handles
- [ ] 3. Record host, model, tool versions, skill path, task IDs, expected
        outputs, token accounting, run count
- [ ] 4. Produce candidate SKILL.md (+ conditional references if any)
- [ ] 5. Run fresh isolated sessions: before / after / no-skill (same tasks,
        tools, budgets, scoring)
- [ ] 6. Validate isolation (no alternate skill leakage), path/link integrity,
        and real tool help — not string-only drift checks
- [ ] 7. Rerun the originally motivating failure
- [ ] 8. Promote or reject with a written evidence record
```

## Acceptance rules

1. Every task and scoring rule exists **before** the candidate edit. Test-fixture
   changes are separately reviewed — never silently tuned to pass the candidate.
2. Prefer machine-readable per-task outcomes (calls, tokens, versions, evidence).
   Unknown tool names or ignored flags are **drift**, not silent success.
3. Losing a previously passing **safety-critical** task rejects the candidate
   even if average tokens drop. Noncritical regressions follow an explicit
   threshold policy; a tiny sample is not a universal guarantee.
4. A no-skill baseline exposes redundant guidance. Prefer moving rules that the
   tool’s own help/errors already enforce out of the skill, while keeping the
   tool-level guard.
5. No fresh adapter / sandbox → **unverified**, not passed.
6. Promotion records old/new revisions, per-layer token footprint, per-task pass
   rates, costs, changed references, and accept/reject rationale.
7. Interrupted re-runs stay idempotent on task/run IDs and must not mix results
   from different skill revisions.

## Failure / reject signals

Task fixture contaminated by candidate text; broken reference anchors; tool
version changed mid-eval; zero discrimination (all variants fail); skill never
loaded; dangerous command accepted; partial timeout; unknown token accounting.

## Smoke matrix (when an adapter exists)

Three representative tasks × three conditions × at least three runs. Seed a known
regression that must reject. Keep fake-adapter scoring checks separate from live
agent evaluation reports.

## Do not

- Copy upstream eval scripts blindly into this template.
- Claim pass when isolation was same-context self-check.
- Promote on token savings alone.
- Turn this into a normative MUST in `docs/requirements/` without a real runner
  and an explicit requirements revision (REQ-04 / REQ-06).
