# V2b–d: durable observations and independent replay

Implemented 2026-11-30. This is a bounded prototype of the
[story-driven V2 plan](production-observation-plan.md), following the
[V2a compiler](observation-planning-v2a.md). It qualifies the geometric padded-booth
guitar recording, its hidden declared amp/capsule signals, stereo mix and an
explicitly selected mastering recipe. Other equipment and comparison acquisition
adapters require their own fixtures. The six production purposes are represented
in the logical planning matrix; this recording adapter does not claim six physical
production qualification fixtures.

## Data ownership and lifecycle

`ObservationBundleService`, injected through `ObservationBundleConfig`, owns:

```text
<observation-root>/
  observation.json                   # typed compiler inputs, schema version 1
  manifest.json                      # current committed fragment inventory
  artifacts/data/<sha256>.json|npy    # durable, content-addressed evidence
  artifacts/fragments/<identity>.json # completed stage and actual parent IDs
<separate-analysis-cache>/
  cache.json                         # explicit disposable ownership marker
  <analysis-key>/data.npy
  <analysis-key>/result.json
```

The manifest identifies observations by semantic acquisition ID, stage, revision,
branch, full ancestor lineage, clock/channel/window, precision and content hash.
Paths are locations, not role encodings. Each stage seals once. Importing a stage
requires exactly the target's selected acquisition inventory and matching actual
parent fragments. A new mastering recipe gets a new bundle with compatible earlier
fragments imported; it does not rewrite a source bundle or its completed master.

Raw observations are durable, while derived numerical results and SVGs are
reproducible. `ObservationAnalysis.clean_cache()` removes only recognized entries
in its separately owned cache. It cannot delete a recording bundle. Deliberately
removing a durable bundle requires an explicit user operation; there is no generic
cleanup operation that silently drops captured evidence.

The schema is a closed, explicit codec of typed data. It does not import serialized
classes, deserialize factories or construct legacy sessions. Version mismatches,
changed compiler acquisition identities and unsupported metric/snapshot encodings
fail explicitly. There is no legacy migration claim, and existing package runtime
guards remain intact. Independent replay consumes recorded descriptive data even
when the old DSP runtime guard is unavailable; numerical caches bind their current
implementation and NumPy version separately.

## Acquisition and producer qualification

`EquipmentObservationRecorder.prepare()` resolves actual effective gear, source
notes/interpretation, room geometry, microphone pattern, routes, parameters,
selected signals and later master obligations before execution. Its source revision
includes the performance, bindings, resolved source notes, execution implementation
identities and numerical version: matching gear and
array shapes do not make two different performances interchangeable.

`record()` observes the same normal equipment execution that publishes audio.
Requested internals come from declared `SignalRef`s already spooled by the executor,
independently of widget visibility. Optional additional retention profiles receive
data from that same execution. Scratch-only and release-ready therefore can be
compared without a second synthesis run. Unselected stages publish no empty fragment.

`master()` reads verified retained stereo mixer output and deliberately executes the
selected recipe once. Existing synchronous `MasteringEngine` callbacks supply the
actual input, EQ, compression, gain, oversampled limiter and delivery arrays. The
sink copies borrowed arrays before returning, preserving each native clock and
extent. Delivery aliases reference that real callback, not an inferred intermediate.
The fragment binds settings, parent mix, implementation and actual backend report.
Actual mastering measurements are retained; estimated gain reduction keeps its
existing method and does not become an exact private controller trace.

Audio publication is independent. A later observation error raises, preserves any
already published valid audio and earlier complete fragments, and never commits a
false completed stage. Output aliases into the durable bundle or its existing files
are rejected. Master audio publication uses an atomic sibling replacement.

Caller-supplied artifact declarations default to `declared-only`. Matching hashes
prove bytes, not that DSP ran. The normal adapter explicitly records normal-execution
provenance; editorial authorship is separate. This is a local producer contract,
not cryptographic attestation against an author who rewrites an entire package.

## Verified reading and derived analysis

Opening a bundle recompiles its bounded typed inputs, verifies composition and
hashes, then copies bounded payloads into private owned storage before parsing
arrays. NPY headers, exact dtype/shape/length and finite values are checked before
mapping. Original files can change after opening without changing the reader's
private view. Closing expires readers, signal adapters and analysis access.

Preflight covers selected payload bytes, records, metadata depth, working memory,
analysis visits and temporary storage. Disk capacity is checked before acquisition;
unknown later costs remain explicit. The reader exposes bounded copies, never an
open mutable memmap. Publication uses a single-writer lock, recovery journal and
committed inventory; interrupted staging cleans only its own new artifacts.

Qualified analysis currently includes:

- Levels: exact count, minimum, maximum and mean-square for each interval/channel.
- Spectrum: periodic Hann, one-sided mean-square power per FFT bin, with DC/Nyquist
  treated separately. This is power per bin, not power spectral density per hertz.
- Stereo correlation: centered paired sufficient statistics and stable bin merging;
  zero variance is explicitly undefined. Scalar RMS values cannot establish phase.
- Exact whole-bin queries over compatible retained level/correlation statistics.
  Partial bins cannot claim exact statistics and envelopes cannot supply a waveform
  or FFT. New algorithms need explicit versioned qualification.

Cache keys include verified input hashes, semantic subjects and timelines, window,
ordered channels, method, resolution, implementation and numerical version. Corrupt
caches fail with an explicit cleanup path, never a fallback audio execution.

## Independent equipment views

`RetainedEquipmentView.from_reader()` adapts frozen descriptive components and
retained signals to the existing V1 renderer. It preserves actual port kinds,
connections, numeric settings, microphone patterns and measured levels, with
producer/hash/timeline metadata. It never fabricates a live performance plan.
Native-clock selection is explicit. Completed earlier stages can be inspected while
a master is pending by selecting `output_stage='mix'`; that does not claim final
output completion. Comparison branches with ambiguous paths must be selected
explicitly rather than merged into a misleading diagram.

## Reproduce acceptance

```sh
PYTHONPATH=src .venv/bin/python scripts/check_observation_replay.py
```

The local qualification uses `build/recording-tools/ffmpeg` and installed Menlo.
Inject `get_meter_options()` or typography options for another qualified tool/font.
Use a new `--output` directory for another acquisition; existing bundles are never
overwritten. Artifacts live under ignored `build/observation-replay-v2/` by default.

The script performs one real booth recording, writes scratch-only/release-ready
profiles from that execution, masters once, destroys the session and launches two
new processes. They trap session creation, synthesis, capture, execution and
mastering plus the old runtime guard. They verify bytes and coverage, compute actual
levels/FFT/correlation and render numeric, meter, polar and internal-graph SVGs.
The second process traps FFT execution and proves persistent cache reuse. Original
bundle/audio hashes must remain unchanged. The proof reports planned resource
costs, actual retained bytes, acquisition/master time and replay times separately.

`observation_data_ready` means verified qualified **data coverage**. It does not
mean that analysis has already run, every future signal was retained, or a release
movie has passed readability/dwell/coverage tests. The proof marks
`videoQualified=false`. V3 owns the eight visualization modes' actual in-video
presentation, scheduling and eventual 360-degree composition.

Tests cover typed schema round trips, corrupted payloads, safe paths, private-copy
lifetime, interrupted publication, import coverage and basename collisions, wrong
performed notes, staged mastering/reuse, exact numerical definitions, impossible
statistics, cache ownership and retained rendering with DSP trapped. See
[implementation review](observation-bundles-v2-review.md).


## Qualified native Cedar and optional performance video

The [Cedar jazz study](../../examples/performance/cedar-jazz/README.md) adds the
accepted native `cedar-electric-guitar` to the qualified recording adapter. A short
fixture proves direct/retained identity, six actual string signals, fresh sessions
and reopened descriptive views without execution. Other native physical families
remain independently qualified. The instrument preset selects the actual instrument-
evaluation objective; a reference remains optional.

`record(..., video=..., video_options=...)` can use the existing performance-video
path during the same spooled execution. It currently requires an unmastered plan.
The movie is staged until all requested normal-stage fragments publish; a copy
failure preserves prior video and independently published audio. Final output alias
checks include authored song/studio/binding/sequence/cover inputs, not only the
intermediate movie path. The new tests cover these publication/alias boundaries.
