# Keep recording equipment together

Story ID: `cluster_recording_equipment`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — composer reading a recording diagram.

When I trace a guitar part through a crowded band diagram, I need to know
which amplifier and microphone belong to it. Moving a microphone in the room
just to tidy the drawing would change the recording.
I can keep each instrument beside its amp and its microphone nearby, so the
component view reads as small equipment groups. I can give a shared microphone
several weighted placement preferences without changing its acoustic placement
or which sounds it captures. The layout leaves room for real cable routes.

Acceptance: explicit hard neighbors retain authored left-to-right order; soft
preferences use actual member positions within measured rotated groups. The
layout is deterministic, readable and nonoverlapping. Invalid hard chains and
insufficient space fail clearly. Existing unannotated layouts remain unchanged.
Audio/render identity and samples remain unchanged; diagram identity records
changed geometry, while descriptor snapshots retain normal provenance checks.

Touchpoints: `layout_tension`, equipment/recording descriptor boundaries,
`tabletop_layout`, rock ensemble and mastering-view metadata. Authority: EQP-23.
Validation: `test_layout_tension.py`, actual ensemble proof frame/movie and exact
source/master PCM comparison. No claim of global optimization or acoustic motion.
