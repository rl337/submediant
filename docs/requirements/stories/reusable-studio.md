# Perform several songs in one reusable studio

Story ID: `reusable_studio_performance`

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — a musician preparing compatible singles or an album.

Wiggle Mouse wants an album to sound as though the band played in one studio.
Rebuilding the setup for every song risks changing the sound, while carrying
over a ringing note could spoil the next opening. The musician selects a studio containing the available instruments and effects,
then supplies each song's performance data. The same studio can perform several
songs. An incompatible song is rejected with a useful explanation before work
begins. One performance cannot leave behind sound or state in the next. The
approved musical result remains unchanged when the execution code is reorganized.

Implementation: typed song/album and patch models; StudioDefinition,
StudioConfig and StudioSession; injected instruments, effects, mixing and video
services. Existing serialized files are accepted at the interchange boundary.

Validation: studio contract and album-preflight tests; independently constructed
performance sessions; an actual injected instrument override; rejection of a
changed approved result; canonical single and album hashes; exact decoded movie
audio. See [requirements and acceptance anchors](../studio-execution.md).
