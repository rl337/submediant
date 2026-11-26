# Reuse physics code with instrument-specific parameters

A shared implementation does not require shared numbers. The magnetic parent
uses the existing GuitarPhysicsCompiler; each child binds damping, excitation,
pickup observation, electrical filtering and every other model field explicitly.
No arithmetic or native defaults change during structural extraction.

Run `python3 scripts/instrument_study.py physics-hierarchy parameterize OUTPUT CANDIDATE...`
to extract compatible standalone magnetic or endpoint/body acoustic candidates.
It emits a pinned structural parent, full leaf overrides and resolved profiles.
The existing modeler `from-template` and `build-template` commands consume these
files. Other candidate families fail explicitly until their adapters are supported.
The extraction completion proves typed profile equality, not audio validation.

Run `python3 scripts/instrument_study.py physics-hierarchy verify-parameterization build/shared-guitar-v1 OUTPUT`
for the historical guitar correction. It restores complete independent fits through
the parent, checks exact floating and PCM output for all 28 registered exposed
clips, and rechecks all eight retrospective scoring rows against historical full
diagnostics. Source, environment, renderer, manifests and recordings are checked.
Original evaluation and reserved files are not opened. Old artifacts remain intact;
the new sidecar archives current code and pins its historical inputs.

The verified run `build/parameterized-guitar-reviewed` retained slopes 0.0032 and
0.0204 in their respective leaves. Parent-induced error is zero. Reference loss
remains 0.021754004118875122 for the Shiny/Cedar reference and 0.009803298230112788
for Emily, exactly equal to the independent fits. Thus the penalty from the tied
coefficient disappears; reference-model mismatch does not. Restoring just one
coefficient into the pooled fit would leave its compensating parameters changed.

Use the project physics-parent-extraction skill when identifying reusable mechanisms.
Its structural/frontmatter checks and this concrete workflow have been exercised;
comparative isolated before/after/no-skill behavioral evaluation is unverified.
Shared numerical defaults still require separate evidence. Native gain, coupling
and availability outside a model profile are not absorbed into this parent.
