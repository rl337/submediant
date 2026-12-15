---
name: project-docs
description: >-
  Create and maintain project documentation under docs/ and keep README short.
  Use when writing, updating, restructuring, or reviewing docs; syncing README;
  architecture notes; guides; reference pages; or docs/requirements/.
---

# Project docs

`docs/` is the source of truth. `README.md` stays a short entry surface.

## Layout (adapt names to the stack)

```text
docs/
  index.md           # TOC / home (optional but preferred)
  architecture/      # or architecture.md — design and boundaries
  guides/            # task-oriented how-tos
  reference/         # stable contracts (CLI, API, types)
  requirements/      # normative MUST/SHOULD
  inspiration/       # non-normative research (REQ-04); not authority
  adr/               # decision records (optional)

README.md            # pitch, install/quick start, links into docs/
AGENTS.md            # agent entry — link skills/rules, do not duplicate long guides
```

| Audience | Location |
|----------|----------|
| Maintainer agents | `.cursor/skills/`, `.cursor/rules/` |
| Humans + agents (product truth) | `docs/` |
| Downstream consumers (libraries) | optional `agent-skills/` kept in sync with public APIs |

## Workflow

```text
Docs task:
- [ ] 1. Audience + type (guide / reference / architecture / requirement / ADR)
- [ ] 2. Read current code + existing docs
- [ ] 3. Create or update the page (kebab-case filenames)
- [ ] 4. Update docs/index.md TOC if needed
- [ ] 5. Touch README only if the entry surface changed
- [ ] 6. Verify commands, paths, and env names against the repo
```

After public behavior changes: update `docs/reference/` (or requirements) first, then guides, then architecture if the design shifted. Do not invent APIs — read the code.

## Writing rules

- Lead with what the reader can do, then how.
- Use real module/CLI paths.
- No secrets in examples; point at `.env/` + tracked examples instead.
- Prefer relative links inside `docs/`.

## Published documentation links

Follow [DOC-01 through DOC-03](../../../docs/requirements/documentation-urls.md)
when changing the Sphinx site or preparing blog citation links.

- Preserve published page paths and API object/member anchors on `api.html`.
  Use explicit labels for new citation sections and list their canonical URLs
  in `docs/sphinx/documentation-links.rst`. Addresses show latest documentation,
  not frozen historical behavior.
- Retain old entries in `tests/fixtures/documentation-urls.json`; add new
  published pages and explicit targets. If material moves, leave compatibility
  pages and anchor aliases at the original locations.
- Use `literalinclude` for executable Python examples so displayed and checked
  programs agree. Document PCM formats, WAV containers, and result lifetimes.
- Run `python scripts/check_documentation.py` with the docs extra installed
  before publication. It checks retained targets, root exports, CLI help, and
  the exact PCM examples as well as the warnings-as-errors Sphinx build.

## Production cards

Follow [PCD-01–04](../../../docs/requirements/production-cards.md) when featuring a
production or preparing video-credit QR assets. Keep the stable production ID
and canonical page independent from display title and edition hashes. Preserve
older page anchors. Include notes, attempted experiments and outcomes, model
limits, attributed artwork, small labelled audio auditions and measured plots.
State gain and parameter differences for comparisons. Build media explicitly
through `scripts/build_production_card_assets.py`; verify its content cache and
the copied HTML audio files rather than relying on private renders. Excerpts
must preserve full-performance state. Keep audio controls accessible, without
autoplay and with a download link. Record edition/clip/credit timing separately.
Generate canonical-address QR PNG/SVG with four-module quiet zones; keep logos
beside the code. Check decoding after video encoding at presentation size and
check the deployed URL separately. Report an unpublished destination explicitly.

## Production project workflow

Production-project documentation follows [PJP-01–06](../../../docs/requirements/production-projects.md).
The [published workflow](../../../docs/sphinx/production-projects.rst) covers
source adoption, score/scene/mix handoffs, card preparation and reviewed snapshots.

## Executable Python API documentation

Follow VAL-05 in `docs/requirements/validation-and-ci.md`. Explain hierarchy roles,
owning Config hooks, units/defaults, validation and lifecycle in source docstrings.
Use cheap deterministic `>>>` examples and real injected overrides. Run
`luthier docs check` or `python scripts/check_documentation.py`; both use the
canonical `docs/sphinx` site and preserve published targets. Inspect
`build/docs/luthier/coverage.json`; static declarations and generated signatures
are not authored explanations or proof of supported instrument capabilities.
Keep generated inventories under build, and publication in the existing workflow.
