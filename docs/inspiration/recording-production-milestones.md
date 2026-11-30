# Recording, mastering and explorable video: proposed milestones

Date: 2026-11-29. Status: proposed delivery plan and user stories; no implementation
or acceptance is claimed. This document does not override existing requirements.

Source: [original inspiration, pinned revision](https://github.com/rl337/submediant/blob/348b0e492a1dec488340f452332df5967b5a0975/docs/inspiration/recording-mastering-immersive-video.md).
Local implementation baseline: `c4a5f6f7110b7d277fe0f5ed8f9ad5d29a68ae54`.

## Delivery sequence

Deliver M1–M5 to produce a mastered stereo album. M6 adds surround and conventional
video delivery. M7–M9 make the production visible, explorable and spatial.
M10 is optional assisted engineering, available after M5 rather than a prerequisite
for video. These are delivery milestones, each divisible into smaller changes.

Dependencies: M1 → M2 → M3 → M4 → M5. M6 and M7 can each follow M4 independently;
M7 → M8 → M9. M9 adds its own spatial implementation; fixed-speaker surround in
M6 is not a prerequisite. M10 depends on M5. There are no calendar estimates yet.

Stories below use stable IDs, personas, narratives, acceptance checks, implementation
touchpoints and validation plans. Touchpoints name existing code to investigate,
not APIs promised by this proposal. Every new check described below is planned,
not an assertion that an existing test already proves the proposed behavior.

## M1 — Capture microphones into a stereo mixing board

Implementation increment: the authored direct-path microphone model, stereo
console and dotted component connections are implemented under
[REC-01–07](../requirements/recording-capture.md). This increment stays at the
existing 24 kHz clock. Native 48 kHz qualification, durable reopened recordings
and the later static room illustration remain outstanding M1 work; the milestone
as a whole is not complete.

**Deliverable:** a short two-source, two-microphone performance captured into mono
microphone tracks and mixed through independently controlled left/right console
buses. Preserve aligned floating-point emitter recordings and microphone tracks
with a manifest, independently reopenable after the execution session closes.
The main working endpoint is microphones feeding a real stereo board. Add the
static room illustration only after that audio path and component view work.

Implementation order within this milestone:

1. Qualify the limited production profile and persist source recordings.
2. Capture every source in a room through each microphone: per-source bounded
   inverse-distance amplitude gain, omni/cardioid directional response and
   fractional propagation delay; sum arrivals, then apply a simple microphone
   high/low frequency-response filter. Retain mono microphone tracks. Prove bleed
   and a separate-room isolation variant without adding reflections yet.
3. Feed microphone outputs into console strips with existing gain/EQ concepts,
   independent L/R gains and separately accumulated stereo outputs. Provide paired
   L/R controls and meters observing the actual post-routing signals, plus a
   stereo master meter. A pan-law convenience is not required at this stage.
4. Represent each microphone as a standard component. Dotted acoustic connections
   identify each contributing source and display its capture distance and angle
   relative to microphone facing. Use ordinary electrical cables from microphones
   to console inputs. Compact layout coordinates do not determine acoustic geometry.
5. Later in M1, generate a static room image from the same arrangement: instrument
   and microphone positions/orientations, stands for supported instruments, and
   freestanding instruments in place. The image is a second view of the same
   production, not another audio execution. Treatment/reflection behavior belongs
   to M2; unsupported acoustic props are not presented as active treatment.

**Story `recording_microphones_to_stereo` — Recordist.** I can hear all the room's
instruments through my microphones, send each microphone to the mixing board,
and set its left and right contribution independently.

**Acceptance:** one source recorded by two microphones demonstrates the expected
distance-gain ratio and arrival-time difference; route one microphone left and the
other right. Add a second source to prove cross-pickup and microphone directionality.
Before implementing M1 DSP, declare numerical tolerances for direct-path travel
time, fractional-delay error, distance gain, cardioid front/side/rear gain and
microphone filter response. Check the response filter separately.
Each console strip receives a mono microphone
output; the output has two independently verified channels. Changing L/R levels
reuses capture and source recordings. Meters observe the actual L/R signals on a
shared scale. Preserve tails, floating-point headroom and existing mono-profile pins.

**Story `recording_inspect_capture_views` — Recordist.** I can inspect the microphone
connections while mixing, then view a static picture of where the equipment was
placed in the room.

**Acceptance:** dotted acoustic labels and the later room image derive from the
same resolved arrangement used for capture. Moving a compact component changes
neither acoustic values nor audio. Moving a microphone in the arrangement changes
capture and both views' relevant data. The static image shows physical placement
and facing; its completion follows the working stereo audio/component path.

**Story `recording_reusable_take` — Recordist.** I can capture one performance once,
close the session, and reopen its recordings to continue production later.

**Acceptance:** manifest records common clock/origin, source and microphone IDs,
lengths including tails, sample format, input and implementation identities, and
content hashes for both source recordings and microphone tracks. Reopened tracks
reproduce the published samples. Close the original session and its temporary
spools, then capture a changed microphone arrangement from the persisted emitter
recordings with synthesis disabled; unchanged source hashes demonstrate reuse.
Missing, truncated
or corrupted tracks fail validation before processing. Failed publication preserves
existing recordings, removes staging files and leaves no accepted partial manifest.
Tracks retain their levels without automatic normalization.

**Story `recording_production_profile` — Musician.** I can choose a production
recording profile while continuing to render my existing approved performances.

**Acceptance:** demonstrate a named, deliberately small set of sources synthesized
natively at 48 kHz, captured before integer quantization. Audit oscillator timing,
filters, delays, tails, spools and observation clocks for that set. Report supported
equipment explicitly; reject unsupported combinations before DSP. Any permitted
legacy-rate conversion is explicit in provenance and is not labeled native 48 kHz.
The existing 24 kHz profiles retain their approved output pins.

**Implementation:** [equipment studio](../../src/submediant/equipment_studio.py),
[performance execution](../../src/submediant/performance_execution.py),
[block lifecycle](../../src/submediant/audio_component.py),
[signal storage](../../src/submediant/signal_spool.py), and
[spooled execution](../../src/submediant/performance_spool.py).
Durable recordings need a publication/lifetime model separate from temporary spools.

**Validation:** new distance/polar/filter, two-microphone delay, stereo-routing,
meter-reference, dotted-label and static-image placement fixtures, followed by
impulse, unequal-tail, reopen, corruption and failure-injection
fixtures; short/long memory and disk measurements; compare block sizes and fresh
sessions. Retain the regression anchors in `tests/test_performance_spool.py`,
`tests/test_signal_spool.py` and `tests/test_studio_execution.py`.

## M2 — Extend room acoustics and recording arrangements

**First slice:** the [geometric capture extension](../architecture/recording-studios.md#compare-geometric-early-reflections)
adds authored Rickshaw Stop and Abbey Road Studio Two shoebox comparisons with
order-two broadband early reflections. It preserves the existing whole-kit emitter.
The complete deliverable and stories below still require per-piece kit emitters,
positioned frequency-dependent treatment and reusable source-capture workflows.

**Deliverable:** a drum kit with independent acoustic emitters, close microphones
and overheads, plus a short chamber ensemble recorded with two arrangements.
Extend M1's direct-path microphones with simple finite reflections and positioned
acoustic treatment. Give materials approximate frequency-dependent absorption;
visible treatment and capture share the same properties. Apply directional
response to reflected arrivals as well as direct sound. Describe approximation
limits rather than claiming a calibrated physical room.

**Story `recording_move_microphone` — Recordist.** I can move or turn a microphone
and compare what it hears without having the musicians perform again.

**Acceptance:** reuse source samples and identities while changing capture identity
and the affected microphone tracks. Each arrival path receives its own directional
response. Retain M1's direct-path numeric fixtures and add reflected-path delay,
directional and filter-response checks with tolerances fixed before M2 DSP changes.
Compare an untreated surface with a positioned treatment patch: verify which
reflected paths hit the patch, their band-dependent attenuation, and unchanged
direct paths. Moving or changing the patch changes the expected affected paths or
response. Displayed material and placement derive from the same resolved data.

**Story `recording_room_bleed` — Recordist.** I hear the whole kit through its
overheads and controlled spill in close microphones; I can isolate a source by
recording it in a separate room.

**Acceptance:** isolate each emitter in turn and verify its expected contributions
to every microphone in its room. No cross-room path exists unless explicitly
authored. Reflected paths and full tails remain aligned across block boundaries.
Reject contradictory geometry/distance inputs. Acoustic geometry is independent
of panel layout. Audition both kit and ensemble comparisons separately from
numeric validation.

**Implementation:** [equipment definitions](../../src/submediant/equipment_model.py),
[existing room DSP](../../src/submediant/equipment_dsp.py), and M1 artifacts.
The current finite-tap room return is not already a geometric microphone model.
**Validation:** new source-by-microphone impulse matrix, polar, isolation, delay and
tail fixtures; musical kit/ensemble demonstrations with a listening record.

## M3 — Develop repeatable alternative stereo mixes

**Foundation implemented:** [production packages](../architecture/production-packages.md)
retain floating-point microphone tracks, immutable mix revisions and explicit
mono/stereo/5.1-side gain matrices. The unchanged stereo settings reuse existing
strip DSP. Pan-law conveniences, mono fold-down diagnostics and direct electrical
input recording remain outstanding; this does not complete M3.

**Deliverable:** two authored stereo mixes of the same recording, extending M1's
working stereo console with saved engineering settings, a documented pan-law
convenience and mono fold-down diagnostics. Retain independent L/R gains.
Add an explicit direct-input recording route for electrical instruments.

**Story `mix_alternative_stereo` — Mix engineer.** I can make an intimate mix and
a spacious mix from the same take, save the settings, and reproduce either one.

**Acceptance:** the two mixes reuse identical source and microphone artifacts;
settings and resulting mix identities differ. Verify center and hard-left/right
pan gains, bus/channel identity, tails, headroom and absence of intermediate integer
clipping. A documented mono fold-down reports cancellation; it need not equal the
stereo loudness or a separately engineered mono mix. Unsupported layouts fail
before processing. Bypassed processing is transparent within a declared tolerance.

**Implementation:** [channel DSP](../../src/submediant/equipment_dsp.py),
[session equipment](../../src/submediant/session_equipment.py), M1 track reader,
and proposed typed layout/bus definitions. Extend mono strips without changing
their legacy meaning; do not make instrument internals multichannel unnecessarily.
**Validation:** new pan/bus/fold-down and direct-input fixtures, fresh-process mix
reload, plus regression anchors `tests/test_session_equipment.py` and
`tests/test_session_ensemble.py`. Audition the two complete mixes.

## M4 — Master and release a stereo single

**Metering foundation implemented:** production packages measure unprocessed
floating-point master-input buses with an injected FFmpeg ebur128 backend and
native peak/RMS/correlation. Analytic integration checks are not comprehensive
meter certification. The [mastering station](../architecture/mastering-station.md) now adds optional
EQ, linked compression, qualified oversampled peak safety and seeded 24-bit
conversion with rate-converted 48 kHz delivery. Comprehensive meter/processor
qualification, native 48 kHz synthesis and artistic release acceptance remain
outstanding.

**Deliverable:** a lossless stereo master, unprocessed comparison, saved mastering
settings and measurement report. Begin with optional EQ, linked dynamics, verified
loudness/true-peak metering and final conversion; advanced multiband processing,
imaging and saturation can follow without blocking the first master.

**Story `master_stereo_single` — Mastering engineer.** I can prepare a finished
single for distribution while retaining its intended dynamics and stereo image.

**Acceptance:** select and record the delivery targets rather than impose one
loudness target on all music. Verify integrated/short-term LUFS, loudness range,
true peak and channel correlation against independent reference fixtures;
include silence and known intersample peaks. Test linked gain reduction, limiter
ceiling and latency/tail alignment. Export a 48 kHz 24-bit lossless master with
explicit final quantization/dither policy and reproducible dither seed if used.
Decoded export agrees with that policy. Level-matched audition records artistic
acceptance separately from measurement compliance.

**Implementation:** proposed injected mastering/measurement services downstream
of M3 buses, using M1 storage and existing staged-export boundaries in
`equipment_studio.py`. **Validation:** new reference-meter, linked-dynamics,
oversampled-peak, conversion and failure-preservation fixtures. Report reference
provenance and tolerances before claiming measurement conformance.

## M5 — Assemble an album and check playback translation

**Deliverable:** at least three stereo tracks with sequencing/gaps, album-level
level/tonal review, lossless masters, and a playback diagnostic report.

**Story `master_coherent_album` — Album producer.** I can sequence several songs
into a coherent release without flattening their deliberate dynamic contrasts.

**Acceptance:** preserve track order, intended gaps and tails; preflight every
selected track before rendering begins. Reproduce album outputs from saved data
with independent per-track runtimes. Report track-to-track measurements and
authored decisions. Produce an explicitly resampled/dithered 44.1 kHz 16-bit stereo
CD-quality derivative when requested, without claiming an authored CD disc image.

**Story `mix_playback_translation` — Mix engineer.** I can identify where a mix
loses bass, masks parts or cancels in mono before I approve its release.

**Acceptance:** compare named headphone, monitor/room, small-speaker, mono and
subwoofer/crossover configurations. Report assumptions, bass audibility, masking,
phase, loudness and peaks; distinguish approximations from calibrated playback.
Use source/microphone observations to diagnose issues. Listening remains part of
acceptance. No storefront integration or price setting is included.

**Implementation:** existing album boundaries described in
[studio execution](../architecture/studio-execution.md), M1–M4 artifacts, and
proposed playback-analysis services. **Validation:** extend scenarios anchored by
`tests/test_studio_album.py`; add album-tail/gap, session isolation and synthetic
playback/crossover fixtures, then document the album audition.

## M6 — Deliver surround and conventional video

**Deliverable:** an independently engineered 5.1 mix and lossless master, plus a
local MP4 with default AAC stereo and selectable AC-3 5.1. Keep the existing
lossless verified video profile separately available.

**Story `delivery_stereo_surround` — Listener.** I can choose stereo or surround
playback of the same performance and hear the intended mix on either system.

**Acceptance:** speaker-ID impulses verify layout/channel order through encoding
and decoding. LFE is distinct from bass redirected by playback crossovers.
Check stream defaults, duration, A/V synchronization and actual stream selection
on named players. Lossless profiles retain sample comparisons; lossy profiles use
declared codec-appropriate checks. Verify installed encoders before rendering and
preserve destinations on failure. Any upload platform gets a separately tested
derivative and dated compatibility report; local MP4 success proves no platform
support. Atmos is outside this milestone.

**Implementation:** M3 bus layout, M4 mastering, [video encoder boundary](../../src/submediant/studio_video.py)
and [equipment video](../../src/submediant/performance_video.py).
**Validation:** new channel-order and encode/decode fixtures plus named-player
manual tests; retain `tests/test_equipment_video.py` and
`tests/test_full_song_video.py` as legacy regression anchors.

## M7 — Show the actual production chain

**Deliverable:** a flat video of instruments, acoustic capture, console and
mastering, using settings and observations from the delivered production.

**Story `video_trace_production` — Curious listener.** I can follow how the music
travels from the instruments through microphones, mixing and mastering, and read
the credits and choices behind it.

**Acceptance:** each displayed control, waveform, meter and connection traces to
versioned settings or an actual observation. Distinguish acoustic paths from
electrical cables and physical microphone placement from panel geometry. Preserve
declared signal coverage and existing skins; no fabricated meters or silently
omitted panels. Include authored liner notes and credits. Layout-only edits leave
audio identities unchanged. Verify synchronization across all production stages,
including processor latency.

**Implementation:** `performance_video.py`, existing panel/layout machinery and
M1–M4 observation manifests. **Validation:** extend `tests/test_equipment_video.py`
with traceability, coverage and latency scenarios; inspect representative frames
and audition synchronized playback.

## M8 — Explore a panoramic production video

**Deliverable:** the M7 production rendered as a short 2:1 equirectangular spherical
video, retaining a flat version. Prototype procedural projection before selecting
a full 3D engine.

**Story `video_explore_panorama` — Curious listener.** I can look around the
production while it plays and discover instruments, recording setup, console,
mastering and liner notes.

**Acceptance:** begin facing instruments; looking left makes liner notes readily
discoverable without displacing the room/microphone view. Establish sector layout
explicitly. Verify seam continuity, orientation, synchronized observations and
readability in ordinary viewports, including a 4K/8K comparison. Report frame cost,
memory and spool use. Demonstrate a named spherical player. This milestone offers
orientation at a fixed viewpoint, not free navigation or interactive controls;
stereo playback remains acceptable until M9.

**Implementation:** M7 scene/observations and a proposed panoramic painter.
**Validation:** projection/seam/label fixtures plus a documented viewport review
and render benchmark. Existing flat video/audio identities remain available.

## M9 — Hear orientation-aware spatial audio

**Deliverable:** a separately rendered spatial production integrated with M8 and
a coherent non-spatial stereo fallback.

**Story `spatial_turn_and_listen` — Immersive listener.** I can turn toward another
part of the production while the music remains coherent, and still enjoy it on
a player without spatial support.

**Acceptance:** first select named target clients and verify their current
ingestion, metadata and playback requirements. Define whether sound follows the
recording room, visual sectors or an authored combination. For an FOA candidate,
verify channel order, normalization, axes/orientation and spherical metadata using
directional fixtures. Test head-tracked playback at multiple orientations and an
actual target-platform upload, plus fallback playback. Metadata inspection alone
does not establish spatial playback. Do not relabel rotated stereo or fixed 5.1
as head-tracked audio. Record unsupported clients explicitly.

**Implementation:** proposed spatial rendering/encoding services using M1 sources
and M2 scene data, integrated with M8. **Validation:** directional reference
fixtures, synchronization and named-device/player acceptance report.

## M10 — Offer repeatable engineering assistance (optional)

**Deliverable:** an injectable assistant that proposes bounded changes to saved
engineering settings, with explanations, comparisons and restoration of the
original. Manual engineering remains sufficient for every earlier milestone.

**Story `engineer_compare_proposals` — Producer.** I can compare a suggested mix
with my original, understand the tradeoffs and keep or discard it.

**Acceptance:** record artistic objectives, eligible parameters, bounds, seed,
algorithm identity and evaluation budget. Keep source/capture artifacts fixed
when changing only engineering settings. Compare at matched playback level;
report metrics, reasons and remaining limitations without declaring louder better.
Cancellation/failure preserves the original; replay reproduces the proposal.
Different objectives can lead to different saved settings.

**Implementation:** proposed injected analysis/optimization service over M3–M5
settings and reports. **Validation:** bounded deterministic cases, no-improvement,
cancel/failure and restoration scenarios, plus producer listening acceptance.

## Decisions and evidence needed before implementation

- Reconcile recording-arrangement ownership with the equipment requirements'
  motivation and EQP-03: proposed boundary is
  studio-owned equipment/room definitions and capabilities, with an arrangement
  selecting placements and connections. Existing studio/song ownership remains
  authoritative until explicitly revised.
- Define immutable recording, engineering and output-profile data with typed
  constructor-injected services and fresh runtimes. Select version/migration rules
  and unsupported-capability behavior before extending public interfaces.
- Separate persisted recordings from closeable execution spools. Bound disk use,
  processing work and memory; preflight resource limits and preserve destinations
  on failure using the existing staged-publication principles. Do not promise a
  joint atomic replacement across every file.
- Start with conservative invalidation: performance/synthesis changes invalidate
  sources and descendants; room/mic changes invalidate captures and descendants;
  mix changes invalidate mixes onward; mastering changes invalidate masters and
  deliveries; layout-only changes invalidate video. Include actual input content,
  implementation identity and sample profile in cache identity, not settings alone.
- Before implementing each milestone, promote its agreed constraints into
  requirements and update corresponding skills together. Fix numeric tolerances,
  resource budgets and named validation fixtures before coding that milestone.
  This plan does not invent test results or settle platform compatibility.

Existing authority: [studio requirements](../requirements/studio-execution.md),
[equipment requirements](../requirements/equipment-performance.md), and
[Wiggle interoperability](../requirements/wiggle-interop.md).

## Review record

The initial reviews below cover the original milestone sequence. Subsequent user
scope refinement moves the working stereo console and compact microphone view
into M1, with a static room image later in M1; M2 adds treatment/reflections and
M3 develops alternative mixes. The architecture remains mono capture followed
by explicit L/R buses, as covered by the microphone advisory consultation.
Fresh review of the revised delivery sequence and M1–M3 found no scope reversal.
Two acceptance findings were accepted: establish direct-path numerical tolerances
before M1 DSP, and verify treatment placement/material against affected reflected
paths in M2. Both are incorporated above; neither was rejected or deferred.

Architectural advisory review informed the sequence: combine groundwork with a
working durable recording, limit initial native-rate qualification, distinguish
recordings from spools, reconcile room ownership, and keep engineering assistance
off the critical path.

Independent review package: this file; baseline commit above; `AGENTS.md`,
`.cursor/rules/*.mdc`, user-stories/fresh-context-review skills; studio, equipment,
Wiggle and requirements-style requirements; studio architecture; cited source URL;
`src/submediant/` and `tests/` for verifying anchors. The reviewer received no
author conversation. Finding R1 (medium, M1/M2): microphone tracks and identities
alone cannot support recapture after source spools close. Accepted: M1 now
explicitly persists emitter recordings and verifies recapture with synthesis
disabled after session closure. No findings were rejected or deferred.
Second fresh review checked the revised milestone/dependency definitions against
the cited sources, without the prior review record or author conversation. It
found no blocking ambiguity and confirmed durable-source recapture and the
temporary-storage lifetime distinction. Implementation still awaits the entry
decisions above; this review does not accept unimplemented behavior.
