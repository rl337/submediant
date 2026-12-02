# Reuse room recordings as performances

Status: agreed contract and planned resolver/composition validation. The booth
example uses existing capture services; the new Performance API is not implemented.

Story ID: `recorded_performance_remaster`

Persona: [Pete](../../personas.md#pete--studio-engineer) — mastering engineer.

I can give the mastering rack a saved performance, choose its recorded output and
make another master without performing or recording it again. I can distinguish a
selected stereo mix from editable microphone and instrument tracks.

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

I can combine a booth-recorded part with performances captured in other rooms,
place them together in time and set their contribution before mastering the
whole. Each part keeps the room sound it already has and its original history.

Acceptance: authored timing/gains/channel mapping, retained tails, common clock,
explicit algorithmic padding and preserved physical delay. Every contributing
recording/room stays identifiable; the output has no invented common capture room.

Touchpoints: future composite value and injected resolver, existing verified-bus
readers/mastering station, future multi-room presentation coverage.
Planned validation: two-room sum/offset fixtures, trims/tails, timing impulses,
clock/layout failures, bounded resolution and unchanged parents (PERF-03–07).

Story ID: `recorded_performance_repeated_placement`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — composer.

I can reuse a recorded phrase several times in one arrangement, with explicit
positions and levels, while keeping one immutable source recording.

Acceptance: repeated source references work, genuine cycles fail, member order does
not imply timing, and recomposition uses deterministic arithmetic. The saved
package states whether it includes enough recorded audio to reassemble the result.

Touchpoints: future composite graph, placement recipe and persistence adapter.
Planned validation: repeated-leaf/cycle contrast, deterministic sums, missing-leaf
failure and separate master/composite rebuild checks (PERF-03/04/06).

Story ID: `recorded_performance_padded_booth`

Persona: [Pete](../../personas.md#pete--studio-engineer) — recordist.

I can record an isolated part in a small padded booth, reuse that recording and
combine it with another room's performance. I can see which treatment and
placements were authored and what the model actually simulates.

Acceptance: padded and hard-boundary captures reuse the same emitted sound and
direct geometry; reflected-path gains differ. Other-room sources do not enter the
booth microphone in the room-membership model. No measured isolation rating or
frequency-dependent padding is claimed.

Touchpoints: padded-booth scene/equipment/example inputs, current room compiler,
source takes and retained captures; future composition resolver.
Current validation: `tests/test_padded_booth.py` and existing room-isolation tests.
Cross-room composition remains planned (PERF-08).

See [recorded performance requirements](../recorded-performance-composition.md).
