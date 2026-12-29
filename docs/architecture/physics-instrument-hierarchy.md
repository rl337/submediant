# Physics-first instrument hierarchy

The target default instrument library is built from accepted physics-tooling
outputs. Authored recipes remain archival comparators or temporary implementations
for families not yet modeled; they do not define physics parents. This is a staged
migration, not an assertion that every generated candidate is already validated.

## Three separate relationships

Model families describe equations and parameter contracts. Template lineage records
which pinned specification supplied parameters. Equipment hierarchy describes
controls, routing, skins and performance placement. Keep these separate: a model
can remain unparented equipment while being a member of a physical model family.

The initial conceptual root is InstrumentModel, with PluckedStringFamily and
StruckBarFamily. These are the planned semantic families, not new runtime Python
base classes. Damped modes are a reusable mechanism, not evidence of one common
physical state or a universal instrument superclass.

A plucked-string model composes initial excitation, harmonic resonator and damping
law with an observation and downstream response. Magnetic velocity observation
plus electrical filtering describes the current Cedar and electric candidates.
Endpoint-force observation plus a one-way body filter describes ukulele. Handling
and weak sympathy are optional explicit mechanisms. A semi-hollow label currently
names a target instrument; it does not mean we solved semi-hollow body mechanics.

A struck-bar model composes contact excitation, inharmonic modes and effective
observation weights. Xylophone currently uses pinned integer Wiggle modal recipes;
marimba uses a floating response bank. Preserve both adapters and their PCM. A
shared family does not require changing numerical backends.

## What the current artifacts establish

Cedar and the electric candidates use the same GuitarPhysicsModel contract.
Ukulele shares triangular initial displacement, harmonic mode frequencies and
T60_n = T60_1 / (1 + damping_slope * (n*n - 1)). Its smoothing, endpoint derivative,
normalization and body observation differ. Share the equation contract first;
extract arithmetic only after independent equivalence and PCM checks.

Marimba and xylophone share finite contact/modal-decay structure. Their compiled
representations, fitted ratios, frequency conditioning and response normalization
do not yet establish a common geometry or material parameterization.

The packaged ukulele is still an authored physical prior. Historical body-1
selection and unified-modeler candidates are separate artifacts. Reconcile their
later evaluation and listening decisions before promoting one; a similarly named
candidate is not evidence that the native instrument was updated.

Ukulele contact_width is Gaussian spatial smoothing. Guitar pickup_width is an
observation aperture. Bar contact_tau_seconds is temporal contact. They cannot be
merged into a generic width parameter. Neither force_scale nor output_scale is a
shared measured unit. Physical dimensions remain unknown.

## First executable foundation

`physics_templates.py` supplies a version-one magnetic-string template and pinned
derivation resolver. A parent contains explicit parameters plus evidence. Each
child names the parent's digest and supplies typed overrides. Resolution requires
a complete GuitarPhysicsModel; missing values are not filled from current defaults.
The resulting standalone profile contains no live parent reference. Omitted overrides
inherit; an optional handling object replaces the whole inherited handling profile,
and explicit handling null disables it. Coupled constraints such as pickup geometry
are checked on the final parent-plus-overrides model, not against a default prior.

`python3 scripts/instrument_study.py physics-hierarchy audit build/hierarchy-new`
records current native profiles, selected study artifacts, source hashes, known
mechanisms and gaps. `--candidate PATH` includes another generated physics model.

`physics-hierarchy extract-magnetic build/magnetic-parent-new` extracts the accepted
Cedar profile and the original Cedar scratch fit plus both electric starts. The
parent shares mode count, output scale and release frames because the experiment
fixed them identically. These are **shared experimental settings, not learned
physical constants**. Every fitted tonal value remains explicit in each child.

`physics-hierarchy resolve PARENT DERIVATION OUTPUT` produces a complete profile.
The extraction writes a separate lineage manifest and proves exact reconstruction;
it does not rewrite historical request/candidate identities. Native Cedar's gain,
resonance and availability remain in its existing release, explicitly outside this
initial tonal-template format. No current runtime behavior changes in this step.

## Migration sequence and acceptance gates

1. Finish locked solid-body evaluation. Keep both starts frozen and candidates
   unparented while investigating bass errors and aperture-bound saturation.
2. Use the magnetic template resolver in modeler request generation. A parent
   revision produces a new candidate, never an automatic installed-model update.
3. Reconcile the fitted ukulele artifact with the packaged prior. Extract shared
   string-source semantics while retaining endpoint/body-specific observations.
4. Add struck-bar templates with the existing integer and floating adapters.
5. Add other strings as validated leaves. Retire their authored default recipes
   when the corresponding physics model meets sound, technique and native-video
   acceptance checks. Keep historical evidence outside the default library.

Structural extraction requires exact resolved parameters, unchanged native pins,
block/spool parity, backend identity and fresh playback without template files.
Changing shared numerical values is a separate experiment: compare independent
fits against constrained shared fits with multiple initializations, locked
pitch/velocity/register evaluation and cross-specimen transfer when available.
Report parameter ambiguity and per-register regressions, not only average loss.

The first audit is an explicit selected-artifact inventory, not an exhaustive scan
or an automatic claim that the newest filename is the best model. It reads no
corpus audio. Existing source-license qualifications stay attached to each study;
there is no inference of physical measurements from fitted coefficients.

## Implemented template workflow and evidence checkpoint

`modeler from-template PARENT DERIVATION OUTPUT --id ID --description TEXT`
creates a complete ordinary request plus an auditable parent/derivation bundle.
`modeler audit-template OUTPUT` replays resolution and checks every pinned file,
resolved profile and request identity. `modeler build-template BUNDLE OUTPUT`
audits, snapshots and reaudits that bundle around the ordinary candidate build.
A generic request's provenance text alone does not prove template lineage.
Standalone candidates require no parent file at playback.

Endpoint/body acoustic templates use their own field and observation contract;
magnetic aperture and acoustic contact width are not interchangeable. Bar children
hold atomic native release snapshots under a `struck-modal-response` parent.
`physics-hierarchy extract-bars OUTPUT` preserves both native backends, and
`physics-hierarchy audition-bar RESOLVED OUTPUT` renders and checks every native
unit pin before declaring success. Float marimba snapshots can generate modeler
requests; integer Wiggle snapshots support native audition only. Unsupported
integer-to-float request conversion fails before creating a bundle. This is
snapshot lineage and backend-preserving audition, not a unified bar compiler.

The locked solid-body evaluation in `build/solid-guitar-v1/evaluation` opened
exactly six registered clips (three pitches, two takes). Average loss improved
45.5% for the inherited fit and 17.0% for scratch versus their respective frozen
priors. Scratch worsened at pitches 45 and 57. Training-only gain correction was
retained; neither candidate was selected or promoted from this comparison. These
are correlated takes of one specimen, not six independent instruments. Reserved
pitch groups and third takes remain unopened. Physical dimensions remain unknown;
source licensing remains attached to the pinned Emily source manifest.

`physics-hierarchy reconcile-ukulele OUTPUT` verifies historical evidence without
opening corpus audio. The packaged native physics prior intentionally remains:
validation-selected body-1 regressed on held-out notes and later transfer. Source-1
is exploratory, not a retrospectively selected winner. The acoustic parent and
three leaves preserve these separate statuses. Neither extraction nor average
loss improvement constitutes permission to replace an installed model.

Verified artifacts for this checkpoint are `build/solid-parent-build-v1`,
`build/ukulele-parent-build-v1`, `build/physics-hierarchy-ukulele-v1`, and
`build/physics-hierarchy-bars-v1`. Both bar auditions verified all historical unit
pins (38 xylophone, 24 marimba). Native release files and default sounds were not
modified. Future parent learning still requires constrained fits, multiple starts
and locked transfer evidence; the current parents establish structural contracts.

## First numerical sharing test

The [shared guitar damping experiment](../guides/shared-guitar-damping.md) tested
one pooled mode-index damping slope against separate coefficients, using two
starts and retrospective grouped scoring. Sharing worsened the Shiny/Cedar
reference while helping Emily on average, with a lower-pitch regression. Retain
slope as a child override; this supports sharing the equation contract without
promoting a numerical constant. The result is not independent transfer validation.

Parameterized extraction is now a reusable stage: [workflow and verified guitar
correction](../guides/parameterized-physics-parents.md). Each independent fit binds
its own full parameter set through the shared compiler contract. The 28-note
render replay and historical scoring are exact; parameterized parenting adds no
error. Only the rejected experimental numerical tie introduced a regression.

The [coordinated scratch/extended batch](../guides/multi-family-physics-trials.md)
now covers both basses, cello and nine percussion states, alongside the existing
solid-body comparison. Keep these calibration-only hypotheses separate from
accepted native leaves: promising isolated-event error is not a replacement gate.

## ARCH01 body ownership

Start with the signal crossing the boundary. A velocity, a force, a
dimensionless filtered signal and a pressure cannot share a transfer function
just because all four arrays eventually reach a speaker. Follow the appropriate
trace for clocks, state ownership, configuration hooks and comparison tests.

| Trace | What can be shared | What stays with the instrument |
|---|---|---|
| [Plucked and bowed strings](body-strings.md) | Centered mode coefficients, bowed filter memory, hardware mode resolution | Bridge variables, FIR history, correction drive, cavity and pressure crossover |
| [Pianos, mallets, membranes and vessels](body-struck.md) | Prepared bar event order and complete ring checks | Action and damper state, support, kernel identity, mallet lookup, summation order and choke |
| [Air, voice and electrical paths](body-air.md) | Typed medium properties and, after verification, pressure increments | Reed and lip stops, delay and return state, port termination, radiation and pickup |

### What changed

[CenteredBodyMode](../../src/submediant/centered_body_mode.py) owns one
amplitude-decay calculation with no service dependencies. Each leaf retains
its own validation. Changing a signed correction cannot change a fitted
passive mode. PassiveBowedBody allocates the delay lines once per render.
ReducedBowedBody extends the count. Hollow and geometry wrappers own their
additional state. Factory selection still belongs to the studio configuration.

[PreparedBarBank](../../src/submediant/prepared_bar_bank.py) asks the injected
provider for a plan, orders simultaneous hits and checks every tail before
allocating kernels. The mallet and pin APIs remain local. Marimba accumulates
strikes directly into a total and then applies level. Xylophone scales each
strike and sums bar outputs. Keeping those operations in their existing order
preserves rounding. See the [preservation record](body-preservation.md).

### Order for further consolidation

1. Keep the mechanism beside its physical inputs. Use the existing string
   hardware resolver and struck-bar response owner. Move construction of
   the renderer inside MarimbaResponseRenderer to the configuration boundary
   after checking zero-argument callers, import direction and provider identity.
   Extend the interrupted preparation test with a substituted renderer.
2. Pin both brass return loops independently, including hard stops and closed
   apertures. Only then consider injecting a common pressure increment. Keep
   the different state transitions and observation ports in the two loops.
3. Before moving board, membrane or cavity code, compare the force and
   observation pairs in the linked traces. Group a solver with its state and
   units. Leave fitted definitions with the instrument, playback orchestration
   with its factory, measurements with analysis and reference adapters with
   their studies. Require parity at every affected port before moving callers.
   Avoid introducing an instrument-wide body base with optional methods for
   missing physics.

The [investigation plan](../inspiration/luthier2-plan.md#object-model-and-body-review)
tracks the review separately from future experiments. No new default or
acoustic verdict follows from this structural comparison.
