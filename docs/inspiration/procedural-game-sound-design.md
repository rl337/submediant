# Procedural game sound design: from references to Pale Blue Dot

Research checked 2026-12-11. This is an exploration and proposed listening study,
not an accepted engine design, acoustic validation, or a new delivery contract.
It follows the note on remote branch `foley-procedural-audio-notes` (`49303b1`).
Existing production context: [Pale Blue Dot modeling plan](pale-blue-dot-sound-effect-modeling-plan.md)
and [sound-kit handoff](../guides/pale-blue-dot-sound-kit.md).

The direction is to extend Submediant's existing object and physical-model
hierarchies: parameterized physical bodies produce concrete sound families.
A body supplies the mechanics and supported responses; concrete definitions bind
its parameters, and interactions make it sound. The existing offline source and
delivery pipeline provides an audition path for those models.

## What the references contribute

### Farnell: analyze the event before choosing generators

Andy Farnell's [Designing Sound](https://mitpress.mit.edu/9780262014410/designing-sound/)
(MIT Press, 2010) presents sound as an interactive process. The publisher describes
examples proceeding from analysis of a phenomenon through a model to a Pure Data
implementation. [MIT's course discussion](https://ocw.mit.edu/courses/21m-380-music-and-technology-sound-design-spring-2016/pages/instructor-insights/course-inspiration-and-design/)
also emphasizes learning to hear the component processes of everyday sounds.

Our application: describe a locker closing as panel movement, contact and latch
settling before deciding how many oscillators it needs. Listen for what makes the
event recognizable and which details can be simplified. The book's thesis is an
approach to investigate, not evidence that our models already sound realistic.
This exploration reviewed the publisher and course descriptions, not the full book
or its example patches. The branch's Spore anecdote is not needed for this proposal.

### GameSynth: separate contact from the object that rings

The [Impact / Contact tutorial](https://tsugi-studio.com/blog/2018/09/06/gamesynth-impacts-contacts/)
separates resonances, impact noise, surface properties and motion control. Its modes
have individual frequency, amplitude and damping. This offers useful independent
controls for body character and the contact that excites it.

[Creating Sound Materials](https://tsugi-studio.com/blog/2023/09/05/creating-materials/)
illustrates different resonance and texture treatments for materials. For our
study, use authored effective responses: a dull casing and a ringing latch, for
example. A material name alone does not identify a measured physical object.
The numerical settings in that tutorial belong to its modules; they are not
portable physical constants for our renderer.

The [Sketch Pad](https://tsugi-studio.com/blog/2019/01/08/procedural-audio-sketch-pad/)
maps position, speed and pressure to several sound parameters. The lesson for a
future sliding door is to drive sound from the movement phases, rather than stretch
an entire rendered file to a new duration. A drawn gesture could be an authoring
input; importing animation or inferring physics from video is additional work.

### Particles: a scheduling idea, with an important distinction

GameSynth's [Particles tutorial](https://tsugi-studio.com/blog/2022/08/30/playing-with-sonic-particles/)
describes a granular synthesizer: emitters control the rate, movement and lifetime
of particles whose sounds come from wave files. It is not evidence of a fully
sample-free debris simulation.

We can investigate the emitter pattern independently: a finite sequence of small
synthetic contacts with an authored density and decay. That could serve container
rattles, recycler chatter or fragments. Neither physical collision solving nor a
granular sample engine is necessary to test this idea. Event count and total work
need explicit bounds. This is a later study, after a single contact is useful.

### FoleyKit and plinkfx: compact, reproducible authoring

[CreatorOps FoleyKit](https://github.com/creatorops-studio/foleykit) documents a
preset/parameters/seed interface with validation and offline WAV rendering. Its
[product page](https://creatorops-studio.com/products/foleykit/) explicitly describes
the results as synthesized and better suited to stylized effects than realistic
Foley. Treat determinism and performance statements as project claims until tested
in a pinned environment. Compact intent specifications are useful independently
of its token-efficiency claims.

[plinkfx](https://github.com/maximilianfeix/plinkfx) combines layered sound recipes
with audition and export tooling. Its [parameter reference](https://github.com/maximilianfeix/plinkfx/blob/main/skills/plinkfx/reference.md)
includes modal sources, FM, formants, swept filters and variation controls, plus
playback cooldown and voice limits. These suggest experiments for resonant objects,
Typo's voice and moving noise textures. We have not audited its DSP or established
cross-renderer equivalence. Its loop and level policies need not replace PBD's.

### Pure Data / libpd: a possible implementation, not a prerequisite

[libpd](https://github.com/libpd/libpd) embeds Pure Data and provides host-language
wrappers. It is worth evaluating if a particular Pd patch or a demonstrated runtime
need warrants it. Learning from a Pd model does not require adopting Pd as the game
runtime. Native Python offline synthesis is the smallest comparison with our current
assets. Runtime scheduling, latency, platform builds and numerical parity would
need a separate evaluation.

## What Submediant already has

The current checkout already implements much of the compact-recipe workflow:

| Responsibility | Existing implementation | Relevant limit |
|---|---|---|
| Immutable source and occurrence | [`sound_effects.py`](../../src/submediant/sound_effects.py): definitions, layers, resolved triggers, renderer and Config hook | Offline 24 kHz float synthesis; no realtime or block-execution claim |
| Contact-like sounds | [`pale_blue_dot_effects.py`](../../src/submediant/pale_blue_dot_effects.py): `impact`, tone/noise helpers | Three damped sine modes plus a noise transient; authored effective character |
| Machinery, robot and rooms | [`pale_blue_dot_world_effects.py`](../../src/submediant/pale_blue_dot_world_effects.py) | Mostly fixed gestures; exact periodic ambience and established base/overlay balance |
| Delivery and evidence | [`pale_blue_dot_effects_export.py`](../../src/submediant/pale_blue_dot_effects_export.py) | Family gains, source identities, seeds, decoded peaks, loop checks and soundboard |
| Game package | [`pale_blue_dot_audio_pack.py`](../../src/submediant/pale_blue_dot_audio_pack.py) | Existing 182-candidate catalog and verified CAF delivery; artistic acceptance remains separate |

Variation currently changes noise and, where enabled, one sound-wide tone detune
draw. That preserves related pitches but does not create new contact patterns,
different strike locations or different motion. Additive damped tones can suggest
resonance; they are not already a resonator responding to an arbitrary excitation.
The current noise layer has a fixed low-pass filter, not an automated band-pass.

## Continue the existing hierarchy with parameterized bodies

The [physics-first hierarchy](../architecture/physics-instrument-hierarchy.md)
already distinguishes equation families, pinned parameter lineage and equipment
placement. Preserve those relationships for Foley. The inheritance in
[`percussion_models.py`](../../src/submediant/percussion_models.py), such as
`DrumDefinition` to concrete toms and kick, is an existing example of a family
contract with concrete definitions. Reuse applicable contracts; a Foley body does
not become a drum merely because both can be struck.

Organize physical families around supported mechanics. Material and game-event
labels alone do not define those mechanics. A metal bar, metal panel and metal
container can require different models, while one bar family can admit several
materials and geometries.

| Family parameterization to investigate | Concrete sound identities it could support |
|---|---|
| Beam/bar geometry, elastic properties, density, supported boundary and loss model | Rods, bars, small structural parts |
| Thin plate geometry, thickness, elastic properties, density, support and loss | Trays, covers, casing panels |
| Air cavity or air column with supported openings and losses | Hollow vessels or pipe air resonances |
| Explicit assembly of compatible bodies, attachments and air responses | Containers, doors and machinery |

This table is proposed scope, not a list of implemented general Foley solvers.
Shells are not interchangeable with plates. A pipe can have structural and air
modes; a container can have walls, enclosed air and loose contents. Compose these
where needed rather than treating an assembled object as a material preset.

Each applicable family owns typed, validated parameters:

- Geometry and material: supported dimensions, density and elastic properties,
  retaining anisotropy where modeled.
- Supports and loss: implemented attachment/boundary conditions and an explicit
  damping law, with measured, derived and effective values distinguished.
- Excitation coupling: contact position, direction and spatial extent. The
  interaction supplies the force/time history.
- Observation: supported location, direction and response quantity. Mechanical
  displacement or velocity is not automatically predicted radiated sound.

The bar solver in [`bar_geometry.py`](../../src/submediant/bar_geometry.py) currently
solves normalized free-free beam modes for effective undercut shapes. It is not
already an arbitrary supported bar with a complete contact/radiation renderer.
[`PlateGeometry`](../../src/submediant/luthier_geometry_body.py) supplies equivalent
plate mechanics within wood-range bounds and instrument-specific assumptions;
simply selecting metal would exceed its current contract. Existing body/cavity
research can inform new families without silently broadening those contracts.

Concrete family members bind complete parameter values through the existing
parent/derivation approach where supported. Sharing a parent shares the equations
and contract; it does not require identical damping or fitted coefficients.
Extend supported adapters explicitly, following
[parameterized parent extraction](../../.cursor/skills/physics-parent-extraction/SKILL.md).
Compatible old leaves retain complete resolved parameters and renderer parity;
new bodies require their own validation. Equal modal backends do not establish
equal physical families.

An interaction can strike or rub a body in a specified support state. Holding an
object, opening a lid or moving a door may change its constraints and damping;
the reusable object need not have an unchanged transfer response in every state.
Game palettes select concrete objects, interactions and balance. PBD filenames
remain delivery identities rather than physical base classes.

## How a body becomes an audible event

```mermaid
flowchart LR
    A[Action and timing] --> B[Contact or excitation]
    B --> C[Object response]
    C --> D[Game palette and balance]
    D --> E[Rendered asset and audition]
```

These are sound-design questions, not five proposed classes or a public graph API.

- **Action:** what happens, and which contact or transition must match the picture?
- **Contact:** is it a hard click, soft thump, irregular scrape or repeated chatter?
- **Object:** what rings, how long, and which frequencies identify its character?
- **Palette:** how much exaggeration, pitch organization, width and prominence fit this game?
- **Delivery:** which variants, lengths, formats and playback rules does the game use?

A strength control might change contact brightness and body amplitude together;
randomizing every parameter independently can destroy the object's identity.
Perceived size, hardness and roughness are descriptive controls until a qualified
physical model supplies units and evidence. Preserve the distinction between an
authored modal sound and a solved contact/material model.

## Luthier as the shared research workflow

Use [Luthier](../guides/luthier.md) to investigate these families alongside musical
instrument bodies. Foley broadens the range of geometries, materials, supports
and excitation we study; documented findings can improve both game sounds and
instruments. This is a shared physical-modeling program, not a separate Foley
research engine. Luthier orchestrates the existing injected modeling, rendering
and analysis services; body definitions continue to own their parameters.

For each resonant study, document:

1. The physical question, family equations, supported parameter ranges, geometry,
   material, support state, excitation and observed quantity. Identify measured
   inputs, authored hypotheses and effective fitted values separately.
2. A reproducible baseline and controlled variations. Register source rights,
   hashes, exposure/roles, fit bounds, budgets and stopping rules before fitting.
   Freeze candidates before evaluation; retain unsuccessful trials.
3. Mechanical/numerical checks alongside audio analysis: mode placement, damping,
   contact sensitivity and available observation/radiation behavior. Use Luthier's
   reference-percentile reporting plus fine-spectrum and temporal diagnostics
   where suitable. Unpitched sounds do not need an invented fundamental.
4. Annotated auditions: what changed audibly, whether it supports the intended
   family, where the model fails, and which other bodies or instruments might
   benefit. Retain complete tails and distinguish source, body and room effects.
5. A transfer experiment on a named second use. Reuse the applicable mechanics
   with explicit concrete parameters, compare against that use's baseline, and
   document gains, controls and observation differences. Promotion remains a
   separate decision from completing a study.

Body characterization and matching a recording are distinct: recorded spectra
combine excitation, body response, radiation and recording conditions. Track
mechanical consistency, reference agreement and listening results separately.
A better spectral fit alone does not establish better physical body parameters.

Examples of useful bridges are bar contacts to mallet excitation, panel responses
to percussion or soundboards, cavity/opening studies to hollow-body resonators,
and attachment losses to instrument supports and damping. These are hypotheses
to test, not evidence that a fitted Foley coefficient transfers unchanged.
Geometry families and equation contracts may transfer even when their numerical
values do not.

Use several supported excitations on a fixed body to distinguish body behavior
from a particular contact recipe. Impacts expose decay and resonant modes;
repeated or sustained drive can expose accumulation and excitation-dependent
behavior. A good isolated clunk does not establish a good bowed or continuously
driven instrument. Keep the input definition fixed within each comparison and
test those different regimes separately.

Existing Luthier commands have bounded adapters, not universal Foley support.
For example, generic `compare` currently accepts aligned, equal-length mono
24 kHz PCM16 clips up to ten seconds; the modeler has specific supported family
methods. Add explicit adapters where a study needs another excitation, format,
observation or family. Do not represent an unsupported event as a musical note
merely to pass an existing interface. Follow the
[Luthier requirements](../requirements/luthier.md) and
[modeling workflow](../../.cursor/skills/luthier-modeling/SKILL.md).
Preserve original reference data; comparison derivatives record their preparation
and any excluded bandwidth or decay. Those CLI limits do not define the research
program's canonical recording format.

Keep reproducible run artifacts under fresh `build/` paths, and maintain authored
study explanations and conclusions in `docs/`. Record enough resolved parameters,
implementation/environment identities and provenance to reproduce the result.
This research proposal adds no new CLI command or accepted model.

## First body-family study

The selected concrete starting scene is now the
[bottle-and-can cave-entrance study](bottles-and-cans-at-the-cave.md), with sourced
container forms, separate cavity/body responses and a registered listening sketch.
The bar/panel suggestion below remains another supported direction to investigate.

Start with a body whose mechanics can be represented credibly: a free bar or a
thin panel under an explicitly supported boundary model. Choose one geometry axis
and one material-property axis, generate concrete members, and excite them with
the same declared contact. A casing panel or tray can supply the intended PBD
identity, with the geometric approximation stated explicitly.

Check parameter validity, expected scaling within the model's assumptions,
deterministic compilation/rendering and audible continuity across the family.
Where extracting existing implementations, check exact resolved-model and PCM
parity separately from acoustic quality. Then test another supported contact on
the same members. This demonstrates extensibility through a physical family,
rather than collecting unrelated recipes. Numerical and listening results still
remain to be produced.

## Subsequent action audition: one locker latch

The earlier latch proposal below is an application study after a defensible body
model exists. It does not define the physical hierarchy or take priority over
the body-family study.

Question: does separating contact and body create a more tactile and recognizable
latch than the current recipe, while remaining comfortable on repetition?

Use the final latch in `sfx-ship-closet-01/02` as the context. The current recipe
places that hit at 0.33 s in a 0.5 s asset. Hold the preceding movement, onset,
duration and scene context fixed. Confirm that this is the intended visual contact
before calling it synchronized to the game. Study the isolated latch as well as
the complete locker sound.

1. Keep the existing recipe as the baseline. Author two contrasting effective
   body characters: damped casing and ringing latch. These are study labels, not
   measured material identities.
2. Make three strengths and three seeds for each character: 18 new candidates,
   alongside the baseline. Change only a few declared contact/body controls.
   Begin with existing tone/noise layers; if they cannot represent the hypothesis,
   document the missing capability before changing the shared renderer.
3. Compare the isolated medium-strength latch contributions at matched listening
   loudness over the same evaluation window, then hear the assembled asset with
   the preceding sound held fixed. Separately audition the strength progression
   with one fixed study gain, preserving the
   intended level differences. Do not normalize every candidate to the same peak.
4. Audition contact alone, body alone, then their sum. A useful result depends on
   their relationship, not merely on adding more treble or a longer tail.
5. Play a fixed repeated-use sequence and a short scene with overlapping effects
   and representative music. Check headphones, mono and a phone speaker. Ask whether
   the action reads clearly, strengths feel ordered, and variation stays unobtrusive.

Contact/body separation here is an authoring decomposition. Additive modes can
demonstrate a useful body character without establishing an excitation-independent
resonator or a physical contact model.

A technical pass checks repeatability in the recorded environment, finite samples,
bounded work, peak headroom, complete tails and the unchanged contact anchor. If
the 0.17 s available tail is too short for a proposed response, record that conflict;
do not silently truncate it or extend the game's asset contract. Record resolved
controls, seeds, source hashes, software versions, gain and measurements with any
future audition under a fresh `build/` directory. Listening acceptance is a separate
record from those measurements. This exploration has not rendered these candidates.

## Applying a successful result

| Next family | PBD opportunity | Next question to test |
|---|---|---|
| Discrete object contacts | Merge drops, feeder and land actions | Does the same object response stay recognizable across different contact sequences? |
| Bounded micro-events | Container rattle, recycler, settling parts | Can density and slowing activity communicate motion without a random clatter? |
| Continuous contact | Door travel, fabric swish, scraping | Which moving filter/contact controls are audible improvements over the fixed noise layer? |
| Powered motion | Door motor, replicator, engine | Can acceleration, steady drive and stopping share a coherent machine identity? |
| Character gestures | Typo | Do formant or FM experiments add expression while preserving the current character? |
| Environment | Pipe drips and local machinery | Can sparse events add life while respecting the approved quiet ventilation and room overlays? |

These are priorities to audition, not assertions that every existing effect needs
replacement. Preserve existing asset bytes and authored mixes while experimenting.
Keep new recipes opt-in and identify revisions explicitly.

For another game, reuse the applicable physical families and concrete body
parameterizations, then author its own palette: object characters, timing,
variation limits, pitch vocabulary and balance. Add new physical families through
the existing hierarchy when their mechanics require them. Keep PBD catalog/export
concerns with the game rather than making them physical-model responsibilities.

Future micro-event variation should use explicit occurrence and sub-event identities
so unrelated edits do not reorder random draws. That is a prospective design issue,
not a reason to change the current seeded renderer. Replay guarantees need pinned
implementations and environments; equal seeds alone do not establish portable PCM.

Pre-rendered variants can establish the sound-design value first. Game-side variant
selection, repetition avoidance, concurrency limits and priority/mix rules deserve
their own integration study. A standalone WAV's peak check does not prove arbitrary
game overlaps safe. MCP, animation ingestion, a universal patch format and runtime
synthesis can wait for a concrete task that needs them.
