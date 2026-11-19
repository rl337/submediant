# Engineering practice (Work → Right → Practice)

## Motivation

Agents need a shared change discipline so “done” means working, then sound,
then reported — without inventing a new process per chat. Adapted from
[unclebob/ub-mode](https://github.com/unclebob/ub-mode) for this bootstrap.

Agent procedure: `.cursor/skills/ub-mode/SKILL.md`.
Always-on reminder: `.cursor/rules/work-right-practice.mdc`.

## Requirements

### ENG-01: Phased changes

Code changes MUST proceed in order: make it work, then make it right, then
practice (summary / optional commit). Agents MUST NOT expand “make it right”
into unrelated refactors unless the user asked.

### ENG-02: Smallest honest edit

Agents MUST prefer the smallest edit that solves the stated problem and keep
one decision in one place (see also `core` rule).

### ENG-03: Tests before production change

When an honest automated test is practical, agents SHOULD write a failing test
before changing production code, see it fail for the expected reason, then make
the smallest change that passes. Agents MUST NOT add low-value tests that would
pass if the code returned nothing useful.

### ENG-04: Behavior over implementation

Tests SHOULD call code the way its user does and assert user-visible results.
Prefer fixture/matrix styles from `data-driven-tests` when covering decision
spaces.

### ENG-05: Subtract before add

Agents SHOULD remove complexity that blocks the change before adding new
abstractions.

### ENG-06: Root causes

Bug fixes MUST reproduce the failure and address the cause. A guard that only
hides the crash is not sufficient.

### ENG-07: Validation entrypoint

Agents SHOULD prove changes with the project `run_checks` (or documented
equivalent) when it exists — see `validation-and-ci.md`.

### ENG-08: Optional structural quality gates

When crapper / dryer / mutator (or project equivalents) are available, agents
SHOULD use them during “make it right.” Projects MUST NOT treat those tools as
mandatory for every bootstrap-derived repo.

### ENG-09: Commit and push

Agents MUST commit or push only when the user explicitly asks. Commit messages
SHOULD state why; include how the change was proved when non-obvious.

## Acceptance anchors

1. A typical code change session cites Work → Right → Practice (rule or skill).
2. Derived repos can omit crapper/dryer/mutator and still satisfy ENG-01–ENG-07
   and ENG-09 via tests + `run_checks`.
3. Agents do not push unprompted.
