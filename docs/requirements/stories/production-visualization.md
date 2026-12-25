# Production visualization stories

Status: a bounded V1 SVG prototype now exercises the first three stories; later
capabilities and complete acceptance remain planned. See the
[V1 implementation and limits](../../architecture/equipment-representations-v1.md).
The original SVG studies are design artifacts,
not executed production observations or completed renderer acceptance. Requirements:
[RPF-01–12](../rendering-profiles.md). Milestones:
[V0–V6](../../inspiration/recording-production-milestones.md). Architectural decisions:
[VIS-AD1–6](../../architecture/production-visualization.md).

## visual_intentional_representation

**V1 prototype evidence:** The bounded V1 prototype renders all seven applicable family examples; tests cover measured bounds, unsupported choices, explicit choices, long labels and configured overrides. See
[implementation/qualification](../../architecture/equipment-representations-v1.md),
`tests/test_equipment_representation.py`, `tests/test_schematic_symbols.py` and
`scripts/check_equipment_views.py`. Complete cross-mode acceptance remains planned.

**Choose a readable representation** — V1. Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — equipment author.

I am preparing an equipment diagram for musicians who need to find a control quickly. A full drawing of every device would crowd out the labels, while a generic box could hide the one control they need. I can give an instrument or processor an intentionally designed symbol, compact face or detailed graph. I choose a view that fits the space and check that the labels and controls are readable. If it cannot fit, I need a clear warning so I can change the view or give it more space.

**Acceptance:** All seven independent families have declared applicability and measured minimum/natural bounds, anchors and required data. For a too-small region the author selects another explicit representation/pages, or the renderer fails; it never shrinks below minimum. Unsupported families are explicit.

**Implementation touchpoints:** component_model.py, equipment_skins.py, panel_arrangement.py, performance_layout.py; future representation services. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Parametrized instrument/mic/mixer/processor cases, minimum-boundary/overflow failures, decoded native-size review and unchanged audio hashes.

## visual_schematic_vocabulary

**V1 prototype evidence:** The53 original glyphs and aliases are packaged and used by standalone schematics and equipment faces. Actual electrical/acoustic/Music routes and scoped junction/crossing geometry are tested; executable Logic/recorded-value ports remain separate planned work. See
[implementation/qualification](../../architecture/equipment-representations-v1.md),
`tests/test_equipment_representation.py`, `tests/test_schematic_symbols.py` and
`scripts/check_equipment_views.py`. Complete cross-mode acceptance remains planned.

**Read a consistent schematic** — V1. Persona: [Pete](../../personas.md#pete--studio-engineer) — audio engineer.

I am tracing a missing sound through a studio. If two cables simply cross on the page but look connected, I could waste time testing equipment that never received the signal. I can follow the actual signal path using familiar functional symbols, clear labels and distinct kinds of connections. I can distinguish a crossing from a connection without relying on color.

**Acceptance:** Catalogue covers every RPF-08 family; family glyphs inherit with specific text labels. All symbols have vector geometry, stable IDs, typed instance anchors and label clearance. Audio, buses, acoustic, Music and control connections are distinguishable; recorded values are labeled. Dots/bridges follow topology, not geometry. No implied type conversion or unsupported DSP.

**Implementation touchpoints:** component_model.py, equipment_skins.py; draft symbol-catalog.json and connection-conventions.svg. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Validate catalogue/anchor geometry, monochrome rendering, graph-derived junction/crossing fixtures, domain/schema mismatch cases and reviewer tracing of a real retained rig.

## visual_same_equipment_many_views

**V1 prototype evidence:** Repeated amplifier representations share semantic/audio identity. Explicit occurrence routes are checked against the existing graph; retained replay traps audio execution and verifies unchanged source artifacts. See
[implementation/qualification](../../architecture/equipment-representations-v1.md),
`tests/test_equipment_representation.py`, `tests/test_schematic_symbols.py` and
`scripts/check_equipment_views.py`. Complete cross-mode acceptance remains planned.

**Recognize equipment across views** — V1/V3. Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — production author.

I am explaining how an instrument made a particular sound. Listeners need to recognize the same instrument as I move from its place in the room to its wiring and then to its internal parts, or they may attribute the sound to another player. I can show the same instrument in a schematic, a physical view and an expanded graph while hearing exactly the same recording.

**Acceptance:** Distinct visual-instance IDs share semantic equipment and observation IDs. No duplicate execution node is created. A visual edit preserves the selected audio recipe, PCM and package identities.

**Implementation touchpoints:** component_model.py, panel_visibility.py, source_takes.py, performance_video.py; future view plan. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Render repeated instances with instrument/capture/mix/master execution blocked; compare PCM hashes and semantic references; reject stale observation revisions.

## visual_retained_observations

**Recompose without making the sound again** — V2. Persona: [Fangore](../../personas.md#fangore--integration-developer) — rendering developer.

A client wants another view of a finished recording after the studio session has closed. Running the instruments again might produce a different take, and inventing missing meter readings would misrepresent what the musicians played. I would like to reopen a saved session and make new views even when its instruments are no longer running. If data is missing, I should learn which view is unavailable before rendering.

**Acceptance:** A bounded coverage union is registered independently of the first visible layout. Retain required samples, aggregates, settings, events/initial states, clocks, latency, tails and lineage. Missing data uses only a permitted labeled alternative or fails. Ten-millisecond envelopes cannot claim full waveform/FFT coverage. No visual request performs audio execution.

**Implementation touchpoints:** source_takes.py, source_capture.py, mastering_view.py, source_take_model.py; future versioned observation artifacts. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Close/reopen a hidden-internals fixture with all audio factories blocked; assert zero execution, budget preflight, lifetime/cleanup, old package identity preservation, corrupt/missing/insufficient observations and valid silent-unavailable measurements.

See [the six production types and scratch/release stories](production-video-purposes.md)
for the revised V2/V3 purpose and observation inputs.

## visual_purpose_independent_output

**Choose purpose separately from size** — V3. Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — composer.

I need to show a work in progress on a large screen and later share a polished performance on a phone. Screen size alone cannot tell me whether my audience wants to inspect an experiment or follow the music. I would try each of six views for experiments and performances as both a draft and a finished video at a size and projection suited to my audience. Changing the picture should preserve the recording.

**Acceptance:** All six production presets and scratch/release modes are independent of 854×480, 1920×1080, 3840×2160 and spherical configuration. Each policy declares minimum content/preferences. Insufficient space/duration is explicit. Resolution/projection/layout are injected, absent from audio identity.

**Implementation touchpoints:** studio_video.py, performance_video.py, tabletop_board.py; future owning purpose/layout configuration. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Purpose × output-config fixture matrix; unsupported combination/insufficient content cases; Config replacement; identity and decoded branch checks.

## visual_independent_modes

**Watch one aspect of a production** — V3. Persona: [Alice](../../personas.md#alice--everyday-listener) — curious listener.

I hear a change in tone and want to know whether the musician changed how they played or the engineer changed the sound. Looking at everything at once makes the moment hard to follow, so I want to focus on one part of the process and then compare it with another. I would like to watch instrument internals, the musical performance, physical acoustics, recording, mixing, mastering, listening analysis or editorial context independently. I would combine the views when there is room.

**Acceptance:** Each of eight modes renders without first drawing the main board. Coverage distinguishes shown, abstracted, intentionally omitted and unavailable. Partial scope is labeled; complete purpose requirements cannot silently disappear. No mode fabricates activity.

**Implementation touchpoints:** room_illustration.py, mastering_view.py, panel_visibility.py, performance_video.py; future view providers. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** One retained production exercises all eight modes separately and selected combinations; missing provider/data and coverage-negative cases; zero audio execution.

## visual_actual_equipment_only

**Show the setup actually used** — V3. Persona: [Pete](../../personas.md#pete--studio-engineer) — recording engineer.

A musician wants to reproduce a sound from one of my recordings. Showing a microphone on a track that went straight from the instrument into the recorder would send them looking for a microphone placement that never existed. I would trace the recording back to a microphone, a direct cable or a digital source. I would expect to see only the mixing, effects and finishing work actually used.

**Acceptance:** Every production identifies instruments, environment, capture and output. No dummy mic, stereo board or rack is required. Used processing retains order/state and provenance even if abstracted. Distance-only captures do not gain invented room positions; composites keep distinct rooms.

**Implementation touchpoints:** recording_model.py, room_capture.py, source_takes.py, mastering_model.py; future coverage policy. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Microphone/DI/digital examples, unprocessed/bypassed/processed chains, multi-room lineage and missing geometry rejection; legacy export regressions.

## visual_isolated_performance

**Present an isolated recording** — V3. Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — solo musician.

I recorded a solo in a padded booth to hear the instrument with very little sound reflected from the walls. I want listeners to connect each change in tone to the way I played and understand how little the room contributed. I would present a solo performance in a padded booth with the actual instrument, musical activity, capture and output visible at useful detail.

**Acceptance:** A padded booth is an environment choice for the solo-performance preset, independent of resolution or scratch/release mode. Use the authored booth scene; do not claim measured isolation. No compulsory mixer/mastering rack. Real retained source/capture observations animate the view.

**Implementation touchpoints:** studios/rooms/padded-booth.room.json, studios/padded-booth-guitar.equipment.json, source_takes.py, room_illustration.py. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Reuse the authored booth fixture and real observations; verify coverage, clocks/tails and legibility at configured native size. Existing booth acoustic qualification does not prove this future visual feature.

## visual_component_specific_readout

**See what each processor does** — V4. Persona: [Pete](../../personas.md#pete--studio-engineer) — mastering engineer.

I need to diagnose why a finished track sounds dull or loses impact. Knowing a device was present tells me little about which frequencies it emphasized, what direction it picked up or how much it reduced loud passages. I would inspect the available measurements for each device, including which tones the equalizer boosts, where the microphone listens and how much the compressor reduces loud peaks.

**Acceptance:** Static/model curves are labeled separately from measured activity. Read-only numerics and meters have measured footprints; seven-segment styling preserves signs/units. EQ/level/compression plots are not interchangeable. Unavailable observations are explicit; no fake movement.

**Implementation touchpoints:** equipment_skins.py, mastering_view.py, recording_model.py; future component plot providers. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Known settings/observations yield correct labeled curves/readouts; silent/bypassed/missing cases, sign/unit bounds, stereo balance and native-size reviews.

## visual_expand_instrument

**Give an instrument its own detailed region** — V4/V5. Persona: [Taloneth](../../personas.md#taloneth--instrument-model-evaluator) — instrument designer.

I am investigating an unexpected sound inside one virtual instrument in a full ensemble. I need room to trace the parts that create it without losing track of the path it takes into the mix. I would explore the connections inside the instrument in a dedicated region while preserving its place in the overall production.

**Acceptance:** Expanded graphs bind actual nested IDs, ports and events. Declared topology fits readable minimums or uses authored temporal pages/additional views. Abstracted descendants are accounted for; no invented wiring or interactive video controls.

**Implementation touchpoints:** component_model.py, panel_visibility.py, performance_layout.py; future graph representation and region planner. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Nested instrument fixture, route/junction/coverage checks, region overflow and temporal coverage; zero-DSP replay of internal observations.

## visual_maximal_360

**Fill a panorama with meaningful views** — V5. Persona: [Jill McCormick](../../personas.md#jill-mccormick--presentation-reviewer) — production designer.

I am designing a video that lets listeners look all around a recording session. A panorama can hold far more information than a conventional screen, but an audience facing any one direction still needs a coherent view of how the sound was made. I would arrange the instrument diagrams, room surfaces, microphones, processing and credits around the viewer, then check which sections also make sense on a flat screen.

**Acceptance:** Plan has initial orientation, stable regions, finite angular capacity, viewport-size/FOV assumptions and a coverage schedule. Ordinary viewports are readable; seam/pole distortion does not hide essentials. Flat subsets preserve references. Panels do not relocate sounds.

**Implementation touchpoints:** room_illustration.py, performance_video.py, studio_video.py; future spherical region/projection services. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Maximal short production plus native flat subsets, perspective viewport/seam/pole/dwell review, oversized-ensemble overflow, budget checks and identical selected audio.

## visual_editorial_context

**Learn who and what made the recording** — V3/V5. Persona: [Alice](../../personas.md#alice--everyday-listener) — listener reading liner notes.

I hear an unfamiliar instrument and want to find out who played it and how the session was recorded. Guessing from the picture could give the wrong person credit. I would like to read the production team’s credits, instrument descriptions and recording context alongside the performance or in a separate editorial view.

**Acceptance:** Text has authorship/source and production revision references. Views distinguish editorial claims, physical models and measured facts. Readable dwell/pages support long notes. No album packaging or storefront delivery is required.

**Implementation touchpoints:** production/package provenance and future editorial view provider; docs inspiration visual examples. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Authored fixture with credits, long text, unsupported claims and missing lineage cases; native-size/viewport reading review and no audio execution.

## visual_turn_and_listen

**Hear sound in a stable world while looking around** — V6. Persona: [Alice](../../personas.md#alice--everyday-listener) — youtube360 listener.

I am watching a concert where I can turn my view toward the players. If a sound follows my head instead of staying with its player, I lose the sense of standing in the room and cannot reliably identify the source. I would turn toward a player and check that the sound stays in the same place in the room. I would also check that the sound measurements describe the version I hear as I turn.

**Acceptance:** Spatial branch has explicit source/capture mapping, orientation, channels and mastering provenance independent of stereo reference and panel poses. Target settings are rechecked before implementation. Actual upload processing, rotation and supported-client listening pass; local metadata alone is insufficient. Dolby is deferred.

**Implementation touchpoints:** recording/channel models and studio_video.py; future spatial renderer and YouTube delivery adapter; selected target ledger. These are existing foundations or explicitly
planned owning services, not a settled public API.

**Planned validation:** Known-direction impulses/rotations, clocks/tails/channel metadata and branch-aware meters; actual processed YouTube upload with viewport rotation and supported-client headphones. Until observed, platform qualification stays pending.



## visual_component_exposure

**Persona:** [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — production author. **Title:** choose each component's exposure per view.
I want to teach listeners how one amplifier shapes a guitar without burying the band overview in internal wiring. I need to choose where to reveal the detail so that people can find the amplifier in both views. I can show the same equipment as a symbol, a face or an internal graph in different
views, while keeping the actual sound and readable labels unchanged.

**Acceptance:** Every root and descendant has all seven declared layout contracts.
Each visual instance requires a single explicit family. Numeric/face/atomic-graph
views identify genuine absence. Plots require an explicit model or actual signal
meaning. Missing observations, invalid detail choices and insufficient space fail
without hidden fallback. Graph boundary/descendant layouts and per-path overrides
are explicit, including distinct inner/outer occurrences of nested composites.

**Implementation:** `component_representations.py`, `equipment_representation_model.py`,
`equipment_representation.py`; [API and migration](../../architecture/component-exposure.md).

**Validation:** `tests/test_component_exposure.py`, migrated V1/retained tests,
`scripts/check_equipment_views.py` and `scripts/check_observation_replay.py`.
The [flat-video prototype](../../architecture/static-presentation-plates.md) now supports scheduling and encoding static plates.
