# Reuse room recordings as performances

Status: agreed contract and planned resolver/composition validation. The booth
example uses existing capture services; the new Performance API is not implemented.

Story ID: `recorded_performance_remaster`

Persona: [Pete](../../personas.md#pete--studio-engineer) — mastering engineer.

A client wants a different final sound from a performance they already
approved. If I ask the musicians to play again, even a small change in timing
will make it hard to judge what my mastering did. I want to start from the
exact output they heard. I would select the approved stereo mix from the saved
performance and check that the mastering equipment uses that mix rather than
individual microphone or instrument tracks. I could then compare two finished
versions of the same take.

Acceptance: typed immutable performance input, verified selected bus and recording
provenance; original runtime/tracks may be absent when bus bytes remain valid.
Legacy verification strength stays explicit. A saved master rebuilds from its
private resolved input after parent packages are removed.

Touchpoints: future performance values/resolver; existing `MasterMixReader`,
`MasterSource`, retained-capture and production adapters.
Planned validation: leaf parity, invalid references, legacy grades, zero source
execution and independent master reconstruction (PERF-01/02/05/06).

Story ID: `recorded_performance_composite_rooms`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — producer.

The players I am producing recorded their parts in different places. I want to
assemble one song without losing the distinct sound of each room or suggesting
that a microphone in one room heard a musician in another. I would line up a
part recorded in an isolated booth with the other takes and balance their
levels. I would check that I could still trace each sound to its original room
before finishing the combined mix.

Acceptance: authored timing/gains/channel mapping, retained tails, common clock,
explicit algorithmic padding and preserved physical delay. Every contributing
recording/room stays identifiable; the output has no invented common capture room.

Touchpoints: future composite value and injected resolver, existing verified-bus
readers/mastering station, future multi-room presentation coverage.
Planned validation: two-room sum/offset fixtures, trims/tails, timing impulses,
clock/layout failures, bounded resolution and unchanged parents (PERF-03–07).

Story ID: `recorded_performance_repeated_placement`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — composer.

I am building a refrain around one recorded phrase. A new take on each repeat
could change its timing and spoil the groove, but I still need to move each
occurrence independently as I edit the arrangement. I would place the same
recording at several points and set each level independently. When I moved one
repeat, I would check that the other placements and the original recording
stayed intact.

Acceptance: repeated source references work, genuine cycles fail, member order does
not imply timing, and recomposition uses deterministic arithmetic. The saved
package states whether it includes enough recorded audio to reassemble the result.

Touchpoints: future composite graph, placement recipe and persistence adapter.
Planned validation: repeated-leaf/cycle contrast, deterministic sums, missing-leaf
failure and separate master/composite rebuild checks (PERF-03/04/06).

Story ID: `recorded_performance_padded_booth`

Persona: [Pete](../../personas.md#pete--studio-engineer) — recordist.

I need a clean part that a producer can put into several different scenes.
Strong reflections from the room where I record it would follow the musician
into every scene and compete with the new surroundings. I can already capture
a part in a padded booth. I would like to combine that take with a performance
recorded in another room and check which booth treatments and microphone
positions the simulation actually used.

Acceptance: padded and hard-boundary captures reuse the same emitted sound and
direct geometry; reflected-path gains differ. Other-room sources do not enter the
booth microphone in the room-membership model. No measured isolation rating or
frequency-dependent padding is claimed.

Touchpoints: padded-booth scene/equipment/example inputs, current room compiler,
source takes and retained captures; future composition resolver.
Current validation: `tests/test_padded_booth.py` and existing room-isolation tests.
Cross-room composition remains planned (PERF-08).

See [recorded performance requirements](../recorded-performance-composition.md).
