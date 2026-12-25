# Retain a recording and reproduce its mixes

Story ID: `production_saved_recording`

Persona: [Pete](../../personas.md#pete--studio-engineer) — recordist.

I am responsible for a session that the musicians may never be able to repeat.
Months later I may have to deliver a new mix after clearing temporary files. I
need to know exactly which takes and settings I can recover.
I can close a recording session and keep its microphone tracks, original inputs
and provenance. I can see what every artifact represents without interpreting its
filename. I can delete generated results and rebuild them from the retained recipe,
with changed inputs or software reported explicitly.

Implementation: production package models, immutable input snapshots, manifest,
locked staged publication, verification and inventory-based cleanup.
Validation: capture lifetime, delete/rebuild hashes, corruption, path/symlink,
concurrent mutation, failure preservation and interrupted-build recovery tests.

Story ID: `production_saved_mix_revision`

Persona: [Pete](../../personas.md#pete--studio-engineer) — mix engineer.

The band wants to hear a different stereo balance before choosing a final mix.
I need to change where the instruments sit while keeping the performance
identical, and I need a way back if the band prefers the first version.
I can save a second mix of the same recording, change its balance and placement,
and reproduce either revision without performing or recording again. Each mix
identifies its speaker channels and measurements, while retaining the original
floating-point audio.

Implementation: named-layout buses, saved strip/send settings, existing mono strip
DSP, injected master-input meter and labeled listening derivatives.
Validation: zero synthesis/capture on remix, existing stereo-console parity,
explicit six-channel routing, immutable revision IDs and meter reference checks.

See [PRD-01–05](../production-packages.md).
