# Recognize the same production across views

Status: planned; revised to match RPF-01–10. Earlier universal-mic/mastering and
purpose/size defaults are superseded. Detailed stories are in
[production visualization](production-visualization.md).

## standard_rendering_shared_recording_rig

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — musician studying a recording.

I can understand the instruments, environment, capture and output that actually
made the sound. Used mixing and mastering remain traceable; an isolated digital
instrument does not gain imaginary microphones or a mastering rack.

Acceptance: microphone, DI and digital-capture examples show their actual paths;
unused processing is absent; bypassed processing is identified. Composite rooms
remain distinct. Partial modes declare scope rather than claiming full coverage.
Implementation: recording/room models, source takes, capture, mastering projection,
future view/coverage planning. Planned validation: positive/negative provenance and
coverage fixtures, native-size review (RPF-01/02/04/09).

## standard_rendering_purpose_and_size

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — composer sharing a performance.

I choose why I am presenting the music separately from its size and projection.
I can request a detailed high-resolution instrument experiment or a compact ensemble
overview without changing the recording.

Acceptance: six purpose presets and scratch/release modes work independently of 480p/1080p/4K output configuration;
layout chooses readable representations or reports insufficient space. No audio
execution occurs; identities remain unchanged. Implementation: injected board/video
factories and future view planning. Planned validation: purpose/configuration matrix,
small-canvas negative cases, execution counters and retained hashes (RPF-03/06/07).

## standard_rendering_explorable_production

Persona: [Alice](../../personas.md#alice--everyday-listener) — curious listener.

I can look around a comprehensive production, discover instruments and their
internals, rooms, recording, used engineering and musical context in stable regions.
The measurements describe the soundtrack I hear.

Acceptance: readable ordinary viewports, seam/polar qualification, bounded angular
capacity, explicit editorial content and branch identity. Sound coordinates remain
separate from panel poses; actual YouTube playback is qualified separately.
Implementation: retained observations, room scene and future spherical painter/
spatial branch adapters. Planned validation: viewport/coverage/timing checks and
actual target-client rotation/listening (RPF-05/06/10).

The revised detailed acceptance is [six production/mode stories](production-video-purposes.md),
with the [V2 observation plan](../../architecture/production-observation-plan.md).
