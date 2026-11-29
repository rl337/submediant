# Inspiration: From synthesized performance to mastered records and explorable music

Date: 2026-11-29
Status: inspiration / proposed roadmap, not an implementation specification

## Motivation

Submediant should evolve from producing a performance and its visual equipment graph into producing a record: an intentionally captured, mixed and mastered musical performance, suitable for album distribution and video. The next major milestone after that is an optional 360-degree production video with spatial audio, in which the listener can explore how the record was made.

The existing equipment studio is the foundation, not something to replace. See [equipment studios](../architecture/equipment-studios.md), [studio execution](../architecture/studio-execution.md), [EquipmentStudio](../../src/submediant/equipment_studio.py). It already separates musical data, equipment definitions, part bindings, executable factories, routing, observations and visualization. Its documented v1 external audio edges are mono; the session documents 24 kHz 16-bit PCM output. Preserve existing render compatibility and deterministic identity while adding recording capabilities.

## Milestone 1 — Multitrack recording, sound engineering and mastering

### 1. Acoustic capture, rather than instrument-to-console wiring

Recent productions use a mixer with inputs for individual instruments, including individual drums. Retain these independent source signals but change the recording topology: acoustic instruments emit into rooms, microphones capture them, and the main recording console receives microphone outputs rather than instrument outputs. Electrically recorded instruments can optionally use an explicit direct input, not an implicit bypass.

Introduce typed acoustic source, room, microphone and acoustic connection concepts alongside existing electrical audio edges. A drum kit exposes separate acoustic emitters for kick, snare, cymbals, etc., without requiring those emitters to become independently patchable electrical devices. A room contains source and microphone positions, orientations, and acoustic properties. Acoustic edges carry or derive distance, incidence direction, attenuation, travel time and reflection paths. Support explicitly authored edge distances where appropriate; geometry-derived edges are a proposed convenience, with a single authoritative source of truth and validation of inconsistent inputs.

Every source in a shared room contributes to every microphone according to its transfer function. A close kick microphone therefore hears other drums as well as the kick. Overheads hear the kit as a whole. Bleed is an emergent result, not a post-hoc effect. For clean isolated capture, put source and its microphones in separate isolated rooms or record separately; cross-room paths are absent unless explicitly modeled. Multiple microphones can capture one performance without resynthesis.

A microphone is a mono composite component: per-source propagation (distance gain, fractional delay, direct/reflected paths), directional filtering, summation, and capsule/electrical frequency response. Begin with omnidirectional and cardioid patterns; extend to figure-eight and other patterns. A first-order ideal cardioid amplitude response is (1 + cos(theta))/2, omni is unity; real frequency-dependent behavior can be added. Apply directional response to each arrival path, not only direct sound. Use bounded near-field behavior; treat simple point-source and room responses as approximations, not measured physical replicas. Microphone placement and acoustic geometry are distinct from tabletop panel layout.

### 2. Recording channels and the mixing console

Capture each microphone output as an aligned mono track with stable identity and sample clock, including tails. Preserve raw recordings and optional source contributions for diagnosis. Do not normalize individual tracks automatically. Keep instrument internals and acoustic capture distinct from recording channels.

A channel strip is a composite of input gain, EQ, optional compression, fader, panner and optional auxiliary sends. For stereo, a mono signal is split into two gain-weighted paths and accumulated in independent L/R buses. Equal-power panning is a reasonable default, with a documented pan law. Retain headroom; avoid intermediate clipping or integer quantization. Use explicit channel layout identities and a configurable bus abstraction so 5.1/7.1 can be added without redesigning instruments. Existing mono processing can remain mono upstream of the console; linked stereo and multichannel processors must preserve channel relationships downstream.

Separate the reusable studio (equipment and wiring), performance (notes/gestures), recording arrangement (room and mic placement), engineering settings (gain, EQ, dynamics, routing), and output profile (format/codec). Use typed immutable definitions, fresh per-render runtimes, constructor-injected factories and validation consistent with the existing model. Preserve observational paths, signal spooling and implementation identities. Cache or spool source/microphone tracks so engineering iterations and alternative mixes can avoid rerendering synthesis. Parameter changes affecting capture invalidate appropriate downstream caches.

### 3. Mastering rack and measurement

Mixing establishes relationships among recorded channels; mastering prepares the finished stereo or surround mix for distribution. Mastering normally receives the mix buses, not individual instrument tracks. An independently patchable rack can include EQ, linked compressor, multiband compression, stereo/multichannel imaging, optional saturation and oversampled true-peak limiter. Each stage is optional; preserve dynamics appropriate to the music rather than impose maximum loudness. Make controls and observations real, including gain reduction, peak/RMS, spectrum, integrated and short-term loudness (LUFS), loudness range, true peak and phase correlation. Use established loudness measurement algorithms and verify against reference fixtures. Album mastering additionally considers track-to-track level and tonal consistency, sequencing and intentional dynamic contrasts.

Proposed production target: 48 kHz floating-point processing, 24-bit lossless masters, with explicit resampling and dithering at final integer quantization as appropriate. Audit the 24 kHz assumptions in the current renderer, timing, filters, spools and video verification before migration. Keep legacy render profiles available and do not mistake upsampling existing outputs for improved source bandwidth.

### 4. Sound engineering as a service

Separate the engineer from the studio: the studio defines available equipment, the engineer selects/adjusts settings against artistic objectives. Start with manual authored settings and repeatable measurement; then implement an injectable analysis/optimization loop with bounded parameters, reproducible decisions, level-matched comparisons and explicit objective tradeoffs. Preserve the intent of the composition and do not confuse loudness with quality. Permit different engineers/presets to make different recordings from the same performance. Report changes, reasons, diagnostics and residual limitations.

Evaluate playback translation using separate virtual listener configurations: headphones (approximately isolated ears), studio monitors, domestic speakers/rooms, small speakers, mono, and systems with subwoofers/crossovers. Model speaker response, room transfer, interaural crossfeed/delay and representative listener geometry where relevant. Compare spectral balance, bass audibility through upper harmonics, masking, phase cancellation, loudness, peaks and spatial stability. Use source/mic observations to diagnose the mix rather than trying to fix every issue on the master bus. Objective metrics identify risks; listening tests remain necessary for artistic quality. These models are approximations until calibrated.

A stereo master is full range L/R; a standard CD is 44.1 kHz 16-bit PCM stereo, with no separate bass channel. Playback crossovers handle bass management. A 5.1 LFE channel is distinct from redirected bass and should not contain all low-frequency musical content by default.

### 5. Distribution outputs

Retain lossless multichannel WAV masters with explicit channel layout (and stereo WAV/FLAC for album releases). Offer CD-quality derivatives as appropriate. For generated videos, the intended local/archive delivery is a compatible MP4 with default AAC stereo plus an independently engineered Dolby Digital AC-3 5.1 alternative. FFmpeg is the natural encoding/muxing integration point; verify installed encoder support, channel order, stream selection, decoder compatibility and actual playback. Stereo is a deliberate mix, not merely an automatic downmix. Preserve the existing lossless verified video workflow (ALAC where supported) as a separate profile; lossy delivery copies cannot be sample-exact and need independent checks. A platform upload may re-encode or discard alternate streams; validate YouTube's current upload/playback rules before claiming both tracks survive. E-AC-3 is another potential delivery codec, not a requirement. Dolby Atmos/object audio is distinct and needs separate tooling/metadata validation.

Audio-only singles and albums are stereo, lossless upload masters for a vendor such as Bandcamp or another suitable storefront, with nominal-price/pay-what-you-want distribution if supported. Check current vendor terms before integration. No storefront automation or pricing policy is implied. All publication profiles should derive from the same captured performance without unnecessary resynthesis.

### Milestone 1 acceptance direction

- Demonstrate a drum kit with independent emitters, close mics and overheads in a shared room; verify bleed, delay, polar response and isolation in a separate-room variant.
- Demonstrate a chamber ensemble with multiple mic placements and repeatable alternative stereo mixes from the same tracks.
- Verify channel identity, pan law, mono fold-down, linked dynamics, tails, no accidental clipping, reproducibility, and memory/spooling behavior; preserve legacy outputs.
- Export a stereo lossless album master and a surround master with explicitly verified layout; verify dual-track video locally and test platform-specific derivatives separately.
- Demonstrate playback diagnostics and engineer-adjustable settings; do not make automated subjective optimization a prerequisite for the first working master.

## Milestone 2 — Explorable 360-degree production video with spatial audio

The existing finite rectangular graph becomes crowded when internal components are fully visible. Introduce an optional panoramic renderer that uses the actual production graph and observations, giving the viewer the ability to look around while the track plays. Keep the existing flat/tabletop renderer.

The viewer begins facing the instrumentation: actual instruments, nested components, cables, controls and synchronized scopes. Rotating around the panorama reveals the recording environment (room geometry, instrument/mic positions, polar patterns and acoustic paths), then the mixing desk (mic channel strips, buses, meters, settings), then everything downstream of the desk (mastering gear, measurements and output). Liner notes and the history/choices that went into the audio should be readily accessible by looking left from the initial view. Exact angular allocation is an open layout decision: the liner notes and recording environment both need space near the initial leftward path; do not silently displace either. Maintain comprehensible signal-flow continuity across sectors, including the panorama seam. Distinguish acoustic paths from electrical cabling.

Use actual captured waveforms and settings, not decorative fabricated instrumentation. Notes can include credits, composition/arrangement choices, instrument models, recording setup, engineering decisions and cover art. Derive what is available from versioned production data, with separately authored narrative notes. Existing skins and observations should carry through; panoramic layout is not permission to omit declared signals silently.

Prototype a 2:1 equirectangular spherical video (or cube faces projected into it) using procedural rendering, before committing to a full 3D engine. Favor a comfortable horizon, readable labels at ordinary viewing angles, suitable angular spacing, seam continuity and limited distortion near the poles. Evaluate 4K/8K viewport readability, frame rendering cost and spooled observations. 360 video enables orientation changes at a fixed viewpoint; it does not provide free navigation, zoomable graphs or interactive equipment controls by itself.

Spatial audio should respond to viewer orientation in supported players. This is a separate render/delivery target from fixed speaker surround and from the conventional mastered stereo album. Consider first-order ambisonics (FOA, four channels) with explicit channel order, normalization, orientation and synchronized spherical metadata. Investigate the platform's current supported spatial audio format, head tracking, ingestion metadata and any supported head-locked audio before selecting a profile. The artistic question is whether spatial sound follows the virtual recording room, the visualization layout, or an intentional combination. Do not simply pan the mastered stereo pair or rotate a fixed 5.1 track and call that spatial audio. Keep the default music experience coherent regardless of where the viewer looks; validate a non-spatial fallback.

### Milestone 2 acceptance direction

- A short real production rendered as both flat and spherical video, with all major production stages and liner notes discoverable.
- Panoramic visualization derives from the same versioned recording/engineering settings and signal observations as the audio master; all displayed controls and meters are traceable.
- Verify projection, orientation, seam, text readability, audio/video sync and spatial channel conventions; test head-tracked playback on target clients, including a real platform upload.
- Confirm fallback stereo experience and document platform restrictions instead of assuming multitrack MP4 and spatial audio coexist everywhere.

## Sequencing and scope

Deliver milestone 1 first; milestone 2 visualizes the actual recording architecture created by milestone 1. Within milestone 1, implement acoustic capture and recording tracks before console stereo, mastering, surround export and iterative engineering. Keep the initial DSP simple and measurable, then improve realism. Preserve existing graph rendering, deterministic execution and safe typed configuration. No new DAW, real-time interactive UI, storefront integration, Atmos certification or fully physical room simulation is required to begin.

The desired result is both a record people can listen to and an explorable account of how that record was made. This document captures direction and candidate designs; concrete requirements, migration contracts, validation fixtures and platform compatibility research should follow in implementation proposals.
