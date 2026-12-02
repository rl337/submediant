# Intentional production visualization: active milestones and stories

Date: 2026-11-29. Status: design work and proposed implementation gates. V0's
design dossier is complete and a bounded V1 SVG prototype is implemented as of
2026-11-30; complete renderer/coverage/platform conformance remains gated. This schedule supersedes the earlier M1–M10 prioritization. The
[previous proposal](https://github.com/rl337/submediant/blob/0068dc66c356ccad7df7e1c055a1adfa5712d83e/docs/inspiration/recording-production-milestones.md)
remains in Git history; implemented recording/mastering work is retained.

Source: [revised studio expansion inspiration](recording-mastering-immersive-video.md).
Architecture: [review and decisions](../architecture/production-visualization.md).
Normative contract: [RPF-01–12](../requirements/rendering-profiles.md).
Stories: [production visualization](../requirements/stories/production-visualization.md).

## Dependency and priority

Design maximal360 first, test its content units in flat views early. Implementation
order is V0 → V1 → V2 → V3; V4 extends the representations with richer faces/graphs;
V3/V4 feed V5, then V6. These are gated deliveries, not calendar estimates.

Dolby/AC-3 and album packaging are deferred. Existing stereo mastering, channel
layouts, source takes and room captures are foundations, not reasons to require new
album or surround releases before visualization. Native48k/advanced acoustics and
the planned typed Performance composition API proceed separately where necessary;
none should trigger a wholesale rendering rewrite or false compatibility claim.

## V0 — Design dossier, vocabulary and acceptance before code

**Deliverable:** reviewed inspiration, implementation audit, architectural decisions,
source-backed schematic vocabulary, all required symbol-family inventory, original
vector examples, purpose/mode contracts and acceptance-oriented stories.

**Stories:** `visual_intentional_representation`, `visual_schematic_vocabulary`,
`visual_purpose_independent_output`, `visual_maximal_360`.

**Touchpoints:** docs/inspiration, production-visualization architecture, RPF and
matching equipment/studio procedures. Draft SVG/catalogue files are design assets,
not runtime service implementations.

**Acceptance:** review actual current code; distinguish existing measured layout
from missing representation selection; reconcile prior mandatory-rig/resolution
rules explicitly. Cover all seven representations/eight modes/six purpose presets and
all requested symbol families. Label adopted conventions versus original glyphs;
inspect source diagram pages and rasterized SVGs. Obtain independent fresh-context
review and resolve material findings. Exact schema/pixel/angular budgets stay
prototype gates rather than claimed implementations.

## V1 — First-class equipment representations and schematic vertical slice

**Deliverable:** renderer-only representation contracts with minimum/natural bounds,
anchors, applicability and data/coverage requirements, plus a working standalone
schematic family. Use a small real retained rig with an instrument, microphone,
mixer and processor where available; unused gear is never inserted into audio.

**Stories:** `visual_intentional_representation`, `visual_schematic_vocabulary`,
`visual_same_equipment_many_views`.

**Touchpoints:** component_model semantic IDs; EquipmentSkin/board factory hooks;
panel_visibility, performance_layout, panel_arrangement; new owning typed
representation/schematic services with Config substitution.

**Acceptance:** replace one equipment representation without changing its graph,
parameters, SignalRefs or source PCM. Distinct visual instances share one semantic
instrument. Demonstrate schematic/minimal/readout/meter/operation-plot/face/graph
choices on suitable components; unsupported combinations fail or use a permitted
recorded fallback. Select a different measured representation or page when bounds
fail; never shrink below declared readable dimensions. Verify anchor/type mappings,
labels/units, long names, compound abstraction, actual junctions and unconnected
crossings. Symbols reusable on a face and standalone diagram come from one
functional definition. Preserve existing technical board fixtures.

**2026-11-30 implementation status:** the
[bounded V1 prototype](../architecture/equipment-representations-v1.md) renders
all seven applicable family examples and actual scoped graphs from retained
results, with packaged glyphs, explicit occurrence routing and coverage metadata.
The existing booth proof forbids audio execution while producing new views.
General paging, purpose/movie composition and portable-font qualification remain
later work; this is not complete RPF conformance. See the implementation review
for regression evidence and limits.

## V2 — Story-driven durable observation plans and verified replay

**Deliverable:** the [observation plan](../architecture/production-observation-plan.md)
implements six-purpose/scratch-release story obligations as stage-aware requests,
bounded retention and independently verified capabilities. Source, capture, mix,
master and editorial fragments link actual parents; future stages remain pending
until explicitly executed/authored. Do not rewrite old package hashes or silently
bypass their recorded-runtime checks.

**Stories:** `visual_retained_observations`, all six `video_*` production stories,
`video_scratch_to_release`, `video_complete_coverage_by_size` in
[the new story package](../requirements/stories/production-video-purposes.md).

**Implementation gates:** V2a compiles typed obligations, applicability, stage/branch/
clock/precision union and budgets; V2b persists graph/events/settings/selected samples
and aggregates from normal owning-stage execution; V2c verifies bundles through a
renderer-only reader with qualified analysis; V2d proves fresh-process reuse and
promotion/cost/failure cases. Qualify bounded equipment scope first and cross-runtime
adapters separately; never promise arbitrary hidden streams or future processors.

**Touchpoints:** source_takes, performance_spool/signal_spool, source_capture,
mastering observers/package lifecycle, room scene and planned observation adapters.

**Acceptance:** close production and reopen verified fragments in a fresh process
with all audio stages/factories trapped. Repeated scratch views and release data-
readiness checks preserve source/audio hashes. Distinguish sufficient raw samples,
aggregates, spectral caches, state/events, models and summaries. Reject scratch-only
promotion gaps, wrong same-name/shape capture/master branches, incompatible clocks,
partial-bin precision claims, corrupt slices and closed readers. Verify protected
parents, staged publication/cleanup and storage/working-set bounds. Optional reference
and controlled A/B branches retain input/variable/audition provenance. Report
acquisition, retention, analysis and rendering costs separately. V2 capability does
not claim V3 readable in-video coverage. Full-plan details own the fixture matrix.

**V2a status, 2026-11-30:** [logical compiler and capability checks](../architecture/observation-planning-v2a.md)
are implemented with six-preset fixtures and a real-booth metadata dry run. No
persistence, artifact-byte verification, analysis execution or release-video
qualification follows from these logical reports.

**V2b–d status, 2026-11-30:** [durable observations and independent replay](../architecture/observation-bundles-v2.md)
are implemented for the geometric booth/stereo/mastering fixture. One normal
recording supplies scratch-only and release-ready profiles; fresh processes verify
real data, run qualified analysis, reuse its cache and render equipment with audio
execution trapped. Alternative masters import compatible earlier stage fragments
without changing their parents. Broader acquisition adapters remain separately
qualified; actual all-mode release video composition is V3.

## V3 — Six video purposes, scratch/release modes and injected composition

**Deliverable:** eight independent view modes plus compositional policies for the six
production types, scratch/release mode and independent resolution/projection/layout.
Release-mode predicates and authored intervals/regions account for every applicable
mode inside that video; scratch is a bounded purpose-specific diagnostic render.

**Stories:** `visual_purpose_independent_output`, `visual_independent_modes`,
`visual_actual_equipment_only`, `visual_isolated_performance`, the six production
stories plus `video_scratch_to_release` and `video_complete_coverage_by_size`.

**Touchpoints:** VideoOptions/composition root, view adapters, board/encoder factories,
room_illustration, mastering projection and representation/coverage plans.

**Acceptance:** render each applicable mode alone and in combined compositions from
V2-verified data with zero audio execution. Actual instruments, environment, capture
and output remain traceable; unused mixing/mastering is inapplicable with a reason,
while missing data/painters are unavailable. Mode labels alone do not satisfy
coverage. Qualify six presets × scratch/release at selected independent sizes,
including a4K instrument study and480p large-production partial preview. Check
native frames/viewports, dwell, seams, participant accounting, actual heard branch
and comparison precision. Reject insufficient release time/space without shrinking
or hiding required coverage; companion outputs do not substitute. Inject custom
layout/representation policy and prove use. Preserve legacy exports and distinguish
visual render cost from acquisition/retention/analysis cost.

**Initial V3 status, 2026-11-30:** [static presentation plates](../architecture/static-presentation-plates.md)
now schedule exact full-frame holds from retained equipment/room data, with explicit
audio placement and decoded PCM/frame/cut verification. This is a bounded partial
flat presentation, not completed six-purpose or all-eight-mode release coverage.

## V4 — Designed faces and dedicated expanded instrument regions

**Deliverable:** complete intentional faces and expanded internals for a qualified
initial set (for example a string instrument, drum kit, microphone and dynamics
processor), including component-specific visualizations and symbols on faces.

**Stories:** `visual_component_specific_readout`, `visual_expand_instrument`,
`visual_same_equipment_many_views`.

**Touchpoints:** existing instrument/component trees, numeric/stereo displays,
new representation assets/painters, retained signal/event bindings.

**Acceptance:** display actual source settings and retained observations at their
known windows/units; no decorative fake readings. Topological expansion accounts
for every actual child/route; unsupported live traces are explicitly unavailable.
Show a microphone's actual pattern, EQ response and compressor reduction/curve on
appropriate equipment rather than repeat generic scopes everywhere. An equipment
face stays readable at its own qualified footprint. Representation choices can
mix per instrument without a global fidelity knob or new audio execution.

## V5 — Comprehensive spherical production and intentional flat subsets

**Deliverable:** a maximal production layout with dedicated fully expanded instrument
regions and physical/capture/engineering/editorial views, plus selected flat
compositions of the same semantic content. Begin with stereo soundtrack if needed.

**Stories:** `visual_maximal_360`, `visual_editorial_context`,
`visual_purpose_independent_output`.

**Touchpoints:** new spherical pose/projection/layout services, shared view units,
retained production adapter, video encoder and metadata publication.

**Acceptance:** prototype2:1 3840×1920 and7680×3840, compare perspective viewports at
specified FOV/display sizes, seam crossings/poles, labels/traces and initial facing.
Repeated visual IDs map to the same equipment/observations. Verify bounded render
cost, memory, retained reads and disk/preparation budget. Test an over-capacity
expanded ensemble: author pages/additional views or recorded abstractions, never
unreadable shrinking. Verify actual spherical-player behavior and clearly distinguish
orientation-only video from navigation/interactivity. Flat subsets retain their
own readability/content qualification; no projection-specific audio regeneration.

## V6 — Orientation-aware spatial audio on the selected target

**Deliverable:** an explicitly authored spatial branch with world/view orientation,
appropriate channel conventions/metadata, synchronized with V5 and a coherent
separate stereo fallback. YouTube360 remains the selected target.

**Story:** `visual_turn_and_listen`.

**Touchpoints:** retained emitted/captured audio and physical geometry, qualified
spatial renderer/clock conversion, spherical delivery/metadata adapter.

**Acceptance:** recheck current official target ingestion rules before implementation;
verify directional fixtures, channel order/normalization, orientation, frame clocks,
head-locked choices if selected and world-to-view mapping. Physical sound does not
follow a conveniently repositioned diagram. Verify actual processed upload and
supported-client orientation/listening; metadata inspection alone does not pass.
Record rate conversion and source bandwidth honestly;48k delivery is not proof of
native48k synthesis. Test fallback separately and keep local multistream/Dolby
research outside this profile. Publication requires a concrete reviewed artifact
and any external-upload authorization, not an unobserved compatibility assertion.

## Deferred tracks and earlier milestone mapping

- Earlier M1–M4 recording/mix/master work: retain implemented features and existing
  tests; additional audio realism remains useful independent work.
- Earlier M5 album sequencing/packaging: deferred from this critical path.
- Earlier M6 Dolby/surround delivery: deferred; keep typed channel layouts intact.
- Earlier M7 production views: now V1–V4 with independent modes/representations.
- Earlier M8 panorama and M9 spatial audio: now V5/V6, with maximal design in V0.
- Earlier M10 assisted engineering: optional, not a rendering prerequisite.

## Readiness and review

V0 completion is documentation/assets plus review, not renderer completion. Record
accepted/rejected findings in [the review log](studio-visualization-review.md).
Before any implementation milestone, select a bounded fixture, explicit capability
scope, expected observation coverage and appropriate tests. Do not infer broader
DSP, instrument or platform support from a symbol or design sheet.
