---
name: luthier-modeling
description: Run Submediant physical-model fitting, reference-conditioned comparisons, spectral diagnosis or accepted-instrument revalidation through Luthier. Use for modeling studies, not ordinary score rendering.
---

# Luthier

When extending Luthier code or commands, follow LUT-07–09 and
[the extension guide](../../../docs/guides/luthier-extension.md). Discover commands
with `luthier list --json` (or the existing script bootstrap). Distinguish native
services from historical checkout adapters. Use owning Config hooks and typed
constructor dependencies; command objects are composition boundaries, not physics
implementations. Prove actual injected replacement and default parity. The
mandolin/piano/voice scenarios in the architecture guide are design checks only.
This additive guidance has not undergone isolated before/after/no-skill evaluation.

Read `docs/requirements/luthier.md`, `spectral-analysis.md` and the relevant
instrument-family requirements before designing a study. Use the repository's
`scripts/instrument_study.py luthier` entrypoint; run subcommand help before use.

- Register corpus/source hashes, licenses, roles, objective version, render budget
  and stop conditions. Keep unknown dimensions as hypotheses.
- For supported target-conditioned generations, extract and freeze observed
  timing, pitch and amplitude controls before fitting. Apply identical controls
  to every candidate; report coverage/fallbacks and retain flat counterfactuals.
  Do not infer pressure from loudness as ground truth or flatten percussion decay.
- Use `matched register/controls/fit/analyze/report/audit` for the existing bowed
  workflow. Use `compare` for explicitly prepared equal-support clips; its
  preparation declaration alone does not establish verified matching.
- Lead with reference-percentile reporting. Share reference-only edges across
  candidates and across a complete dynamic triplet. Retain full-spectrum error,
  excess energy and fine/harmonic diagnostics. Use `--legacy-absolute` only for
  the historical comparator. Do not change historical optimizer objectives.
- Freeze winners before nontraining evaluation. Preserve every failure and
  candidate-selection rule; examined data is development, not fresh validation.
- For the bounded bowed experiments (LUT-05), use `experiments register` then
  `experiments run`. Keep the exact incumbent bundle feasible, distinguish local
  from broad source corrections, and retain constant-proxy/non-bite texture
  controls. Read `docs/guides/luthier-bowed-experiments.md` before extending a grid.
- For body excitation (LUT-06), use `body-feed register/run/audit` and read
  `docs/guides/luthier-body-feed.md`. Freeze training-only body-energy scalars,
  preserve source/modes/T60, retain raw and muted controls, and verify cached
  mixes against native renders. Do not infer decay from cropped sustain clips.
- Audit artifact hashes and native deterministic replay. Revalidate accepted
  native definitions without retuning or promotion; historical backfill commands
  do not establish current-native acceptance.
- Report licensing, geometry, recording-chain and unsupported-adapter gaps.
  Put generated artifacts under a new build/ path. No automatic promotion.

See `docs/guides/luthier.md` for implemented commands and pending experiments.

For Luthier2 follow LUT-10 in order. Register the hypothesis, controls and
verdict rule, build the measurement and freeze the comparator before implementing
the intervention. Use the current implementation for change, a qualified
external sample for absolute agreement, or both for improvement toward a target.
Preserve provenance, rights, units, preparation, hashes and uncertainty. Report
paired deltas, failures and a scoped verdict. Keep exploratory probes separate.

Start Luthier2 work from the [investigation plan](../../../docs/inspiration/luthier2-plan.md).
Check [evidence holds](../../../docs/inspiration/luthier2-plan.md#evidence-holds)
with `python scripts/luthier2_queue.py --evidence` and retry prerequisites with `--retests`.
For shared mechanisms see [ARCH01 body ownership](../../../docs/architecture/physics-instrument-hierarchy.md#arch01-body-ownership)
and the [physics parent extraction skill](../physics-parent-extraction/SKILL.md).
See the [experiment stories and replay revisions](../../../docs/requirements/stories/luthier2-experiments.md) and [batch skill reviews](../../../docs/guides/luthier2.md#batch-skill-reviews).
For piano work see [contact, support and partial measurements](../../../docs/guides/luthier2.md#batch-eighteen--piano-contact-and-support)
and the [fixed and moving carrier comparison](../../../docs/guides/luthier2.md#batch-33--measuring-moving-partials).
For tuning trajectories, block cutoff changes and impulse-calibrated
pressure, see [continuous controls and calibrated pressure](../../../docs/guides/luthier2.md#batch-34--continuous-controls-and-calibrated-pressure).
For signed string returns, panel pressure and native cutoff prediction see
[reflections and receiver controls](../../../docs/guides/luthier2.md#batch-35--reflections-and-receiver-controls).
When authorized, dispatch independent subagents early for related investigations.
Give each a separate question, fixed base and isolated workspace or file scope.
Keep references and baselines independent of candidate edits. One integrator
owns shared files and links each completed checkbox to the evidence.
Add a matching plan item for each new gap or ranked trial. Use the
[acceptance tests skill](../acceptance-tests/SKILL.md) to prove supported
behavior independently of historical research verdicts.

For Luthier2 research, update the [project and reference register](../../../docs/inspiration/luthier2-sources.md)
with each discovery. Keep the pinned source, description, findings, each
Submediant gap and its test in the relevant project block. Record new reference
data and limitations there and include the update in the study commit.

Apply LUT-11 when adopting external ideas. Record project, revision, mechanism,
local owner and limits in docs/guides/luthier2.md. Use Submediant types and
typed constructor dependencies through the owning Config. Test replacement
through real execution, fresh state and unchanged defaults. Check `list --json`
and `compare --help`. Replay archived commands in their pinned checkout. Distinguish measurement-only paths from
studio implementations and preserve the exact saved comparator.

For dimensional physical-guitar requests (PMO-15), start from
`examples/instruments/modeler-stiff-guitar.json`. Keep the six courses in
string order. Check equal pitches across different voices, open tension,
fixed pickup extent and a zero-shape bridge control. See the archived G01
and G02 stories for replay with fresh output files. Verify modeler build, audit
and fresh candidate playback. Distinguish bending loss and local energy
transfer from body radiation. See [PMO-15](../../../docs/requirements/physical-modeler.md).

[Luthier2 partial migration checklist](../../../docs/guides/luthier2-partial-migrations.md)
