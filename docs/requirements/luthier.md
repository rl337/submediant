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

### LUT-07 — Dependency-injected extension boundaries
New or migrated Luthier workflows MUST receive their compiler, renderer,
measurement, fitting and reporting dependencies through typed constructors.
Owning Config subclasses MUST expose replacement hooks and immutable options;
configuration MUST NOT carry mutable per-run state. Injectors MUST stay at
composition boundaries, not inside scientific services. CLI commands MUST adapt
arguments to requests and publish results without owning scientific algorithms.
No global service locator, string-keyed service registry or executable import
path in user JSON is permitted. Explicit supported-format dispatch at decoding
and composition boundaries remains appropriate.

Each migrated path MUST demonstrate a real injected replacement affecting its
execution, independent configurations, preserved default numerical behavior and
explicit rejection of unsupported capabilities. Existing closed family adapters
remain migration work; this requirement does not claim universal family support.

### LUT-08 — Family and observation semantics
Family physical descriptions and resolved performance controls MUST retain typed,
versioned meanings and units. Shared orchestration MUST NOT assume independent
notes, fixed linear body convolution, a fixed number of strings, or a universal
mapping from loudness to pressure. New mechanisms MUST be implemented through
owning injected services, not family-name branches spread across study logic.
Reuse MUST preserve complete leaf coefficients and declared capabilities.

Physical excitation, resonator state, observation/recording models, and
reference-conditioned corrections MUST be distinguished. Candidate snapshots MUST
identify which stages are needed for standalone playback and which require a
reference. Promotion, parameter fitting, parent extraction and audition remain
separate operations. Future instrument scenarios are design checks, not approved
implementations or claims of physical completeness.

### LUT-09 — Discoverable commands
New and migrated Luthier commands MUST be separate pyiv command objects exposed
through one entry point. Discovery/help MUST NOT open corpora, initialize solvers
or perform fitting. Command inventory MUST distinguish packaged workflows from
checkout-only historical adapters; checkout availability MUST NOT imply a corpus
or fitted artifact is present. Adapters MUST preserve argument and exit behavior.
Configuration failure MUST prevent execution; command cleanup MUST run once.
The existing `instrument_study.py luthier` entry point MUST remain compatible.

### LUT-10 — Luthier2 experiments

Follow [STORY-01 through STORY-04](executable-stories.md) for current Luthier2 behavior
and [STORY-05](story-narratives.md) for each narrative, including archived stories.

Each experiment MUST follow this order.

1. State a falsifiable hypothesis. Freeze inputs, controls, metrics, thresholds,
   regression limits and the decision rule before observing results.
2. Build the measurement into Luthier and check its units and reference.
3. Freeze comparison evidence before implementing the intervention. Choose
   the comparison that answers the stated question.
   - **Change from current behavior** requires a saved measurement from
     unchanged code with per-case inputs, implementation identity and metrics.
   - **Agreement with an external target** may substitute a real-world sample,
     published measurement or independent simulation for the previous sample.
     Freeze the reference, units, uncertainty, alignment, preparation and
     absolute tolerance. This design alone cannot establish improvement.
   - **Improvement toward a target** requires both. Score the unchanged code
     against the frozen target and preserve its measurements.
4. Implement the intervention in isolation and repeat the same measurement.
5. Pair every case with its frozen comparator, report deltas and apply the
   declared rule. Verify or refute the hypothesis for the declared scope.
   Missing, incompatible or invalid evidence leaves the experiment inconclusive.

External sources MUST retain origin, rights, role and content hash. Match
observables and operating conditions. A microphone recording cannot directly
verify contact force. Document any transformation and its uncertainty.

Retain failures. Changed criteria require a new protocol and baseline.
Exploratory probes MUST remain labeled as such. Verification alone does not
promote a candidate to production.

### LUT-11 — Native family integration and attribution

Each adopted mechanism MUST use Submediant domain types, typed constructor
injection and owning Config hooks. Keep alternate implementations opt-in and
identify resolved algorithms and parameters. State MUST be local to a session
or component. Document upstream project, revision, idea, local owner and scope.
Distinguish analytical studies, preview models and equipment playback. Credit
alone MUST NOT be treated as a license for code or data reuse.

## Acceptance anchors

`tests/test_luthier_families.py` exercises injected replacements, native family
types, preview behavior, conditional wear, isolated capture and block replay.
See [family components and credit](../guides/luthier2.md).


For LUT-10, keep each investigation in the [experiment stories](stories/luthier2-experiments.md)
with its controls, acceptance criteria, linked evidence and immutable replay
revision. Retire one-off scripts and commands after recording the result.
Keep reusable capabilities in typed services with replacement tests.
See the [experiment log](../inspiration/luthier2-experiments.md).

`tests/test_luthier_commands.py` exercises LUT-07/09 through the actual command
entry point, analyzer/comparison replacements, default isolation and lifecycle.
LUT-08 describes the extension boundary for subsequent family work; it does not
add a new instrument family. Existing native piano support remains governed
by its equipment requirements. See the
[extension guide](../guides/luthier-extension.md) and
[architecture boundary](../architecture/luthier-extension-boundaries.md).

`tests/test_luthier_body_feed.py` covers neutral, bypass/muted, fixed resonators and compensation parity.
`tests/test_luthier_experiments.py` covers opt-in source invariants and selection helpers.
`tests/test_luthier.py` verifies shared schemas, excess-frequency accounting,
explicit preparation, immutable outputs and CLI routing. Existing reference-band
and matched-analysis tests cover the underlying numerical and lifecycle services.
The [Luthier guide](../guides/luthier.md) distinguishes implemented commands from
pending experiments. Follow the [Luthier skill](../../.cursor/skills/luthier-modeling/SKILL.md).
