# V2: a story-driven production observation plan

Date: 2026-11-30. Status: V2a logical planning and the bounded V2b–d
persistence, independent analysis and fresh-process proof are implemented. See
[the V2a guide](observation-planning-v2a.md) and
[the V2b–d guide](observation-bundles-v2.md) for qualified scope and limitations.
This follows the [bounded V1 representation prototype](equipment-representations-v1.md).
[Six production/mode stories](../requirements/stories/production-video-purposes.md)
and [RPF-06/10/11/12](../requirements/rendering-profiles.md) drive the plan.

## Outcome and ownership

A recording declares which future questions its retained data can answer before
its normal audio stages run. Subsequent scratch/release views and different sizes
consume that evidence with zero synthesis, recapture, mixing or mastering execution.
A layout does not choose observation coverage; a filename does not identify a stem.

Keep four concerns separate: production purpose/participants; acquisition capability;
render mode/visual coverage schedule; injected output configuration. Release-ready
acquisition collects the bounded union needed by intended scratch/release views.
Scratch-only acquisition may collect less and records what cannot later be shown.
An acquisition policy is a capability promise, not a claim that the final V3 video
schedule or target playback has already passed visual qualification.

Production definitions own semantic IDs, musical roles and actual processing.
Stage observers own measurements. A typed plan compiler resolves view obligations
to data requests; a bounded writer/verified reader owns retention and lifetime.
Capability checks explain satisfied/derivable/missing obligations without audio.
Services use typed constructor injection and owning Config hooks. These are proposed
responsibilities, not frozen class names or an untyped Settings/registry interface.

## Current implementation to reuse and extend

- [SourceTakeService._prepare](../../src/submediant/source_takes.py) retains emitter/DI
  stems and full samples for the original layout's visible observations. The
  supported source execution is a finite recording-equipment subset at24kHz;
  copying this list does not cover hidden internals or all production presets.
  V2 must register supported nonvisual observation requests in planning/spooling
  without adding dummy display widgets. The capture inventory and display inventory
  are separate; unsupported hidden/private signals fail before execution.
- [SignalStore/SignalStoreBuilder](../../src/submediant/signal_spool.py) provide bounded
  disk-backed readers, block copies, close checks and cleanup. Reuse their lifecycle
  and budget discipline rather than allocate whole productions in memory.
- [Retained captures](../../src/submediant/source_capture_model.py) identify actual
  capture and mix artifacts; room scene/compiler identities establish geometry.
  Existing source/capture artifacts can be verified parents, not invented new stems.
- [MasteringObservations](../../src/submediant/mastering_view.py) holds export-scoped
  10ms stage min/max/mean-square envelopes. The existing
  [mastering DSP](../../src/submediant/mastering_dsp.py) computes qualified reduction
  observations. Persist their actual method/precision; neither implies arbitrary
  stage waveforms, FFTs or exact controller traces are already durable.
- [runtime_identity](../../src/submediant/production_audio.py) hashes package source/
  data and the numerical environment. Existing source-take replay requires that
  recorded runtime. V1 proves same-runtime retained reuse, not old-package migration.

## From each story to retained evidence

Every preset begins with the common baseline below. These are increments, not six
separate databases. Each requirement cites its story ID in the eventual plan.

### Single-instrument experiment — video_instrument_evaluation

Scratch needs studied parameter/technique/event history, the relevant instrument
subgraph, selected internal/output samples or sufficient qualified analyses, and
comparison conditions. When a reference exists, retain/verify its exact excerpt,
clock/channel mapping, identity, conditions and audition schedule/gain/alignment.
A missing reference is an optional absence, not a missing mandatory acquisition.

Release-ready adds the observations for every applicable mode and authored context,
not every possible internal stream. Selecting a new studied internal node later
requires a capability check; a generic instrument glyph cannot satisfy a requested
measured decay/FFT diagnostic. Display cadence does not change comparison precision.

### Solo — video_solo_performance

Scratch needs actual timed playing/activity, selected instrument/capture levels and
used routing. Release-ready adds chosen internals coverage, actual room geometry/
materials and microphone orientation where physical, output analysis and credits.
For later-mix contributions, identify emitted/dry, captured/wet and processed artifacts
actually stored, with origin, tails and already-applied room/processing lineage.
No editable tracks or mandatory finished-single mastering are inferred.

### Duet/trio — video_small_ensemble

Retain authored participant membership and resolved shared timing/entrances, selected
per-part/capture/contribution observations and actual mix/channel order. Scratch
supports balance/timing diagnosis; release-ready adds the remaining applicable room,
internal, capture, used mastering and editorial view evidence. Microphone/kit-emitter
counts never replace musical participant count.

### Environment/mastering study — video_environment_mastering_comparison

Retain the held emitted performances for environment variants or held pre-master
mix for mastering variants. Each already-executed branch has its own scene/capture/
recipe, actual observations, output and timing lineage. Record intended variables,
all additional changes and any confounds. Scratch needs decision-relevant stage/
room analyses; release-ready adds full applicable mode coverage and comparison context.
Audition level matching/alignment is separate from canonical files. A view selects
existing branches; it cannot create them by rerunning room or mastering processing.

### Quartet/quintet — video_medium_release

Retain every participant's identity/activity and sufficient contribution/capture
signals for balance diagnosis, plus the actual group/mix/output mappings. Release-
ready adds evidence for all applicable modes and the authored arrangement/focus
context. Sparse instrument activity remains real silence rather than missing data.

### Six or more — video_large_release

The same data obligations apply to a larger explicitly inventoried ensemble, with
group membership and stable instrument/observation identities across views. Expanded
regions need topology and selected internal evidence; they do not justify retaining
all possible raw streams without a budget. Preflight larger storage/analysis/read
work and later finite visual capacity separately. Scope changes produce a new plan,
not a silent storage cap that truncates late instruments.

## Common baseline and requested data capabilities

1. **Semantic snapshots:** complete declared effective component graph, IDs, typed ports,
   scoped wiring, parameters/units/ranges and initial settings, participant and
   part bindings, actual capture and processing order/bypass. Preserve declared
   signal meaning; normalized AUDIO is not newly calibrated volts or pressure.
2. **Timeline/state:** authored and resolved notes/strikes/gestures, interpretation
   lineage, parameter changes and declared event/control initial state, not private
   DSP buffers. Logic state/trigger traces are
   conditional on actual supported producers; planned SIG ports are not fabricated.
3. **Physical/capture context:** actual authored room/source/microphone geometry,
   directionality/material values, scene/compiler identities and direct/return
   meanings. Distance-only data does not become a reconstructed physical room.
4. **Requested samples:** explicit SignalRefs or stage/bus/channel references, encoding,
   frame spans/rate/origin, algorithmic latency, physical propagation and finite
   tails, artifact/parent hashes. Retain only the selected union; missing portions
   are gaps, not zero padding. Shared aliases need proof of identical data/timing.
5. **Qualified aggregates/analysis:** interval endpoints and exact sample counts,
   minima/maxima/mean-square, numerical method/version/precision and source identity.
   Raw PCM or sufficient qualified spectral data supports waveform/FFT analysis;
   coarse meter envelopes do not. Paired-channel statistics are required for
   correlation; scalar RMS/peak does not establish it. Partial-bin windows cannot claim exact peaks/RMS
   unless the retained data supports those boundaries. Approximate queries need
   an explicit approximation/error policy, never proportional slicing of a bin.
6. **Processing/output observations:** actual used-stage settings/status, retained
   measured reduction or control-gain observations with their correct meaning,
   clocks/compensation and delivered-branch measurements. A model transfer curve
   is not measured dynamic gain; a reduction estimate is not an exact controller
   trace. Do not reverse-engineer missing controller state from silence.
7. **Comparison/editorial context:** source/reference/excerpt identities and conditions,
   A/B selection schedule, audition adjustments, controls/changed variables, authored
   titles/credits/notes and revision/source attribution. Missing authorship is not
   invented from a filename.

Capabilities are precise: a scoped topology snapshot, static response model,
full-sample window, event/state history, meter aggregate, spectral cache and whole-
track summary are different. Qualified derivation contracts identify required inputs, supported clocks/channel
layouts, window semantics, output resolution and algorithm identity; bundle strings
do not select arbitrary executable classes. A view request declares what it needs, not just a
string such as "has signal". Cached analysis records source+method+window identity;
reduced visual cadence does not substitute lower-precision analysis.

## Plan compilation and staged acquisition

Resolve the selected stories/purpose, authored participants, actual gear and intended
view representations into explicit data obligations. Determine applicability from
actual production semantics, then union/deduplicate requests by verified semantic
reference, stage/branch, clock, span and required precision. Do not infer coverage
from the first layout or retain an unlimited future-view superset.

Preflight retained bytes, staging/spool volume, working set, event/node counts,
analysis preparation and read/encode work. Report acquisition, retention, analysis preparation and
repeated rendering/encoding separately. Establish limits by prototype qualification, not copied
universal numbers; existing safety bounds are not automatically raised.

Acquisition is stage-specific. The source stage registers its observations before
source execution; capture/mix/master child stages register theirs before their own
normal execution. A future unselected mastering recipe has no observations to save.
When it later runs explicitly, publish a new verified child observation revision
referencing its real parents. The release-intent plan can list pending obligations,
but no pending/unexecuted data counts as a satisfied capability or complete release.
Changing the picture never executes those stages. Explicitly selecting a new
capture/mastering recipe is instead an audio-production revision and may execute
that stage from verified retained input. Editorial/reference authoring publishes
independent versioned fragments without rerunning audio.

At initial recording, release-ready is relative to declared source obligations
and identified later obligations; it cannot promise arbitrary future processors
or plots. Complete production readiness requires all applicable selected-stage
fragments. Composite assembly additionally requires an explicit timeline mapping
for each fragment: origins, trims, scheduling, real travel delay, algorithmic
latency, tails and comparison-only alignment remain distinct.

## Versioned bundles and independent reading

Prototype a new observation-bundle format alongside historical packages. A possible
layout is shown below; paths/schema remain subject to the V2 prototype:

```text
<configured-observation-root>/<plan-id>/
  observation.json           # typed plan inputs, purpose/participants/intent
  manifest.json              # committed immutable snapshot/artifact inventory
  artifacts/<artifact-id>.*   # safe typed JSON or bounded sample/aggregate arrays
```

Manifest records, not filename parsing, identify each artifact's role, semantic
reference, branch/stage, clock/extents, precision/method, byte hash and parents.
Complete safe typed graph/event/setting snapshots let a renderer consume retained
facts without importing serialized executable classes or constructing DSP factories.
Resolve locations through owning storage adapters, not absolute machine paths in
domain values. Existing immutable parents remain external verified references;
new bundles do not rename or rewrite their recipe/artifact hashes.

Stream writes and hashes, stage publication, and commit each immutable bundle only
when internally consistent. Later stage bundles compose through verified parent
manifests; an aggregate capability report may list pending obligations explicitly.
Close/failure cleanup owns only its new temporary storage and never deletes audio
parents, inputs or another publication. Check path/symlink/hardlink aliases before
writes; keep readers alive through analysis/encoding and expire them on close.

A new renderer-only reader verifies schema, hashes, bounds, semantic references and
method compatibility independently of legacy DSP session reconstruction. This is a
new qualification boundary, not permission to remove the old runtime guard. A
legacy adapter must establish an explicit verified conversion; unsupported old
snapshots/streams remain unavailable. Cross-runtime fixtures must prove qualified
schema/analysis compatibility and reject incompatible versions. No hidden old
internal samples can be recovered by documentation or metadata relabeling.

## Capability and promotion checks

Check every selected view obligation before export. It can be satisfied by verified
stored evidence, derivable by qualified analysis of sufficient retained evidence,
or unavailable with a concrete reason. Genuine inapplicability is a separate
production fact; missing data/unimplemented analysis is not inapplicability.

Allowed analysis includes meter reduction/FFT from sufficient retained PCM and
model plots from actual coefficients/settings. It does not include replaying an
instrument or applying a room/mix/master recipe to manufacture an absent stage.
A scene may establish that a physical view applies yet lack geometric evidence;
that is a coverage failure, not a reason to call the view unused.

Promotion from scratch to release resolves the intended release obligations against
this inventory. Use only explicitly allowed abstractions that actually communicate
the relevant mode, fail with missing references/windows/methods, or author a separate
acquisition/revision. Never relabel a partial view or stale branch as complete.
V2 data readiness does not guarantee V3 readable in-video schedules: video space/
dwell and data capabilities are independent gates.

## V2 implementation sequence and acceptance

- **V2a — compile obligations/capabilities.** Typed immutable requests and capability
  report, story links, stage-aware union and budget preflight. Stage obligations, fragment compatibility and partial/complete readiness.
  Matrix six presets × scratch/release intent; optional reference, dry/wet contribution and pending
  master branches. Fail before audio on invalid refs, precision/windows or budgets.
- **V2b — retain stage evidence.** Versioned baseline snapshots and selected signal/
  event/setting/aggregate observers, persisted from the same normal execution.
  Start with the existing qualified booth/small recording fixture; expand equipment
  scope only with fixtures. Alias/dedup proof preserves clock/extent/meaning.
- **V2c — verify/reopen without execution.** Read-only independent bundle reader and
  qualified analysis/cache reuse. Test same-runtime reopen first; qualify a bounded
  cross-runtime/schema adapter separately. Reject corrupt paths/hashes, stale
  branches, incompatible methods, missing samples and closed readers.
- **V2d — story acceptance and costs.** Fresh-process replay with instrument/capture/
  mix/master factories trapped; repeated scratch renders and release capability
  checks use identical source/audio hashes. Reject scratch-only promotion gaps,
  confounded comparison claims, wrong A/B branch, lost physical delays/tails and
  partial-bin precision claims. Reject stale capture/master fragments even when
  SignalRefs and array shapes match, plus clock/timeline mapping mismatches. Prove staged failure/cleanup and parent protection;
  report retention/preparation and render costs separately. Preserve legacy fixtures.

These gates have a bounded booth/mastering implementation and proof; broader acquisition
adapters and cross-runtime migrations require additional qualification. V3 owns actual eight-mode video
composition and in-video coverage, including too-short/too-small release rejection.
The [fresh specification review](production-video-observation-review.md) records
readiness and any unresolved tradeoffs before runtime implementation.
