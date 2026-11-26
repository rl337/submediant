# Luthier modeling and analysis

Luthier is Submediant's physical modeling and reference-conditioned analysis pipeline.
It orchestrates existing injected physics, rendering and analysis services; it is
not a replacement synthesis engine. The CLI owns orchestration, analyzers own
measurement protocols, and instrument definitions own synthesis parameters.

## Requirements

### LUT-01 — Reproducible lifecycle
Studies MUST register inputs, corpus eligibility, roles, objective versions,
render budgets and stop conditions before fitting. They MUST freeze candidates
before nontraining evaluation and preserve source/control/input hashes. Existing
examined material MUST NOT be relabeled fresh validation. Output MUST use new
artifacts under build/; analysis MUST NOT promote or mutate accepted instruments.

### LUT-02 — Performance-conditioned preparation
Target-conditioned fitting, evaluation, preparation and auditions MUST use the
same frozen, supported reference-derived timing, pitch and amplitude controls
across candidates. Reports MUST expose tracking coverage, fallbacks and a flat
counterfactual. Inferred pressure, bow position and geometry MUST remain labeled
hypotheses, not observable controls. Percussion decay MUST remain a model property;
matching MUST NOT replace its natural decay with the reference envelope. A generic
supplied-clip comparison MUST declare its preparation status and MUST NOT claim
that declaration proves verified matching.

### LUT-03 — Percentile reporting and metric migration
New paired reports MUST lead with SPC-09 reference-energy percentile bands,
retain full DC–Nyquist discrepancy and within-band error, and freeze reference-only
edges across candidates. Cross-dynamic contrasts MUST use one shared reference
partition for the complete triplet. Silent references MUST report unavailable or
fail explicitly. Absolute eleven-band reports MAY remain explicit legacy views.
Historical objectives and artifacts MUST remain reproducible; optimizer changes
require a new objective version. Lower scores under a different partition MUST
NOT be presented as model improvement. Fine-spectrum and harmonic diagnostics
remain necessary to explain errors hidden by aggregate shares.

### LUT-04 — Revalidation and uncertainty
Accepted-instrument revalidation MUST identify the current native definition and
reference corpus, preserve sound and parameter values, and distinguish historical
candidate backfills from current-native evaluations. Missing adapters, corpus
licenses, measurements and confounded recording chains MUST remain explicit.
Texture proxies MUST NOT be represented as identified physical pressure laws.

### LUT-05 — Bounded bowed-source experiments
Localized corrections MUST preserve unaffected coefficients and exact neutral
behavior, report energy increases and compare with the broad incumbent separately.
Dynamic fitting MUST retain the exact incumbent bundle and freeze its joint
shape/contrast selection rule before evaluation. Event texture experiments MUST
preserve reference controls, include non-bite windows, and compare selected timing
against a frozen constant or shuffled proxy. They MUST NOT imply measured force.
Selected native candidates MUST preserve deterministic block rendering and strict
serialization. Changing a reporting partition MUST NOT silently change the
historical texture-fitting objective.

### LUT-06 — Body-excitation isolation
Body-feed tests MUST keep source and performance controls, body modes and decay
parameters fixed. Compensated and raw selection rules MUST be declared separately;
compensation MUST be derived on training data and frozen for evaluation. Body
energy compensation MUST NOT be labeled per-note or perceptual loudness matching.
Reports MUST retain direct/body ratios and whole-output changes, expose unavailable
compensation, and pin injected options and factory identities. Body-muted and
unchanged controls MUST remain available. Cached stem recombination MUST be checked
against native compensated rendering. Cropped sustained clips MUST NOT establish
body T60 or distinguish room decay from instrument ringing.

## Acceptance anchors

`tests/test_luthier_body_feed.py` covers neutral, bypass/muted, fixed resonators and compensation parity.
`tests/test_luthier_experiments.py` covers opt-in source invariants and selection helpers.
`tests/test_luthier.py` verifies shared schemas, excess-frequency accounting,
explicit preparation, immutable outputs and CLI routing. Existing reference-band
and matched-analysis tests cover the underlying numerical and lifecycle services.
The [Luthier guide](../guides/luthier.md) distinguishes implemented commands from
pending experiments. Follow the [Luthier skill](../../.cursor/skills/luthier-modeling/SKILL.md).
