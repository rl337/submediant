# Record once, compose recordings, master the result

A reusable **Performance** is recorded sound with an explicit selected output bus
and its history. It can represent a booth-recorded guitar, drums captured in Abbey
Road, or a whole ensemble captured at Rickshaw Stop. A composite places those
recordings together before a shared mastering pass.

The conceptual flow is:

**Room capture + stereo console → recorded Performance → composite Performance →
mastering rack → master.**

[Strict signal domains](typed-signal-domains.md) distinguish low-level Waveform
from amplifier-output Audio. A recorded Performance remains a different value
category; saving samples cannot bypass its selected bus's signal contract.

The new Performance API/resolver/compositor is a design contract and is not yet
implemented. [PERF-01–08](../requirements/recorded-performance-composition.md) own
the requirements. Proposed names below describe roles, not shipped imports or JSON.

## Keep the existing meanings distinct

- **MusicalSong:** instructions to perform notes/events.
- **Source take:** emitted audio retained before room/microphone capture.
- **Recording package:** editable microphone/DI tracks and immutable mix revisions.
- **RecordedPerformance:** a verified selected recording/mix bus with provenance.
- **CompositePerformance:** explicitly placed/routed/gained performances, itself
  usable as a performance.
- **PerformanceResult:** an execution result whose temporary readers have a lifetime.
- **MasterSource:** the mastering package's private retained input snapshot.

A selected stereo mix does not contain independently editable instrument tracks.
Its recording package may retain those tracks; changing their balance creates a
new mix revision/recorded performance. Applying another room to a wet selected mix
would be new processing, not reconstruction of its original acoustic capture.

## Example: combine rooms intentionally

Record a guitar part in the padded booth, drums in Abbey Road and a second part at
Rickshaw Stop. Choose each recording's console output and record its clock,
content hash, timeline, layout and latency. Place the three outputs at authored
musical positions, with explicit relative gains and channel routing. Resolve this
assembly to a floating-point bus, then pass that Performance to the mastering rack.

The compositor mixes the already recorded room sound. No instrument is synthesized
again, and the three recordings are not convolved through a fictional fourth room.
Room/microphone changes require a new capture from emitted source recordings.

Mixers may build performances from instruments; a composite assembly stage builds
performances from recordings. The mastering rack works on the resulting selected
bus. Its lower DSP blocks still process audio blocks normally.

## Resolution and time

Keep value objects immutable and free of file handles. A future injected
PerformanceResolver receives explicit locators/readers, checks pinned source audio
and produces a bounded verified bus. Mastering imports that bus while retaining
its recipe and recording lineage. Existing MasterMixReader is the verified-leaf
adapter to investigate; existing mastering snapshots remain the materialization
boundary. No schema retrofit is needed for existing production/capture packages.

Initially use a common clock and integer-frame placements. Source intervals name
stored samples, including any authored tail trim. Destination positions are
explicit; member order is not sequencing. Unequal extents retain their tails with
zero padding elsewhere. Declared algorithmic alignment uses nonnegative padding;
physical propagation stays in the recording. Unsupported clocks, fractional or
negative placement/alignment fail until an explicit qualified policy exists.
Prototype impulse/trim/nested-composite mappings before freezing the public schema.

The dependency graph is bounded and acyclic, but using the same recording in two
placements is valid. Deterministic summation order, explicit matrix sends and no
automatic normalization preserve the author's mix choices.

## Rebuild promises

A saved master can rebuild from its private resolved bus without original room
recordings. Reassembling the composite needs its placement recipe and selected
recording bytes. Retaining only their hashes is a history record, not a backup of
those bytes. Package metadata must distinguish these guarantees. Cleaning a child
must never delete parents. New revisions bind new identities rather than silently
following an edited parent's latest mix.

Visuals retain each recording's own room and timeline. The profile may show several
rooms or schedule views of them; it does not pretend all players shared one room.
Old observations of another mix/capture cannot animate the new composite.

## Padded booth example

The initial authored booth is **2 × 2.4 × 2.4 metres**, with effective broadband
absorption **0.7** on padded walls/ceiling and **0.4** on a soft floor. These are
illustrative parameters, not measured material data. Geometry/treatment can be
reused separately from recording-specific placement. The current scene file bundles
both explicitly, like the existing room examples; no new RoomPreset API is claimed.

`studios/rooms/padded-booth.room.json` places one amplifier and a front-facing
cardioid microphone 0.6 m apart. The companion
`studios/padded-booth-guitar.equipment.json` uses existing guitar/amp/model-2 mic
processors and a one-channel stereo console. Its microphone response filters are
bypassed so the room comparison does not manufacture treatment through capsule EQ.
The four-second score/binding are in `examples/performance/padded-booth-guitar.*.json`.
This is an authored diagnostic, not an imported real recording or a qualified new
480p presentation. Current audio execution remains 24 kHz.

The booth reduces early reflection gains under the current model. Room membership
provides exact modeled separation of other-room emitters; transmission through
walls and measured isolation ratings are outside that model. A reflective control
uses identical geometry/placements and zero absorption, preserving direct paths.
`tests/test_padded_booth.py` recaptures both from one retained emitter take.


Generate retained captures, room images, PCM16 listening comparisons and a
clean/rebuild verification report without a second source execution:

```sh
python scripts/check_padded_booth.py --output-dir build/padded-booth-study
```

Use a new output directory. The report inventories hashed authored room-scene
snapshots and compiled recording inputs so the geometry can also be reopened.
The captures/mix remain float64; the WAVs are listening
previews at the actual24kHz clock, not release masters or a completed Performance
composition API.
