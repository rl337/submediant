# Pausable static presentation plates

Requirements: [RPF-07/13](../rendering-profiles.md). Implementation and API:
[static plate guide](../../architecture/static-presentation-plates.md).

## video_static_context_plates

**Persona:** [Alice](../../personas.md#alice--everyday-listener) — listener. **Title:** inspect one readable production view at a time.

I am watching a performance and want to understand how the musicians were
recorded. A tiny diagram moving past while I follow the music gives me too
little time to trace a microphone back to its player.
I can pause a directed signal-path plate, then scrub to the room and microphone
positions, without comparing several tiny diagrams on one frame. The images have
clear titles and consistent instrument identities. Each can stay visible for about
five seconds after the complete performance and its tail, with other placements
explicitly selectable.

**Acceptance:** Author explicit plate IDs and positive frame-based holds. Render
unique plates once and reuse their pixels, including repeated holds. Require the
component exposure choices and actual retained room/source/microphone facts. Check
native readability and the first/last frames on both sides of cuts. Missing evidence,
unreadable space and schedules that cannot fit the recording fail explicitly.
Static observations identify their sampled interval and do not imply live activity.

**Implementation:** `static_plate_model.py`, `static_plate_artwork.py`,
`static_plate_tools.py`, `static_plate_export.py`; existing equipment representation
and observation reader services.

**Validation:** `tests/test_static_plate_schedule.py`, `tests/test_static_plate_export.py`,
`scripts/check_static_plates.py`; native PNG/cut review. The real proof traps sessions,
source/capture/mastering factories and room compilation. Full all-mode release
composition is not established by this bounded static-context export.

## video_plate_audio_timeline

**Persona:** [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — production author. **Title:** preserve the selected recording's timing.

I am preparing a performance video with still diagrams that explain the
recording. Some audiences need that explanation during the music, while others
want an uninterrupted performance. I need to place the diagrams without
cutting off the last note or its echo.
I can place the context after the complete performance, during the music, or
explicitly add a silent introduction.
The export retains the complete selected recording, and its metadata explains when
the sound starts. A failure leaves my recorded evidence and previous outputs intact.

**Acceptance:** Require an explicit timeline mode. During-audio starts at zero;
a silent introduction maps an authored video-frame offset exactly to audio samples.
A picture-only outro starts at the next whole video frame after the full audio and
its tail, with an explicit positive duration and transition boundary. Audio ends
naturally without added silence; the video continues to show every context plate.
Reject short/long schedules or unrepresentable offsets. Preserve PCM16/24 rate,
channel order, precision and every source sample. Hold a final partial video frame
without silently padding/truncating the music. Verify the decoded result, account
for scheduled audio/verification volume and bounded image buffers, terminate stalled
encoders and publish only a complete new output directory.

**Implementation:** `compile_plate_schedule`, `StaticPlateExporter`,
`PlatePcmWave`, configured rasterizer and video encoder boundaries.

**Validation:** Exact/fractional timing matrix; actual mix/master PCM16/24 exports;
portable classic/extensible/odd mono24 cases; unavailable tools/data; path aliases;
raster failure/cancellation, nonconsuming encoder timeout and staging cleanup;
low image-memory and long-intro disk budgets. Separate explicit recording setup:
`scripts/create_static_plate_example.py`.
