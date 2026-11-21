# Reusable studios and typed performances

## Motivation and ownership

A studio is an execution environment with instruments and effects. A song is
performance data. An album orders song data. Several compatible songs can use
the same studio without each requiring a Python program.

The composition root owns pyiv bindings and studio capabilities. Domain models
own validated immutable data. Performance sessions own runtime services and
state. The interchange boundary owns JSON, canonical identities and pins.

## Requirements

### STD-01: Typed definitions

Songs, albums, patches, graph nodes, gains, routing, and full-song presentation
MUST use typed domain objects internally. Imported collections MUST be
immutable, including nested collections. Dictionaries MAY represent serialized
boundary records or typed lookup maps; they MUST NOT be hidden mutable backing
records for domain objects. Imported execution fields MUST agree with their
verified provenance. Changing a verified definition requires loading new data
and re-establishing its identities, not retaining an old pin on changed fields.

### STD-02: Studio and song ownership

A studio MUST own executable instrument, effect, mixer, and renderer bindings.
Song data MUST own musical patches, dependencies, placements, authored gains,
and presentation cues. Compatibility MUST NOT depend on a song title, path, or
asset-name prefix. Existing baked-pitch recipes remain song data; importing
must not reinterpret them as a newly composed performance (WIG-04).

### STD-03: Compatibility and verification

The studio MUST derive requirements from validated song contents and check
sample format, semantic profile, instrument variants, graph engines/operations,
source roles, dependencies, and routing before execution. A reusable filter
MUST NOT be accepted as a placed sound source or composite sound child. Final
WAV verification MUST still enforce the song's approved hash, including when an
injected implementation declares compatibility but produces different PCM.

### STD-04: Injection and lifetime

Studio services MUST use pyiv Config and typed constructor injection. Runtime
services MUST NOT receive an injector or resolve dependencies through a global
service locator. Studio configuration classes and immutable definitions MAY be
reused. Each performance MUST construct a fresh Config instance and injector;
configured scope caches MUST NOT leak between songs. Render buffers, lineage
caches, and observations MUST reset between executions of one session too.
Service-specific options belong to their owning types, not shared Settings.

### STD-05: Albums

Every selected song in an album MUST be validated and checked against the
selected studio before any track audio executes. Each track MUST receive an
independent performance session. Existing sequence-byte pins, side membership,
cues, gaps, frame counts, and WAV pins MUST remain enforced.

### STD-06: Interchange and optional outputs

Existing dictionary-taking public interchange functions, old song/album JSON,
excerpt commands, and both skins MUST remain compatible. Optional video MUST
not make Pillow or FFmpeg necessary for an audio-only performance. A full
WAV/video export MUST use one verified audio execution (WIG-02/WIG-03).
Execution MUST reject output aliases before destructive destination access.
The protected inputs are the selected sequence/album documents, selected track
sequences, selected studio descriptor, explicitly selected presentation/rig
metadata and artwork, and automatically discovered adjacent presentation
metadata and artwork. Outputs MUST also be checked against each other. Alias
checks MUST normalize absolute paths and `..`, resolve symlinks (including an
existing parent of a nonexistent destination), and compare filesystem identity
for existing hard links. This is a bounded preflight, not protection against
concurrent filesystem changes.

Full WAV/video export MUST stage both outputs. Audio-render, approved-hash,
painting and encoder failures before publication MUST preserve existing
destinations, leave absent destinations absent, remove staging files, and reap
any started encoder. Successful publication replaces each file atomically; the
two replacements are not a joint transaction. Default services MUST remain
usable for a subsequent performance after failure. Trusted overrides own their
internal failure recovery; their state cannot be automatically rolled back.

### STD-07: Studio descriptors

A JSON studio descriptor MAY select the supported execution profile and
restrict capabilities. It MUST NOT import Python modules or select arbitrary
executable classes. Trusted programmatic StudioConfig subclasses provide
implementation extension. Song and album data MUST NOT require per-song Python
classes or contain executable dependency-injection instructions.

### STD-08: Studio-owned skins

A studio MUST own an immutable typed default skin. Render options MAY override
it for one call; subsequent calls MUST return to the studio default. Skin
identity, display text, material family, excerpt palette and full-song palette
MUST be typed validated data, independent of Pillow and song identities.
Painters MUST consume resolved skin properties without looking up custom IDs.
Colors MUST use `#RRGGBB`; source palettes MUST be defensively copied tuples.
The current excerpt painter requires four signal colors; full-song source
palettes MAY have any nonzero length. Material families are the implemented
analog and digital legacy painters plus the equipment-profile glossy wood
renderer. A rendering family does not automatically add arbitrary geometry.

Descriptors MAY select built-in skins by name; they MUST NOT import executable
skin implementations. Custom palettes use typed programmatic definitions.
Trusted Config subclasses MAY replace the board factory for different layouts.
Explicit skin selection takes precedence over studio defaults. The equipment
profile additionally allows independent device overrides as specified in
[EQP-08](equipment-performance.md#eqp-08-device-skins-and-physical-numeric-controls). Without a
selected studio or skin, excerpts MUST retain LED City and full-song export
MUST retain the default studio's Atomcore. The historical `vacuum-tube-core`
name MUST remain an alias for Atomcore.

## Acceptance anchors

- `tests/test_skin_model.py`: custom palette rendering, studio selection,
  override reset, injected board-factory propagation, immutability and validation.
- `tests/test_studio_execution.py`: immutable data, strict versions, real
  injected instrument use, rejected incompatibility, independent sessions,
  repeatability, identity consistency, hash enforcement, and protected paths.
- `tests/test_studio_album.py`: reject a later incompatible or invalid-role
  track before any earlier track executes; valid tracks share a studio.
- `tests/test_typed_recipe_execution.py`: explicit v3 splitter/tuning integer
  examples and older-engine rejection. This is regression evidence, not a
  complete pinned-upstream v3 interoperability claim.
- `tests/test_full_song_video.py`: one actual injected audio execution per full
  export, decoded PCM equality, timing, artwork, and failure preservation.
- Run both canonical singles with `studios/wiggle.studio.json` and the complete
  album with the same descriptor; preserve their original pins.

### Full-video comparison oracle

Run `python scripts/check_full_song_video.py --studio studios/wiggle.studio.json
--output-dir build/studio-verification` from the checkout root (one shell line).
The script selects both canonical singles through its `SINGLES` mapping and
runs each checked-in `render-patchboard.py` unchanged against the same sequence,
cover and verified WAV. This reference comparison applies to Atomcore.

At 24 fps compare decoded H.264 frames with zero-based indices 0, 288, 2880,
and `ceil(outputFrames * 24 / 24000) - 1`. The extraction timestamps MUST match
index/24 within 0.0001 seconds. Both decoded images MUST be 1680 by 720. For each
proof, mean absolute RGB-channel error on the 0–255 scale MUST be below 2 in
every half-open pixel region: case `(1280,145,1680,540)`, scope
`(599,554,1232,679)`, sources `(20,80,1030,265)`, rhythm
`(20,340,1200,520)`, chapter `(86,656,519,684)`. These are deterministic measured
criteria for the designated reference, not MP4 byte equality or full-frame
pixel equality. The generated `verification.json` records errors and timing.
LED City has no checked-in matching reference painter; its acceptance covers
runtime, exact decoded PCM, artwork and synchronization through the video tests,
without claiming Atomcore pixel equivalence.

## Migration boundary and scope

The legacy excerpt geometry/control path still consumes detached wire records
through compatibility adapters. This is explicit remaining presentation
migration work; it does not justify new dictionary-driven domain models. The legacy `Studio` supports the imported Wiggle mono sequence profile.
The distinct [equipment profile](equipment-performance.md) adds note-driven
composition through `EquipmentStudio`; it does not infer notes from imported
graphs. Generalized multi-studio album routing and a complete upstream-v3
fixture suite remain separate work.

Agent procedure: [studio-development](../../.cursor/skills/studio-development/SKILL.md).
Design and commands: [studio execution](../architecture/studio-execution.md).
