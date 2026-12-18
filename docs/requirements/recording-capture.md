# Microphone capture and stereo equipment consoles

## Scope and ownership

This increment adds authored direct-path microphone capture, a stereo console and
component diagrams to equipment studios. The opt-in version-2 recording definition
owns room membership and acoustic arrivals; microphones own polar and response
parameters; the console owns engineering settings. Existing version-1 mono studios
and Wiggle playback keep their semantics and pins. The sample clock remains 24 kHz.
Native 48 kHz qualification, durable reopened recordings, general room simulation, positioned treatment props and the static room
illustration remain later work. REC-08–10 add a bounded geometric early-reflection
extension without changing the original direct-capture profile.

## Requirements

### REC-01: Immutable capture and complete routing

Recording definitions, emitters, microphone arrivals and channel settings MUST be
typed immutable data, including nested collections. Each emitter MUST name a real
mono output and one room. Each microphone MUST declare exactly one arrival for
every emitter in its room and none from another room. Missing/duplicate emitters,
unresolved endpoints, invalid master outputs, cycles and disconnected devices MUST
fail before DSP. Capture MUST NOT emit from microphones or consoles. Acoustic
arrivals and electrical routes MUST be separate authored concepts; execution and
visualization MUST use the same derived, validated effective graph.

### REC-02: Direct-path propagation

Each arrival MUST own distance in metres and incidence angle in degrees relative
to the microphone's forward axis: 0 is front, ±90 is side, ±180 is rear. This first
profile supports 0.01–9.99 m and integral angles in [-180,180]. Propagation MUST use
distance / 343 metres per second on the common clock, with linear fractional-sample
delay for microphone model version 1. REC-11 specifies explicit model version 2. Waveform amplitude MUST scale as 1 / max(distance, 0.25 m), relative to 1 m,
multiplied by the signed polar response. The gain bound MUST NOT clamp travel time.
Every microphone MUST remain mono. Whole-kit aggregate capture MUST be labeled as
one emitter, without claiming per-drum geometric placement.

### REC-03: Signed microphone patterns and response

Microphones MUST support ideal omni, subcardioid, cardioid, supercardioid,
hypercardioid and figure-eight patterns using a + (1-a) cos(angle), with a equal
to 1, 0.7, 0.5, 0.37, 0.25 and 0 respectively. Rear-lobe polarity MUST remain
signed. Source arrivals MUST be delayed and weighted before summation; the summed
pressure MUST feed the common sensitivity and finite high/low response filters.
Cutoffs and declared filter support MUST determine finite tails. A zero cutoff
MUST bypass that filter. These are ideal first-order approximations, not measured
commercial microphone replicas or frequency-dependent polar models.

Coefficient source: [DPA first-order patterns](https://www.dpamicrophones.com/dictionary/0-9/1st-order-pattern/).

### REC-04: Stereo console and output

Console strips MUST accept mono input, apply input gain, trim, EQ and fader before
independent L/R gains, then accumulate separate left/right master buses. Meter
pairs MUST observe the actual post-gain signals on one fixed scale. Displaying
the same mono observation twice MUST NOT substitute for stereo metering. The
current console MAY accept an explicitly authored electrical direct-input route.
It MUST NOT automatically infer an instrument bypass around microphone capture.

Batch stereo PCM MUST have shape (frames, 2), with left then right interleaving.
Disk-backed output MUST preserve that order and bounded window processing. Frame
counts MUST remain time frames across both channels. WAV and lossless video MUST
carry both channels from one execution; each channel MUST pass finite/headroom
checks before final integer quantization. Unsupported master selections MUST fail
before DSP. Existing mono outputs MUST retain their original one-dimensional API.

### REC-05: Observable component connections

Microphones MUST retain standard nested component contracts and actual observations.
Their default surface MUST use the checked exposed-interface projection with one
actual mono output display and readable plain-text arrival summaries instead of
individual arrival/capsule scopes. Source endpoints, distance/incidence, response
settings and processing latency MUST derive from the effective microphone model.
Geometric summaries MUST label the direct path separately from reflected-path
counts and identify rounded values. Hidden implementation panels/routes MUST
remain completely accounted for without changing capture or observation identities.
Every declared acoustic arrival MUST appear exactly once as a dotted connection,
with distance/angle labeling traceable to the DSP arrival, in the routing legend
and microphone arrival summary. Acoustic links MUST be distinct from musical dashed
links and electrical cables; they MUST have no physical cable length, coils or
electrical plugs. Compact component positions MUST NOT change acoustic values or
audio. Stereo strips and master MUST expose paired actual L/R meters and independent
L/R level controls. Input strips MUST appear side by side in authored channel
order, with the master controls beside them to minimize vertical space. Required
widgets MUST retain readable measured sizes; layouts that exceed canvas bounds
MUST fail explicitly rather than shrink or silently wrap channels. Physical room
illustration is not required by this increment.

### REC-06: Runtime, identities and failure behavior

Microphone and stereo-console factories MUST use typed constructor injection and
Config hooks. Runtime instances MUST be fresh per render and retain only bounded
block history/state. All new acoustic parameters, output-channel mapping and
effective implementation identities MUST participate in render identity. Changing
the console MUST NOT change upstream DSP signals. Existing staged publication,
input/output alias protection, failed-export cleanup and observation lifetime
contracts MUST also apply to stereo. Temporary spools MUST NOT be advertised as
durable recordings after result closure.

### REC-07: Rock ensemble acceptance

The current 80-second rock recording MUST preserve the authored score and use one
dedicated microphone for the aggregate drum kit, plus microphone captures of the
three authored amplifier/speaker emitters. Each of the four shared-room microphones
MUST capture all four emitters. Four microphone outputs MUST feed four stereo
console strips; individual drum dry outputs MUST NOT also feed that console.
Internal drum observations MUST remain available. The historical mono arrangement
MUST remain separately executable with its per-drum console routing.

## Acceptance anchors

- `tests/test_microphone_capture.py`: independent signed polar/impulse/filter checks.
  Polar tolerance is 2e-16 absolute; impulse tolerance is 1e-17 absolute. Linear
  interpolation is the legacy model-1 approximation; model 2 follows REC-11.
- `tests/test_recording_stereo.py`: room membership, effective graph, mono/stereo
  shape/order, actual observations, repeated sessions, DI, aliases and failures.
  Block comparisons use zero relative and at most 2e-12 absolute float error;
  quantized batch/spool WAVs remain exact across tested block sizes.
- `tests/test_session_ensemble.py`: preserved mono fixture and the new four-strip,
  one-kit-mic recording structure.
- `scripts/check_recording_ensemble.py`: full stereo ensemble, decoded ALAC equality,
  exact frame count, synchronized proof frames and non-silent AAC derivative.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
Guide: [recording studios](../architecture/recording-studios.md).

## Geometric early-capture extension

### REC-08: Explicit geometric re-recording

The room compiler MUST accept an immutable single-room direct-capture template
and a complete typed source/microphone arrangement. It MUST replace authored
capture distances/angles, preserve source equipment and electrical endpoints,
and reject missing, duplicate, outside-room, coincident or incompatible placements.
The compiled runtime MUST own full-precision resolved paths and compiler/scene
provenance; rendering MUST NOT reconstruct a second geometric authority. Version-2
capture remains unchanged; version 3 MAY contain the new room-microphone devices.
Room propagation MUST remain independent of console output channel count.

### REC-09: Bounded specular early reflections

This extension MUST support shoebox image-source orders zero through three with
at most 63 paths per emitter/microphone, including exactly one direct path first.
The six boundaries MUST have independently validated effective broadband energy
absorption in [0,1]. Each reflected path MUST apply its own incidence/polar gain,
full-precision distance, fractional delay and the product of sqrt(1-alpha) per
boundary hit. This is a nontransmitting boundary approximation. Direct paths MUST
remain unchanged when only absorption changes. No path may exceed one second of
travel; unsupported budgets and complete composed tails beyond the existing
four-second processing allowance MUST fail before audio execution. Fractional-delay
support and capsule-filter support MUST both count toward the declared tail.

The execution MUST use bounded histories and injected compiler/runtime factories.
Compiled values and effective implementations MUST participate in identities.
The component view MUST retain one dotted relation per emitter/microphone, label
the direct distance/angle and reflection count, and expose actual captured signals.
Display rounding MUST NOT change path precision or audio.

### REC-10: Honest room comparisons

Rickshaw Stop and Abbey Road Studio Two presets MUST distinguish sourced geometry,
recollections and authored interior/treatment values. Treat both presets as room
approximations. Version 1 scenes model broadband early reflections only. Describe
source height as elevation unless the scene includes a reflecting platform. Use the
authored performance-room interior for Rickshaw Stop.

The comparison MUST freeze score, source execution, microphone profiles and console
settings, verify identical emitter PCM and direct paths for the common arrangement,
and retain unnormalized masters. Listening derivatives MAY use documented constant
per-clip gain. Path-gain energy statistics MUST NOT be called measured reverberant
energy or decay time. The report MUST include provenance and complete output tails.

Acceptance: `tests/test_room_capture.py` covers analytic images, absorption limits,
direct-profile parity, signed pickup, strict interchange, identities, geometry and
block/spool equality (2e-12 absolute float tolerance; exact quantized test WAVs).
`scripts/check_room_comparison.py` checks full-score A/B source invariance,
serialized capture replay, headroom, component frames and output provenance.
Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).

### REC-11: Qualified bandlimited propagation

Microphone `modelVersion: "2"` MUST select a separately identified bandlimited
propagation factory. Version 1 and omitted versions MUST retain their original
linear interpolation, serialized identity shape, finite tails and PCM. Constructors
remain version 1 unless explicitly selected. Current authored rock microphones
MUST select version 2. The studio JSON format version is independent of microphone
model version.

Model 2 MUST use 65-tap Kaiser-windowed sinc interpolation (beta 8.6), with each
fractional kernel normalized at DC before applying path distance, signed polar
and boundary gains. A combined multipath response MUST NOT be renormalized. At
24 kHz, magnitude error MUST remain below 0.01 dB and phase error below 0.001 rad
through 11 kHz relative to physical travel delay plus 32 samples of algorithmic
latency. The 11–12 kHz guard region and Nyquist MUST NOT be described as transparent.
This fixed profile MUST have explicit numeric qualification and an independent
sample-domain oracle, including signed and nearly cancelling paths.

The shared 32-sample processing latency MUST apply exactly once per path, including
integer delays, and MUST NOT change the physical distance. Finite support MUST end
no later than floor(travel delay) + 64, plus the capsule-filter support. Integer
paths MAY use an exact central impulse while retaining that conservative extent.
The FIR is causal but has sidelobes before its delayed principal arrival; removing
the common latency is not a promise of no pre-ringing. Mixed algorithmic microphone
latencies and direct electrical console feeds beside model-2 microphones MUST fail
until explicit alignment is implemented. Preserve real acoustic timing differences.

New durable packages MUST retain versioned per-track timing as a hashed frozen
`capture-timing` input snapshot. The package mix path MUST validate that every
track agrees with its microphone model and shares a common algorithmic latency;
it MUST preserve that common latency on the stored frame-zero timeline. Legacy
version-1 packages MAY omit the snapshot. Existing package inputs MUST NOT be
rewritten during this migration.

Per-source IR preparation MUST be bounded to 63 paths, 65 coefficients per path
and at most 24,065 float64 IR samples (one-second travel plus FIR support). Device
count/routing limits MUST bound aggregate storage, and block history/convolution
scratch MUST remain bounded. Versions, actual selected factories and timing inputs
MUST participate in capture/render identities. New renders MUST use new packages;
old artifacts remain byte-verifiable even when their recorded runtime is unavailable.

Acceptance: `tests/test_bandlimited_capture.py` covers dense magnitude/phase sweeps,
integer/near-integer/half-sample delay, Nyquist behavior, independent impulse/path
summation, timing rejection/metadata consumption, awkward block parity and actual
factory substitution. `tests/fixtures/acoustic-delay-v1.json` pins legacy definitions,
components, tails and float output to commit 8103272. Existing room, capture,
production-package and legacy mono/Wiggle tests remain regression anchors.

### REC-12: Compact stereo level observation and numeric controls

Stereo consoles MUST use a split L/R level widget with the same measured width
as one mono vertical LED meter. One widget MUST retain two distinct typed signal
references in L/R order, sample both over one aligned time window and use one
fixed shared scale; independent channel normalization is forbidden. Missing or
incompatible observations MUST fail before DSP. Both references MUST survive
parent selection, JSON decoding and supported compound, tabletop, compact and tiny
presentations. Text aggregation MUST represent both channel values explicitly.
Existing single-signal widget canonical representations MUST remain unchanged.

Mixer-style controls MUST retain their existing at-most-three-digit values,
including signs, decimal points and meaningful units. Geometry MUST use the full
formatted value and wrapped label, without truncating precision or clipping text.
The console MUST arrange each strip's sliders abreast at their measured readable
sizes. Readable width and canvas-overflow checks remain authoritative.


### REC-13: Static physical room schematic

An optional overhead schematic MUST derive positions, microphone front directions,
heights and all six effective boundary labels from the authored room scene used
for the compiled recording. It MUST verify that the supplied scene and compiler
reproduce that complete recording definition before painting. It MUST execute no
DSP. Panel layout coordinates MUST NOT determine physical geometry. Vertical
microphone axes MUST be explicitly marked rather than assigned a false azimuth.

The PNG MUST embed scene, compiled capture, compiler, renderer and view-option
identities, represented source endpoints/microphone IDs and approximation provenance.
View options MUST NOT enter audio identity. Output MUST publish atomically and
reject aliases of supplied protected inputs. Unsupported canvas overflow MUST fail
rather than clip labels. Generic emission markers MUST NOT imply modeled cabinets,
stands, stage decks, balconies or positioned treatment absent from the scene.

Acceptance: `tests/test_room_illustration.py` covers both presets, vertical axes,
metadata, deterministic images, changed-scene rejection, source-free execution,
protected outputs and unchanged capture identities. The retained-performance proof
produces both schematics alongside captures. This initial schematic does not fulfill
the later realistic instrument/prop room illustration.

### REC-14 — Banded room fields

Version 2 scenes MAY describe banded boundary absorption, scattering, occupancy,
source directivity, low room modes and a coupled space. Compilation to microphone
model 3 MUST preserve the banded image-path gains and bounded, deterministic
decay parameters through serialization. Describe venue parameters as authored
estimates when measurements are unavailable. Legacy scene and microphone versions
retain their early-path rendering behavior and tail limits. Version 3 fields
use the bounded extended tail in EQP-05.

Acceptance is covered by `tests/test_room_capture.py` and
`tests/test_recording_panel_layout.py`.


### REC-15: Open-space direct capture

An opt-in open-space acoustic scene MUST represent source and microphone poses
without an enclosing room. Its compiler MUST resolve exactly one direct path per
source/microphone arrival and no early reflections, late field, room modes or
coupled-space returns. It MUST preserve the selected microphone's polar response,
capsule response and existing versioned distance/delay semantics. It MUST reject
unsupported fields, incomplete inventories and source/microphone separation outside
0.01–343 m; coordinates retain the existing ±100 m bound. Room scenes, microphone
schemas, execution defaults and historical identities MUST remain compatible.

Already-spotted listener-perspective audio MUST NOT receive geometric propagation
again merely to select an open-space mix. A dry mix MUST report no added
reflections separately from unknown reflections embedded in source recordings.
The profile MUST NOT claim dereverberation, atmospheric absorption, ground
interference, wind refraction or unlimited-distance qualification. Intentional
musical effects remain separately owned by the score.

Acceptance: `tests/test_open_space_capture.py` checks direct-only structure, analytic
geometry, strict interchange, injected compiler identity, whole/streamed rendering
and PCM parity against the existing zero-reflection capture. Procedure:
[open-space capture guide](../guides/open-space-capture.md), linked from the
[studio-development skill](../../.cursor/skills/studio-development/SKILL.md).

### REC-16: Geometry compilation for saved emissions

The room compiler MAY expose a geometry-only microphone compilation entry point
for externally supplied mono emissions. It MUST retain the full-studio compiler's
path, field, capsule, identity and ordering semantics without weakening that
compiler's equipment/endpoint validation. Standalone compilation MUST validate
original authored microphone types, unique microphone IDs, exact microphone poses
and complete per-microphone scene-source coverage. It MUST reject compiled
microphones, missing/unknown source endpoints and more than128 total arrivals.
Existing per-scene24-source and24-microphone bounds remain in force.

Geometry compilation MUST NOT claim that PCM exists, synthesize sources or invent
an executable equipment identity for recorded audio. The consuming producer MUST
bind every declared endpoint to verified finite mono PCM with an explicit clock,
length, source hash and channel mapping before capture. Recorded room processing
MUST NOT be applied twice. New algorithmic latency compensation MUST be distinct
from physical propagation and existing listener-space timing.

Acceptance: `tests/test_retained_room_geometry.py` verifies equality to full-studio
compilation, identities, injection and strict rejection. A retained producer's
actual PCM adapter requires complete microphone-output parity with the normal
renderer, including capsule, room field and tails. Procedure:
[retained emission capture](../guides/retained-emission-room-capture.md).
