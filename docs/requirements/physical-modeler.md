# Unified physical modeler

The offline modeler owns compilation, optional calibration and evidence. Its
output is an immutable experimental instrument candidate. A candidate factory
creates fresh unparented Submediant audio components. Equipment adaptation and
placement remain separate operations; a completed experiment is not acceptance.

## PMO-01 — Explicit descriptions and supported physics

A request MUST use strict bounded versioned declarative JSON and typed family
hypotheses. It MUST distinguish physical evidence, authored or inherited effective
parameters, calibration policy and observation processing. Descriptive text MUST
NOT silently create equations or defaults. Unsupported physics MUST fail explicitly.
No corpus MUST produce a prior with no acoustic-validation claim. Known equations,
frequency anchors, units, approximations and unknown dimensions MUST remain visible.

## PMO-02 — Optional corpus and bounded calibration

Corpus entries MUST declare source, licensing, processing, exposure, pitch/voice,
frequency anchor, content hash and train/evaluation/reserved role. Reserved files
MUST NOT be opened by ordinary modeling. Identical content MUST NOT cross roles.
Evaluation MUST NOT select or retune candidates. Fitting MUST use a named supported
family method, bounded actual residual calls, cancellation and explicit fallback
when no converged improvement exists. Partial coverage MUST NOT silently modify
untrained exact-pitch bars. Shared string parameters MAY affect unobserved notes;
that is interpolation/extrapolation, not validation of those notes.

The first corpus interface accepts explicitly onset-aligned isolated PCM clips:
mono 24 kHz, PCM16/32, two seconds for bars or 900 ms for strings. Other formats,
segmentation, conditioning and performance fitting require explicit adapters.

## PMO-03 — Standalone candidate and deterministic execution

Candidate artifacts MUST contain complete executable model data and content,
request and runtime implementation identities. Playback MUST NOT require a corpus,
physical solve or optimization execution. Audio components MUST have fresh state,
bounded preparation and scheduling, supported-note validation and complete tails.
Sparse bar candidates MUST remain auditionable without a complete native marimba
inventory. Missing pitches MUST fail. Native equipment conversion MUST validate
its inventory and renderer requirements; it MUST NOT place or register equipment.
Existing packaged instruments and legacy rendering MUST remain unchanged.

## PMO-04 — Snapshot and override

An existing supported instrument profile, candidate or physical request MAY seed a
new model. Inheritance MUST be flattened into immutable resolved values. Derivation
MUST preserve a hashed starting-request snapshot and explicit overrides, reject
unknown fields and validate the resolved request. Arrays MUST be explicitly
replaced rather than ambiguously merged by index. Original inputs MUST remain
unchanged. Reports MUST distinguish inherited, authored-overridden and subsequently
fitted values. Compiled responses MUST NOT be represented as recovered geometry.
Corpus roles/exposure remain separately declared; derivation grants no fresh
holdout status. Playback MUST NOT follow a mutable parent/base reference.

## PMO-05 — Auditable evidence and experiment lifecycle

Each run MUST use a new output directory and preserve the resolved request,
optional manifest, source snapshot, environment, actual implementation identities,
method bounds/starts/convergence/budgets, model and detailed analysis. Reports MUST
include baseline and candidate per-recording diagnostics; derived runs MUST also
compare the starting model where supported. Absolute/relative band, level, attack
and decay diagnostics MUST remain distinct from the optimization objective.
Unavailable measurements and physical/licensing gaps MUST remain explicit.

A completion manifest MUST bind artifact hashes without circular identities and
be written last. Source/request/active-reference changes MUST prevent completion.
Failure MUST NOT publish a success marker. Integrity auditing MUST NOT be presented
as proof of physical correctness or acoustic fidelity. Old experiments belong in
research artifacts; building a candidate MUST NOT add runtime legacy variants.

## Initial supported scope and acceptance

Normalized undercut-bar compilation and existing per-note acoustic fitting;
concrete effective-bar seeds and per-note acoustic fitting; current reentrant
ukulele source/body compilation and four-parameter source fitting. Geometry
inversion, shared register-law fitting, body fitting, constrained decay correction,
fresh holdout release and polyphonic performance fitting are not unified methods
yet. The existing research commands retain their evidence and behavior.

Acceptance: `test_physical_modeler.py`, fresh-process candidate playback probe,
`modeler example/seed/derive/validate/build/audit/audition` under
`scripts/instrument_study.py`, full suite and existing native pins.
See [guide](../guides/physical-modeler.md) and
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).

## PMO-06 — Independent Cedar and guitar hypotheses

Native Cedar seeds MUST preserve its actual quantized synthesis and pickup graph.
`cedar-grid-v1` MUST score the rendered quantized controls. The independent
`physical-guitar` hypothesis MUST declare its normalized string displacement,
velocity observation, finite pickup aperture and electrical approximation;
normalized per-note positions MUST NOT be described as measured hardware geometry.
`guitar-physics-grid-v1` MUST report its bounded search schedule, actual candidate
and render counts, parameter bounds and training-only acceptance. Completing a
schedule MUST NOT be described as convergence or a global optimum.

Two-path recording studies MUST prospectively group repeated recordings of each
pitch together, qualify a common observation, preserve unchanged priors, and freeze
both training-selected candidates before evaluation access. Listening level gains
MUST be derived only from training data and frozen separately from executable
output gain. Same-specimen pitch validation MUST NOT imply independent-instrument
validation. New guitar candidates MUST remain unparented until separately accepted.

## PMO-07 — Optional string handling observations

An experimental guitar MAY declare an explicit per-string handling profile with
outer surface, gauge, effective roughness, bounded levels and deterministic seed.
Such priors MUST NOT be represented as measured friction or identified recording
noise. Woundness MUST NOT be inferred solely from pitch, thickness or core material.

Pluck/contact and open-string rattle MUST be tied to actual nonzero-velocity
attacks. The initial inferred movement policy MUST require a recent preceding
fretted note on the same physical string, a different incoming fret, and a gap
measured from the preceding note's end. Movement starts at the incoming onset;
future notes MUST NOT retrospectively alter earlier audio. Inference MUST remain
explicitly distinguished from authored slide/contact gestures.

Noise MUST be deterministic from explicit seed and stable musical coordinates,
independent of note IDs, unrelated event ordering, global RNG state and block size.
All source/color/envelope/electrical tails, work and headroom MUST be preflighted.
Absent handling profiles MUST preserve frozen candidate JSON identities and audio.
Enabled profiles MUST identify the actual injected handling backend. Zero levels
MUST reproduce the dry audio. Pure pickup-domain observations MUST NOT imply an
airborne microphone, sympathetic coupling or complete bass/nylon instrument model.

Acceptance: `test_string_handling.py`, unchanged frozen guitar auditions,
`cedar-study handling OUTPUT` and same-gain dry/combined/isolated-layer auditions.

## PMO-08 — Shared sympathetic receiver experiments

Candidates MAY carry an optional strict resonance profile: explicit receivers,
modal frequencies/decays/weights, sparse source routes, gain, initial availability,
observation stage and evidence. Absent profiles MUST preserve historical candidate
identities and PCM; zero coupling MUST bypass the native execution unchanged.
The initial method MUST be named as finite observation-domain weak coupling. Its
L1 amplitude bound MUST NOT be described as mechanical energy conservation or
bidirectional string/bridge/bar coupling. Unsupported stages and fitting methods
MUST fail instead of silently scoring an uncoupled surrogate.

Performance availability controls MUST remain separate from candidate topology and
participate in the render identity. Muting MUST stop new drive, fade stored output,
and clear recurrence/history. Reopening during an unfinished mute fade MUST fail.
A fretted string MUST NOT simultaneously remain an available open-string receiver;
note-off MUST NOT silently reopen it. Open strings MAY be played and receive other
sources concurrently. Self-drive MUST be excluded. Bars MUST NOT inherit string
fret/busy rules or automatic nearest-neighbor coupling.

The engine MUST preflight actual finite source/receiver/downstream support, work,
delay storage, topology and combined headroom. Each modal recurrence MUST clear at
its own verified quiescence, including re-excitation while longer modes ring.
Blocks, mute boundaries and fresh executions MUST be deterministic. Instrument
adapters MUST declare their drive stage and apply the appropriate downstream
response once. Received energy, coherent cross term and combined output MUST be
reported separately; synthetic sensitivity probes MUST NOT imply corpus validation.

Acceptance: `test_sympathetic_resonance.py`, absent-profile guitar/uke/bar pins,
`resonance-study guitar/probes`, and modeler audition availability controls.
Native pinned-xylophone source probes demonstrate processor reuse only; native
xylophone equipment integration and two-way bar/resonator solves remain separate.


## PMO-09 — Accepted native Cedar and solid-body follow-up

The current `cedar-electric-guitar` selector MUST use the user-accepted physical
profile, handling observations and weak sympathetic receivers packaged with the
runtime. It MUST NOT depend on build artifacts, training data or fitting imports.
The calibrated gain MUST apply exactly once. Obsolete recipe/pickup controls MUST
fail explicitly; retained historical candidates MUST execute their explicit generic
voicings without introducing a selectable legacy Cedar instrument.

Cedar MUST support ordered bends and linked slides through a bounded, absolute-age
phase-following modal approximation. A glide spans min(960,duration) samples,
including both endpoints; it joins the destination bend curve at its last glide
sample. A slide retains excitation age, velocity, phase and original modal inventory;
intermediate releases and pluck/contact/rattle reattacks MUST be suppressed. The
terminal note uses the accepted cosine release. Both fingerLift values use this
release: native physical Cedar has no separate legacy lift-residual excitation or
recipe pressure controls. These Cedar-specific rules supersede recipe-specific
partial/lift/generator topology requirements; other instruments remain unchanged.

The named availability policy MUST begin closed, open on explicit unbent open-note
plucks and close one mute-fade duration before fretted/bent/slide events. Intervals
that cannot finish the mute fade MUST be omitted. Note-off MUST NOT reopen a
receiver. The policy is anticipatory, not prefix-invariant; its identity and profile
MUST be bound into rendering identity, and audition proofs MUST record controls.

Observed string readouts MUST use actual per-string pre-electrical drive. Full
source, receiver and filter tails MUST be included. Preflight MUST account for the
calibrated gain and reject clipping without hidden normalization. An analytical
bound MAY be tightened by a bounded deterministic rendering pass. Verification MUST
include exact accepted PCM, archived candidate playback, independent discrete phase
integration, expressive block/spool parity, short chains, availability boundaries,
clipping and unchanged non-Cedar regressions.

The next solid-body study MUST register whole-pitch splits before decoding and keep
evaluation/reserved recordings unopened until both training paths are frozen.
Known surface/recording metadata MUST be distinguished from unknown measurements.
Inherited and independent physical starts MUST remain unparented during fitting.


## PMO-10 — Physics-first families and pinned templates

The target default instrument hierarchy MUST use accepted physics-tooling outputs.
Unmodeled families MAY retain authored implementations during migration. Model
family, parameter-template lineage and equipment placement MUST remain distinct.
Generated candidates MUST NOT become accepted instruments solely by compilation
or by sharing a family. Historical recipe comparators MUST NOT define physics
parents. Shared modal mathematics MUST NOT imply shared physical state or units.

Parent specifications MUST be immutable, versioned and pinned by content digest.
Typed overrides MUST resolve into a complete validated executable snapshot before
playback. Playback MUST NOT resolve a live parent. Parent changes MUST create new
candidates; established request/model identities and accepted sounds MUST NOT be
rewritten to invent lineage. Units, observation normalization, provenance and
unknown measurements MUST remain explicit. A failed or incomplete resolution MUST
NOT produce an executable artifact.

The initial magnetic-string template supports top-level typed overrides only.
Common fixed experiment settings MUST be labeled as such, not as learned physical
constants. Sharing numerical parameters across instruments requires separate
constrained-fit and held-out/transfer evidence. Extraction MUST prove exact profile
reconstruction, deterministic resolution, rejection of drift/incompatible fields,
and playback without template files. Existing integer and floating bar backends
MUST retain their own identities and pins during structural migration.

See [the migration design](../architecture/physics-instrument-hierarchy.md).

## PMO-11 — Audited template builds and backend-preserving bar snapshots

Template-generated requests MUST include a replayable, content-pinned parent,
derivation, complete request and origin bundle. A verified template build MUST
audit and snapshot the bundle before compilation and recheck it before success.
Provenance prose alone MUST NOT count as verified lineage. Acoustic endpoint/body
and magnetic observation contracts MUST remain distinct. Bar artifacts MUST be
atomic native snapshots, validate their native inventories and retain their own
backend identities. Declared audio pins MUST NOT be reported as render-verified
until native rendering checks them. Unsupported integer-bar modeler conversion
MUST fail before bundle creation. Template extraction MUST NOT promote experimental
fits or alter native release defaults. Historical held-out regressions and unknown
physical dimensions MUST remain explicit.

## PMO-12 — Experimental shared numerical coefficients

Shared-coefficient experiments MUST register exact specimen/pitch/recording groups,
complete starts, bounds, objective weighting, search order and exposure before
fitting. All takes of a pitch MUST stay together. Correlated takes MUST NOT count
as independent specimens. Training selects starts; scoring MUST follow immutable
fit completion and MUST NOT retune models. Historically exposed partitions MUST
be labeled retrospective development. Existing reserved data MUST remain unopened.

The constrained solution MUST be replayable in the independent parameter space.
An independently fitted loss above that feasible solution MUST be reported as a
search limitation. Reports MUST retain per-specimen/pitch regressions, all starts,
actual costs and parameter ambiguity. A pooled effective coefficient MUST NOT be
installed as a physical constant or parent default without separate validation.
Acceptance: shared-guitar register/fit/score, test_shared_guitar_fit.py and
 test_shared_guitar_study.py; see the shared damping experiment guide.

## PMO-13 — Parameterized parent extraction

Parent extraction MUST first identify compatible equations, units, observation
stages and backend contracts. It MUST preserve complete child parameter values,
including optional mechanisms, rather than implicitly tying coefficients or
inferring constants from coincident values. Unsupported families MUST fail
explicitly. Extraction MUST prove complete typed resolution; claims of sound
preservation additionally require exact deterministic rendering comparison.

Historical score reproduction MUST retain frozen inputs, method/environment
checks and exact original metrics. Current-path parity alone MUST NOT imply
historical reproduction. Reports MUST distinguish parent-induced differences from
remaining reference mismatch. Refitting or tying coefficients is a separate
experiment; native gain, resonance and availability outside the extracted profile
remain separately owned. See [physics-parent-extraction](../../.cursor/skills/physics-parent-extraction/SKILL.md).
Acceptance: parameterize/verify-parameterization commands, parameterized parent
unit tests, and the guitar historical replay sidecar.

## PMO-14 — Coordinated scratch and extended trials

A multi-family batch MUST register its explicit instrument/state coverage, complete
scratch and extended priors, permitted controls, observation windows, objective,
search budget, source pins and exposure before fitting. Families MUST retain their
own mechanisms and qualification limits. Native baseline adapters MUST preserve
execution; scratch models MUST NOT inherit fitted coefficients while claiming
independence. Existing recipe extensions MUST remain labeled as authored models.

Both fits MUST be frozen before evaluation access. Reports MUST preserve all four
prior/fitted comparisons, per-target failures, per-group weighting and detailed
shared diagnostics. Unpitched sources MUST NOT receive invented fundamentals.
Completion MUST NOT imply native replacement or validation of performance states
absent from the corpus. See the multi-family trial guide and batch adapter tests.

## PMO-15 — Dimensional guitar hypotheses

A physical guitar MAY carry a versioned six-course scale. With a scale,
both modeling and candidate playback MUST use the declared physical
string and fret, pin tension to open tuning and keep pickup dimensions
fixed relative to the saddle. Reports MUST distinguish authored material
parameters, inferred tension and observed output. Without the extension,
the normalized guitar MUST retain its original identity and behavior.

Optional modal bridge loading MUST require a scale, preserve zero-load
parity and add only nonnegative decay. A weak-load estimate MUST NOT
claim bidirectional coupling, measured radiation or acoustic validation.
See [workflow](../../.cursor/skills/luthier-modeling/SKILL.md),
[modeler guide](../guides/physical-modeler.md) and
[acceptance tests](../../tests/test_luthier_scale.py).
