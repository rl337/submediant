# V2a observation compiler implementation review

Date: 2026-11-30. Baseline: `0068dc6` plus the working-tree V2a modules, fixtures
and tests. Status: independent code review and resolution check passed in the
[logical planning scope](observation-planning-v2a.md). Persistence, physical artifact
verification, numerical analysis execution/qualification and video release acceptance
remain separate later gates.

## Review package

A fresh read-only reviewer received only the public V2a implementation brief and:

- `src/submediant/observation_plan_model.py`
- `src/submediant/observation_planning.py`
- `tests/test_observation_planning.py`
- `tests/test_observation_derivations.py`
- `tests/support/observation_plan_cases.py`
- `tests/fixtures/observation-plans/production-cases.json`
- The V2 architecture plan, RPF-06/10/11/12 and six-purpose production stories.

No author conversation, private reasoning or prior advisor verdict was supplied.
The reviewer examined typed invariants, scope/completeness, resource accounting,
clock/precision/branch compatibility and false-readiness risks. It ran focused
reproductions and tests using the repository `.venv`; no edits or further delegation.
The architectural advisor had independently reviewed the proposed needs/capabilities/
inventory boundaries before implementation, establishing their distinct meaning and
allowing a bounded authored catalogue rather than requiring a legacy adapter now.

## Findings and resolutions

1. **P2: duplicate semantic correlation channels — accepted/fixed.** Different
   encodings of the same mono subject/channel no longer count as two distinct inputs.
   Validation uses subject/channel identity independently of fidelity. Regression
   rejects the float64+PCM16 duplicate while retaining genuine paired inputs.
2. **P2: aggregate bypasses input alignment — accepted/fixed.** Catalogue validation
   now checks every metric input against declared timeline constraints after all
   offers are known. Raw placement0/placement1 cannot become a falsely aligned
   correlation by adding an aggregate. Regression checks both offer orders.
3. **P2: exponential comparison ancestry — accepted/fixed.** Stage DAG validation
   and ancestry traversal use iterative processing/visited nodes. The reviewer
   reproduced rapidly increasing work with overlapping ancestry; a48-node shared-
   ancestor regression now completes in the normal focused suite.

No findings were rejected. The reviewer rechecked the fixes, ran the then13 focused
tests successfully and reported no remaining concrete issue in the focused scope.

Additional author hardening commits full ancestor-lineage identity in each claimed
inventory descriptor; changed grandparents cannot hide behind unchanged leaf ports.
Acquisition observer work and subsequent derivation work have separate budgets;
direct metrics and FFT workspace are accounted for. The reviewer checked these
changes in its resolution pass. Later focused cases add promotion gaps, direct-
observer budgets, distinct metric windows sharing one acquisition and genuine
inapplicability; the focused suite now has16 tests.

## Validation and scope

- Six presets, including both room and mastering comparison variants, are exercised
  over scratch/release mode and scratch-only/release-intent acquisition choices.
- Optional reference and solo contribution metadata, source/future readiness,
  same-name wrong-branch/parent/timeline descriptors, whole/partial aggregate bins,
  units/fidelity/channel conversion refusal and every budget category have fixtures.
- Config overrides change actual planning selection and rejection behavior.
- `scripts/check_observation_plan.py` compiles the real padded-booth typed song,
  binding, studio and room scene with source/block/capture/master execution trapped.
  It binds real left/right console ports, preserves one release-intent acquisition
  ID across scratch/release rendering, and keeps its empty inventory pending.
  Its JSON files are planning reports, not saved observation artifacts.
- Documentation checks and `git diff --check` passed. The final stable-source full suite passed: **1017 tests run,4 skipped**,
  in250.387s. Results are in `build/observation-v2a/unittest.log`;
  previous V1 results do not establish these new V2a checks.

Reports explicitly remain conditional on later verification/analysis qualification.
A producer offer does not imply a retained artifact; a claimed hash is not a byte
check. Default resource policy bounds observation work under declared assumptions,
not total DSP/render process memory or universal performance. Old package guards
and audio execution paths are unchanged. Generated reports/logs remain in ignored
`build/observation-v2a/`.
