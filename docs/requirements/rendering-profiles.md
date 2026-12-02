# Intentional production visualizations

## Scope, status and ownership

Agreed design; complete conformance below remains **planned**. A bounded V1 SVG
prototype implements the first representation/schematic slice; see
[its scope and limits](../architecture/equipment-representations-v1.md).
This revision replaces the earlier proposed universal microphone/stereo/mastering
rig and purpose/resolution pairings. Existing exports retain their technical
contracts and do not yet claim conformance. Inspiration remains non-normative.

Production models own instruments, environment, capture, processing and provenance.
View plans own semantic coverage and representation choices. Injected render/export
configuration owns resolution, projection, layout, timing and encoding. Observation
storage owns durable, bounded evidence. None of these visual choices changes audio.

## Requirements

### RPF-01: Actual production context

Every production MUST identify its actual instruments, recording environment,
capture mechanism and output. Capture MAY be microphone, DI or explicitly modeled
digital capture. Mixing, effects and mastering MUST be included when actually used;
unused equipment MUST NOT be invented to complete a visual template. No universal
microphone, stereo-console or mastering-stage minimum applies.

A physical room view MUST use authored geometry/placements, not fabricate geometry
from distance-only recordings. Composite performances MUST retain each contributing
room and capture lineage rather than invent one shared room (PERF-01–08).
Electrical connections and acoustic propagation MUST remain distinguishable.

### RPF-02: Actual selected processing and output

Used processing MUST retain its order, settings, active/bypass status and output
branch. Omitted and bypassed are distinct. An unprocessed experiment is valid;
a diagram MUST NOT imply that meters or an unused rack processed its audio.
Operation-specific displays MUST use actual settings/observations. General output
levels MUST NOT substitute for EQ response or measured dynamics reduction.
Measurement method, interval, branch and unavailable values MUST be identified.
No universal loudness target or release qualification follows from a visualization.
MST-01–06 continue to govern qualified mastering/delivery where applicable.

### RPF-03: Compositional purpose and independent output

The system MUST provide six named planning presets: single-instrument experiment;
solo performance; duet/trio performance; duet/trio environment or mastering
experiment; quartet/quintet release; six-or-more-instrument release. These replace
the previous four-purpose preset proposal. They MUST compose independent objective,
authored musical participant inventory, scratch/release rendering mode and output
configuration, rather than six separate DSP pipelines. An experiment with four
participants MAY use the same evaluation policy without needing a seventh preset.

Participant counts MUST follow declared musical instruments/roles, not DSP nodes,
microphones, emitters or channels. A kit counts as one participant unless separately
authored musical roles are explicitly declared. Solo MUST NOT imply an isolated
booth. Preset/count validation MUST NOT select executable instruments or processing.

Resolution, projection and layout MUST be injected rendering configuration, not
intrinsic audio Performance properties. No purpose or scratch/release mode MUST
force a resolution or synthesis-quality change. 854×480, 1920×1080 and3840×2160
remain independent flat targets;360remains a projection. Actual purpose, participant
inventory, render mode, dimensions, frame rate, projection and layout MUST be recorded.

### RPF-04: Six purpose-specific content briefs

Minimum useful content MUST be defined independently of pixel size:

1. **Single-instrument experiment:** instrument/technique/settings, studied question,
   relevant internals and time/spectral/envelope/decay evidence, actual capture/output
   context and an optional identified reference. Prefer diagnostic schematics,
   selected plots and explicit candidate/reference comparison (RPF-12).
2. **Solo performance:** performer/instrument, musical activity, actual environment/
   capture/output and any used processing. Prefer musical presentation with purposeful
   context. Publishing and later-mix contribution are both valid; a contribution
   MUST identify actual dry/wet/processed availability and MUST NOT acquire compulsory
   final mastering or invented stems.
3. **Duet/trio performance:** identifiable participants, shared musical timing and
   interaction, capture, actual balances/routing and output. Prefer an ensemble
   overview and authored focus changes with useful detail scheduled separately.
4. **Duet/trio environment/mastering experiment:** participants, declared hypothesis,
   controlled source/mix, changed conditions, actual compared branches and relevant
   physical/capture or mastering observations. Prefer the changed stage and audible
   A/B comparison; preserve input/variable provenance under RPF-12.
5. **Quartet/quintet release:** musical arrangement, every participant's identity,
   readable focus schedule, actual rooms/capture/used engineering and final output.
   Prefer performance-led composition with scheduled instrument and engineering detail.
6. **Six-or-more release:** complete participant/group inventory, stable focus/regions,
   physical/capture/used engineering, final output and production context. Prefer
   discoverable groups/regions and dedicated detail intervals; finite pixel/angular/
   time capacity MUST NOT be treated as unlimited space for expanded graphs.

Every use case MUST identify actual instruments, environment, capture and output.
Applicable release-mode coverage is governed by RPF-11, independently of these
focus preferences; the primary viewer-facing performance board follows RPF-14.
Complete coverage MAY use readable shown/allowed abstracted
content over authored intervals/regions; intentional omissions do not silently
satisfy mandatory coverage. Native-size decoded frames/viewports MUST be checked
for readability, dwell, clipping and coverage. Insufficient duration/space MUST
yield failure, an explicitly revised plan or a partial preview, not illegible scaling.

### RPF-05: Maximal spherical composition and spatial branch

The comprehensive 360° production MUST be the maximal design case. Flat productions
MUST select intentional subsets of its reusable content units. Spherical plans MUST
declare orientation, dimensions, finite angular capacity and readable ordinary
viewports. Dedicated instrument regions MAY expose full internal graphs; actual
rooms/materials/microphones, used engineering and editorial content MUST be
accounted for by the selected purpose. Overflow MUST use authored temporal pages,
additional views or permitted abstraction, never unlimited shrinking. Seams/poles
MUST NOT hide essential content. Ordinary video MUST NOT imply interactive controls.

Projection MUST NOT implicitly generate spatial audio. Physical sound coordinates
MUST remain separate from explanatory panel poses. The heard branch and its actual
observations MUST be identified; stereo reference and spatial delivery identities
MUST remain distinct. Orientation-aware YouTube360 playback requires actual upload,
platform processing, viewpoint rotation and supported-client listening, as tracked
in the [target ledger](../architecture/production-completion.md#selected-immersive-target).
Local inspection MUST NOT claim those gates passed. Dolby is not a prerequisite.

### RPF-06: Truthful visual reuse and compatibility

Changing visualization MUST NOT execute synthesis, capture, mixing or mastering.
For unchanged audio selection, source/capture/mix/master PCM and recipe identities
MUST remain unchanged. Presentation identity MUST be versioned separately, with
coverage, observations and provenance. Missing required data MUST cause preflight
failure or an explicitly permitted alternative; fake activity, stale recordings
and hidden audio regeneration are prohibited. Mathematically undefined values,
such as correlation during silence, MUST be explicitly unavailable.

The legacy full-detail board and MST-07's existing six-stage technical projection
MUST retain their behavior and approved fixtures. New views inherit their truthful
signal/timing guarantees, not their fixed card geometry or movie codec. Selected
lossless audio MUST decode to the selected samples; lossy derivatives require
codec-appropriate checks and MUST NOT claim bit identity.

### RPF-07: Intentional equipment representations

Equipment MUST support applicable independent representation families: schematic;
minimal labeled physical equipment with I/O; read-only numerical displays;
dynamic meters; component-specific plots; designed faces; expanded internal graphs.
These MUST NOT be treated as a cumulative mandatory ladder. Each representation
MUST declare its applicable equipment, represented identities/ports/parameters,
observation needs, natural/minimum readable footprint, anchor and label bounds.
Layout MUST select compatible representations rather than scale below those bounds.
Repeated visual instances MUST share equipment/observation identity without
creating additional execution nodes.
Static boundary views MAY select an explicit nonempty subset of real component
ports. Unknown/duplicate ports MUST fail; displayed connections MUST terminate at
visible endpoints. The view MUST record omitted ports with their semantic kinds
and directions and identify its selected-interface scope. Port order MUST follow
the declaration; audio identity and retained observations MUST remain unchanged.
 Faces MAY reuse schematic glyphs.

Every component, including hidden descendants and atomic leaves, MUST expose a
complete declaration for all seven layout families. Each rendered instance MUST
require one explicit selected family; an omitted choice or the former automatic
fallback list MUST be rejected. Actual content MUST raise the declared minimum
footprint when needed; insufficient space MUST fail rather than downgrade or scale.
Expanded graph requests MUST require explicit boundary and descendant layouts and
validate per-component overrides. Resolved occurrence families and abstracting
ancestors MUST be recorded. A leaf graph MUST identify its atomic boundary without
invented internals. Numeric/face views MUST identify the absence of declared
settings/controls explicitly. Plots MUST distinguish model responses from actual
retained waveform/spectral observations; unavailable data MUST NOT become a fake
measurement or implicit alternative. These choices belong to visual instances,
not the component's audio definition or canonical source identity.

The bounded SVG implementation and mandatory-family API are described in
[component exposure](../architecture/component-exposure.md). This does not claim
that every component has a bespoke physical face or transfer-response model.


### RPF-08: First-class schematic vocabulary

Schematics MUST be independently renderable using monochrome vector symbols with
consistent geometry, anchors, labels and minimum sizes. The vocabulary MUST cover
instrument families (bowed/plucked strings, keyboards, drums, cymbals, mallets,
winds, voice, synths); sine/square/saw/triangle/noise/impulse generators;
envelopes/resonators/delay/filter/gain/product/sum/split internals;
microphones/patterns/preamps/DI/recorders/spaces; mixers/amplifiers/panners/EQ/
compressors/limiters/gates/saturators/reverb/crossovers; scopes/level/stereo/spectrum/
loudness/phase measurement; speakers/headphones/masters. Family symbols SHOULD be
inherited, with labels distinguishing instruments.

Electrical audio, multichannel buses, acoustic propagation, musical events and
control connections MUST have distinguishable monochrome conventions and payload/
channel labels. Recorded-value relationships MUST also be explicit. Connection
style MUST NOT imply payload compatibility. Continuous automation MUST NOT be
misidentified as Boolean Logic. Junction dots and crossing bridges/gaps MUST derive
from actual topology, never visual intersection alone. Asset/source provenance and
licensing MUST be recorded; draft glyphs MUST NOT claim standards certification or
implemented DSP capability. See the [research and original examples](../inspiration/studio-schematic-vocabulary.md).

### RPF-09: Independent views and coverage

Instrument internals, musical performance, physical acoustics, recording/capture,
mixing, mastering, final listening/analysis and editorial material MUST each be
independently renderable from the same retained production. They MAY be combined,
abstracted or omitted according to purpose and available space, subject to RPF-11
for a complete release video. A view MUST NOT
require rendering the main board first. Every plan MUST distinguish **shown,
abstracted, intentionally omitted and unavailable** equipment/topology/observation
coverage while preserving full underlying graph and provenance accounting.
An instrument glyph MUST NOT claim its internal waveforms were displayed.

### RPF-10: Bounded durable observation coverage

Before normal production execution, a reusable-view coverage profile MUST register
the bounded union of required observations, independently of initial layout:
selected full sample streams, qualified aggregates, settings/control changes,
musical/logical events and initial states, clocks/origins, latency, tails and lineage.
Disk, preparation and working-memory costs MUST be preflighted. Legacy packages
MUST retain their identities; added coverage MUST be a versioned artifact/revision.
Only sufficient retained data MAY produce a claimed observation: 10ms envelopes
MUST NOT be presented as reconstructed full waveforms or arbitrary FFT evidence.
Lifetimes MUST cover encoding; failures MUST clean up unpublished storage safely.
Missing data follows RPF-06. Additional audio execution is a separately authored
production revision, never a visualization fallback.

The concrete stage-aware acquisition, capability, versioning and reader plan is
[V2 observation planning](../architecture/production-observation-plan.md).
Descriptive graph snapshots mean the complete declared graph and declared event/
control initial state, not all private DSP implementation state. Observations MUST
bind stage/branch/revision and timeline mapping as well as semantic SignalRefs;
matching names/shapes alone MUST NOT establish compatible lineage. Qualified
analysis contracts MUST specify required data, clocks/layouts, window semantics,
resolution and implementation identity; no arbitrary executable name in a bundle
MAY instantiate DSP or an analysis implementation. Explicit capture/master recipe
changes are production revisions, separate from visualization changes.

Persisted timeline origin, placement, trim, algorithmic latency and tail frame
quantities MUST use the declared production clock; each sample window retains its
independent native sampling clock. Stage tails MUST derive from that stage's own
extent. Clock conversion MUST be exact or explicitly rejected when the integer
schema cannot represent it. Metadata corrections MUST preserve original immutable
bundles and identify the correction; unchanged audio/observations MUST be reused
without re-executing their producers. Acceptance: `test_master_observation_clocks.py`.

### RPF-11: Scratch and release are rendering modes

Every release use case MUST support explicit scratch and release rendering modes.
The user's production-mode term means release mode here, not a third mode or a
rendering resolution. Modes MAY also be used for published experimental videos.
A mode change alone MUST NOT change selected audio, synthesis fidelity, capture,
processing or canonical audio identity. Render mode MUST NOT imply audio mastering
qualification, publication authorization or target-client acceptance.

Scratch MUST prioritize purpose-specific diagnostics within a declared bounded
visual-work budget. Simpler representations, reused analysis, reduced visual update
frequency and explicitly identified excerpts MAY reduce cost. Diagnostic emphasis
MUST NOT be confused with displaying every analyzer simultaneously. Updates MUST
measure their declared interval: sparse instantaneous samples MUST NOT claim an
interval's actual peak, and envelopes MUST NOT imitate full waveforms. Comparison/
optimization measurement precision MUST NOT silently decrease with visual cadence.
Acquisition, retention and render/encode costs MUST be reported separately, with
analysis preparation identified;
cheap scratch rendering does not promise cheap full-retention recording. Budget
values and speed claims require qualified fixture measurements.

A complete release video MUST cover all eight applicable modes within that video:

- **Internals:** actual sound-generation/processing structure for participating
  instruments, using identified schematic abstraction or readable expanded detail.
- **Musical performance:** participants and their actual timed activity/arrangement.
- **Physical environment:** actual authored geometry, placements and relevant modeled
  materials/conditions. A room name alone does not satisfy this mode.
- **Recording/capture:** actual capture mechanisms, channels and relationships to
  sources. A nonphysical/digital environment may explicitly declare the physical
  room mode inapplicable; missing geometric data for a real room is unavailable.
- **Mixing:** the used routing, contributions and balances, when mixing is used.
- **Mastering:** actual selected processing/order/status and appropriate stage
  observations, when mastering is used. A later-mix solo contribution need not be
  mastered merely to satisfy this mode.
- **Listening/analysis:** actual delivered branch and relevant levels/peaks and
  other purpose/channel-appropriate measurements, with methods and windows.
- **Editorial:** authored title, participants/credits and explanatory production or
  experiment context tied to the actual revision.

The plan MUST record each mode's applicability/reason, covered content/abstraction,
readable intervals or regions and supporting observations/production identities.
Naming a mode or drawing a generic block with its name MUST NOT satisfy coverage.
All applicable modes means meaningful mode coverage, not every available widget,
representation family or internal live trace. Genuinely unused/inapplicable modes
MUST have reasons. Unavailable evidence or an unimplemented renderer MUST NOT be
classified as inapplicable. Missing mandatory coverage MUST prevent a complete-
release claim. Companion outputs MAY supplement but MUST NOT substitute for
required coverage within the video. Temporal pages/regions MUST retain readable
minimums and dwell; scope remains explicit if a preview is partial.

A **release-ready acquisition** MUST preregister the bounded union of intended
scratch/release view data before each owning stage executes, regardless of initial
layout. Future-stage obligations MUST be conditional until the selected stages
run and publish their actual observations; a sealed source acquisition MUST NOT
claim arbitrary future-master coverage. Complete readiness requires every applicable
selected-stage obligation to be satisfied.
A **scratch-only acquisition** MAY retain less but MUST record its capability limits.
Promotion MUST check coverage first: select only an allowed representation, fail,
or require a separately authored acquisition/revision. No render-mode switch MAY
silently rerun audio. Existing recorded-runtime checks and identities MUST remain;
cross-runtime migration is not implied by these planned policies.

### RPF-12: Traceable references and controlled comparisons

An instrument reference MUST be optional and separately identified, with source/
excerpt identity, rate/channels, technique conditions, alignment and any audition
gain/conversion. No-reference studies MUST remain valid. Candidate/reference
branches and A/B schedules MUST match the heard audio; differing techniques,
pitches/dynamics or uncontrolled conditions MUST be disclosed rather than treated
as a calibrated optimization target. Automatic optimization is not required.

Environment comparisons MUST identify the same retained emitted performances and
all changed room/material/placement/capture conditions. Mastering comparisons MUST
identify the same selected pre-master mix and changed stages/settings. Intended
variables, controls and additional differences MUST be recorded; a confounded
subjective comparison MUST NOT claim an isolated causal result.

Comparison-only level matching/alignment MUST be explicit and MUST NOT overwrite
canonical recordings/masters or silently remove physical travel delay/tails.
Raw and audition-adjusted measurements MUST remain distinguishable. Each plot or
meter MUST bind the actual selected branch/revision. Creating compared audio
branches is a separate explicit engineering operation; visualization remains
zero-audio-execution under RPF-06.

## Acceptance anchors and non-goals

[Six-purpose/mode stories](stories/production-video-purposes.md),
[representation stories](stories/production-visualization.md) and [V0–V6 milestones](../inspiration/recording-production-milestones.md)
define planned fixtures, negative cases and visual qualification. The original SVG
sheets are design evidence only. No new renderer/profile conformance is claimed.
Preserve legacy tests; add zero-audio-execution/identity, coverage, resource,
topology, missing-data, native-size and viewport checks as implementation lands.
Typed recorded Performance, strict signal domains and calibrated acoustics remain
separate work. Dolby delivery and album packaging are deferred.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md)
and [studio development](../../.cursor/skills/studio-development/SKILL.md).
Design: [six purpose briefs and coverage](../architecture/production-video-purposes.md)
and [production visualization](../architecture/production-visualization.md).


### RPF-13: Pausable static presentation plates

A flat presentation MAY schedule a sequence of full-frame static views. Each plate
MUST identify its content and component exposure independently of its hold duration.
Holds MUST cover the complete intended video frame range with positive integer
frame counts and explicit references; about five seconds is an authoring default,
not permission to omit coverage or shrink unreadable content. Each unique plate
MUST be rendered once and reused rather than rerendered for each held video frame.

Audio placement MUST explicitly select during-audio, an authored silent-introduction
or an authored picture-only context-outro policy. During-audio MUST preserve the original origin and complete PCM. An intro
MUST declare an exactly representable sample offset and preserve every subsequent
source sample. A context outro MUST start at the next whole video frame after the
complete performance/tail and declare a positive duration separately from frame
rounding. The original audio MUST end naturally without appended PCM silence;
the video MUST continue through all trailing plates. No visual change MUST silently stretch, repeat, trim, remaster or
regenerate audio. A final partial video frame MAY hold the last image beyond the
exact audio end; it MUST NOT imply silently appended PCM. Static measurement views
MUST label their actual observation window rather than imply live activity.

Room plates MUST use verified geometry/capture evidence in the selected audio's
actual ancestry without reconstructing sessions or invoking capture compilation.
Static exports MUST preflight resources/aliases, validate native readable dimensions,
verify decoded audio and frame/cut timing, and publish only complete owned outputs.
Missing or unrelated data and insufficient duration/space MUST fail explicitly.
A static context export MUST NOT claim all-mode release coverage solely from having
mode labels. See [the plate guide](../architecture/static-presentation-plates.md)
and [the stories](stories/static-presentation-plates.md).

### RPF-14: Viewer-facing performance board

A viewer-facing solo, small ensemble, medium ensemble or large production MUST
use the compact native equipment presentation as its primary performance view.
All participating instruments MUST remain visible together with their actual
activity throughout the performance. An automatically rotating isolated-instrument
diagnostic view MUST NOT replace that ensemble board. Supplemental focus/detail
views MAY accompany it without removing the primary participant overview.

Actual amplifiers, microphones, mixing and used mastering MUST remain represented.
The selected mastering components MUST occupy a row below the performing equipment,
connected to the real mixer outputs and observing the actual selected master.
Bypassed processors MUST be identified accurately; equipment MUST NOT be invented
or signal activity fabricated for display. Unmastered contribution workflows remain
valid under RPF-04 and MUST NOT acquire compulsory mastering.

Presentation configuration owns native packing, readable detail selection and
output size. It MUST preserve actual endpoint and signal identities and MUST NOT
shrink a completed widget collection to force a fit. Diagnostic event cards or
verbose routing legends MAY move to context material with explicit omission/
abstraction accounting. Full audio and acoustic routing MUST remain traceable.
Experiments and inspection MAY use focused diagnostics as their primary view.
Trailing graph/room views follow RPF-13.

Acceptance anchors: `tests/test_performance_gallery_board.py`, native-size complete
ensemble proof frames, mastering-stage/native-clock checks and decoded movie PCM
verification in [the gallery](../architecture/production-purpose-gallery.md).
Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
