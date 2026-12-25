# Agent guide

This repository is **Submediant**, a Python composition and rendering project descended from a ChucK-inspired prototype. The first milestone is faithful Wiggle VM interoperability; preserve the distinction between importing an authored performance and composing a new one.

## Before you change anything

1. Read this file and `.cursor/rules/` (always-apply rules first).
2. Check `docs/requirements/` for any constraints that already exist.
3. For note-driven equipment, musical bindings or recursively composed panels, read [the equipment requirements](docs/requirements/equipment-performance.md) and `equipment-studio-development`.
4. Before changing studio/model/injection boundaries, read [the studio requirements](docs/requirements/studio-execution.md) and the `studio-development` skill.
5. Before changing compatibility behavior, read [the Wiggle interoperability requirements](docs/requirements/wiggle-interop.md) and the `wiggle-conformance` skill.

## Where things live

| Kind | Location |
|------|----------|
| Always-on guidance | `.cursor/rules/*.mdc` with `alwaysApply: true` |
| Opt-in / stack guidance | `.cursor/rules/*.mdc` with `alwaysApply: false` (e.g. Docker workflow) |
| Repeatable workflows | `.cursor/skills/<name>/SKILL.md` (canonical); `.agents/skills/` (Codex discovery wrappers) |
| Product / tech requirements | `docs/requirements/` |
| Non-normative research | `docs/inspiration/` (REQ-04 — not authority) |
| Architecture notes | `docs/architecture/` |
| Why these skills exist | `docs/meta/COMMON-THREADS.md` |
| Editor defaults | `.vscode/`, `.editorconfig` |
| Local compositions, source assets, and renders | `local-music/` (ignored except its README) |
| Deliberately shared original music | `examples/` and `tests/fixtures/` |
| Secrets / local env | `.env/` only (gitignored + dockerignored; see `env-secrets`) |

## Production coordination

Use `submediant projects` for maintained production metadata, validation, card
preparation and reviewed source snapshots. Read
[production project requirements](docs/requirements/production-projects.md) and
[the workflow](docs/sphinx/production-projects.rst). Keep source projects separate
from capture/mix `production.json` packages. Exchange immutable artifact editions
and explicit clocks/coordinates for score → scene → spatial-audio work; never
infer a sibling checkout or execute its scripts. Adopt existing sources in place.
Transfers preserve originals and releases; Git and deployment remain manual.

## Skills

| Skill | Use when |
|-------|----------|
| `bootstrap-new-project` | Starting a new repo from this template |
| `di-config-ownership` | Studio service options and pyiv Config hooks |
| `luthier-modeling` | Physical modeling, performance-matched studies, percentile diagnostics and revalidation |
| `physics-parent-extraction` | Parameterized physics reuse with exact leaf/render parity; no implicit tying of coefficients |
| `equipment-studio-development` | Note-driven equipment, composite instruments, bindings and complete panels |
| `studio-development` | Typed song/album models, reusable studios, compatibility and performance isolation |
| `project-docs` | Writing or syncing `docs/` + README |
| `procedural-audio` | Event/chip synthesis, authored bends and private production separation |
| `data-driven-tests` | Fixture matrices instead of clone tests |
| `user-stories` | Acceptance stories tied to validation |
| `acceptance-tests` | Enforce [STORY-01 through STORY-04](docs/requirements/executable-stories.md) for Luthier2 stages, source links, controls and guide checks |
| `write-requirements` | Normative MUST/SHOULD under `docs/requirements/` |
| `docker-dev-workflow` | Reproducible CLI/tests via Docker |
| `ub-mode` | `/ub-mode` — Make it Work → Right → Practice (see also `work-right-practice` rule) |
| `skill-eval-gate` | Before/after/no-skill evals before promoting a skill revision |
| `fresh-context-review` | Independent spec review with no author-context leakage |
| `wiggle-conformance` | Importing, rendering, or verifying Wiggle assets and sequences |
| `submediant-single-packaging` | Finishing a serialized single: cover art, sourced liner notes, and a square PDF booklet |

## Writing new meta

- **Rules** — short, enforceable, one concern per file. Use `alwaysApply: true` sparingly.
- **Skills** — procedural “how to do X” with clear trigger descriptions in frontmatter.
- **Requirements** — durable decisions and constraints (must/should), not chat notes. Follow `write-requirements` and `docs/requirements/requirements-style.md`.
- **Requirements → skills** — when requirements are added or change, create or update `.cursor/skills/` in the same effort (see `.cursor/rules/requirements-skills-sync.mdc`).

## Do not

- Put new local musical projects outside `local-music/` or force-add its contents. Promote reviewed original examples or fixtures explicitly; see [music workspaces](docs/requirements/music-workspaces.md).

- Commit anything under `.env/` (except the tracked `.env/README.md`), or put secrets anywhere else in the tree.
- Claim interoperability from a listening comparison alone; prove the supported scope with fixtures.
- Commit complete private sessions or rendered albums merely to run tests; use a distributable example fixture and store generated output under ignored build paths.
