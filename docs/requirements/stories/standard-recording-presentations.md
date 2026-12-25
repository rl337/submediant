# Recognize the same production across views

Status: planned; revised to match RPF-01–10. Earlier universal-mic/mastering and
purpose/size defaults are superseded. Detailed stories are in
[production visualization](production-visualization.md).

## standard_rendering_shared_recording_rig

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — musician studying a recording.

I want to recreate a sound I hear in a recording. If the diagram invents a
microphone or hides a processor, I may spend time adjusting equipment that
never shaped that sound. I would follow the signal from the instrument through
the room, recording equipment and any final processing. For a sound recorded
directly from a digital instrument, I would expect to see only the stages it
passed through.

Acceptance: microphone, DI and digital-capture examples show their actual paths;
unused processing is absent; bypassed processing is identified. Composite rooms
remain distinct. Partial modes declare scope rather than claiming full coverage.
Implementation: recording/room models, source takes, capture, mastering projection,
future view/coverage planning. Planned validation: positive/negative provenance and
coverage fixtures, native-size review (RPF-01/02/04/09).

## standard_rendering_purpose_and_size

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — composer sharing a performance.

I share work both with instrument builders who need to inspect small details
and with listeners who want to follow a whole band. I need to choose what the
presentation explains independently of how large the screen is. I would
request a detailed instrument study and a compact band overview, check that
both are readable at the requested size and listen for the same recording in
each.

Acceptance: six purpose presets and scratch/release modes work independently of 480p/1080p/4K output configuration;
layout chooses readable representations or reports insufficient space. No audio
execution occurs; identities remain unchanged. Implementation: injected board/video
factories and future view planning. Planned validation: purpose/configuration matrix,
small-canvas negative cases, execution counters and retained hashes (RPF-03/06/07).

## standard_rendering_explorable_production

Persona: [Alice](../../personas.md#alice--everyday-listener) — curious listener.

I hear a sound in a busy recording that I cannot place. I want to follow it
from the player to the finished mix without losing my bearings when I change
the view. I would look around the room, open the instrument and follow its
sound through the recording equipment. Keeping each part in a familiar place
and matching the readings to what I hear would let me check my guess.

Acceptance: readable ordinary viewports, seam/polar qualification, bounded angular
capacity, explicit editorial content and branch identity. Sound coordinates remain
separate from panel poses; actual YouTube playback is qualified separately.
Implementation: retained observations, room scene and future spherical painter/
spatial branch adapters. Planned validation: viewport/coverage/timing checks and
actual target-client rotation/listening (RPF-05/06/10).

The revised detailed acceptance is [six production/mode stories](production-video-purposes.md),
with the [V2 observation plan](../../architecture/production-observation-plan.md).
