# Recording arrangements belong to the performance

Venue dimensions and effective boundary treatment describe the room. Source and
microphone placement, capsule choice and console routing describe a particular
recording in that room. The current scene files bundle those explicit inputs for
compilation; the microphone layout is not an intrinsic property of Rickshaw Stop
or Abbey Road. Moving compact panels changes neither set of physical inputs.

## Whole-kit ensemble and close/overhead study

The original `studios/session-ensemble.equipment.json` keeps one whole-kit
microphone. A separate eight-second study adds individual kit emissions:

- `studios/drum-kit-close-overhead.equipment.json`
- `examples/performance/drum-kit-close-overhead.song.json`
- `examples/performance/drum-kit-close-overhead.binding.json`
- `studios/rooms/rickshaw-stop-drum-close-overhead.room.json`
- `studios/rooms/abbey-road-studio-two-drum-close-overhead.room.json`

Kick, snare, high/low/floor toms, hi-hat, crash and ride are eight exposed mono
emissions at independently authored positions. The aggregate kit output is excluded
so the same instrument energy is not counted twice. All four microphones receive
all eight emissions: close kick, close snare and a separated downward-facing stereo
overhead pair. They use the existing signed cardioid model and model-2 propagation;
there is no new synthesis approximation. Each microphone feeds its own stereo
console strip. The left/right overhead contributions remain explicit linear sends.

Placements are authored point-source approximations, not measured kit radiation or
professionally calibrated microphone technique. Abbey Road translates the same
relative arrangement off the assumed Rickshaw stage elevation. Direct inter-source
and microphone geometry is preserved; floor/wall reflections change with the room.
The study's score is an explicit drum-only excerpt of the distributable ensemble.
The eight-second excerpt strikes seven pieces; its ride stem is retained as a
valid silent endpoint. This proves eight-endpoint inventory/routing, rather than
an audible ride comparison. All source/capture execution remains at 24 kHz.

Regenerate the authored example files and schematic proofs:

```sh
python scripts/build_multimic_drum_study.py
```

Run one performance through both rooms in a fresh guarded process:

```sh
python scripts/check_retained_performance.py --profile drum-close-overhead \
  --output-dir build/drum-close-overhead-proof
```

The destination must be new. Its take retains eight distinct emitted stems; each
room package retains four microphone captures and one stereo mix. Every pass checks
source hashes and exact clean/rebuild results. `tests/test_retained_capture.py`
qualifies the authored inventory and zero-source recapture in both presets.

Explicit DI retention is supported by source takes and algorithmically aligned
capture tracks. It does not imply that a DI signal becomes an acoustic emitter or
is automatically included in the default console revision. A chamber arrangement,
pan-law convenience and named mono/translation diagnostics remain planned.


## Padded isolated booth

The [padded-booth example](recorded-performance-composition.md#padded-booth-example)
adds a small high-absorption capture arrangement and a guitar diagnostic. It uses
existing room processing and preserves the emitted source when compared with a
hard-boundary control. Acoustic room membership provides exact modeled separation;
wall transmission and measured soundproofing are not simulated. Typed reusable
recordings/composites are covered by [PERF-01–08](../requirements/recorded-performance-composition.md).
