# Master a retained mix

Story ID: `master_retained_stereo_mix`

Persona: [Pete](../../personas.md#pete--studio-engineer) — mastering engineer.

I am preparing an approved mix for delivery. A louder version can sound more
exciting even when processing has damaged the music, so I need a fair
listening comparison before deciding whether to keep my changes.
I can take a saved stereo mix, adjust its overall tone and dynamics, set delivery
headroom and a loudness goal, and retain a reproducible finished file. I can inspect
what each stage changed and compare it with an unprocessed version at matching
loudness. Existing recordings remain available and do not need to be performed or
captured again. Passing the numerical checks does not approve the artistic result.

Implementation: immutable mastering settings/source inventory, injected FFmpeg EQ
and linked dynamics, oversampled limiter chain, independent peak qualification,
final seeded PCM24 conversion and shared locked package publication/recovery.

Validation: processor/reference fixtures, actual linked gain estimates, decoded
export checks, source-free rebuild, failure preservation and full room-pair passes.
See [MST-01–06](../mastering-station.md).
