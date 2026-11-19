---
name: ub-mode
description: >-
  Disciplined change workflow: First Make it Work, then Make it Right, then
  Practice. Use when the user runs /ub-mode, asks for the reduced principles,
  Uncle Bob mode, or wants TDD / root-cause / subtract-before-add discipline on
  a change. Adapted from unclebob/ub-mode for this template.
---

# ub-mode

Every change follows:

1. **First Make it Work**
2. **Then Make it Right**
3. **Practice**

Normative stubs: `docs/requirements/engineering-practice.md`.
Always-on reminder: `.cursor/rules/work-right-practice.mdc`.

Upstream inspiration: [unclebob/ub-mode](https://github.com/unclebob/ub-mode)
(companion tools optional — see Make it Right).

---

# First Make it Work

## Laziness Protocol

- One decision lives in one place.
- Ship the smallest edit that solves the problem.

## Foundational Thinking

- Get the data shape right before you write the logic.
- Do first whatever helps every later phase.
- If a concurrent writer would matter, do not share state.

## TDD

- Write the failing test before you change the code.
- See it fail for the reason you expect.
- Make the smallest change that makes it pass.
- If an honest test is impractical, do not write a bad one — prefer
  `data-driven-tests` matrices when covering a decision space.

## Redesign From First Principles

- Do not bolt a new requirement onto the old design.
- Ask what you would have built if it had been there from the start; deliver
  that design in pieces.
- If the change is a durable constraint, update `docs/requirements/` and sync
  skills (`requirements-skills-sync`).

## Attack the Premise

- When two fixes that share one premise fail the same gate, write that premise
  in one sentence and count which actors hold the imbalance.
- Remove the assignment.
- Do not start another fix until you have done that.

## Subtract Before You Add

- Take complexity out before you add anything.

## Outcome-Oriented Execution

- Aim at the end state you can check.
- A break in the middle is allowed when you planned it and can undo it.

## Build the Lever

- If the work is not obvious at a glance, build the tool that does it.
- Do one unit by hand, then make the tool match that unit.

## Architecture

### Model the Domain

- Put the domain in a structure that makes illegal states impossible.
- Maintain a glossary of domain terms when the domain is non-trivial.
- If the code is already clear and local, leave it.

### Boundary Discipline

- Check the data where it enters. Inside, trust it.
- Keep business logic in pure functions when practical.
- For pyiv DI projects, keep Settings slim — see `di-config-ownership`.

### Type System Discipline

- Make the illegal value impossible to write.
- Parse outside data once, where it comes in.
- Do not silence the type checker / compiler.

### Make Operations Idempotent

- Running twice, or after a crash halfway through, ends in the same state.

### Separate Before Serializing Shared State

- If they do not need the same mutable thing, give each its own.
- If they do, allow one writer, and enforce that in the structure.

---

# Then Make it Right

## Fix Root Causes

- Reproduce it. Fix the cause. A guard that only hides the crash is not a fix.

## Sequence work into verifiable units

- Finish one small unit and check it. Then start the next.
- Prefer the project `run_checks` entrypoint (`validation-gates`).

## Test Behavior, Not Implementation

- The test calls the code the way its user does and checks the result that
  user would see.
- If the test would still pass when every function returned nothing, throw it out.

## Optional quality-gate tools

When these CLIs are installed and relevant to the stack, use them; otherwise
rely on `run_checks` + focused behavior tests. Do **not** block bootstrap
projects on missing tools.

| Tool | Intent | Upstream |
|------|--------|----------|
| **crapper** | Keep functions under CRAP 10 (split and/or test) | [unclebob/crapper](https://github.com/unclebob/crapper) |
| **dryer** | Eliminate duplication ranked ≥ 0.8 | [unclebob/dryer](https://github.com/unclebob/dryer) |
| **mutator** | Cover uncovered code; kill surviving mutants; delete dead code | [unclebob/mutator](https://github.com/unclebob/mutator) |

## Refactoring

- Pin what the code does. Change the structure. Prove the behavior did not change.

---

# Practice

## Keep a Log

- Keep a short log of actions and why.
- On completion, report the log (or an equivalent summary): what changed and
  how you proved it.

## Guard the Context Window

- Keep the main thread small.
- Send bulk exploration elsewhere; keep the summary.

## Worktree Cleanup

- Reclaim what is safe to remove only after confirming nothing in use needs it.
- Uncommitted work waits for a user decision.

## Commit and Push (template override)

- Commit and push **only when the user explicitly asks**.
- When committing: small ordered commits; message says **why**; include how you
  proved it when non-obvious.
- Do not push to main/remote unprompted.

---

# Completion checklist

```text
ub-mode:
- [ ] 1. Work: smallest edit; honest failing test when practical
- [ ] 2. Right: root cause; behavior checks; optional quality gates if present
- [ ] 3. Practice: summary/log; commit/push only if requested
```
