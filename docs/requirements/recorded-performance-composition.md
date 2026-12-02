# Reusable recorded performances and composite mastering

## Scope, status and ownership

The product abstraction is **Performance**: immutable reusable recorded audio and
its provenance. A selected output bus defines what the mastering rack receives.
The typed performance/resolver/composition API is **planned**, not implemented by
this specification. Existing source-take, capture and mastering packages remain
valid. The padded-booth example uses existing qualified capture machinery.

MusicalSong remains authored notes/events. PerformanceResult remains a live
execution result with a closeable storage lifetime. Source takes retain emissions
for new room capture. Recording packages own microphone tracks and mix revisions.
A recorded Performance references a verified selected bus; it does not imply that
its stereo mix is an editable multitrack recording. MasterSource remains a private
materialized input snapshot for one mastering job.

The planned strict signal-domain extension is [SIG-01–10](typed-signal-domains.md).
Recorded Performance is a value category, not a low-level signal domain. Retaining
or wrapping Waveform samples does not implicitly create a compatible Audio bus.
Legacy selected-bus adapters keep their qualified original profile.

## Requirements

### PERF-01: Immutable recorded-audio contract

A Performance MUST be typed immutable data, including nested references and
placements. It MUST describe a selected recorded output with ordered channel
layout, sample clock, frame origin, extent including finite tails, declared
algorithmic latency, content identity and source provenance. It MUST NOT infer
semantics from filenames or contain an injector, open buffers or executable wiring.
A recorded leaf MUST pin its selected PCM hash. An unresolved composite MUST pin
its immutable composition recipe; the resolved PCM hash belongs to the accepted
materialization manifest and MUST NOT be invented before resolution.

The recording provenance MUST identify the source take, capture/microphone setup,
room/arrangement, console revision and processing history when known. Unknown
historical information MUST be explicit. Existing packages MAY be adapted without
rewriting their schemas or hashes. Their verification strength MUST be preserved;
a recorded-only legacy lineage digest MUST NOT become recomputed verification by
being wrapped in a Performance or included in a composite.

### PERF-02: Selected bus and recording ownership

A recorded leaf MUST bind an explicit verified recording/mix bus and its identity.
Its optional references to editable stems, microphone tracks and alternate mixes
MUST remain distinct from that selected bus. Retained valid bus audio MUST remain
usable without locating or executing its original synthesis/capture runtime.

Recorded room sound is already part of those samples. Reuse or composition MUST
NOT apply its room/microphone processing again, infer new positions or claim to
remove bleed. A new room/microphone capture MUST be a separately identified
recording produced from retained emissions, not a reinterpretation of wet PCM.

### PERF-03: Explicit composite performances

A composite MUST itself satisfy the Performance contract. It MUST contain immutable
placements of selected recorded or composite performances, with explicit source
selection, destination timing, gain and channel mapping. Layering and sequencing
MUST be authored rather than inferred from member order or names. Summation order
MUST be deterministic. Reusing a leaf in several placements MUST be supported;
genuine dependency cycles MUST fail. No automatic normalization, repanning,
downmix, LFE assignment, tempo matching or time stretching is implied.

A source selection MUST identify the stored half-open frame interval it retains.
Absent an explicit trim, the complete recorded extent including its tail MUST be
preserved. Explicit trims MUST disclose the samples/tails excluded. Composite
extent MUST include all placed selected extents and declared processing tails;
shorter members MUST be zero-padded rather than truncated to another member's end.
The composite MUST retain every contributing recording/room identity. It MUST NOT
invent a single shared room in which separately captured performances occurred.

### PERF-04: Clock, timeline and latency

A composite MUST declare a common clock and output layout. The initial resolver
MUST reject mixed clocks and unsupported layouts before processing. A later rate
conversion MUST have an explicitly selected, identified conversion recipe; changing
metadata MUST NOT relabel source bandwidth as native synthesis at the new clock.

Placements MUST distinguish source frame selection, destination frame, recorded
algorithmic latency and any authored alignment padding. The qualified initial
policy MUST use integer frames on the common clock and preserve recorded samples.
Any scheduling alignment MUST be explicit, nonnegative padding to a declared
common algorithmic latency. Unsupported fractional/negative placement or alignment
MUST fail rather than round or silently crop pre-roll. Trims remain separately
authored sample selections. Physical microphone travel and room delays MUST remain
in the audio; alignment MUST NOT remove them or automatically peak-align recordings.

Musical alignment between independently performed parts MUST be authored. A common
sample rate alone MUST NOT imply that different performances start on the same beat.
Nested composites MUST retain time/latency mappings through every placement.

### PERF-05: Typed mastering input and resolver boundary

The mastering rack's new public input MUST be a typed Performance, whether a leaf
or composite. An injected resolver MUST validate and resolve it into one verified
floating-point bus before the selected post-mix mastering stages execute. Value
objects MUST NOT locate packages, perform I/O, synthesize or capture. Explicit
locators and typed readers belong to the resolver/composition root.

Compositing is a pre-master mixing/assembly operation. Mastering MUST process the
resolved bus without changing member arrangements or secretly rebalancing stems.
Internal DSP stages MAY continue consuming typed audio blocks; every compressor
block need not carry a package-level Performance. Existing source-package/mix-ID
entry points MUST remain supported adapters with unchanged behavior.

### PERF-06: Storage, verification and rebuild guarantees

Resolution MUST verify selected PCM hashes, dtype, extents, channel order, finite
samples, timing and lineage consistency before publishing accepted output. Missing
selected audio, unsupported timing/routing, cycles and corrupt inputs MUST fail
without modifying parents or replacing existing outputs. Graph depth, placement
count, duration, read windows, memory and temporary storage MUST have explicit
qualified limits; source access and publication MUST follow the existing lock,
path confinement and manifest-last recovery contracts.

A mastering package MUST retain its resolved input bus and provenance so that the
master can rebuild after parent recordings are removed. Rebuilding a composite
additionally requires its selected leaf audio and placement recipe. A package MAY
claim self-contained recomposition only if it retains those required bytes and
recipes. Parent hashes or manifests alone MUST be described as provenance, not a
self-contained audio backup. Cleanup MUST delete only owned generated artifacts,
never recordings referenced by another performance. Parent edits create a new
performance/composite revision rather than silently retargeting accepted identities.

### PERF-07: Recording-aware presentation

A multi-room standard presentation MUST account for each contributing recording's
room, microphones, console and local timeline, then the composite and shared
mastering/output. It MAY schedule these views according to RPF, but MUST NOT draw
an invented common capture room. Live observations MUST map through source trims,
placements and alignment to the delivered timeline. Missing historical geometry
or observations MUST remain explicit and cannot satisfy a complete standard view.
Presentation-only changes MUST preserve the selected performance/composite audio.

### PERF-08: Padded booth profile

The initial padded booth MUST be an explicitly authored small shoebox with declared
high effective broadband absorption and valid source/microphone placements. Its
geometry/treatment is reusable; the example placements belong to a particular
recording and MUST NOT be silently applied to other performances.

Under the current model, padded boundaries MUST reduce individual reflected-path
gains relative to an otherwise identical hard-boundary control, while preserving
direct propagation and source audio. Separate acoustic-room membership MUST exclude
other-room sources from the booth microphone's inputs. This modeled separation
MUST NOT be advertised as measured soundproofing or transmission loss. Frequency-
dependent padding, wall transmission, ventilation and calibrated late decay remain
unimplemented. Absorption changes MUST NOT be faked with unrelated microphone EQ.

## Acceptance anchors and implementation gates

Current booth qualification: `tests/test_padded_booth.py` checks the authored
geometry, direct/reflected paths, reuse of unchanged emitted audio and real capture
in the padded and reflective controls. Existing room-membership isolation is checked
by `tests/test_recording_stereo.py`. These checks do not implement the new typed
Performance contract or prove physical soundproofing.

Planned resolver/composition cases: single-leaf mastering parity; two-room layering;
explicit sequence offsets and gaps; repeated leaf placements; cycles; bad hashes;
wrong dtype/layout/clock; explicit gains/matrices and deterministic sums; silence;
source trims/tails; algorithmic-latency impulses with physical delay preserved;
unsupported fractional/negative alignment; extent/resource limits; failed
publication and parent preservation. Master rebuild after deleting parents and
composite rebuild with/without retained leaf bytes MUST be tested separately.
Historical verification grades and legacy import/audio pins remain regression gates.

Guide: [recorded performances](../architecture/recorded-performance-composition.md).
Stories: [compose recorded performances](stories/compose-recorded-performances.md).
Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
