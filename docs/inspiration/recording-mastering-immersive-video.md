# Inspiration: reusable productions and intentional visual equipment

Date: 2026-11-29. Status: revised inspiration and proposed roadmap, not a runtime
implementation or a claim of standards conformance. This revision supersedes the
earlier audio-release-first sequence and purpose-to-resolution pairing.

Implementation update, 2026-11-30: the
[bounded V1 SVG prototype](../architecture/equipment-representations-v1.md) now
exercises the first three visualization stories using retained audio. The broader
modes, reusable observation expansion and360roadmap remain planned.

## Direction

Treat a retained production as something listeners can inspect from several points
of view: its instruments, musical events, acoustic environment, recording process,
mix, mastering when used, final signal and authored context. Design the comprehensive
360-degree production as the maximal visual case. Smaller flat productions are
intentional compositions/subsets of that vocabulary, not shrunken panoramas or
scaled collections of all available widgets.

Prioritize equipment representations, a schematic vocabulary, independently
renderable production views and eventual orientation-aware spatial video. **Dolby
codec delivery and album packaging are deferred.** Preserve their existing research
and channel-aware infrastructure; neither is a prerequisite for visual progress.

See [implementation milestones](recording-production-milestones.md),
[architectural decisions and implementation review](../architecture/production-visualization.md),
[stories](../requirements/stories/production-visualization.md) and
[the revised presentation requirements](../requirements/rendering-profiles.md).

## Reviewed implementation: build on the current system

The current implementation already has typed immutable components, ports, parameter
bindings and signal references; injected board/skin/encoder factories; recursive
visibility accounting; measured widget footprints; explicit arrangements and
collision/overflow checks. It does **not** simply scale every widget arbitrarily.
Those protections are useful and should remain.

Its main abstraction is nevertheless a collection of panel elements with
STANDARD/COMPACT/TINY presentation policies, not a catalogue of deliberately designed
representations of a particular kind of equipment. Equipment videos use the board's
natural dimensions. The technical mastering view appends a fixed six-card row.
Room schematics exist separately. Source takes persist full samples for their
original visible observations, but that does not establish complete reusable data
for every future expanded graph or mastering analysis.

Retain the typed graph, parameter ownership, observation references, Config hooks,
bounded spools and safe export lifecycle. Add semantic representations and view
planning around them; do not replace the synthesis engine or infer execution from
labels. The detailed [audit](../architecture/production-visualization.md#current-implementation-evidence)
identifies concrete reuse points and missing capabilities.

## 1. Equipment representations with intentional footprints

Provide seven discrete representation families. They are choices, not a cumulative
quality slider; a graph is not automatically a better equipment face.

1. **Schematic:** a functional symbol, identity, typed anchors and logical connections.
2. **Minimal equipment:** a simple physical enclosure with labels, inputs and outputs.
3. **Numerical readout:** selected read-only values, usually seven-segment displays,
   with meaningful units, sign and precision.
4. **Signal levels:** actual dynamic levels or gain reduction with declared scales.
5. **Component-specific visualization:** EQ/filter response, microphone polar pattern,
   compression transfer curve, spectrum or another appropriate view of that equipment.
6. **Designed equipment face:** an intentionally composed face with the controls,
   displays and functional glyphs appropriate to that instrument or processor.
7. **Expanded internal graph:** the actual nested implementation and its connections,
   with observations only where retained data supports them.

A representation declares its equipment families, semantic equipment/port IDs,
parameters, required observations, minimum and natural dimensions, supported poses,
anchor mapping and explicit abstractions/omissions. Repeated representations of one
instrument have separate visual instance IDs but share the same audio identity.
A small canvas selects another representation, pages intentionally or fails; it
does not shrink text below readability. Numeric displays do not become manipulable
sliders merely because a more elaborate face also offers controls. Video faces are
read-only depictions of settings, not a promise of interactive controls.

The [compressor example](visuals/studio-visualization/representation-families.svg)
shows all seven families with provisional footprints. Its numeric readout uses
actual vector seven-segment geometry. Sizes are design candidates requiring
component/content qualification, not a claim that every device fits one rectangle.
Expanded graphs are measured from their actual contents.

## 2. A first-class schematic vocabulary

A schematic is an independent rendering family, not a fallback skin on the full
hardware board. Its functional symbols are reusable on equipment faces. Use
monochrome vectors, common geometry, stable IDs, named connection-anchor slots,
readable labels and explicit legends. Prefer established functional conventions;
use original, consistently documented glyphs where there is no suitable established
instrument/DSP symbol. Do not present our drawings as a complete USITT or IEC set.

Required families are:

- **Instruments:** bowed strings, plucked strings, keyboards, drums, cymbals, mallet
  percussion, wind instruments, voice and synthesizers.
- **Generators:** sine, square, sawtooth, triangle, noise and impulse.
- **Internals:** envelopes, resonators, delays, filters, gain, multiplication,
  summation and splitters.
- **Recording:** microphones; omni, cardioid and figure-eight pattern marks;
  preamps, DI, recorders and acoustic spaces.
- **Processing:** mixers, amplifiers, panners, EQ, compressors, limiters, gates,
  saturators, reverb and crossovers.
- **Measurement:** oscilloscopes, level/stereo meters, spectrum and loudness
  analyzers and phase meters.
- **Output:** speakers, headphones and recorded masters.

Use family inheritance: violin, viola and cello share a bowed-string symbol;
guitar variants share a plucked-string symbol. Text and stable equipment identity
identify the particular instrument. A glyph does not imply that a corresponding
instrument DSP implementation already exists.

The [53-symbol draft atlas](visuals/studio-visualization/symbol-atlas.svg) and
[machine-readable design catalogue](visuals/studio-visualization/symbol-catalog.json)
provide original starting assets. [Research and geometry decisions](studio-schematic-vocabulary.md)
explain their provenance and limits.

Connections distinguish electrical signals, named multichannel buses, acoustic
propagation, musical events and controls using stroke patterns/weight and labels,
not color alone. Waveform/Audio domain badges and Music/control schemas remain
explicit. A filled junction dot indicates actual connectivity; an unconnected
crossing uses a bridge or gap and no junction dot. A bundle does not discard channel
order. A recorded-Performance reference is not a physical cable. The
[connection sheet](visuals/studio-visualization/connection-conventions.svg) is our
proposed visual vocabulary, not a new signal-conversion rule. Continuous gain
control is not automatically Boolean Logic. SIG's pending acoustic/electrical
terminology remains a separate decision.

## 3. Production purpose is independent of resolution and projection

The six [production-video briefs](../architecture/production-video-purposes.md)
now define the audience's question: single-instrument experiment; solo performance;
duet/trio performance; duet/trio room/mastering experiment; quartet/quintet release;
and six-or-more release. They replace the earlier four-purpose preset grouping.
A solo need not be isolated; participant counts do not count DSP children or mics.

Scratch and release are independent rendering modes. Scratch emphasizes targeted
diagnostics while bounding visual work. Release includes all applicable eight view
modes within the video, using readable regions or scheduled detail, rather than
requiring every widget at once. Missing data is unavailable, not inapplicable.
An unused processor is not invented to complete coverage. Companion exports do not
replace required in-video coverage.

Resolution/projection/layout remain injected choices.480p/1080p/4K and360change how
content is composed, not the audio or production purpose. Complete-release coverage
that cannot fit must fail or be explicitly partial. Optional references and controlled
room/mastering comparisons retain actual branch/input/condition provenance.

The [new stories](../requirements/stories/production-video-purposes.md) drive the
[V2 observation plan](../architecture/production-observation-plan.md). Release-ready
acquisition retains a bounded union independent of the initial scratch layout;
scratch-only acquisition discloses its limits and cannot silently promote by
rerunning audio. Recording/retention costs are separate from quick scratch rendering.

## 4. Eight independently renderable production modes

Each view consumes the same retained production and timeline, with its own content
and observation contract. Views may be combined, abstracted or intentionally omitted.

1. **Instrument internals:** implementation structure, parameters and retained internal
   observations; full topology and live-trace coverage are separate claims.
2. **Musical performance:** actual notes, strikes, gestures, activity, score/piano-roll
   context and source timing; musical events are distinct from recorded Performance.
3. **Physical acoustic environment:** real authored room geometry, instrument/mic
   positions and acoustic material parameters. Logical symbol footprint is not a
   room-plan object dimension.
4. **Recording/capture:** microphone directionality, contributions, capture channels,
   DI/preamp paths and recording state where modeled.
5. **Mixing:** actual strips, sends, buses, balances and relevant signal observations.
6. **Mastering:** the actual selected stages and operation-specific readouts, if used.
7. **Final listening/analysis:** delivered audio, levels, spectrum, loudness, phase
   and listening references with declared measurement methods and availability.
8. **Editorial/liner notes:** authored credits, source material, arrangement choices,
   lyrics/notes where provided and production history.

Each plan records **shown, abstracted, omitted or unavailable** content. Accounting
for hidden descendants is not the same as displaying their topology or signals.
A schematic symbol can represent a composite instrument without claiming that all
its internal traces are visible. A mode that needs unavailable data cannot invent it.

## 5. Observation coverage independent of the first layout

Changing a visualization must not regenerate synthesis, capture, mixing or mastering.
Register the union of data required by a chosen reusable-view coverage profile
before normal audio execution: resolved settings/control changes, relevant events
and initial states, sample streams when waveform/spectral views need them, qualified
aggregates for meters, stage clocks/extents, latency and provenance.

Persist this data with a bounded storage/preparation budget. Reuse source-take and
mastering observation infrastructure, while recognizing their actual limits: visible
source samples and 10ms stage envelopes are not arbitrary unseen internals or a
full-band waveform. Plotting a spectrum from saved PCM is analysis, not resynthesis;
turning meter envelopes into an invented waveform is not acceptable.

If a later view lacks data, use a declared permitted abstraction, show the limit,
or fail before output. An explicitly new audio/observation production revision may
be authored separately; the visualization renderer itself never reruns audio as a
fallback. Preserve the full production graph, selected audio branch and immutable
observation references across all visual instances and views.

## 6. Design the maximal spherical experience first

Allow individual instruments dedicated regions with fully expanded internal graphs.
Include physical room configurations, mic positions/materials, capture views,
mixing/mastering that exists and authored liner notes. The
[maximal planning sheet](visuals/studio-visualization/maximal-360-plan.svg) sketches
these regions; it is a planning strip, not an equirectangular frame.

Use a comfortable horizon, stable regions and a declared initial view. Prototype
2:1 3840×1920 and 7680×3840 candidates; qualify actual perspective viewports rather
than infer readability from a flat panoramic image. A sphere has finite readable
capacity. When all expanded instruments do not fit, use authored temporal pages,
additional view outputs or explicit abstractions; never silently scale everything
smaller or promise unlimited detail. Spherical video offers orientation, not free
movement, graph interaction or clickable equipment controls.

Physical sound coordinates stay separate from explanatory panel positions. Moving
an internal graph to another sector does not move the instrument's sound. Retained
sources/room/capture data support a separately qualified orientation-aware spatial
branch. YouTube360 remains the selected target; actual upload and supported-client
head-orientation/listening checks remain required. Stereo spherical prototypes are
useful before that audio branch is ready. Dolby/AC-3 delivery is not a prerequisite.

## 7. Revised priorities and implementation discipline

The active [milestones](recording-production-milestones.md) are: agree the design and
vocabulary; prototype first-class representations/schematic rendering; retain the
needed view observations; implement independent modes and injected flat composition;
complete designed faces/expanded instrument regions; qualify spherical composition;
then qualify orientation-aware spatial delivery.

Native48k audio, richer calibrated acoustics and Performance composition remain
separate enabling work where actually needed. Explicit rate conversion can support
an experimental delivery clock without claiming native source bandwidth. Deferred
Dolby and album packaging research is retained below, not part of the visual critical
path. Manual engineering stays sufficient; automated mastering assistance is optional.

Before renderer implementation, settle the representation/coverage contracts,
source map, user stories, original vector examples, acceptance fixtures and
independent review. Preserve existing technical exports, typed models, injection,
observation identity, aliases/staging/recovery and old approved audio fixtures.

## Deferred research retained from the original direction

Future work can include independently engineered surround/LFE/link policies,
validated Dolby Digital alternatives, album sequencing and CD/storefront derivatives,
cover/liner packaging and bounded engineering assistance. A stereo fallback is an
intentional mix; LFE is distinct from bass management; spatial/head-tracked audio is
not a rotated stereo or fixed5.1 track. No storefront integration, Atmos certification,
real-time DAW, full physical room solver or album distribution is required for this
visualization evolution. Earlier details remain in Git history and existing audio
requirements; deferral does not remove implemented bus/layout capabilities.
