# Save a recording, remix it and reproduce generated results

A production package separates retained inputs and settings from disposable audio.
Its recipe and manifest identify roles and relationships explicitly. Renaming an
artifact requires updating its inventory path; no reader parses its filename.

```text
build/productions/rickshaw-stop/
  production.json          # input pins, clock, capture tracks, saved mix revisions
  manifest.json            # generated roles, subjects, paths, hashes and parents
  inputs/                  # retained original/resolved JSON snapshots
  artifacts/
    capture/               # exact mono float64 microphone NPY tracks
    mix/                   # ordered floating-point master-input NPY buses
    measurement/           # observational meter reports
    listening/             # explicit PCM16 WAV listening derivatives
```

Hash-based output names are opaque. For example, a capture inventory record's
`subject` refers to a track in `production.json`, which supplies its source device,
port, frame-zero origin, extent and processing tail. `role`, `dtype`, `sample_rate`,
`channels`, `parents`, `sha256` and `path` are authoritative metadata. Bus channel
orders are mono `[FC]`, stereo `[FL, FR]`, or 5.1-side `[FL, FR, FC, LFE, SL, SR]`.
Every matrix send names its channel explicitly. There is no automatic upmix or
LFE/bass redistribution. Listening WAVs use PCM WAVEFORMATEXTENSIBLE with a matching
channel mask; the retained NPY mix is the unprocessed floating-point master input.

## Initialize and build

```sh
.venv/bin/python -m submediant.production init build/productions/rickshaw-stop --id rickshaw-stop --song examples/performance/session-ensemble.song.json --studio studios/session-ensemble.equipment.json --binding examples/performance/session-ensemble.binding.json --room studios/rooms/rickshaw-stop.room.json
.venv/bin/python -m submediant.production build build/productions/rickshaw-stop --ffmpeg build/recording-tools/ffmpeg
.venv/bin/python -m submediant.production verify build/productions/rickshaw-stop
```

Use an installed `ffmpeg` or an explicitly selected executable. The local
`build/recording-tools/ffmpeg` path above is an existing local helper, not a shipped
runtime dependency. Initialization and hash verification need no FFmpeg; a build
requiring measurements preflights its selected backend before audio execution.
Repeat initialization/build for `abbey-road-studio-two.room.json` in another package.
Omit `--room` to retain an already-authored direct or compiled recording.

Initialization copies input JSON, compiles the room when selected, and saves the
exact resolved studio as canonical provenance beside the executable recording
snapshot. This first profile supports the self-contained rock equipment families;
other engines/dependencies fail explicitly. Input snapshots, capture configuration,
package source/data bytes and Python/NumPy/SciPy runtime are pinned. Built-in
instrument models remain software dependencies, not separately supplied recordings.
A package can be moved with its relative input/artifact paths. Rebuilding requires
the recorded implementation and environment; a changed runtime fails explicitly.
Retaining the recipe alone is not a source-code/environment backup.

## Add a mix without recording again

`production.json` initially saves `console-original`, copied from the resolved
console's strip EQ/trim/fader, independent L/R sends and master levels. To make a
second revision, copy one complete mix object from its `mixes` list into a separate
JSON settings file, give it a new `id`, and edit its values. Each strip names a
capture and the existing mono strip settings; its ordered `sends` list contains
explicit `{ "channel": "FL", "gain": 1.0 }` records, one per output channel.

```sh
.venv/bin/python -m submediant.production add-mix build/productions/rickshaw-stop build/alternate-mix.json
.venv/bin/python -m submediant.production build build/productions/rickshaw-stop --ffmpeg build/recording-tools/ffmpeg
```

Published mix revisions are immutable: reusing an ID with different settings fails.
New revisions become published with the next successful build. Saved captures are
validated and reused; valid recordings do not execute synthesis or acoustic DSP.
The mixer runs the existing mono channel-strip implementation over bounded mapped
reads, then routes it into the named buses. No extra mastering processor is applied.
A future mastering rack can consume these buses without changing capture formats.

## Delete and reproduce

```sh
.venv/bin/python -m submediant.production clean build/productions/rickshaw-stop --stage mixes
.venv/bin/python -m submediant.production build build/productions/rickshaw-stop --ffmpeg build/recording-tools/ffmpeg
```

`mixes` removes recorded mixes and their measurement/listening descendants while
retaining captures. `all` also removes captures; `measurements` and `listening`
select only those derivatives. Recipe/input files and expected output hashes stay.
A subsequent build checks reproduced bytes against those expected hashes. Missing
outputs are rebuildable; corrupt files require explicit cleanup before rebuilding.
Unlisted files are left alone. The entire ignored package can also be removed and
initialized again from the original inputs, but its locally saved mix revisions
then need a separate backup.

Verification reports valid/missing/corrupt artifacts, unbuilt outputs and runtime
compatibility. Valid media can be hash-verified even when its implementation is
unavailable. Input changes or unsafe metadata are errors. Generated paths must
remain under `artifacts/`, with no traversal or symlink components. Do not manually
change published manifests to repurpose package files.

Build, verify, mix addition and clean take an exclusive `.production.lock`. A stale
lock after process termination requires checking that its process has stopped
before manually removing the lock. During publication an owned `.pending.json`
journal records staged outputs. Recovery removes only its uncommitted outputs and
owned staging directory; after the atomic manifest switch it retains committed
files. No existing immutable artifact is overwritten. This protects against process
interruption; it does not promise a multi-file power-loss transaction or tolerate
uncooperative processes modifying files during an operation.

## Master-input measurements

Reports include per-channel peak/RMS, explicitly named uncentered normalized
cross-correlation pairs, integrated LUFS, maximum eligible three-second short-term
LUFS sampled every 100 ms, loudness range and oversampled true peak. Undefined,
gated or insufficient-window fields are `null`. Reports record the FFmpeg executable
hash, version/configuration, filter options, input channel layout and 0.1-unit
summary precision. A changed backend cannot silently reproduce an old measurement.
The backend follows [FFmpeg's ebur128 scanner interface](https://ffmpeg.org/ffmpeg-filters.html#ebur128).

Tests cover approximate 1 kHz mono/stereo loudness, gain changes, silence, short
clips, signed correlation, six-channel/LFE behavior and a known intersample-peak
signal. These analytic checks establish the initial integration, not comprehensive
EBU/ITU meter certification. No delivery loudness target is imposed.

Listening derivatives use one constant gain `min(1, 0.95 / peak)` and round-to-even
16-bit quantization, without dither. Their actual gain is recorded in the inventory.
They are for audition, not release masters. Original capture/mix values are retained
unchanged, including headroom above integer full scale. Native 48 kHz, final 24-bit
conversion/dither, mastering EQ/compression/limiting, visual observation reopening
and Dolby Digital encoding remain separate stages.

Implementation: `submediant.production`, `production_model`, `production_storage`,
`production_audio` and `master_meter`. `ProductionPackage` creates a fresh
`ProductionConfig` per operation; its typed hooks substitute capture, mix/strip and
meter services and their owning options. No service receives an injector.
Requirements: [PRD-01–05](../requirements/production-packages.md).

New packages also retain `inputs/capture-timing.json` as an explicitly inventoried
`capture-timing` role. It records each microphone model and algorithmic latency.
Mix loading validates common latency and preserves the stored frame-zero timeline;
legacy model-1 packages may omit this input. See [propagation accuracy](recording-studios.md#propagation-accuracy-and-microphone-model-versions).

## Post-mix mastering

Use the [mastering station](mastering-station.md) to import a verified retained mix
into a separate immutable mastering revision. It preserves the existing production
and needs no synthesis or capture execution, even when the historical recording
runtime is unavailable.

For emitted stems, exact view replay and microphone recapture, see
[retained performances](retained-performances.md).
