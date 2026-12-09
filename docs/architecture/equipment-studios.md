# Perform musical data with equipment studios

The equipment profile accepts notes and playing gestures. A studio supplies
configured instruments, an amplifier/cabinet, acoustic response, routing and
skin. Bindings connect song parts to equipment. The included Cedar and Neon
rooms are authored examples, not measured reproductions of a real place or
commercial instrument.

## Patch an effects pedal

Add a `pedal` device to an equipment studio. Route an upstream device's `out`
to the pedal's `in`, then route the pedal's `out` to the next audio input.
For example, put this delay between a guitar and its amp, or between a drum
kit and the mixer.

```json
{
  "id": "echo",
  "label": "Delay",
  "kind": "pedal",
  "effect": "delay",
  "settings": {"time_ms": 250, "feedback": 0.48, "repeats": 5, "mix": 0.3}
}
```

Omit `settings` to use the defaults below, or set `"bypass": true` for a
sample-identical pass-through with no added tail. The output waveform is
available to equipment panels and observations. Pedals default to the
`chrome-pedal` skin, with a beveled chrome enclosure, etched labels, recessed
knobs, and a waveform window. Set the device's `"skin"` field to override the
finish, or select it explicitly with `"skin": "chrome-pedal"`.

Pedals process mono audio at
the equipment studio's 24 kHz clock. Each model is a generic digital effect.

| Effect | Settings and defaults | Sound |
| --- | --- | --- |
| `overdrive` | `drive` 4, `level` 0.65 | Soft saturation |
| `distortion` | `drive` 9, `level` 0.45 | Hard clipping |
| `fuzz` | `drive` 18, `level` 0.35 | Asymmetric saturation |
| `compressor` | `threshold_db` −18, `ratio` 4, `attack_ms` 8, `release_ms` 90 | Reduces peaks with smoothed gain |
| `tremolo` | `rate_hz` 4.5, `depth` 0.65 | Pulses the volume |
| `chorus` | `rate_hz` 0.8, `depth` 0.65, `mix` 0.35 | Adds a short, gently varying copy |
| `flanger` | `rate_hz` 0.4, `depth` 0.85, `mix` 0.5 | Sweeps a comb filter with a very short inverted copy |
| `phaser` | `rate_hz` 0.7, `depth` 0.8, `mix` 0.5 | Sweeps notches using four all-pass stages |
| `delay` | `time_ms` 250, `feedback` 0.48, `repeats` 5, `mix` 0.3 | Adds a finite series of decaying echoes |
| `reverb` | `decay_s` 0.85, `mix` 0.25 | Adds a diffuse, decaying impulse response |

`mix` sets the wet fraction from 0 to 1. Modulation `depth` also ranges from
0 to 1. Drive and level are linear multipliers. Delay supports 20–450 ms
spacing and 1–8 repeats. Reverb supports 0.15–1.80 seconds of decay.
Serial pedals contribute to the graph's four-second total tail budget.

## Run the clean electric solo

Install `python -m pip install -e '.[video]'` and put FFmpeg on PATH for movies.
The [platform setup](../production/full-song-video.md) covers macOS and Linux.
Audio-only installation is `python -m pip install -e .` and needs no Pillow or
FFmpeg. From the checkout root:

```sh
python -m submediant audio examples/performance/slide-study.song.json build/cedar-solo.wav --studio studios/cedar-room.equipment.json --binding examples/performance/cedar.binding.json --video build/cedar-solo.mp4 --fps 12
python -m submediant audio examples/performance/slide-study.song.json build/neon-solo.wav --studio studios/neon-room.equipment.json --binding examples/performance/neon.binding.json --video build/neon-solo.mp4 --fps 12
```

Omit `--video` for WAV only. `--skin led-city` or `--skin atomcore` overrides a
studio's default for that movie while preserving explicit device choices.
The guitar declares `"skin": "guitar"` and keeps its glossy wood treatment in
both studios; amps, cabinets and other equipment inherit the selected fallback. Adjacent `cover.png` is used in the jewel case;
otherwise the case uses the song-title tape fallback. The new `audio --fps`
option defaults to 24; the examples use 12 to keep the demonstration small.

The solo has bends, two explicitly declared slides with hand/string squeaks,
and quiet residual open-string vibration on finger lift. String generation
layers the fundamental, 2×, ½×, a small third partial and a quiet 4× layer.
¼× is available but off in the examples. `octaveUpLevel`, `subOctaveLevel`,
`fourthHarmonicLevel`, `quarterFrequencyLevel`, `slideLevel` and `liftLevel`
belong to the guitar definition. The example's `pluckStrength: 0.2`, `pluckDecaySeconds: 0.07`,
`decaySeconds: 1.2` and `harmonicDecaySeconds: 0.5` give a falling pluck and
faster upper-partial damping. Slides preserve the excitation age.
The warm amp has `drive: 0` for clean gain,
plus `lowCutHz` and `highCutHz`. It uses a finite causal high-pass/two-stage
low-pass response. The cabinet has a separate short FIR branch and finite
body modes. Cedar's modal frequencies are 165, 330 and 660 Hz, with amplitude
T60 values 0.38, 0.55 and 0.23 seconds and resonant gains 0.3, 0.65 and 0.2.
Each damped-sine kernel is faded over its final five percent, then normalized
independently using that completed response at its modal frequency. The dry branch is not normalized away.
`modes` entries carry `id`, `frequencyHz`, `t60Seconds` and `gain`; their
configured duration determines the tail. Empty modes preserve the old FIR.
The visible 'cedar-style' body is an authored modal preset, not wood physics. Room reflections
are a separate wet return. These are deliberately modest authored synthesis
models, not a physical guitar/amp or acoustic-space simulation.

## Browser playback copies

The verified MP4 uses ALAC for sample-exact audio. ALAC is not supported by
many browser players ([codec support](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Audio_codecs#alac_apple_lossless_audio_codec)).
For in-app/browser delivery, make an AAC-LC copy and retain the lossless master:

```sh
ffmpeg -i build/solo.mp4 -map 0:v:0 -map 0:a:0 -c:v copy -c:a aac -profile:a aac_low -b:a 192k -ar 48000 -ac 2 -movflags +faststart build/solo-playback.mp4
```

The video is copied unchanged. AAC is a playback derivative, so sample-exact
verification continues to use the original ALAC movie and WAV. Verify the
playback copy's audio stream and non-silent decoded levels too; a source hash
check alone does not establish preview playback compatibility.

## Domain and lifetime

- `MusicalSong` contains `MusicalPart`, `Note` and `BendPoint` objects.
- `PerformanceBinding` contains explicit `PartAssignment` objects.
- `EquipmentStudioDefinition` owns typed equipment definitions, audio
  `Connection`/`Endpoint` objects, master endpoint and `SkinDefinition`.
- `ComponentDefinition` owns ports, sub-components, internal connections and
  an optional `ComponentPanel` with typed setting, waveform or meter elements.
- `GuitarDefinition` requires musical input and contains string generators,
  slide behavior and finger-lift resonance. Its external ports are just musical
  input and audio output; internal panel visibility adds no external sockets.
- `DrumKitDefinition` composes deterministic kick/snare/hat generators and an
  internal summing component. Its explicit MIDI mapping is validated at binding.
- `AmplifierDefinition`, `CabinetDefinition`, `RoomDefinition` and
  `MixerDefinition` are configurable waveform processors.

A model definition is immutable data. Factories create fresh mutable runtime
objects for **each render**, including a second render of the same session.
`CompositeAudioComponent` executes the declared internal connections against
its already constructed children; these connections also establish the signal
identities used for observations. Internal musical connections carry the
containing instrument's note events. External version-1 cables carry mono audio
only; each song part binds directly to one instrument's musical input.

The compiler resolves external cables into source indices in topological order.
It checks family/voice/kit compatibility, required ports, complete bindings,
cycles, duplicate routes, reachability, complete panel layout and memory bounds
before device execution. Multiple parts cannot share one instrument in this
profile. Independent device instances of the same model are supported. Fan-in
is allowed only on declared summing inputs.

## Musical semantics

JSON declares `format: "submediant.performance"`, `version: 1`, `sampleRate:
24000`, `durationFrames` and `parts`. A part has an ID, family (`string` or
`percussion`) and notes. Each note has an ID unique within that part,
`startFrame`, `durationFrames`, integer MIDI `pitch`, finite `velocity` in 0–1,
and `voice`. Guitar voices are `string-1` through `string-6`, corresponding to
the configured low-to-high `tuning` tuple; pitches below that open string fail.

Notes sort by start, voice and ID. Same-voice overlap fails; different voices
may overlap. `slideFrom` names the immediately preceding note on the same
voice. Its end must equal this note's start, and pitch must change. The guitar
preserves phase/envelope during that handoff, glides pitch over up to 960 frames
from the source's final bent pitch to the destination's bent pitch at the end
of that glide,
and adds a separately observed squeak. A note's `bends` are ordered
`{offsetFrames, semitones}` points, linearly interpolated on the sample clock.
The last value holds through release. `fingerLift` defaults to true. It adds a
quiet decaying tone at the string's open pitch on fretted-note release, skips
slide handoffs, and stops when the same string is played again.

Partials taper from 90% to 98% of Nyquist and are suppressed above that to avoid
folded harmonics. Guitar fundamentals reaching Nyquist fail preflight. MIDI
pitch/velocity do not carry an assumed fingering, strum model or automatic slide
inference beyond the explicitly assigned string and gestures.

## Injection

`EquipmentStudioConfig` binds concrete factories and performance services using
pyiv Config plus constructor injection. Each `session()` uses a new Config and
injector. Factories own their algorithms and receive a typed device definition
in `create()`. A factory can construct coherent internal components normally;
oscillators do not each need an injector registration.

```python
from submediant import EquipmentStudio, EquipmentStudioConfig
from submediant import EquipmentStudioDefinition, MusicalSong, PerformanceBinding
from submediant.equipment_dsp import AmplifierFactory

class MyAmpFactory(AmplifierFactory):
    implementation_id = 'my-amp-v1'  # Change when changing the algorithm.
    # Override create(definition) to return a compatible concrete processor.

class MyStudioConfig(EquipmentStudioConfig):
    def get_amp_factory_class(self):
        return MyAmpFactory

studio = EquipmentStudio(
    EquipmentStudioDefinition.load('studios/cedar-room.equipment.json'),
    MyStudioConfig,
)
session = studio.session(
    MusicalSong.load('examples/performance/slide-study.song.json'),
    PerformanceBinding.load('examples/performance/cedar.binding.json'),
)
result = session.export('build/custom.wav')
```

Hooks also cover guitar, kit, cabinet, room, mixer, routing renderer, layout,
video, board factory, encoder and session. Multiple same-model devices receive
separate instances from the same injected factory. Runtime processors receive
resolved data/collaborators, never an injector. Safe JSON selects supported
kinds/settings only; it cannot import an implementation.

## Device skin rendering

An equipment JSON object can declare `"skin": "guitar"` independently of its
studio. Programmatic definitions accept `skin=GUITAR` (from
`submediant.skin_model`). Resolution is device override, render `--skin` fallback,
then studio default. The selected root skin propagates through all internal
component panels; internal components do not become independently patchable.

`SkinDefinition.style` selects a typed rendering family. `EquipmentSkinFactory`
receives concrete painters through constructor injection and returns a bound
theme/renderer. `PerformanceBoardFactory` receives that factory; the board
orchestrates layout and observations, then delegates drawing. Board constructors
require the factory explicitly and never create injectors. Studio chrome uses
the fallback renderer; internal links use their containing device skin, external
audio links their source device skin, and musical links their target device skin.

The guitar renderer provides procedural glossy wood, binding, f-hole accents,
knobs, sliders, smoked display glass and seven-segment digits. Atomcore uses the
physical chassis/floor and analog meter treatment; LED City uses its digital
chassis/floor. Generic rounded diagram groups require the explicitly selected
`diagnostic` family. Custom typed themes can reuse a family without a name lookup.

NumericDisplay owns an immutable ranged value and control kind. Bounds,
precision, units and digit capacity live in IntegerRange/FixedRange, shared by
validation and display. RangedFixedFloat stores integer ticks; DSP explicitly
calls `as_dsp_float()` (or `as_int()` for exact integer units). Authored values
are never rounded. Equipment JSON still uses base units: `highCutHz: 4800`
becomes a 4.8 kHz readout; 4801 fails the authored 0.1 kHz resolution. Cabinet
mode frequencies are integer 20–999 Hz. Legacy Wiggle parameters stay unchanged.
Timing/counts/seeds and computed samples/coefficients keep their existing types.
Only declared adjustable parameters get knobs/faders. Ordinary numeric settings
get readouts. Sign/decimal do not count toward one-to-three digit capacity;
result-derived metric summaries are separate from parameter text. They use one
decimal for dB and three fixed decimals for peak (scientific notation for
nonzero peaks below 0.001 or at least 1000). A seven-character dB / ten-character
peak envelope is reserved before DSP; RMS uses peak-scaled arithmetic to avoid
overflow. Named scope/history/bar/readout/VU rectangles are disjoint and checked
before audio and again on direct board construction. Renderer
minimum sizes are queried during preflight, including a per-render fallback
change; overlarge widgets fail before audio. Textures are painted once per board.

EquipmentStudioConfig hooks include `get_guitar_skin_class()`,
`get_atomcore_skin_class()`, `get_led_city_skin_class()`,
`get_diagnostic_skin_class()` and `get_skin_factory_class()`. An algorithm can be
replaced through these hooks without putting executable class paths in JSON.
Skin modules import Pillow only inside painting methods. Audio and DSP are
unchanged by a device skin. The legacy Wiggle path supports its existing
Atomcore/LED City families and rejects guitar/diagnostic before playback.

## Compact and tiny component presentation

`ComponentDefinition.children_presentation=Presentation.COMPACT` applies only
to descendants. Explicit compact declarations accumulate: zero is standard,
one is compact, two or more is tiny. A standard declaration preserves inherited
presentation; it does not increment it. This differs from counting tree depth.
Compact uses labels and short seven-segment values; tiny uses ordinary text
`name: value unit`. Neither removes a declaration, signal or connection. All
measurement/painting goes through the resolved device skin.

The guitar now has six independent string composites (generator → slide →
finger lift), a string sum, neck/bridge volume/tone paths and a pickup sum.
The guitar declares compact children, and each string declares compact children:
its root readouts are compact; generator/slide/lift are tiny. Four guitar-level
knobs remain standard: `neckVolume`, `neckTone`, `bridgeVolume`, `bridgeTone`
(0–10, defaults 10/10/0/10). Tone 10 is bypass; lower tones use a causal 64-tap
filter with a declared 63-frame tail for active pickups. Its finite DC gain is
`1-(1-alpha)**64`; that small attenuation is intentional. Muted pickups do not
extend the output. Both pickup volumes at 10 add both paths
at unity without normalization. Factory ID is
`submediant.stringed-instrument-v5` and its injected string implementation;
this representation migration preserves existing PCM while updating render identities.

Compact/tiny signals display actual frame RMS percent with explicit ties-to-even
view quantization (two decimals ≤9.99, one ≤99.9, integer ≤999, `---` above).
The lossless observations remain untouched. Standard plots retain their full
scope/history/peak/dB presentation. Layout still rejects a canvas that cannot
fit every declaration; compact is never a license to hide complexity.

## Flowing text panels

Tiny leaves become rich text; a nonstandard parent with all-text children
recursively aggregates them. This is a presentation transform over the original
component tree. It preserves titles, own settings, actual readouts and every
scoped connection. Labels/titles are bold; values/units are regular.
`text_flow.py` owns typed FlowToken/FlowWord/TextFlowBlock records and pure
space-only wrapping. Whitespace is normalized; long words fail instead of
being split. Separators come from structural levels, independent of soft wraps:
leaf siblings use ` | `, parents of inline groups use a newline, and parents
of line groups use double newlines. Mixed levels use the highest child level.

The guitar's string bank explicitly declares compact children. Together with
the existing declarations, this lets its six string trees become one text
section while the four guitar knobs remain standard. `Flow:` entries preserve
internal port-to-port connections (`->` audio, `~>` notes); graphical cables
still connect the text section's boundary to pickups and the containing rig.
Pipes organize siblings and do not imply wiring.

Text fields/groups retain their original semantic IDs. Wrapped fragments are
validated instead of treating overlapping bounding rectangles as collisions.
The union of textual links and routed cables must exactly equal the original
connection set, without duplicates. The selected skin supplies TextMetrics and
paints each flow block. Video export requests exact Pillow font measurement
before DSP and reserves dynamic reading widths once. The audio-only planner
uses conservative metrics without loading Pillow; direct boards verify that
their actual fonts fit those reserved slots. macOS uses Menlo when available,
Linux uses installed DejaVu Sans Mono, and a measured Pillow fallback remains
available. Fallback bold is painted with a reserved one-pixel stroke.

## Parent-owned visibility of tiny descendants

`ComponentDefinition.descendant_visibility` owns an immutable
`DescendantVisibility(mute_tiny_from_depth=2)` policy. None is full detail;
depth two starts at grandchildren, and larger depths defer hiding. Eligibility
uses original effective TINY modes. `panel_visibility.py` derives disjoint
HiddenSubtree/HiddenConnection records from the full tree, with the first
applicable ancestor recorded as controller. It never edits the DSP graph.

The examples opt in on the guitar string bank with:

```json
"stringDetail": {"muteTinyFromDepth": 2}
```

Remove `stringDetail`, use `{}`, or set `muteTinyFromDepth` to null to restore
full detail. Any other composed parent can own the same typed policy through
its definition. All six strings retain their names, tuning and output; their
three inner components/17 fields become one explicit hidden-detail summary.
Bank-to-string and string-to-sum connections remain visible. Wiring wholly
behind the existing string interface is recorded as hidden-internal. Partial
hidden/visible sibling dependencies require a valid boundary projection and
are rejected if unsupported; hiding never creates independent sockets.

The compiler validates disjoint visible/hidden sets against every original
component, display and route, and independently derives the policy projection
rather than trusting the layout. Summaries retain component/field counts;
verification reports retain original hidden paths and controllers. Signal
capture and audio execution still include every hidden component. Tests compare
all captured arrays as well as WAV bytes. The visible text hierarchy supplies
its separators after hiding; presentation counts still come from the original
full hierarchy. Full-detail fixture tests keep the default policy off.

## Panels, signals, and identity

Every declared display gets a stable path such as
`guitar/strings/string-4/slide/squeak`.
Recursive composition prefixes child signal paths, preserving repeated names
in different component instances. Each device gets one compound panel. Every
composite puts its children in a shared rounded enclosure with white sibling
dividers. Its own controls remain outside that enclosure. Every child retains
its title, values and displays; nested composites repeat the same grouping.
Real routes crossing a divider have a directional triangle. Unconnected
neighbors have only their divider; crossing wires do not imply junctions.
Actual internal audio/musical links have directional arrows; independent
neighbors do not. Dashed blue links show musical bindings/events, solid links
show waveform flow. A routing legend identifies every exposed source/target
and gain without overlapping fan-out labels. Internal links remain inside their
parent device boundary and add no external patch sockets.

Layout validates group titles/ports, display coverage and source references,
space, containment and exact scoped connection coverage. It packs children using typed flow/column/grid policies and stacks devices
vertically, rejecting more than 256
displays or any canvas dimension over 3840. The cover has a reserved column.
A different injected layout must preserve the same declarations and flow.

Waveforms, fixed-scale RMS bars/history (-60..0 dBFS) and numerical peak/RMS
readouts use the actual recorded signals. Fades are never auto-normalized. A skin changes
appearance without changing references or omitting internals. Observations are
bytes-backed read-only arrays, separate from mutable DSP buffers. The one
performance result supplies both WAV and video. The movie uses lossless ALAC;
verification compares its whole decoded mono 24 kHz s16le stream to the WAV
without trimming or padding removal. Output length includes the
explicit authored duration plus conservative finite release/response tails
propagated along the longest master path. Serial tails add and parallel paths
take their maximum. More than 96,000 tail frames beyond the authored duration
fails preflight; no tail is silently truncated. Version 1 has no extra scheduling
latency; filter phase is part of its response. There is no general latency
compensation or external feedback engine.

`render_id` includes score, studio settings and skin, binding, model versions,
effective factory and routing-renderer implementation IDs, NumPy version and
output format. Source file locations are excluded. `wav_sha256` records the
actual output. Routed and recorded signals must remain finite. A master
exceeding magnitude 1 fails, rather than clipping; PCM conversion rounds
`master * 32767` to nearest with ties to even. `session.render(expected=(render_id, wav_sha256))` checks a pin
for that complete configuration. Different studios normally produce different
PCM. This profile does not claim bit parity across arbitrary numerical runtimes.

## Verification and migration

```sh
python -m unittest discover -s tests -v
python scripts/check_equipment_performance.py
```

The slow check renders both complete studios and writes PCM, frame-count,
proof-time, panel-coverage and render-identity evidence under
`build/equipment-verification/`. Use `--output-dir build/compound-rig-verification`
to keep a separate revision of the rendered evidence. Tests exercise nested composites, missing
panels, spectral layers/bends, same-string technique behavior, dry/wet alignment,
finite tails, actual factory overrides, read-only buffers, pinned render
identity, file aliases, encoder failure and an audio-only subprocess without
Pillow/FFmpeg.

The legacy `Studio` still performs verified Wiggle `SongData` and albums. Its
baked graph pitches are not transcribed into this new format. Existing excerpt
commands remain in that profile. Equipment-format albums, arbitrary musical
output ports, background ambience, spatial propagation, measured commercial
models and real named-studio presets are future work.

Requirements: [EQP-01 through EQP-20](../requirements/equipment-performance.md).

## One-minute demonstration

The stable `examples/performance/slide-study.song.json` path now contains
**Porchlight**, an authored 170-note, 80 BPM guitar piece: four C–G–Am–F
arpeggio cycles (48 seconds), followed by a four-bar C-blues coda with a final
Bb-to-C bend. See the example README for the form. The authored duration is
60 seconds; Cedar exports 61.117125 seconds including the natural tail.
Routine regression tests use the separate 15-second
`tests/fixtures/guitar-techniques.song.json` fixture.

Normal exports spool full-rate float64 observations to temporary disk storage.
See the storage contract below. `session.render()` remains the batch comparison
API, with its 90-million-observation-sample guard. Routine exports need no budget
flag. `check_equipment_performance.py --reuse` verifies existing masters without
encoding them again.

## Tabletop modules and string pressure

The two demo studios now select `layoutStyle: "tabletop"`. Widgets are packed
at selected-skin minima, modules use individual dimensions and deterministic
small tilts, and CaseLayers composites each whole module with the same pose
used by its cable sockets. The existing physical cable/plug painters are reused;
flattened cable curves are validated against rotated cases, socket corridors,
input cards and the reserved cover area. `compound` remains available for
full-detail inspection. New tabletop board factories use Config injection.

The guitar opts into `showComponents: false` and `stringLeds: true`: four knobs,
a small scope and six output strips remain. The compact/tiny implementation
interior is explicitly accounted for behind that surface. No hidden-count
paragraphs are painted. This is a view selection, not the future parameter
ownership/bubbling model. Each strip measures its own real string output with
fixed -60..0 dBFS RMS scaling. It includes audible squeaks and residual vibration.

Pitch bends are still musical JSON `bends` arrays containing `offsetFrames` and
`semitones`; no phrase/bend shape is selected by song name. The optional
instrument pressure articulation adds a separate cent offset to those pitches.
The demo settings are `pressureCents: 6`, `pressureSettleMs: 35`, and
`pressureLiftMs: 25`. A half-cosine settles from flat to tune, with a matching
dip before finger lift. Their bounded union handles short notes. Open strings
skip pressure, and legato slide handoffs skip contact reattack/release dips.
Set pressure depth to zero to disable it. The current shared instrument/string implementations are v5; the pressure curve remains unchanged.

## Block DSP and disk-backed captures

Normal `session.export(...)` and equipment CLI exports use offline node-major
block processing. Composite and external routing keep their existing dependency
and summation order. Each leaf inherits `AudioComponent`, declares per-input
`InputHistory` (zero by default), and emits bounded `DeviceAudio` blocks. State
persists across its blocks and is cleared when the iterator completes or closes.
Sources generate current spans; phase, excitation age and note-local RNG state
cross block boundaries without retaining a whole-note waveform. Terminal phase
uses a bounded pairwise reduction matching the independent NumPy oracle order
([algorithm reference](https://github.com/numpy/numpy/blob/v2.3.5/numpy/_core/src/umath/loops_utils.h.src)).

`SampleHistory` leases expose checked absolute intervals over the existing spool.
They reject undeclared lookback, accidental lookahead, stale windows and released
buffers. Known pre-start and end-of-source ranges are zero-padded. A read is at
most twice the configured block size; larger histories use tiles. Long finite
filters use bounded tap partitions, and support checks preserve exact causal
silence without thresholding quiet audio. This is not live time-major scheduling:
upstream recordings remain on disk for later consumers and video. Leases do not
create another recording or propagate a parent's retention into every child.

`BlockOptions` defaults to 2048 frames and comes from
`EquipmentStudioConfig.get_block_options()`. `SpoolOptions` defaults to one
million float64 samples (8 MB), with a maximum of 30 million. Disk extents are at
most one million samples. Both route staging and simultaneous output staging
share that cache allowance; small incoming windows are coalesced before writes.
All cached and pending pages occupy one fixed NumPy arena. A contiguous-span
allocator coalesces released spans and evicts unpinned completed pages before
reusing them. Pending-page ownership transfers its completed prefix and frees
its unused tail exactly once. Public observations remain independent immutable
copies, so arena reuse cannot mutate a caller's old samples. Reserving staging
may spill cached input pages; offline latency is an accepted tradeoff.
Block, read and extent sizes remain independent. The obsolete whole-leaf
workspace option has been removed. Custom leaves must explicitly supply block
behavior if they override whole-array processing; custom composites must supply
a compatible `spool_plan`. All effective instances are checked before DSP starts.

The cache ceiling is not a process-RSS ceiling: block scratch, active impulse
kernels, event/extent metadata, Python and optional video/encoder memory remain
separate. Modal kernels are constructed only for the currently executing leaf
and released with its state. The score has a 240-second validation bound, with at most four further seconds
of processing tail. Metadata permits 8192 total note/strike/control events while
retaining 4096 per part. These admission bounds do not size sample allocations;
the shared spool cache and block scratch remain independently bounded.
The independent `session.render()` whole-array path retains its explicit
allocation guard and serves as the frozen oracle.

A successful export owns its private files. Use a context manager:

```python
with studio.session(song, binding).export("build/song.wav") as result:
    samples = result.signals[signal_ref].read_slice(0, 2400)
    print(result.wav_sha256)
```

Observers get immutable slice copies, and implicit `np.asarray(reader)` fails.
Video/history read windows; WAV quantization writes sequentially with the same
header and ties-to-even s16 conversion. Explicit `.wav`/`.pcm.tobytes()` load only
the final encoded audio. Exceptions and cancellation release processing leases,
staging and temporary storage; the CLI closes results automatically. Audio-only
export imports neither Pillow nor FFmpeg. Stores remain single-threaded.

### Refactor acceptance

Before changing execution, the new edge tests found one existing room-reflection
bug: a render shorter than its delay could produce a negative slice length. It
was corrected independently; **231 tests passed before the refactor**. Frozen
short-fixture WAV/per-signal hashes live in
`tests/fixtures/audio-history-baseline.json` and
`tests/fixtures/percussion-history-baseline.json`; they remain assertions on the
unchanged whole-array oracle. Raw float-byte hashes are scoped to the original
NumPy/CPU environment; fixed boundary probes and exact WAV pins remain
unconditional for portable checks. The same delay/nested-graph/percussion boundary
assertions now run on the block path, including blocks of one sample.

Run these from the checkout with FFmpeg on PATH:

```sh
python -m unittest discover -s tests -v
python scripts/check_audio_blocks.py
python scripts/check_performance_spool.py
python scripts/check_session_ensemble.py --output-dir build/ensemble-block-verification
```

The block acceptance script compares 127-, 2048- and 4093-frame blocks in both
short studios. It requires exact PCM/WAV and reports every signal's maximum
absolute difference; numerical comparisons have zero relative tolerance and at
most 2e-12 absolute tolerance. The full-minute script compares all signals and
measures independent-process peaks without claiming intermediate arrays remain
bit-identical after FFT regrouping. The block renderer is explicitly versioned
`submediant.equipment-block-pcm-v3`. Original imported Wiggle single/album pins
remain a separate compatibility check. All media, profiling captures and generated reports belong
under ignored build directories.

In the pre-acoustic-model buffer-refactor acceptance (explicit Rock v1),
the measured macOS 80-second ensemble preserved WAV SHA-256
`1497063035cd50773f7b64bb54762fd64e07091ca71b62b7d6e4b5460aa263bb`.
Whole-leaf export peaked at 595.2 MiB; block processing at the same 240 MB cache
peaked at 404.6 MiB. With the fixed 8 MB arena, it peaked at 75.0 MiB (about
15 seconds to render). The full-minute Cedar/Neon fixtures retained their pinned
WAVs and all 53 observations within 1.7e-16 absolute error; their block process
peaks were 81.0/85.6 MiB versus 1283.1/1283.0 MiB for the whole-array oracle.
These are observed process peaks, not ceilings for every supported graph.
Use the spool check's `--short` option in another output directory for a
same-cache/block short-versus-long measurement. Detailed stage/allocator
profiles and review resolutions remain ignored build evidence.

## String models and instrument families

`StringVoicing` owns validated synthesis parameters, and each immutable
`GuitarStringDefinition` pairs that voicing with one open pitch. Instruments own
a tuple of complete strings; tuning derives from them. Optional 4x overtone and
1/4x subharmonic levels use zero to disable waveform work. All audio is synthesized
procedurally; there are no recorded guitar samples to provide.

`StringedInstrumentDefinition` is abstract. `ElectricGuitarDefinition` and
`BassDefinition` remain abstract musical roles. `CedarBassDefinition` and
`SolidWoodBassDefinition` are abstract bass families. Concrete
`FourStringCedarBassDefinition` / `FourStringSolidWoodBassDefinition` declare four
strings, while `SixStringCedarElectricDefinition` /
`SixStringSimpleElectricDefinition` declare six. A bass family can also underpin
a concrete five-string definition; open MIDI 23 B is supported. Studio JSON
kinds are `cedar-bass`, `solid-wood-bass`, `cedar-electric-guitar` and
`simple-electric-guitar`. A kind selects a supported model, never Python imports.

Cedar defaults enable richer 4x/1/4x layers; simple bass/electric defaults share
less brightness, stronger harmonic damping, nine-cent pressure response and
higher lift-resonance level. The simple models also use a darker pickup tone.
These are authored family choices. They can be overridden in complete string
records and do not assert that material alone determines a real instrument's
sound. The two bass models have one actual pickup path, volume/tone controls,
and reject bridge settings that would otherwise be invisible.

Runtime classes are shallow: abstract `GuitarString`, shared
`SynthesizedGuitarString`, and one instrument assembler. The Config hook
`get_guitar_string_factory_class()` selects `GuitarStringFactory`; its identity
joins the instrument factory identity in the performance pin. Internal components
still use ordinary constructors. Direct factory clients now pass the explicit
collaborator: `GuitarFactory(GuitarStringFactory())`.

The public legacy `GuitarDefinition` constructor/flat `kind: guitar` loader is
an adapter into complete six-string definitions. Compatibility properties read
that data. `dataclasses.replace(old_guitar, level=...)` rewrites the owned voicing;
there is no separate flat DSP parameter store. If the reconstruction constructor
receives existing uniform strings plus flat keyword overrides, the flat keywords
explicitly rewrite those strings; this is the documented `replace` behavior.
The adapter preserves constructor/JSON behavior, not the former `asdict()` shape.
Custom heterogeneous per-string
settings use the new concrete definitions. Exact full-minute hashes and all 53
signals remain unchanged for Cedar/Neon; render identities change to reflect
the representation and effective factory hierarchy.

New string records use `id`, `openPitch`, and optional `voicing` with the domain's
snake_case parameter names, for example:

```json
{"id":"string-1","openPitch":28,"voicing":{"fourth_harmonic_level":0.045,"quarter_frequency_level":0.02,"pressure_depth_cents":6}}
```

Omitted voicing fields inherit the selected model's immutable family template;
the resulting runtime definition is complete. Unknown/excess fields and precision
fail validation. MIDI value validity does not bypass the existing fundamental/
bend Nyquist checks and upper-partial taper. See `tests/test_guitar_families.py` and the distributable
`examples/performance/string-families/` study for usage and acceptance.

## Parent ownership, hardware families and the rock ensemble

The normal planner injects `ParameterResolver`, resolves direct-child published
slots, rebuilds immutable effective definitions and stores `effective_studio` in
the plan. Existing factories receive those effective definitions; the render identity
also includes the effective execution plan, not just authored configuration. Panel controls
come from the same ranged values. Bindings retain origins, owner, alias and
provenance; hidden bindings remove the child's control and publish no alias.
Unbound parameters stay visible. Higher parents can override exposed aliases;
fan-out requires identical specifications and defaults. The explicit no-binding
flat-guitar visual adapter remains for compatibility.

Studio device JSON can declare `parameterBindings`, for example:

```json
{"child":"strings","parameter":"s1-pressure","value":9,"exposeAs":{"id":"pressure","label":"Finger pressure"}}
```

Omitting `exposeAs` hides the bound parameter. Modern guitar constructors explicitly
bind their internal settings when their parent selects `showComponents: false`.
`powerDisplays` independently selects actual signals:

```json
{"id":"first-string","label":"String 1","path":["guitar","strings","string-1"],"port":"out","kind":"led-strip"}
```

An empty power list hides all signal displays. Controls and signal projections
change appearance, not audio; collapsed children must be genuinely empty after
ownership resolution. Complete metadata and visible widgets have separate limits.

Device/family/render/studio skin precedence is shared by preflight and painting.
`amp` paints matte black, knurled knobs, seven-segment values, scope and real VU;
`mixer` shares black hardware with vertical channel faders/meters and white
separators. `drum-machine` has activity pads, and `bass` is the shared glossy white
resin finish. Cedar families use glossy wood. Numeric values still use the ranged
parameter specifications, not strings parsed by a painter. The drum and mixer
surfaces are authored hardware styles, not replicas of a measured commercial unit.

`guitar-amp` and `bass-amp` inherit one amp skin/processor, with fixed cuts of
70/4800 Hz and 30/3200 Hz. Those cuts are hidden parent bindings, not omitted DSP
settings. The generic `amp` remains configurable. `channel-mixer` owns independent
channel dB input gain/calibration/gain/three-band EQ, actual channel outputs and master. All-zero EQ
is bypass; active finite EQ contributes 127 tail frames. The ensemble parent
binds its flat EQs to zero and hides those controls, retaining trim/faders/meters.
Tabletop `layoutWidth` is optional validated studio geometry. Tall-module escape
rays clear the rotated padded bounds; multiple musical cards have real plug/cable
gutters and wrap into extra header rows when needed.

### Percussion events and pieces

`RockDrumKitDefinition` defaults to model version 2: immutable acoustic profiles
and ranged controls owned by abstract drum, snare, cymbal and hi-hat families.
The [Dot study](../inspiration/drum-synthesis-study/) supplies coherent models:
balanced open/closed band-probe hats; dense modal/FFT-noise crash and ride;
energy-calibrated high/low toms; learned kick; separate snare accent/ghost voices.
The floor tom transposes the low-tom fit by .625; alternate strike zones are
authored voicings, not independent measured fits. No source recording is used
by production DSP. Packaged coefficient data retains the original full precision
and source SHA-256s, with no runtime import from the research directory.

`AcousticPiece` owns an `AcousticProfile` and `AcousticControls`. `DrumDefinition`,
`SnareDefinition`, `CymbalDefinition` and `HiHatDefinition` constrain profile and
control compatibility. `HiHatAssembly` describes two plates but the fitted
response observes contact, resonance and wash—not fabricated individual plate
waveforms. Snare head, wire and contact contributions remain distinct before sum.
A kit's optional serialized `pieces` inventory declares ID, label, role, validated
profile ID, level, polyphony and role-compatible ranged `controls`. Parent binding
can surface or hide those actual controls through the usual projection.

`PercussionConfig` owns preparation options and constructor-injects the acoustic
compiler, voice factory and kit factory. `EquipmentStudioConfig` inherits it.
Effective identities include all three algorithms and SciPy version. Natural-hit
calibration is sequential, independent of future choke, and bounded before
allocation (default 32 MiB scratch; conservative 64 float arrays/frame for membrane
calibration, 32 for other models). Generated contributions are immediately written
in checked batches to private files; overlapping voices retain disk metadata and
read only the current block. FFT excitation is a declared fixed-hit preparation
exception, not whole-song streaming scratch. Source profiles cap preparations
at 120000 frames; compiler options can impose stricter bounds. Cleanup includes
cancellation and failure. The shared signal cache is a separate 8 MB arena;
neither allowance is a total-process memory ceiling.

Explicit `modelVersion: "1"` selects the former Rock adapter. Omitted version
selects v2. Pocket's original procedural path is unchanged. Legacy waveform pins
remain frozen; v2 is intentionally a different sound.

Percussion parts use `events` instead of gated notes:

```json
{"type":"hat","id":"open","frame":0,"piece":"hi-hat","state":"open"}
{"type":"cymbal","id":"hit","frame":0,"piece":"hi-hat","velocity":0.6,"zone":"bow"}
{"type":"hat","id":"close","frame":6000,"piece":"hi-hat","state":"closed"}
```

Drum strikes use `type: drum`; cymbal `zone` is bell/bow/edge. Chokes use
`type: choke`, ID/frame/piece. Controls precede same-frame strikes; remaining
ordering is authored and stable. Rings overlap naturally. Hat closure/chokes
use a 120-frame (5 ms) default release, affect existing rings only, and never
change earlier samples. Preflight polyphony uses the same duration policy as
DSP. The kit exports each named piece after kit level. A private output-bank
fan-out binding keeps all piece branches and the summed branch tied to the same
kit-level parameter. `out` preserves raw-piece summation followed by kit gain;
summing the individual float outputs may differ only at rounding precision.
The ensemble routes only individual dry outputs, with one console strip per
piece. Lead gain remains .52; kick/toms/snare retain 6 dB input gain and 1.25–1.3
faders. The former quiet-cymbal compensation is removed: v2 hats/crash/ride use
0 dB input and unity faders. Channel meters are post-fader. Pocket retains
original 60/180/6000 Hz tuning, durations, noise/RNG and exact WAV.

### After the Count-in

The current arrangement now uses microphones and a stereo console; see
[recording studios](recording-studios.md). The per-drum mono routing and numerical
evidence described below are retained in `studios/session-ensemble-mono.equipment.json`.
The numerical report below describes an older snapshot; the recording guide also
records a separate exact comparison with the current pre-change HEAD baseline.

The checked-in `examples/performance/session-ensemble.song.json` is 32 bars at
96 BPM: one-bar drum-fill intro, 22 bars of guitar/bass harmony and rock time,
an eight-bar bass feature from 32.5–52.5 seconds with the lead resting and
restrained one-chord-per-bar accompaniment,
and a closing fill. C–G–Am–F supplies the main form, with G–C cadence, lead
ornaments/bends and a blues ending. Bass uses chord anchors and chromatic approach
notes. The rhythm part's `strums` explicitly author up/down direction, string
pitches, velocity and spread; the boundary expands those into validated note
onsets. There is no random/song-name behavior in DSP.

```sh
python -m submediant audio examples/performance/session-ensemble.song.json build/session-ensemble-mono/session.wav --studio studios/session-ensemble-mono.equipment.json --binding examples/performance/session-ensemble.binding.json --video build/session-ensemble-mono/session.mp4 --fps 12
python scripts/check_session_ensemble_mono.py --reuse
```

The authored music is 80 seconds; declared finite tails produce 2,014,100 mono
24 kHz samples (83.920833 seconds) and 1008 frames at 12 fps. Verification records
211 actual signal digests, sample-exact decoded ALAC, intro/stem checks, selected
proof timestamps and a playable AAC-LC derivative. The WAV is spooled from the
same execution used by video. `--reuse` validates existing masters while exporting
one independent normal audio reference. Run the full unittest suite with FFmpeg
on PATH. macOS/Linux installation is documented in
[the production setup](../production/full-song-video.md). Media and verification
reports stay under ignored build paths.

For the fitted 16-second hi-hat/snare study, see [jazz percussion fitting](jazz-percussion-fitting.md).

### Acoustic-model acceptance (Rock v2)

The default kit now intentionally differs from the v1 waveform. Its hi-hat
uses the accepted jazz-fit controls: brightness 11.8 dB, damping 0.1/s and noise
gain .84. The snare retains its original Dot-informed Rock controls. The complete
ensemble WAV SHA-256 is
`5361b52192a6ebbfdd0ef42761b3e759cb66f59e593fc68e2e3d216d360b3e6c`.
The normal CLI export produced 2,014,100 samples, 1008 frames at 12 fps, and 211
actual observations. Every decoded ALAC sample matches the WAV. AAC playback
is finite and unclipped (peak 0.282). Proof frames cover the intro, bass feature,
lead reentry, ending and final tail; the title fallback remains in the jewel case.
The longer cymbal profiles intentionally extend the export from 82.52 to 83.92
seconds. The former quiet-hat/crash/ride console boosts are removed.

Fresh processes rendering the same fitted two-piece jazz studio for 8/80 authored
seconds peaked at 118.9/128.0 MiB on macOS (NumPy 2.5.5, SciPy 1.18.1). Each uses
one fixed 8 MB signal arena and a separately preflighted 32 MiB maximum natural-hit
scratch allowance; the latter is not retained per active voice. The long run
has 440 event records versus 44 and retains preparations on disk. These are
observed process peaks, including interpreter/libraries and metadata, not total
memory ceilings. Six overlapping long-crash preparations also pass a 32 MiB
traced-allocation regression with disk-owned hit contributions.

Pocket and explicit Rock-v1 characterizations retain their original waveform
pins. Both original single WAV pins and all 11 imported album tracks pass.
See the [review record](../inspiration/jazz-percussion-fit/review.md) for independent
findings and resolution. Generated verification/media remains under build.

The accepted-hi-hat ensemble rerender preserves the other seven drum stems
exactly and the same runtime; all 272 regression tests pass. Verification and
playback outputs are in `build/dot-kit/accepted-jazz-hat/`.

For long dense scores, acoustic percussion resolves immutable matching-hit,
profile and choke/hat spans once per component state. Playback still prepares
bounded waveform data only when a planned hit intersects the current block.
The legacy cymbal span cache likewise uses an explicit presence check rather
than an eagerly evaluated `setdefault` default. Event order and full control
context remain unchanged. Frozen pre-optimization float64 fixtures cover open/
closed hats, later chokes, simultaneous/unrelated events and odd block sizes;
planning-call tests ensure later blocks do not re-resolve whole event histories.

### Distinct tabletop patch cables

`PatchSocket` is presentation metadata keyed by logical connection identity and
`ConnectionEnd`; it does not create audio ports. `PanelLayout.connection_port()`
resolves these allocated terminals through the module pose, while `endpoint_port()`
retains canonical logical-port geometry. Shared sums occur inside the illustrated
device rather than at a shared external jack. Unconnected visible ports retain
reserved sockets. Skins paint the same allocated socket and plug geometry.

`EquipmentStudioConfig.get_cable_policy()` supplies immutable `CablePolicy` to
`PerformanceLayout`. The illustrative inventory starts at 1/2/3/5/10 m, then uses
5m increments; one metre is 100 scene pixels. This is not a physical equipment
scale. Wires route independently around component footprints. Bézier corners use
the original loose curvature, with tighter candidates only where clearance needs
it. Cable crossings and overlaps are allowed; deterministic semantic-ID colors
with collision handling make wires traceable. Source and target sockets remain
separate even when they map to the same logical input or output.

Excess stock length forms tangent-aligned oval coils on free feeder portions.
The preferred radius is 24px; subsequent turns grow by 22% rather than tracing the
same circle invisibly. The fitter constructs a fixed unit-oval polygon, measures the fixed feeders,
then solves radius linearly and verifies the final painted centerline within 0.3px. Bounded alternatives vary turns, side, position, curvature and route. Each
candidate is checked against all rotated component footprints with 12px clearance
for jacket, outline and shadow. Incident panels allow only narrow plug corridors.
No cable is merely hidden beneath a panel. There is no permanent slack strip.

Module gaps are 75px and the left margin is 86px, approximately one-third of the
former 224/256px lane layout. Header/cover space, controls and 24px socket spacing
are preserved; the right margin and routing legend are tighter too. Measured
rotated module bounds use the same bottom-left packing service as hardware
widgets, so small modules fill space beneath shorter neighbors instead of
forcing a new shelf row. Musical-card routing envelopes retain curve clearance.
Fitted paths are resampled by subdividing each original segment to at most 4px;
every original vertex is preserved so dashed musical wires remain continuous
without changing curve shape or length. Immutable
geometry has a four-entry cache keyed by layout, policy and algorithm version.
Video metadata identifies the actual geometry; audio identities/pins remain unchanged.

Long feeder spans have up to 6px of gentle drape, using two cubic Béziers with
matching midpoint derivatives and endpoint tangents. Canonical bend direction is
unchanged by reversing traversal. Each coil insertion is an explicit split whose
feeders meet with the original segment tangent, including off-center placement.
The default oval aspect is 0.9 with small bounded variation between turns. The
solver reuses the exact same unit polygon for scaling and length measurement.
If a shaped feeder is obstructed, the fitter tries the other bend direction,
half drape and zero drape at the same stock length before trying a longer cable.
All reshaped and subdivided geometry is checked again; legacy physical primitives
and accepted audio remain unchanged.

Coil radius bounds apply separately: the minimum limits the innermost major
radius, while the maximum limits the outermost major radius. Oval aspect controls
the minor axis. The finite catalogue search includes feeder drape in every length
calculation, rather than using a circle-only early cutoff.

### Hanging terminal bends and schematic music links

`patch_cable_geometry.terminal_turn` constructs each audio terminal from its
jack outward: an axial strain-relief lead, a true quarter circle and a protected
tangent continuation. Default radius is 14px with smaller 10/8px candidates;
continuation is 8px. CablePolicy owns both values. Destination geometry is reversed
when assembled. Terminals prefer the adjoining span when the other endpoint lies clearly above
the default perpendicular; same-height horizontal jacks default downward and
vertical normals default laterally right. Alternative orientations are tried on
clearance failure. This is endpoint-aware routing, not a gravity simulation.
Body routing reserves 16px of nonreversing approach, and uses a short
4px Bézier guide after the protected continuation.

The fitter receives immutable source/destination terminal paths, subtracts their
measured lengths when solving the body budget, and validates the final combined
path. It cannot reshape those terminal pieces. Schematic musical/performance
connections bypass this physical fitter: they remain orthogonal, have no coil
or nominal length, and use accumulated-distance dashes with a final solid tail.
The legend omits physical length labels for those schematic links.
