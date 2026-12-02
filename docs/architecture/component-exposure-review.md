# Component exposure review and validation

Date: 2026-11-30. Baseline commit: `0068dc66c356ccad7df7e1c055a1adfa5712d83e`.
Review target: current uncommitted exposure implementation, not only that baseline.

## Architectural advice

The existing recording architecture advisor reviewed the proposed API boundary
before implementation. It recommended mandatory single-family visual requests,
complete seven-family contracts, truthful common layouts, explicit graph policies
and preservation of audio ComponentDefinition constructors/identity. Those choices
were adopted. Missing observations do not trigger fallback or fabricated data.

## Fresh review input manifest and scope

A separate reviewer received no author conversation or prior reviewer verdicts.
Its initial file manifest named `component-exposure.md`, RPF-07,
`equipment_representation_model.py`, `component_representations.py`,
`equipment_representation.py`, `observation_views.py`, the exposure/V1 tests and
both retained-view proof scripts. Its advisor environment had no read-only filesystem
access, so the review was explicitly limited to supplied text rather than presented
as a complete workspace review.

The supplied package contained the specification/acceptance summary, exact model
validation and seven-layout declarations, graph traversal, coverage/manifest logic,
observation validation and footprint/placement excerpts, plus a test-matrix summary.
The reviewer received fresh-context-review instructions. Unseen integration/file
completeness was not independently verified; final execution and visual checks
remain the primary agent's responsibility.

## Findings and resolutions

- Medium, input validation: non-GRAPH requests accepted arbitrary non-GraphLayout
  objects because the original Boolean equivalence only tested isinstance.
  Accepted: non-GRAPH now requires exactly None; regression added.
- Medium, input meaning: POLAR requests could include an unused retained signal.
  Accepted: model-only polar views reject a signal reference; regression added.
- Low, specification ambiguity: an atomic graph has no expanded occurrences for
  boundary/descendant policy. Accepted: document its fixed graph-boundary layout,
  require the API policy uniformly and reject nonexistent descendant overrides.
- Requested follow-up coverage: nested outer override with separately selected
  inner boundary, actual edge endpoints, occurrence observation metadata and
  unchanged audio identity. Accepted and exercised by tests.

The supplied-text reviewer reported no unresolved confirmed defect and judged
those supplied contracts sufficient for a cold implementer. Confidence in broader
integration was explicitly limited by unavailable file access. No findings were
rejected or silently deferred as completed.

## Qualification

`tests/test_component_exposure.py` checks every checked-in studio/example component
contract, all seven families on atomic/composite fixtures, invalid API choices,
unknown overrides, unavailable data, explicit graph occurrences, native observation
meaning, one-sample spectrum rejection, provider injection and stable audio identity.
Migrated V1 tests retain typography, routing and overflow checks. Actual recording/
master tests and fresh-process replay qualify integration with retained observations.

`scripts/check_equipment_views.py` produces actual retained numeric, meter, polar,
waveform, spectrum, face and expanded graph examples, with DSP trapped and original
hashes unchanged. Native-size PNG conversions were inspected for readable labels,
controls, axes and graph wiring. The new waveform/spectrum plots are measured signal
views, not claims of newly implemented physical transfer-response models.

The documentation checker and full regression suite are run before delivery.
Five-second plate scheduling and video composition remain separate work; generic
truthful faces do not claim bespoke physical artwork for every device.

Final validation: full regression suite **1041 tests run, 4 skipped**, all passing;
**7 focused exposure tests** passed including the final nested-boundary regression;
documentation checks passed. Both actual retained-view proofs passed, including two
fresh replay processes, persistent analysis-cache reuse, trapped audio factories
and unchanged source/audio hashes. Proof outputs are under ignored
`build/component-exposure-final/` and `build/component-exposure-replay/`.
