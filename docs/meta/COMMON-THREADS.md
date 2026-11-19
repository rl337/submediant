# Common threads across `/Users/richard/dev`

Inventory note from consolidating project-local agent meta into this bootstrap.
Project-specific skills (FOLK pipelines, Thora encyclopedia, Taicho buildings,
Session protocol, home_network Swarm, MechaHarness recipe catalogs) stay in
those repos.

## Recurring patterns (generalized here)

| Thread | Seen in | Template landing |
|--------|---------|------------------|
| DI-first; Settings is not a provider bag | coinmageddon, prep, mechaharness, FOLK | `.cursor/rules/di-first.mdc`, `.cursor/skills/di-config-ownership/` |
| Docs layout + README stays short; sync on API change | mechaharness, pyiv | `.cursor/skills/project-docs/` |
| Fixture / matrix tests over clone `test_*` functions | mechaharness (+ taicho coverage bar) | `.cursor/skills/data-driven-tests/` |
| User stories as acceptance + docs | mechaharness | `.cursor/skills/user-stories/` |
| Unambiguous basenames in listings | mechaharness | `.cursor/rules/unambiguous-names.mdc` |
| Secrets + local runtime under `.env/` | taicho, this template | `.cursor/rules/env-secrets.mdc`, `.env/README.md` |
| Normative MUST/SHOULD requirements with IDs | june, mechaharness | `.cursor/skills/write-requirements/`, `docs/requirements/` |
| Docker for reproducible CLI/tests | coinmageddon, session, taicho | `.cursor/skills/docker-dev-workflow/` |
| `run_checks.sh` + PR CI gate | coinmageddon, pyiv, taicho | `.cursor/rules/validation-gates.mdc`, `docs/requirements/validation-and-ci.md` |
| Build artifacts under `build/` | pyiv | `.gitignore`, `docs/requirements/validation-and-ci.md` |
| Work → Right → Practice (ub-mode) | [unclebob/ub-mode](https://github.com/unclebob/ub-mode) | `.cursor/rules/work-right-practice.mdc`, `.cursor/skills/ub-mode/`, `docs/requirements/engineering-practice.md` |
| Eval-gated skill edits; fresh-context design review | Trouble → skill-diet, Elephant-Goldfish Model | `.cursor/skills/skill-eval-gate/`, `.cursor/skills/fresh-context-review/`, `docs/inspiration/trouble-skill-evals-and-review-2026-10-29.md` |

## Left project-local on purpose

Creative pipelines, product ownership splits (June↔MechaHarness), game domain
rules, network inventory, and library-specific host contracts. Derive those
after bootstrap when the stack is known.
