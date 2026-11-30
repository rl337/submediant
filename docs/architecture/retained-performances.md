# Keep performances for new recording passes

Three independent package directories separate source performance, recording
arrangement and mastering. Their versioned metadata defines meaning; artifact
filenames are opaque. Existing production packages remain supported.

- `take/take.json`, `take/manifest.json`, `take/inputs/`, `take/artifacts/` retain
  emitted/explicit DI float64 stems, a full-fidelity observation bank and the
  original PCM16 monitor. Every bank slice has a signal reference, offset, rate
  and extent. This is the original view's audio, including its microphones/mixer.
- `room-pass/capture.json`, `room-pass/manifest.json`, `room-pass/inputs/`,
  `room-pass/artifacts/` bind that take to a resolved recording arrangement and
  retain float64 microphone/DI tracks plus immutable mix revisions.
- `master/mastering.json`, `master/manifest.json`, `master/inputs/`,
  `master/artifacts/` import one verified float mix and produce the existing
  mastering derivatives independently of both earlier packages.

The initial qualified source/capture profile runs at 24 kHz. Mastering conversion
to 48 kHz preserves that source bandwidth; it is not native48k synthesis.

## Create and reuse a take

From the repository root, with the package installed:

```sh
python -m submediant.source_takes init build/my-take --id my-take \
  --song examples/performance/session-ensemble.song.json \
  --studio studios/session-ensemble.equipment.json \
  --binding examples/performance/session-ensemble.binding.json --di rhythm out
python -m submediant.source_takes build build/my-take
python -m submediant.source_takes verify build/my-take
python -m submediant.source_capture init build/my-recording --id my-recording \
  --source-take build/my-take --studio studios/session-ensemble.equipment.json
python -m submediant.source_capture build build/my-recording --source-take build/my-take
python -m submediant.mastering init build/my-master --id my-master \
  --source-package build/my-recording
python -m submediant.mastering build build/my-master
```

Pass a different compiled recording studio to create another capture package.
Instrument/source processing and electrical source routing must still match the
retained performance. Room placement, microphone direction, capsule filtering and
console settings belong to the new recording pass. DI retention is explicit;
adding it to a mix is a separate authored `MixRevision` decision.

`RetainedCapturePackage.add_mix` adds an immutable revision; `build()` can remix
without a take locator when all captured tracks are valid. `clean(mixes_only=True)`
removes only generated mixes. Rebuilding missing captures needs the take locator.
Neither cleanup deletes the source take. Every build verifies expected hashes.

`SourceTakePackage.open_view()` returns a context-managed
`SpooledPerformanceResult`. Its signal readers contain exact samples and expire
on result close. `render_view(audio, video, options=...)` renders the original
performance from that bank without synthesis. Layout tensions can be overridden;
this does not manufacture observations for a different capture. The saved monitor
is PCM16 stereo/mono at the original clock; stems/observations remain float64.

## Validation

```sh
python scripts/check_retained_performance.py --output-dir build/retained-proof
```

The output directory must be new. The script records the short rock ensemble once,
closes it, and recaptures Rickshaw Stop and Abbey Road Studio Two in a fresh process
with source execution blocked. It checks original microphone parity, unchanged take
hashes, exact clean/rebuild and a reopened component image. The room presets remain
authored early-reflection approximations rather than calibrated venue measurements.
See [requirements](../requirements/retained-performances.md) and the
[remaining completion ledger](production-completion.md).


## Static room schematic

`RoomCaptureConfig.illustrate(scene, compiled_recording, path)` generates an overhead
PNG independently of audio. Pass the same compiled definition used by capture.
The method checks scene/compiler agreement and embeds provenance in the PNG's
`submediant` text record. Squares identify emission endpoints; circles and arrows
identify microphone fronts, with heights and effective absorption in the legend.
These are schematic symbols, not inferred instrument or stage geometry. Explicit
`protected_inputs` prevent overwriting file inputs held by a caller. Illustration
options change the image identity while preserving the capture identity.

The retained-performance proof writes both room PNGs without another audio execution.
Legacy production-v1 master imports preserve their opaque settings-parent checksum
with `recorded_only` verification; the format did not retain implementation IDs for
independent recomputation. New retained captures use a recomputed settings parent.

See [recording arrangements](recording-arrangements.md) for the separate kit study.
