# Video purpose, ensemble size and scratch/release stories

Date: 2026-11-30. Status: planned behavior and acceptance; the bounded V1 SVG
prototype does not yet implement these composition policies. This expands the
[purpose-independent output story](production-visualization.md#visual_purpose_independent_output).
The [V2a logical compiler](../../architecture/observation-planning-v2a.md) now
implements authored obligation/capability/budget planning for these stories;
the bounded [V2b–d implementation](../../architecture/observation-bundles-v2.md)
qualifies persistence/replay. [Static plates](static-presentation-plates.md) now
provide an initial V3 flat composition slice; complete purpose/release coverage
remains a later gate.
The six use cases are planning presets, not six resolution classes or DSP engines.
Normative contract: [RPF-03/04/11/12](../rendering-profiles.md). Their data requests
are mapped in the [V2 observation plan](../../architecture/production-observation-plan.md).

## video_instrument_evaluation

Persona: [Taloneth](../../personas.md#taloneth--instrument-model-evaluator) — instrument designer.

I am deciding whether a change to a virtual instrument brings it closer to the
sound of the real one. A difference in recording level could fool me into
keeping the wrong version. I would listen to clearly labeled examples at
matched loudness and inspect how each note starts and fades before deciding
which version to keep.

Acceptance:

- Identify the instrument, technique/pitch/dynamics, candidate revision and actual
  environment/capture/output. Show the relevant internal structure/settings and
  selected time/spectral/envelope/decay evidence appropriate to the experiment.
- A reference is optional. When supplied, record its identity, source excerpt,
  clock/channel format, comparison alignment and any audition gain/rate conversion.
  The heard candidate/reference branch and A/B schedule are explicit. Unadjusted
  measurements remain distinguishable from level-matched audition measurements.
- A reference mismatch in pitch/technique/dynamics is disclosed, not silently treated
  as a calibrated optimization target. No reference yields a valid instrument-only
  experiment without fabricated target curves or claims of objective similarity.
- Scratch prioritizes a bounded studied interval and cheap targeted diagnostics;
  release presentation covers the applicable production views while keeping the
  experiment's question and comparison clear. Both retain the selected audio.

Implementation: source_takes, component_model, instrument_candidate/luthier analysis
foundations; planned typed reference/comparison records, observation plan and view
composition. Validation: reference/no-reference, mismatched technique, differing
clocks/channels, alignment/gain provenance, wrong heard-branch rejection, missing
required samples, and zero-DSP recomposition. No automatic optimizer is implied.

## video_solo_performance

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — solo musician.

I have a solo take that might stand on its own or become a part in a larger
arrangement. I need to see the playing and hear the complete ending before I
decide whether to keep it, publish it or record it again. I would watch the
instrument as I listen through the last fading note, then check that the take
I choose is the one saved for later use.

Acceptance:

- Musical activity and the performer/instrument are primary. Environment, capture,
  signal path and final output remain traceable; intrinsic instrument diagnostics
  do not overwhelm ordinary listening.
- Scratch provides targeted playing/technique, level and capture diagnostics with
  a bounded visual-work budget. Release includes readable applicable production
  views and authored context/credits, scheduled where space is limited.
- A solo may use a booth, studio or reflective venue; solo does not mean isolated.
  The recorded contribution identifies dry/emitted, captured/wet and processed
  artifacts actually retained. It never claims editable stems that do not exist.
- Later assembly preserves room/processing lineage and does not silently apply the
  original room or mastering again. Typed reusable recorded Performance composition
  remains the separate planned PERF contract.

Implementation: existing booth fixture, source_takes/source_capture and room scene;
planned composition policy and recorded-performance adapters. Validation: booth and
reflective solo, published/mix-candidate intent, dry/wet availability, missing-stem
rejection, room lineage, scratch/release coverage and unchanged selected audio.

## video_small_ensemble

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — duet/trio performer.

When two or three of us trade a tune, a quiet reply can disappear behind the
lead. I need to connect the entries I see with what I hear so we can decide
whether to rebalance the parts. I would follow each player’s entrance on
screen while listening for the reply. If I can follow the exchange without
watching a bank of meters, the presentation is doing its job.

Acceptance:

- Two or three authored musical participants remain identifiable with shared
  timing, entrances/activity, actual room/capture and used routing/mix/output.
- Scratch emphasizes timing, contribution levels, balance and capture/routing
  concerns. Release emphasizes the ensemble and useful focus changes while covering
  instrument internals, physical context and used engineering in readable intervals.
- Instrument count follows authored musical participants/roles, not component,
  microphone, drum-emitter or channel count. A drum kit does not become a large
  ensemble merely because it contains several modeled pieces.
- Applicable mono/stereo/spatial observations follow the actual heard branch; no
  arbitrary stereo rack or room layout is invented.

Implementation: musical bindings, effective equipment graph, retained captures and
stereo console; planned participant inventory and musical/view composition.
Validation: duet/trio fixtures, shared timing, drum-kit count, unequal activity,
used/unused mixing, readable focus schedule and branch-aware measurements.

## video_environment_mastering_comparison

Persona: [Pete](../../personas.md#pete--studio-engineer) — recording/mastering engineer.

I need to recommend a room or a final processing choice for a small group. A
better performance on the second take could be mistaken for an improvement in
the room or the processing, so I want to compare the same playing under each
condition. I would compare recordings of the same two or three parts with only
the room or the final processing changed. I would want the video to show what
changed and disclose anything else that might explain what I hear.

Acceptance:

- Environment comparisons reuse the same retained emitted performances. Display
  actual room/material/placement/capture differences and real resulting observations.
  Changed microphone arrangements are identified as changed conditions.
- Mastering comparisons use the same selected pre-master mix. Display the ordered
  active/bypassed stages, changed settings and actual branch-specific measurements.
- Comparison records name intended variables, controlled inputs and any additional
  differences. Distinguish an authored subjective comparison from an isolated causal
  experiment when conditions cannot be held constant.
- Heard A/B branch, playback interval, optional level matching and algorithmic
  alignment policy are explicit. Physical travel delays and tails are not silently
  removed. Comparison gains do not overwrite canonical recordings/masters.
- Scratch prioritizes the changed stage and cheap decision-relevant plots. Release
  includes applicable views, explanatory context and the comparison schedule.
  Switching the picture never recaptures or remasters a branch.

Implementation: source_takes, source_capture, room scenes, mastering_model/view and
measurements; planned comparison provenance and composition services. Validation:
same-source two-room and same-mix two-master fixtures, confounded placement changes,
wrong/stale branch observations, bypass/level-matching cases and forbidden audio
execution during all view changes. Creating comparison audio branches is a separate
explicit engineering operation.

## video_medium_release

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — quartet/quintet producer.

I am preparing a video of four or five players who take turns leading. If the
picture stays on one player, a listener may miss who picked up the melody. I
need to check that the focus moves with the music. I would watch the video
through each handoff and check that I could identify the new lead, then
inspect how the group was recorded and mixed.

Acceptance:

- Four or five authored participants have readable ensemble/activity coverage and
  an authored focus schedule; dedicated instrument detail is scheduled or placed
  where readable rather than forcing every full panel on screen together.
- Scratch emphasizes balance, timing, routing and processing diagnostics within
  an explicit visual budget. Release covers every applicable production-view mode,
  actual used stages, final branch analysis and authored credits/context.
- All participants, rooms and engineering remain accounted for through explicit
  shown/abstracted/omitted/unavailable coverage. Required mode coverage cannot be
  silently omitted because the arrangement is busier.

Implementation: existing equipment IDs, retained signal/room/mastering projections;
planned coverage scheduler and view composition. Validation: quartet/quintet cases,
unequal solos/activity, used-stage changes, coverage/dwell and native-size failures.

## video_large_release

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — large-production director.

I am directing a performance with at least six instruments. Showing every
detail at once would make it hard to follow the tune, yet leaving a section
out would hide its contribution. I want viewers to follow the group and still
find each player. I would follow the main performance, then try to find a
particular player and trace that instrument through recording and mixing
without losing the rest of the group.

Acceptance:

- Stable musical groups/regions and an authored focus schedule keep all participants
  identifiable. Dense instrument graphs receive dedicated regions or time instead
  of unreadable scaling. Declared abstraction is distinct from displayed internals.
- Scratch prioritizes a cheap overview and selected diagnostics. Release includes
  every applicable production-view mode and complete semantic/provenance accounting,
  using readable flat pages/intervals or spherical sectors as configured.
- Six or more participants do not imply unlimited capacity. Excess content fails
  preflight or requires an explicitly revised plan; a companion export alone cannot
  make an incomplete release video pass its own required coverage.
- Moving a diagram region does not move its physical sound source or change the
  soundtrack. Orientation-aware playback remains a separately qualified branch.

Implementation: existing immutable graph/observations and planned group/focus,
spherical projection and coverage services. Validation: six-part and larger fixtures,
angular/pixel/time overflow, seam/viewports, participant accounting and zero-DSP
flat/spherical recomposition. No arbitrary maximum is promised before qualification.

## video_scratch_to_release

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — producer iterating on a release.

I am checking a performance for mistakes before investing time in a finished
video. Once I approve the take, a change of sound during final production
would invalidate that review. I need to compare the audio across both
versions. I would use a quick draft to catch problems, then compare it with
the finished presentation to make sure the audience hears the approved
performance.

Acceptance:

- Scratch/release are explicit visual render modes available to every release use
  case. The selected mode alone changes no instruments, capture, audio processing,
  audio quality or canonical audio identity. A scratch label is not an audio engine.
- Scratch has more decision-focused diagnostic emphasis but lower bounded total
  visual work, using simpler representations, cached analysis and fewer visual
  updates where appropriate. Budgets and excerpt/partial scope are recorded.
- Release includes all applicable modes in that video, with readable dwell/regions,
  actual observations and disclosed abstraction. Rendering in release mode does not
  itself qualify loudness, mastering, rights or target-platform playback.
- A recording intended for later release registers a bounded union of scratch and
  release observation needs before each owning stage executes. Source-stage
  readiness does not promise arbitrary future masters; complete readiness requires
  the selected later-stage fragments. A deliberately scratch-only
  acquisition discloses missing coverage. It cannot promote silently: choose an
  allowed representation, fail, or author a separate observation/audio revision.
- Scratch/release visual cost is measured on qualified comparable fixtures; no
  universal wall-time or speedup is claimed without prototype evidence.

Implementation: planned observation acquisition plan (V2), composition/render-mode
policy (V3), current Config/encoder hooks and representation metadata. Validation:
same retained audio through both modes, missing-data promotion, pending-stage
readiness, stale same-name/wrong-branch fragments, storage/working-set
budgets, invalid mode/partial labels, visual-work metrics and no audio execution.

## video_complete_coverage_by_size

Persona: [Jill McCormick](../../personas.md#jill-mccormick--presentation-reviewer) — release video editor.

I need to deliver one performance for both small screens and large displays.
Simply shrinking the large layout could make the credits or instrument details
unreadable. I want to check each version at its intended size before release.
I would compare how the two layouts distribute the information and check that
each keeps all the required details and the original performance.

Acceptance:

- Purpose, participant count, scratch/release mode and injected output dimensions/
  projection/layout are independently recorded. No purpose or mode forces a size.
- At 480p use a small principal view with scheduled detail; at 1080p use a principal
  view plus useful context; at4K allow several readable regions; in360use discoverable
  sectors judged in ordinary perspective viewports. These are prototype strategies,
  not guaranteed capacities or fixed dimensions for each purpose.
- Release coverage includes applicable instrument internals, musical activity,
  physical environment, recording/capture, used mixing, used mastering, final
  listening/analysis and editorial context. Unused processing is not invented.
- Required material is present within the video through readable shown/allowed
  abstracted coverage and authored intervals/regions. Missing required observations,
  time or space cause failure or an explicitly partial label, never false completion.
  Companion outputs supplement but do not replace required in-video coverage.

Implementation: planned purpose/mode policy, representation selection, coverage
scheduler and flat/spherical layout. Validation: six presets × two modes at selected
flat/spherical sizes; include a4K experiment,480p large-production excerpt and an
insufficient-duration release. Validate decoded frames/viewports and actual soundtrack
identity; do not claim prototype plans are already implemented.


## V2b–d implementation evidence

The [durable observation prototype](../../architecture/observation-bundles-v2.md)
adds a bounded actual booth/solo acquisition and mastering fixture to the six-type
logical planning matrix. `tests/test_equipment_observations.py` proves same-execution
hidden signals, two retention policies, explicit pending/master completion, reuse
of earlier fragments for another master and rejection of changed performed notes.
`tests/test_observation_bundles.py` covers byte verification, composition and failure
ownership; `tests/test_observation_analysis.py` qualifies levels, spectra,
correlation, exact bins and disposable cache lifetime. Run
`scripts/check_observation_replay.py` for two independent processes with DSP trapped,
release-data coverage and scratch-only promotion rejection. This is not evidence
that every production type already has an acquisition adapter or V3 release movie.
