# Record one performance in different rooms

Story ID: `recording_reuse_emitted_performance`

Persona: [Pete](../../personas.md#pete--studio-engineer) — recordist.

I can keep the actual sound emitted by each instrument, close the performance,
and try different microphone positions and rooms without playing it again. I can
retain a direct electrical feed alongside microphone tracks. Each recording tells
me which performance and arrangement produced it, and I can reproduce deleted
results without guessing what their filenames meant.

Implementation: source-take recipes, retained-capture recipes, saved signal provider,
existing microphone block graphs, explicit timing and immutable artifact inventory.
Validation: direct/geometric live parity, zero-source execution, DI alignment,
wrong-take rejection, corruption and exact clean/rebuild checks in
`tests/test_retained_capture.py` and `scripts/check_retained_performance.py`.

Story ID: `recording_reopen_original_instrument_view`

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — musician.

I can reopen the original component view after closing the performance and see its
actual signal activity. Moving component panels preserves that performance. A new
microphone arrangement does not silently show me the old recording's activity.

Implementation: full-fidelity observation bank, owned temporary reader lifetime and
layout-only override validation in `source_takes.py`.
Validation: exact visible samples, both stereo references, render identity, expired
readers and failed-copy cleanup in `tests/test_source_takes.py`.

Story ID: `mastering_import_saved_recapture_mix`

Persona: [Pete](../../personas.md#pete--studio-engineer) — mastering engineer.

I can master a saved mix even after its regenerable source tracks are removed.
The mastering package keeps the selected audio and its history, so deleting the
recording directory does not prevent me from rebuilding the final master.

Implementation: injected selected-mix reader and independent mastering snapshots.
Validation: upstream deletion, source execution guards, source lock, corruption,
lineage and independent master rebuilding in `tests/test_master_mix_source.py`.

See [TAKE-01–05](../retained-performances.md).


Story ID: `recording_separate_kit_close_overhead`

Persona: [Pete](../../personas.md#pete--studio-engineer) — recordist.

I can record each drum's own emission through a close kick microphone, close snare
microphone and stereo overhead pair. Every microphone hears the entire kit, so
changing room or placement changes the bleed naturally. The whole-kit ensemble
example remains available as a simpler starting point.

Implementation: authored drum-only score/binding, separate kit emitter endpoints,
close/overhead recording template and two geometric room arrangements.
Validation: `test_authored_close_overhead_kit_retains_separate_emissions` and the
`drum-close-overhead` retained-performance proof profile verify eight source stems,
four complete microphone captures, source reuse and both room passes.
