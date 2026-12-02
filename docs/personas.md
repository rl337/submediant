# Submediant personas

Alice, Bob, and Wiggle Mouse carry forward the three personas from the Wiggle
Token project, using the descriptions supplied by the project owner. These
profiles expand their motivations for Submediant's composition, instrument
modeling, recording, mastering, and presentation workflows. They are design
references, not claims that every desired capability is implemented.

A persona can take several roles. Story labels name the person first and retain
the role to explain what they are doing in that particular workflow.

| Persona | Source role | Submediant focus |
|---------|----------------------------|------------------|
| [Alice](#alice--everyday-listener) | Wiggle Token collector / investor, adapted here as a listener | Enjoying songs, readable presentations, credits, and liner notes |
| [Bob](#bob--listener-and-remixer) | Listener / remixer | Listening, understanding a production, and composing from permitted reusable material |
| [Wiggle Mouse](#wiggle-mouse--producer-and-original-creator) | Producer / original creator | Designing instruments, composing, recording, mixing, mastering, and publishing reusable work |
| [Pete](#pete--studio-engineer) | SpirO: Producer concerned with ordinary hardware and schedules | Studio engineer |
| [Fangore](#fangore--integration-developer) | MechaHarness: Application developer concerned with durable plans and enforced contracts | Integration developer |
| [Taloneth](#taloneth--instrument-model-evaluator) | MechaHarness: ML engineer concerned with qualified validators and honest experiments | Instrument model evaluator |
| [Jill McCormick](#jill-mccormick--presentation-reviewer) | NeoStudio: Journalist and news anchor | Presentation reviewer |

## Alice — everyday listener

**Background.** Alice enjoys listening to Submediant songs. Her name comes from
Wiggle Token's collector/investor persona, but her role here is an everyday music
listener. She does not need to collect assets, use a wallet, or produce music.

**Submediant goals.** Alice wants to discover songs she likes, play a complete
recording, and enjoy a polished listening experience. When she is curious, she
wants readable song information, credits, and liner notes. Accompanying visuals
should support the music and make sense without knowledge of the studio tools.

**Needs and frustrations.** Confusing versions, missing song information,
unreadable captions, distracting visuals, and audio that cuts off before the
performance ends get in her way. She wants to understand what she is listening
to without having to inspect routing graphs or technical measurements.

**Typical journey.** Alice chooses a song, listens or watches its presentation,
reads the credits if interested, and finds another recording to enjoy.

**Success.** She can enjoy the complete song and understand its presentation
without learning how it was produced. These goals describe her experience; they
do not imply that Submediant already provides a discovery or playback application.

**Existing story entry points.**

- [Audience views and liner notes](requirements/stories/production-visualization.md).
- [Readable recording presentations](requirements/stories/standard-recording-presentations.md).
- [Inspect a presentation at her own pace](requirements/stories/static-presentation-plates.md).

## Bob — listener and remixer

**Background.** Bob discovers sounds and compositions by listening. He wants to
try permitted material in his own arrangements and learn how a recording was
made without first becoming a blockchain expert or an audio engineer.

**Submediant goals.** Bob wants straightforward playback, useful credits, and
readable views of instruments, routing, rooms, and processing. As he moves from
listener to remixer, he wants to reuse a retained performance, combine recordings,
try a different mix, and understand the effect of mastering choices. He wants
visuals that explain the audio he is actually hearing.

**Needs and frustrations.** Bob needs clear remix permissions and visible source
attribution; missing terms are not permission. Unreadable diagrams, unexplained
meters, and having to regenerate an approved performance just to change its
presentation get in his way. Playback of an imported authored performance and
creation of a new arrangement are distinct activities for him.

**Typical journey.** Bob listens to a release, inspects a readable production
view, identifies a reusable performance and its supplied terms, then builds a
new arrangement or mix while keeping the source contribution traceable.

**Success.** He can follow the production, reuse suitable material without
accidentally changing its source performance, and tell an original recording
from his own derivative work. Remix permissions and attribution are needs; this profile does not imply
implemented rights enforcement or royalty settlement.

**Existing story entry points.**

- [Reuse recorded performances in a composition](requirements/stories/compose-recorded-performances.md).
- [Understand the mastering signal path](requirements/stories/see-mastering-signal-path.md).
- [Read standard recording presentations](requirements/stories/standard-recording-presentations.md).
- [Inspect static presentation plates](requirements/stories/static-presentation-plates.md).

## Wiggle Mouse — producer and original creator

**Background.** Wiggle Mouse creates reusable sounds and compositions. In
Submediant, that creative practice extends from code-driven instruments and
physical models through performance, recording, mastering, and release design.
Wiggle Mouse owns musical intent and original creation. Pete supports recording
and engineering, Taloneth evaluates instrument models, Fangore builds integrations,
and Jill reviews how the production is explained to its audience.

**Submediant goals.** Wiggle Mouse wants to build expressive instruments and
complete reusable studios, author intentional performances, record them in
chosen acoustic spaces, and retain the results for later mixing and mastering.
They want to diagnose sound with meaningful measurements and listening studies,
and produce visuals and liner notes that explain the actual recording.
Repeatable results and honest distinctions between physical modeling, fitted
approximations, and authored sound design support that work.

**Needs and frustrations.** Losing a performance during a presentation change,
unclear source lineage, incomplete instrument controls, misleading diagrams,
and irreproducible renders interrupt the creative process. Wiggle Mouse wants
durable attribution, preserved source ownership, control over remix permissions,
and verifiable downstream royalties. Recording provenance supports those goals
but does not by itself enforce rights or distribute payments.

**Typical journey.** Wiggle Mouse designs or selects an instrument, authors a
performance, chooses a studio and microphone setup, retains the recording,
revises the mix and master, then packages a release with credits and appropriate
technical or audience-facing views. Reusable source material remains identifiable
through later production stages.

**Success.** They can revisit and explain a released result, reuse the studio
and retained recordings, and share work with its source history intact. Royalty
and permission mechanisms remain future or external concerns unless separately
specified and implemented.

**Existing story entry points.**

- [Perform songs in a reusable studio](requirements/stories/reusable-studio.md).
- [Retain a durable production](requirements/stories/durable-production.md).
- [Connect compatible signals](requirements/stories/connect-compatible-signals.md).
- [Master a retained mix](requirements/stories/master-a-retained-mix.md).
- [Choose production video purposes](requirements/stories/production-video-purposes.md).

## Pete — studio engineer

**Source identity.** SpirO: Producer concerned with ordinary hardware and schedules. Source file: `spiro/spiro/docs/personas.md`
(relative to `~/dev/`; inspected 2026-12-02).

**Submediant context.** Pete wants a recording session to finish predictably on available hardware. In Submediant we extend his production mindset to microphone placement, routing, retained takes, mix revisions, mastering, and delivery. Audio engineering is a local adaptation of his source role.

**Needs and frustrations.** He needs identifiable recordings, recoverable work, clear routing and measurements, and bounded execution costs. He is frustrated by repeated synthesis, lost takes, unexplained clipping, and revisions that silently change the source performance.

**Journey and success.** He records an ensemble, retains the takes, compares mix and master revisions, then checks the delivered audio and its provenance. Success means he can reproduce and explain the result within the available resources.

**Story entry point.** [Studio engineer workflow](requirements/stories/durable-production.md).

## Fangore — integration developer

**Source identity.** MechaHarness: Application developer concerned with durable plans and enforced contracts. Source file: `mechaharness/tests/fixtures/models/personas.json`
(relative to `~/dev/`; inspected 2026-12-02).

**Submediant context.** Fangore builds applications around Submediant. He carries over his concern for explicit product contracts, recoverable work, and requirements that cannot silently disappear.

**Needs and frustrations.** He needs supported APIs, validated signal connections, reusable studio definitions, isolated performance state, and reusable observations for rendering. Hidden coupling, silent data loss, and presentation changes that regenerate audio make integrations fragile.

**Journey and success.** He builds a reusable studio or rendering integration, supplies explicit inputs, checks invalid combinations, and replays retained observations. Success means an application can evolve without changing an approved performance accidentally.

**Story entry point.** [Integration developer workflow](requirements/stories/connect-compatible-signals.md).

## Taloneth — instrument model evaluator

**Source identity.** MechaHarness: ML engineer concerned with qualified validators and honest experiments. Source file: `mechaharness/tests/fixtures/models/personas.json`
(relative to `~/dev/`; inspected 2026-12-02).

**Submediant context.** Taloneth evaluates physical models and fitted instrument candidates. His source emphasis on offline fixtures, versioned evidence, honest comparisons, and rejection of failing candidates becomes a Submediant research workflow. Acoustic expertise is an adaptation, not a claim about his original biography.

**Needs and frustrations.** He needs pinned references, comparable passages and levels, spectral and temporal diagnostics, and separate listening evidence. He is frustrated by cherry-picked notes, metrics presented as proof of realism, and fitted coefficients described as recovered physical measurements.

**Journey and success.** He compares candidate and reference performances, examines failures across pitches and articulations, and records the limits of the conclusion. Success means another investigator can reproduce the comparison and understand why a candidate was retained or rejected.

**Story entry point.** [Instrument model evaluator workflow](requirements/stories/production-video-purposes.md).

## Jill McCormick — presentation reviewer

**Source identity.** NeoStudio: Journalist and news anchor. Source file: `neostudio/packages/n14e/tests/stories/personas.json`
(relative to `~/dev/`; inspected 2026-12-02).

**Submediant context.** Jill carries over her practical, prepared approach to explaining unfamiliar subjects and separating sourced facts from interpretation. In Submediant she reviews release visuals and explanatory material for an audience.

**Needs and frustrations.** She needs readable labels, accurate credits, clear units, meaningful views, and graphics that describe the recording being heard. Tiny diagrams, unexplained meters, and attractive visuals that imply unsupported claims undermine the presentation.

**Journey and success.** She reviews a production view and liner notes, asks what each visible element means, and checks that the explanation matches the recording. Success means a viewer can follow the production without knowing the authoring tools. She is not assumed to write renderers or master audio.

**Story entry point.** [Presentation reviewer workflow](requirements/stories/static-presentation-plates.md).

## Reading the story labels

Labels use **name — role in this story**. Bob owns listening, learning, and remix
outcomes; Wiggle Mouse owns original musical creation; Pete owns recording and
engineering; Fangore owns application integration; Taloneth owns model evaluation;
Jill owns audience-facing presentation review. Alice owns everyday listening, song information, and audience enjoyment. Bob
focuses on active exploration, learning, and remixing.

These are fictional design personas, not interview findings. Source identities
are preserved; Submediant responsibilities above are explicit adaptations. Source
checkouts are provenance references, not dependencies required to use this document.
NeoStudio's unnamed production operator and editor remain unnamed in their source;
they have not been relabeled as Jill. Other inspected casts in Weirdness and
Unchartable were not imported where their needs duplicated these profiles.

Story IDs, acceptance criteria, and implementation status are independent of persona
assignment. Faithful playback and new composition remain distinct activities; see
[Wiggle interoperability](requirements/wiggle-interop.md).
