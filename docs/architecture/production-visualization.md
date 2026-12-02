# Intentional equipment and production visualization

Date: 2026-11-29. Status: architectural decisions and prototype brief; no new
renderer API is frozen. A bounded V1 SVG prototype is now implemented; see
[its scope and qualification](equipment-representations-v1.md). This document supports the revised
[studio inspiration](../inspiration/recording-mastering-immersive-video.md) and
[active milestones](../inspiration/recording-production-milestones.md).

## Current implementation evidence

The review uses checkout baseline `0068dc6` plus the pending design documents and
padded-booth fixture. Implemented capabilities and proposed work are distinct.

- [ComponentDefinition/SignalRef/Presentation](../../src/submediant/component_model.py)
  provide immutable identities, typed ports, recursive component structure and
  STANDARD/COMPACT/TINY element policies. Those policies are not the seven proposed
  equipment representation families. Existing PERFORMANCE means musical performer
  events; it is not the proposed reusable recorded Performance.
- [EquipmentSkin](../../src/submediant/equipment_skins.py) measures minimum hardware
  and text/numeric/signal sizes. [Panel arrangements](../../src/submediant/panel_arrangement.py)
  cover child/display declarations and reject overflow. The current system already
  protects minimum footprints rather than simply scaling every widget to fit.
- [VisibilityPlan](../../src/submediant/panel_visibility.py) preserves hidden-node
  accounting; [PanelLayout](../../src/submediant/performance_layout.py) validates
  coverage, geometry and routed endpoints. Reuse these invariants while extending
  the meaning of explicit representation/abstraction. Rect and several paths have
  a3840-pixel bound;8K projection is not solved by silently raising global limits.
- [PerformanceBoardFactory/PerformanceVideo](../../src/submediant/performance_video.py),
  [tabletop boards](../../src/submediant/tabletop_board.py) and
  [VideoOptions/VideoEncoder](../../src/submediant/studio_video.py) supply injected
  painters/encoders and stage-safe exports. VideoOptions currently has no independent
  purpose/view/representation/projection plan. Movies follow natural board size.
- [MasteringProjection/MasteringObservations](../../src/submediant/mastering_view.py)
  already separate rendering from DSP and use actual stage observations. The
  technical board is a six-card300px row on a2520–3840px board. Its10ms
  min/max/RMS stage envelopes cannot support arbitrary waveform/FFT views.
- [RoomIllustrator](../../src/submediant/room_illustration.py) binds an overhead
  schematic to the compiled scene and embeds provenance. It is a separate view,
  not a full material/stand/room visualization engine.
- [SourceTakeService](../../src/submediant/source_takes.py) persists exact visible
  sample observations with budgets and lifetimes. Its observation inventory derives
  from the original layout's placements. Hidden internals and future view data are
  not automatically retained. Capture/mix/master packages retain selected artifacts,
  not every possible downstream stage sample stream.

These findings favor an additive presentation layer around existing typed models,
DI, observation storage and safe output infrastructure. There is no reason to
replace the instrument DSP, serialize arbitrary renderer classes or add global
service locators.

## Decisions

### VIS-AD1: Representation is independent of equipment execution

A representation describes an existing semantic instrument/device, not a new DSP
node. Plan seven explicit families: schematic, minimal equipment, numerical readout,
level meter, component-specific visualization, designed face and expanded graph.
They are independent capabilities rather than cumulative levels. A face may reuse
functional glyphs without becoming a schematic, and a graph may show topology
without claiming every internal live trace.

Proposed representation data records applicable equipment families, represented
component/port/parameter IDs, requirements for observations, minimum/natural bounds,
anchor slots, label clearance, supported poses and explicit abstraction. An instance
has its own visual ID plus the semantic equipment path. A second view of a cello
does not instantiate another cello or alter its source PCM.

Choose a representation meeting content/data/bounds constraints; otherwise use an
explicitly permitted alternative, author pages or fail. No arbitrary reduction
below readable glyph/text/meter sizes. The original [vector family examples](../inspiration/visuals/studio-visualization/representation-families.svg)
are provisional footprint studies, not a frozen API or universal size table.

### VIS-AD2: Schematic symbols are reusable functional assets

Keep glyph geometry separate from equipment faces and port semantics. A draft
symbol has a stable family/variant ID, local viewBox/grid, stroke/foreground policy,
anchor slots and label bounds. An instance binds those slots to actual typed ports.
The symbol never manufactures controls/inputs/outputs. Family inheritance and label
variants avoid separate violin/cello/guitar-model drawings where one family symbol
communicates the same role. Unknown equipment gets a permitted labelled-block
abstraction, not a fake exact pictogram.

Connection style is not payload type: electrical, bus, acoustic, Music, control and
recorded-value relationships have distinguishable monochrome conventions, with
schema/channel/domain labels. Continuous gain automation is not Boolean Logic.
Connected dots/unconnected bridges derive from topology. Keep physical room-plan
geometry separate from logical schematic footprints. Original assets and references
are in [the vocabulary study](../inspiration/studio-schematic-vocabulary.md).

### VIS-AD3: Purpose, mode, representation and output are separate

The [six production presets and scratch/release policies](production-video-purposes.md)
select minimum useful content and preferences independently of video size.
Independent view descriptions select instrument internals, musical performance,
physical environment, recording/capture, mixing, mastering, final listening/analysis
and editorial content. Each can render alone without rendering the main board first.
A representation plan chooses how each selected device is shown within those views.
Layout/projection configuration composes them for flat or spherical output.

Resolution, projection, frame rate, layout strategy, encoding and audio-branch
selection belong to owning render/export configuration supplied through Config
hooks and typed constructor injection. They are not fields that change the audio
Performance's identity. Do not infer purpose from titles/counts or resynthesize
because a user selects another view.

The latest user direction replaces earlier proposed mandatory mic/stereo/mastering
and purpose/resolution pairings: instruments, environment, capture and output remain
part of production context; actual mixing/effects/mastering are included when used.
The normative [RPF contract](../requirements/rendering-profiles.md) is revised in
this change rather than relying on inspiration to override it informally.

### VIS-AD4: Semantic coverage has four states

Record shown, abstracted, intentionally omitted and unavailable content separately,
including equipment paths, parameters, topology and observation kinds. A compact
instrument glyph can account for descendants as abstracted; it cannot claim their
topology or waveforms were shown. A numeric meter is not a scope. Purpose-specific
minimums and explicitly selected modes determine acceptance, not a requirement to
put every widget into every movie.

Retain complete underlying graph/provenance accounting. Preserve the existing
full-detail technical board and its legacy fixtures; EQP's compound-panel rules
continue to apply there. New representation plans use explicit coverage rather than
quietly deleting nodes or weakening technical rendering checks.

### VIS-AD5: Retain reusable observations before normal audio execution

Preregister the union required by a bounded reusable-view coverage profile. Data
requirements include settings/control changes, musical and logical events/initial
states, selected full sample streams, qualified aggregates, stage clocks/origins,
latency, finite tails and source/processor lineage. Source/capture/mix/master views
must bind the actual selected revision; a prior room's console traces cannot animate
a new recording. An audio-mix identity alone does not establish visual coverage.

Estimate disk/preparation/working-memory cost before execution; raw data volume
can exceed existing retention budgets even when block memory is bounded. Deduplicate
proven aliases while preserving explicit references. Use versioned new observation
artifacts/coverage metadata instead of rewriting historical package hashes.
Derive RMS/FFT/curves only from sufficient retained samples/settings. Static/model
response, aggregate-meter and full-waveform capabilities are not interchangeable.

A visualization request performs zero synthesis/capture/mix/master executions.
Missing data permits only a declared alternative/annotation or preflight failure.
Collecting additional observations is a separately authored production revision,
not a hidden renderer fallback. Retain actual data through encoding and preserve
failure cleanup, path protection and manifest publication semantics.

### VIS-AD6: Design maximal360, qualify finite capacity

Design an observatory with dedicated instrument regions that can expose complete
internal graphs, plus actual rooms/materials/mics, capture, mixing/mastering when
used and authored liner notes. Prototype the content units alongside native-size
flat compositions; maximal design does not require completing a spherical engine
before discovering text-budget problems.

Use typed spherical poses/region geometry and a dedicated projection budget rather
than widening legacy Rect validation globally. Keep equipment and observation IDs
stable across flat placement and spherical instances. Qualify normal perspective
viewports at the intended FOV/display size, plus seam/polar behavior, timings and
resource cost. An8K panorama does not guarantee readable internals everywhere.

When expanded instruments exceed angular capacity, use authored temporal pages,
additional independently rendered views or permitted abstraction, with the same
coverage record. Do not imply interactive switching in ordinary video. Physical
sound-source coordinates and explanatory panel poses are independent. Qualify a
separate orientation-aware audio branch and its world/view orientation on YouTube360;
fixed5.1/Dolby delivery is not a prerequisite.

## Prototype boundary and non-goals

First use real retained samples for a small instrument/booth rig, mixer and one
processor. Render applicable representations and independent views; assert audio
execution counters stay zero and source hashes stay fixed. Extend observation
retention where coverage is insufficient, then compose larger/360 examples.
Concrete class names, schema, fonts, default footprints, dwell/angular budgets and
resource limits become public only after these prototypes and review.

The original dossier did not implement renderers. The additive V1 SVG prototype
now implements a bounded subset; it does not implement strict signal ports, a Performance
resolver/compositor, calibrated acoustic materials, native48k synthesis or spatial
encoding. Existing audio capabilities remain. Dolby delivery and album packaging
are deferred; automated engineering, storefront publishing and a new DAW are out
of this critical path.
