# Trouble inspiration: evaluation-gated skills and fresh-context design review

Status: **candidate research incorporated as opt-in skills**; not yet normative project-template requirements (REQ-04).
Reviewed: 2026-10-29. Incorporated: 2026-11-01. Owner: **project-template** (development-agent prompts, rules, skills and behaviour).
Capability IDs: **TR-20261029-SKILL-EVAL** and **TR-20261029-FRESH-REVIEW**.

### Incorporated

| Candidate | Landing |
|-----------|---------|
| PT-SKILL-01 | `.cursor/skills/skill-eval-gate/` |
| PT-REVIEW-01 | `.cursor/skills/fresh-context-review/` |

No MUST/SHOULD under `docs/requirements/` yet — no reproducible eval runner ships in this template. Missing adapters still mean **unverified**, never “passed”.

## Source and version map

1. Trouble skill-diet discovery: https://rl337.org/trouble/posts/2115538529468207485.html ; archived JSON https://github.com/rl337/trouble/blob/main/posts/2026/10/28/2115538529468207485.json ; original https://x.com/LLMpsycho/status/2115538529468207485 .
2. Upstream skill-diet: https://github.com/nicobailon/skill-diet ; implementation https://github.com/nicobailon/skill-diet/blob/main/SKILL.md , https://github.com/nicobailon/skill-diet/blob/main/references/diet.md , https://github.com/nicobailon/skill-diet/blob/main/references/tool-skills.md , https://github.com/nicobailon/skill-diet/blob/main/scripts/eval.mjs . Read-file blob SHAs during this audit: SKILL.md 8535f0754f20ebae1550c45e47dacda6ff98b098, diet.md 3665348e0db1bcb5124ad7ee5588cc92f32a3853, eval.mjs 6e59eb15cfd9f00268f8abc233055a32f5dc0f5b.
3. Trouble fresh-review discovery: https://rl337.org/trouble/posts/2115396040417505736.html ; archive https://github.com/rl337/trouble/blob/main/posts/2026/10/28/2115396040417505736.json ; original https://x.com/ArthurLiu0725/status/2115396040417505736 .
4. Google Elephant-Goldfish Model (EGM): https://github.com/google/elephant-goldfish-model ; https://github.com/google/elephant-goldfish-model/blob/main/README.md ; design/review skills under https://github.com/google/elephant-goldfish-model/tree/main/skills ; upstream announcement https://opensource.googleblog.com/2026/10/introducing-elephant-goldfish-model-plugin.html . Inspected README blob SHA f48fe5e1adcc65e468999a35b19b1b15d53ca024.
5. Adjacent source to investigate, not a finding here: https://rl337.org/trouble/posts/2115660960728047630.html and https://github.com/MiniMax-AI/mcode-stack (developer workflow skills).

## Source mechanisms and limitations

**skill-diet** separates facts by when the agent actually needs them: trigger description (session-level), core SKILL.md (on invocation), reference files (case-specific), tool help/schema (on tool selection), and tool errors/checkers (on failure). The tool-drift check is not string matching alone: commands and flags must be exercised or verified against source. Its full-diet protocol records token sizes and real consumption; inventories consumers; creates evaluation tasks **before** rewriting; compares before/after/no-skill in isolated agent sessions; checks rule preservation; and rejects a candidate that misses a previously passing task, degrades statistically, or has contaminated skill reads. The evaluation adapter records answer, input/output/cache tokens, tool calls, work directory and task result. The script calibrates that the intended skill is loaded and no-skill runs are clean; runs multiple tasks/repeats; reports pass rates, tokens, turns, files read and wall time; fails on MISS, WORSE or WARN. The project claims 70–80% token reductions on some skills without lower test scores, but **we have not reproduced this claim**.

**EGM** uses a context-rich drafting agent and reviewers that receive only the proposed document and explicitly referenced sources, not the drafting conversation. It separates brainstorming, drafting, review, resolution, documentation bootstrap and drift reports. Review requires genuinely fresh subagent contexts; if the host cannot provide them, the system stops rather than silently reusing the author's context. The human chooses architectural trade-offs and approves the design. This is an independent critique pattern, not evidence that all reviews are unbiased or that tests can be skipped.

## Project-template baseline inspected

- https://github.com/rl337/project-template/blob/main/AGENTS.md lists current skills and requires agents to consult requirements.
- https://github.com/rl337/project-template/blob/main/.cursor/skills/user-stories/SKILL.md already defines stable ID, persona, narrative, implementation and validation, but no fresh-context review or paired agent-skill evaluation.
- https://github.com/rl337/project-template/blob/main/.cursor/skills/write-requirements/SKILL.md separates non-normative inspiration from normative requirements and requires a corresponding skill update when normative requirements change.
- https://github.com/rl337/project-template/blob/main/docs/requirements/requirements-style.md REQ-04 and REQ-06 explicitly enforce those boundaries.
- A targeted search for eval/review skill implementation and a check of open PRs returned no matching project-template capability or open PR as of 2026-10-29. Absence from search is not a full proof of absence; the implementing agent must refresh this audit.

**Coverage:** partially specified maintenance of skills and user stories; **new** candidate behavioural requirement for evaluation-gated skill revisions; **new** candidate review workflow for isolated fresh-context design critique. These belong in project-template, not June's operational scheduler or MechaHarness's generic execution primitives. If a generic evaluation runner is later needed across multiple hosts, that reusable substrate may be proposed separately to MechaHarness.

## Candidate PT-SKILL-01: prove a skill change before promoting it

**User story:** As a developer maintaining project skills, I want proposed changes to an agent skill tested against representative real tasks, including a no-skill baseline, so that a shorter or more current skill is promoted only when it retains the behaviour users depend on.

**Setup:** Select a real project-template skill with a reproducible CLI/tool or documentation task. Freeze a baseline revision and versioned test tasks before editing. Include common calls, difficult syntax, safety-critical constraints, wrong flags, a task that should not invoke the skill, and at least one failure that the baseline skill handles. Record host, model, version, tool version, skill path, task IDs, expected outputs, token accounting and run count.

**Action:** Produce a candidate SKILL.md plus conditional references, then run fresh isolated agent sessions under before, after and no-skill conditions with the same tools, tasks, budgets and scoring. Validate adapter isolation (no installed alternate skill leakage), path/link integrity and actual tool help. Rerun the originally motivating failure.

**Observable acceptance:**
1. Every task and scoring rule exists before the candidate edit; changes to tests are separately reviewed, never silently tuned to make the candidate pass.
2. The runner emits a machine-readable per-task outcome, calls, tokens, version and evidence references. Unknown tool names or ignored flags are classified as drift, not silently accepted.
3. A candidate that loses a previously passing safety-critical task is rejected even if its average token cost is lower. Noncritical regressions follow a documented statistical/threshold policy; do not claim a three-run sample establishes a universal guarantee.
4. A no-skill baseline makes it possible to identify redundant guidance. Where the tool's own error/help provides the rule reliably, the agent may move text out of the skill while retaining that tool-level guard.
5. If an eval cannot run because a fresh agent adapter or reproducible sandbox is unavailable, the result is **unverified**, never “passed”.
6. Promotion records old/new revisions, per-layer token footprint, per-task pass rates, costs, changed references and the reason for accepting or rejecting the candidate.
7. Re-running an interrupted evaluation is idempotent with respect to task/run identifiers and cannot mix results from different skill revisions.

**Failure cases:** task fixture contaminated by candidate text, broken reference anchor, tool version changed mid-eval, zero task discrimination (all variants fail), skill never loaded, a dangerous command accepted, partial timeout, unknown token accounting.

**Potential implementation:** Landed as opt-in `.cursor/skills/skill-eval-gate/` (host adapters remain outside this template). Use skill-diet's adapter/calibration, before/after/none matrix and source-of-truth hierarchy as patterns; do not copy its script blindly. If adopted as a MUST/SHOULD requirement, update docs/requirements and the matching skill in the same change per REQ-06. No runner is installed here yet.

**Test fixture outline:** Three representative tasks × three conditions × at least three runs for smoke testing; explicit seeded known regression must reject; fake adapter validates scoring and contamination checks deterministically; live agent results are a separately reported evaluation.

## Candidate PT-REVIEW-01: independent specification review with no author-context leakage

**User story:** As a developer preparing a significant design or user-story change, I want an independent reviewer to evaluate a self-contained specification from only the document, cited sources and repository state, so that unstated assumptions and hidden dependencies are caught before implementation.

**Setup:** Author produces a spec with acceptance criteria, implementation touchpoints and source map. Create a fresh reviewer context containing only that spec, exact permitted source references and the checked-out code snapshot. Keep the author's private conversation, draft chain of thought and prior reviewer verdicts out of the reviewer's context.

**Action:** Reviewer independently identifies unsupported claims, ambiguous acceptance criteria, missing negative cases, source-version mismatch and integration risks. Author then resolves findings with explicit accept/reject/defer rationale. For important revisions, a second fresh reviewer checks the final document.

**Observable acceptance:**
1. The reviewer input manifest enumerates exactly what was provided, including code commit and source URLs; no implicit author-history access.
2. The review produces typed findings with location, severity/impact, evidence and a reproducible question or counterexample; “looks good” without checks is not sufficient.
3. The author resolution log preserves both accepted and rejected findings, with reasons. Reviewers cannot silently rewrite normative requirements.
4. When fresh-context execution is unavailable, the workflow records a blocked independent-review stage rather than calling a same-context self-review independent.
5. A seeded spec missing a required failure scenario must yield a finding; a self-contained control spec should not be penalised for information that is explicitly out of scope.
6. Final readiness includes a test that a new implementation agent can locate sources, understand the setup and determine whether acceptance passes without the author's chat.

**Potential implementation:** Landed as opt-in `.cursor/skills/fresh-context-review/` (manifest + typed findings). EGM's separated brainstorm/draft/review/resolve and drift-report patterns are useful; this template stays agent-neutral and does not require any one plugin. MechaHarness may later own a generic context-isolated review recipe; project-template owns the development-agent instructions and quality bar.

## Integration with the Trouble discovery workflow

Use these two candidate stories as the **quality gate for inspiration PRs themselves**. Before submitting a story dossier, a fresh-context reviewer should be able to reconstruct the source claim, distinguish it from repository facts, and identify concrete tests. The project-template user-stories skill currently has the right fields; this adds the missing evidence and evaluation discipline without creating a second story vocabulary.

**Deferred:** The MiniMax mcode-stack source may overlap both stories; inspect its actual skills and current project-template files before adding anything. Normative MUST/SHOULD and a shipped eval runner remain deferred. Stable ledger IDs TR-20261029-SKILL-EVAL and TR-20261029-FRESH-REVIEW are maintained in rl337/trouble's proposed state/inspiration-watch-ledger.json.

Cross-repository discovery ledger draft PR: https://github.com/rl337/trouble/pull/38 . Other resulting draft PRs: https://github.com/rl337/mechaharness/pull/37 , https://github.com/rl337/project-template/pull/1 , https://github.com/rl337/june/pull/26 .
