# Static presentation plates

Status: implemented bounded flat-video prototype, 2026-11-30. Follow-on to
[explicit component exposure](component-exposure.md) and V2 retained observations.

A presentation holds one readable view at a time. An author can schedule about
five seconds of signal routing, then five seconds of room/microphone positions,
then other views. Viewers can pause and scrub between these full-frame plates.
Every unique plate is rendered once; video frames reuse its pixels.

## Plan and audio timeline

A typed plan contains unique plate definitions and ordered positive-duration holds.
A hold references a defined plate and uses integer video frames. Injected flat output
configuration owns dimensions and integer frame rate; 854×480, 1920×1080 and
3840×2160 are independent targets. Detail choices remain mandatory per component.
A five-second convenience duration is exactly five times the chosen frame rate.

The author explicitly chooses one timeline policy. The example defaults to trailing context:

- Silent context outro (default example): the complete performance and its tail
  play first. Context begins at the next whole video frame and continues for the
  explicitly authored outro duration. The audio track ends naturally, with no added
  PCM silence; video continues after it. A hold boundary at that transition is required.
- During audio: plate holds cover the original audio duration, with the last video
  frame rounded up when necessary. The soundtrack begins at zero and is preserved.
- Silent introduction: an explicitly declared video-frame offset introduces silence
  before the original complete audio. That offset must map exactly to integer audio
  samples. Holds cover the resulting duration; no extra silent outro is inferred.

None of these policies stretches, repeats, trims, remasters or otherwise regenerates music.
A schedule too long/short for the selected policy fails before encoding. Audio and
video clocks remain distinct, with exact integer conversions and a reported final
partial-video-frame duration. This first increment renders static snapshots, not
live meters pretending to update over the hold. Any measured plate identifies its
selected observation window separately from its display interval.

## Retained plate sources

Equipment plates use the existing required-family requests, graph policies, actual
routes and retained equipment view. A room plate decodes the verified geometry and
capture snapshots into descriptive room/source/microphone data, validates their
scene/timing lineage, and draws positions, heights, directions and actual boundary
materials. It must not reconstruct an equipment session or run the room compiler.
No geometry may be inferred from a recording that only retained distances.

Each plate has a title and mode/meaning. A component graph is not a physical room.
Missing data, unknown IDs, incompatible branches or unreadable content fail rather
than substitute another view, shrink text or fabricate facts. The first proof is
an intentionally partial presentation, not complete eight-mode release coverage.

## Tooling, ownership and failure

The owning injected rasterizer converts SVGs once to exact-size PNGs. Its executable
is configured explicitly and preflighted; the core must not bake in a host-specific
Node/package path. A configured resvg-compatible command is the default boundary;
the local proof may inject a Sharp adapter. The injected encoder uses FFmpeg with
lossless ALAC soundtrack and records tool/configuration identities. Reuse existing
encoder process lifecycle conventions and keep optional image dependencies lazy.

Preflight plate counts, frame counts/duration, pixel/working/disk budgets and output
aliases. Verify a bounded private source-audio copy against the selected fragment's
actual audio hash before reading it. Reject existing output directories and overlap
with inputs or the durable observation bundle. Build an owned sibling directory,
then publish it as one complete disposable presentation after encoding succeeds.
Failures/cancellation clean only that owned staging area; parent evidence and prior
outputs remain untouched.

The output manifest describes schedule intervals, source/audio offset, original
hash, stage/fragment lineage, plate SVG/PNG hashes and component exposure metadata,
encoding configuration, costs and qualification scope. It must not infer semantics
from filenames. Titles and chapter locations make related paused plates discoverable.

## Acceptance stories

### video_static_context_plates

Persona: [Alice](../personas.md#alice--everyday-listener) — listener. I want to work out which microphone picked up a sound in a performance. I need time to compare the wiring with the positions of the players. I can pause a readable routing view and scrub to the room view
without having to inspect several tiny diagrams at once.

Acceptance: explicit full-frame plates, exact holds, distinct labels, actual source/
room/microphone identity and readable native-size output. Static images are rendered
once and repeated without rerunning audio or analysis on every video frame.

### video_plate_audio_timeline

Persona: [Wiggle Mouse](../personas.md#wiggle-mouse--producer-and-original-creator) — production author. I want to explain a recording setup without interrupting the music or cutting off a fading note. I can choose trailing context, context during the music, or an explicit
silent introduction while preserving the complete selected recording.

Acceptance: integer clock alignment; exact source PCM after its declared offset;
rejection of ambiguous timing, incorrect total durations and unrepresentable offsets;
no implicit audio padding/truncation policy. Failed rendering/encoding preserves
parents and does not publish a partial presentation.

## Validation plan

Data-driven schedule and invalid-input cases; real retained booth export with all
session/DSP/capture/master factories trapped; decoded ALAC PCM equality, exact video
frame count, chapter/manifest intervals, native-size plate inspection and repeated
image reuse. Include unknown plates, unreadable layout, wrong audio hash/branch,
missing geometry, unsupported tools, output aliases, encoding failure and cancellation.


## Reproduce the example

Normal audio production is an explicit separate step:

```sh
PYTHONPATH=src .venv/bin/python scripts/create_static_plate_example.py --output build/static-plate-example
PYTHONPATH=src .venv/bin/python scripts/check_static_plates.py \
  --bundle build/static-plate-example/observations \
  --audio build/static-plate-example/source.wav \
  --output build/static-plate-video
```

The first command authors a fifteen-second note excerpt of the checked-in
*Porchlight* score, copies inputs and records it once. It retains the usual
performance tails and stays inside the existing acquisition-record budget; it
is not a visual trim of an already recorded sixty-second song. The second command
runs in a fresh process with sessions, instrument factories, execution, capture,
mastering and room compilation trapped. It shows the listening equipment overview for the complete performance and its
tail, then routing for five seconds and room positions for five seconds. Those
context plates trail the performance silently; the soundtrack is not padded. These are static context views, not animated playing.

The proof defaults to the local qualified FFmpeg at `build/recording-tools/ffmpeg`
and a configured Node/Sharp adapter available in the development environment.
Use `--ffmpeg`, `--node` and `--sharp` to identify other installations explicitly.
It records the Sharp package version and FFmpeg version. This qualifies that
Sharp configuration, **not the untested default resvg adapter**. Typography uses
installed Menlo and must be qualified again on another platform/font.

Use `--during-audio` for the earlier context-during-music arrangement. For an
explicit introduction instead, add `--silent-intro` to explicitly put the first
ten seconds before the complete audio; use `--stage master` and its actual WAV
for a retained PCM24 master. A short during-audio recording cannot fit ten seconds
of context and is rejected. Each run requires a new output directory.

## Python API

Use `StaticPlateConfig` to inject artwork, rasterizer and encoder implementations
or owning options. Pass an open verified `ObservationBundleReader`, a
`StaticPlatePlan`, `FlatPlateOutput`, the selected mix/master WAV and a new output
directory to `StaticPlateExporter.export`. `compile_plate_schedule` can validate
frame/sample timing without Pillow, rasterizers or audio execution. The public
values live in `static_plate_model.py`; the API remains a bounded prototype.

`EquipmentPlate` carries required-family requests and a separate native observation
window. `RoomPlate` names actual geometry/capture acquisition IDs. `PlateHold`
references a defined plate; `PlateHold.seconds(id, 5, fps)` is the five-second helper.
Repeated holds reuse a rendered plate. For an outro, set `audio_mode=PlateAudioMode.SILENT_OUTRO`, `audio_start_frame=0`
and a positive `outro_frames`. Holds cover the rounded performance duration plus
that outro, with a boundary at the first trailing plate. Rounding metadata describes
only the fractional performance frame; authored outro frames are reported separately.

Models reject absent policies, duplicate IDs,
unknown/unused plates, zero durations and nonstandard flat dimensions. Size and
frame rate are independent of the audio performance.

The output directory contains `presentation.mp4`, `soundtrack.wav`,
`presentation.json`, chapter metadata, SVG/PNG plates and decoded cut checks. The
manifest records semantic IDs and hashes; paths alone do not identify roles.
ALAC preserves packed PCM16 or PCM24 exactly. A bounded explicit RIFF parser supports
classic and PCM-extensible WAV without relying on Python 3.12's wave enhancement;
a narrowly defined final unpadded data chunk accommodates older stdlib writers.

Before publication the exporter decodes every audio sample, checks rate/channel/
precision/extent and PCM equality, decodes the complete video frame count, and
checks first/last frames of every hold against the scheduled plate. Cut checks use
an explicitly bounded RGB RMS/nearest-reference prototype test; they do not qualify
all viewing conditions or complete release readability. Native-size plates/cuts are
also inspected manually. The final partial video frame holds the last picture;
no matching silent audio samples are silently appended.

Rasterization is once per unique plate and only the current encoded RGB frame is
cached. The Python working-memory bound conservatively includes transient Pillow
buffers and verification comparisons; the external rasterizer has its own configured
backend/time limit. Asset preflight includes decoded cut images, actual asset bytes
are checked, and scheduled intro audio/verification volume is included in disk
preflight. A nonconsuming encoder times out, is killed and its writer is stopped.
Failures and cancellation leave parents and existing outputs untouched.

Qualification evidence and independent findings are recorded in
[the implementation review](static-presentation-plates-review.md). Full eight-mode
scheduling, purpose presets, dynamic performance views and spherical composition
remain later V3/V5 work.
