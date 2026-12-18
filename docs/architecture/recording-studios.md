# Record microphones into a stereo console

The current rock example performs the same 80-second score through four shared-room
microphones and a four-strip stereo console. One microphone captures the whole drum
kit aggregate. Guitar and bass amplifier outputs are explicitly designated as
simplified audible speaker emitters; this does not add a calibrated cabinet model.

```sh
.venv/bin/python -m submediant audio examples/performance/session-ensemble.song.json build/recording-ensemble/session.wav --studio studios/session-ensemble.equipment.json --binding examples/performance/session-ensemble.binding.json --video build/recording-ensemble/session.mp4 --fps 6
.venv/bin/python scripts/check_recording_ensemble.py
```

FFmpeg with libx264 and ALAC is needed for video. Audio-only rendering remains
independent of FFmpeg/Pillow. Use the normal local environment described in
[runtime setup](../sphinx/runtime-setup.rst). The verification script produces the
master WAV, verified ALAC movie, an AAC playback movie, proof PNGs and a report
under ignored `build/recording-ensemble/`. `--audio-only` omits movies but still
generates panel proofs using Pillow. The direct CLI audio-only path needs neither.

## Object model

- `RecordingStudioDefinition` extends the existing immutable equipment definition.
  Version-2 JSON adds `emitters` (each with `source: [device, port]` and `room`) and
  `masterRight`. `master` selects left; `masterRight` selects a distinct output on
  the same device. The runtime composition root remains `EquipmentStudio`.
- `MicrophoneDefinition` owns a room, `MicrophonePattern`, sensitivity, low/high
  cutoffs and a tuple of `MicrophoneArrival` objects. An arrival owns its ID,
  source endpoint, distance and incidence. Explicit authored distances/angles are
  authoritative here; there is no second geometry definition.
- `routing` includes electrical connections plus derived `AcousticConnection`
  records. Each microphone has exactly one arrival from every emitter in its room.
  Validation, planning and drawing consume the effective routes. Electrical
  connections are still authored separately in `connections`.
- Each arrival delays its source and applies signed directional/distance gain.
  The arrival components feed a pressure sum and finite capsule filter. These
  outputs remain actual individually observed signals. Mic outputs are mono.
- `StereoMixerDefinition` holds `StereoMixerChannel` strips. Existing mono input,
  trim, three-band EQ and fader arithmetic precedes independent `left` and `right`
  gains. L/R buses have separate signals. Paired vertical meters and L/R sliders
  compose existing typed widgets into the stereo strip interface.
- Config exposes `get_microphone_factory_class()` and
  `get_stereo_mixer_factory_class()`. Custom factory IDs participate in identity.

Ideal first-order patterns use published pressure/gradient coefficients, including
the inverted rear lobe of figure-eight, supercardioid and hypercardioid patterns.
They are useful approximations rather than measured responses of commercial mics.
The common response is a finite causal high-pass/low-pass cascade. The near-field
gain is bounded at 25 cm; propagation uses the actual distance and 343 m/s. The
declared model supports centimetre distance precision up to 9.99 m, integer-degree
incidence, and (for legacy microphone model 1) linear interpolation between adjacent
delay samples. Its fractional
delay is approximate, particularly near Nyquist. [DPA polar equations](https://www.dpamicrophones.com/dictionary/0-9/1st-order-pattern/)

## Views and output

The component view shows dotted acoustic edges. The routing legend identifies
each source/receiver pair with its distance and angle; receiver panels repeat
those capture settings. Dotted edges have no electrical cable length or coils.
Ordinary cables connect microphones to the console. Layout positions are display
coordinates and do not affect acoustic delay or gain. The geometric capture below
adds bounded reflected paths, a physical room view and a banded late field.

The sample clock remains 24 kHz and final PCM is signed 16-bit. Mono results keep
shape `(frames,)`; recording results have shape `(frames, 2)` and L/R interleaving.
Signal observations remain mono float64 arrays, including separate stereo ports.
Disk-backed readers count time frames, and `pcm.tobytes()` returns interleaved
samples. Returned signal readers and temporary WAVs expire when the result closes.
Lossless movie audio is the same stereo PCM; the AAC copy is a lossy derivative.
Native 48 kHz qualification and durable recording publication are not delivered here.

The original arrangement is retained in `studios/session-ensemble-mono.equipment.json`.
Run `scripts/check_session_ensemble_mono.py` for its original per-drum routing checks.
`scripts/check_session_ensemble.py` now delegates to the recording verification.
The preserved mono fixture was also compared sample-exactly against an isolated
pre-change HEAD render. Both produced WAV SHA-256
`ea93a91bd86497bd2cbfe421875f5ec7cf9642d74e211560efc6f08f736a0e40`
and 2,014,100 frames. The older `5361b5...` report in the equipment-studio notes is
historical evidence, not the current baseline; it was not rewritten to bless a
changed waveform. Verification details live in
`build/recording-ensemble/legacy-mono-verification.json`.

Requirements: [REC-01 through REC-07](../requirements/recording-capture.md).

## Compare geometric room captures

```sh
.venv/bin/python scripts/check_room_comparison.py
```

The command renders the unchanged 80-second ensemble twice, including all finite
tails, into `build/room-comparison/<room>/ensemble.wav`. It retains common console
gain in those masters and writes separately labeled `ensemble-listening.wav`
derivatives using a constant per-clip RMS match, peak-capped at 0.95. It also saves
component-view frames, standalone compiled recording JSON and a verification report.
Pillow is needed for this script's component frames; normal audio-only CLI replay
of the compiled recording still needs neither Pillow nor FFmpeg.

`RoomScene.load()` in `submediant.room_capture` reads the authoring JSON in
`studios/rooms/`. `RoomCaptureConfig().compile(template, scene)` resolves a complete
single-room arrangement into `RoomMicrophoneDefinition` devices. Override
`get_compiler_class()` for authoring extensions. Runtime extensions use
`EquipmentStudioConfig.get_room_microphone_factory_class()`. Both implementations
and the resolved scene/path data participate in identities. The original template
is immutable. Its direct-arrival values are explicitly replaced, not retained as
another authority. Scene descriptors cannot select executable classes.

Version-3 recording JSON has the same electrical envelope as version 2 and adds
the `room-microphone` kind. Each arrival owns a source and `paths`; each path stores
`distanceM`, `angleDegrees`, `reflectionGain`, six `wallHits` and three `imageIndex`
values. Mic records also retain `sceneId` and `compilerId`. `capture_fields()`
encodes these capture-specific fields for merging into the original device
record; it is not a generic serialization of custom inherited display/binding
objects. The comparison command preserves the source JSON envelope and verifies
canonical equality after reload. Rendering compiled JSON requires no scene file
or geometry compilation. Existing version-2 captures retain their original range,
precision, identities and DSP.

The shoebox solver supports order 0–3 (1, 7, 25 or 63 paths per source/mic), limits
travel to one second per path. Source and early-path processing tails are
bounded to four seconds. It unfolds source images across six infinite,
axis-aligned boundaries. Each path applies inverse-distance amplitude, its own
signed polar response, versioned fractional travel delay, and a boundary product
`sqrt(1 - energy_absorption)` per hit before the common capsule filter. Direct
paths retain unity boundary gain. Opposite second-order images can share the same
wall hit counts; image indices preserve them as distinct arrivals. The microphone
still has one exposed input and dotted diagram relation per emitter, with a direct
path readout plus a reflection count. Full-precision runtime values are independent
of rounded display text and layout.

### Banded native captures

The standard Studio Two and Rickshaw Stop scenes use scene version 2 and
compile to room microphone model 3. Each emitter keeps its existing
performance signal, position, and optional forward axis. The compiler
resolves the scene into per-microphone data. A saved capture includes the
resolved gains, decay, mode coupling and seeds so it can replay without
the scene or an external impulse-response file.

The version-two acoustic fields are:

| Field | Meaning |
| --- | --- |
| `surfaceBands` | Six triples of energy absorption, in x-min, x-max, y-min, y-max, floor, ceiling order. Bands cross over at 350 Hz and 2.4 kHz. |
| `scattering` | Six energy fractions removed from the specular reflection. Mean scattering contributes to the diffuse return. |
| `occupancy`, `audienceAbsorptionM2` | Fraction of a fully occupied audience and its equivalent absorption area in each band. It changes the decay after the early arrivals. |
| `lateGain`, `modeGain` | Amplitudes of the diffuse return and the bounded rectangular-room modes. Mode coupling depends on each source and mic position. |
| `coupledSpace` | Optional secondary return with `delaySeconds`, three `decaySeconds`, and `gain`. Use it for an authored doorway or connected-space contribution. |
| Source `forward` and `directivity` | Optional axis in room coordinates and a three-band blend from omnidirectional (0) to cardioid-like (1). A piano lid or directional amp can use this approximation. |

Model 3 combines band-dependent image paths with an Eyring-style decay
estimate, partly correlated seeded diffuse responses for stereo capture,
and the first sixteen eligible low-frequency modes. Its FIR has a
declared processing latency of 160 samples at 24 kHz and a bounded room field under four seconds. The planner gives the source, early
paths and other processing four seconds and caps the complete tail at eight
seconds. Capsule response and console processing remain separate. Scene version 1 and compiled microphone
models 1 and 2 retain their legacy replay.

Both native scenes use authored absorption, occupancy and scattering
parameters. Their decay values are model estimates. Neither scene has
a measured impulse response, and the secondary-space return is a
delay-and-decay approximation when an arrangement supplies it.

### Preset assumptions and limits

The early paths of both presets use **order two**. The comparison uses identical
source and microphone coordinates, source execution, capsule profiles and console. Four mono captures still feed
the stereo board. Room compilation has no left/right or speaker-layout logic;
future multichannel mastering can consume these mono captures separately.

- **Rickshaw Stop:** authored interior 7.6 × 24 × 6.5 m, within the sourced parcel
  bounds but not measured from them. Boundaries in x-min, x-max, y-min, y-max,
  floor, ceiling order use legacy broadband energy absorption
  `[0.20, 0.20, 0.10, 0.10, 0.03, 0.15]`. The curtained side-wall values combine
  unknown theatrical-drape coverage/mounting with the underlying wall. The
  sparse-show recollection motivates the target. The banded scene uses a
  fractional audience absorption allowance.
  [Research and opposing photographs](../inspiration/rickshaw-stop-room-research.md)
  distinguish visual evidence, accepted assumptions and unresolved geometry.
- **Abbey Road Studio Two:** approximate 38 × 60 × 24 ft envelope, converted to
  11.5824 × 18.288 × 7.3152 m, follows
  [Joanna Bolme's firsthand session account](https://tapeop.com/interviews/11/abbey-road-pictorial).
  Converted digits do not establish measurement precision. The authored treated
  configuration uses `[0.60, 0.60, 0.55, 0.55, 0.12, 0.50]` energy absorption.
  These coefficients were chosen for early-reflection contrast, not fitted to a
  venue impulse response or the article's reported decay time. Abbey describes
  [Studio Two's warm acoustics and isolation booths](https://www.abbeyroad.com/studio-two);
  controlled does not mean an anechoic room. Hinged screens and booths are not
  represented in this first shoebox approximation.

All arrangement elevations include the same authored 1.2 m stage-relative offset
for the A/B fixture. That does not add a reflecting stage deck to either room:
the shoebox floor is the modeled lower boundary. Rickshaw's accepted 4.2672 m stage
depth constrains placement. The stage face, door passage, mezzanine, irregular
ceiling and PA geometry remain unmodeled. The banded materials describe effective
boundaries and audience absorption. The response is a venue-inspired approximation.

Run the previous broadband path comparison with
`scripts/check_room_comparison.py --early-only`. The report checks identical
emitted PCM and direct paths, distinct capture/output
identities, full-tail/headroom validity and serialized replay. Its reflected/direct
path-energy statistic sums squared path gains before interference and capsule
filtering. It is not measured reverberant energy, RT60 or perceptual loudness.
General method reference: [Pyroomacoustics' shoebox image-source documentation](https://pyroomacoustics.readthedocs.io/en/pypi-release/pyroomacoustics.room.html).
No Pyroomacoustics dependency is added; this implementation retains the project's
bounded scalar-audio execution and explicitly approximates fractional delays.

## Retain captures and remix

Use [production packages](production-packages.md) to retain microphone float tracks,
add immutable mix revisions, measure named master-input buses and clean/reproduce
generated outputs through an explicit recipe and inventory.

## Propagation accuracy and microphone model versions

The current authored rock example explicitly selects microphone `modelVersion: "2"`.
Its travel delay uses a 65-tap Kaiser-windowed sinc (beta 8.6), qualified at 24 kHz
for less than 0.01 dB magnitude error and 0.001 rad phase error through 11 kHz.
The design sweep measured about 0.003 dB worst magnitude error. The final 11–12 kHz
Nyquist guard region is outside that claim. Microphone capsule settings, signed
polar patterns, distance gains and room boundary coefficients are unchanged.
The studio descriptor's format version is separate from the microphone model.

A fixed **32-sample / 1.333 ms algorithmic latency** is applied once to every path,
including integer travel delays. Physical travel remains distance/343. The
principal arrival is delayed by their sum. The causal FIR begins no earlier than
floor(physical travel), with sidelobes before its delayed principal arrival; this
is not a claim of no pre-ringing. Conservative last propagation support is
floor(travel samples)+64, followed by the capsule tail. Integer travel uses an
exact central impulse and retains the same conservative support allowance.

Each path's fractional kernel is DC-normalized, multiplied by its physical gain,
and added to one emitter-to-mic IR. The combined room IR is never normalized:
its interference/cancellation is part of the model. At most 63 paths and 24,065
float64 IR samples per emitter/mic bound preparation/storage; existing graph and
block-history limits bound aggregate execution. Batch and block rendering share
that impulse response. Qualification uses an independent scalar sinc/Kaiser oracle,
including signed and nearly cancelling paths, and retained legacy fixtures.

Model 1—including omitted JSON versions and default constructors—keeps its original
linear interpolation, factory identities, component definitions and PCM. That
approximation can strongly attenuate treble at fractional delays; it is retained
for explicit historical playback, not selected in the current rock example.
Version-2 algorithm extensions use `get_bandlimited_microphone_factory_class()` and
`get_bandlimited_room_microphone_factory_class()` on `EquipmentStudioConfig`;
the original microphone factory hooks still select model 1.

The current recording profile rejects mixed microphone algorithmic latencies and
unaligned direct electrical feeds into a model-2 console. It preserves physical
propagation differences. New production packages save a hashed `capture-timing`
input with each track's model and algorithmic latency. Mix loading validates that
those latencies agree and preserves their common latency on the frame-zero timeline.
Old model-1 packages without the timing snapshot remain readable and hash-verifiable;
changed-runtime rebuilds remain explicitly unavailable. Never retrofit old captures:
initialize a new package/output directory for the corrected profile.

Method background: Julius O. Smith's discussions of
[linear fractional-delay amplitude error](https://www.dsprelated.com/freebooks/pasp/Fractional_Delay_Filtering_Linear.html)
and [windowed-sinc bandlimited interpolation](https://www.dsprelated.com/freebooks/pasp/Windowed_Sinc_Interpolation.html).
The numeric accuracy claim above comes from this implementation's qualification,
not a claim that any finite fractional-delay filter is ideal across Nyquist.

### Compact recording surface

Both direct and geometric microphones now share a rendering-only interface helper
in `microphone_panel`. The microphone shows one actual mono output scope, plain
source endpoint/distance/incidence summaries, and compact polar, filter, sensitivity
and latency text. Geometric summaries explicitly label rounded direct-path values
and the reflected-path count. The internal arrival/sum/capsule components, routes
and observations remain intact and are accounted for by the existing checked
exposed-interface visibility projection. Dotted acoustic source connections and
legend labels remain available. This does not change signal processing or audio
identity, and does not add a separate acoustic model or a global text renderer.

The stereo console uses a single horizontal bank of input strips in authored
order. Its master meters and controls sit beside the strips, rather than above
another tall stack. Each strip keeps its real L/R meters and controls; the small
implementation-bus panels remain accounted for in the child enclosure. Readable
widget minima and explicit overflow failures apply to wide consoles.

`tests/test_recording_panel_layout.py` checks both microphone profiles, maximum
arrival count/long source names, horizontal channel order and exact WAV/render-ID/
observation parity against an expanded interface. The mastering preview script
exercises actual rotated geometry, cable routing and lossless movie audio.

Historical acoustic-delay fixtures remain unchanged. Their compatibility test
normalizes only the explicitly authorized compact root presentation back to its
original surface before comparing the historical component hash. It first checks
the exact new interface, and retains every current child, port, connection and
original display object. Definition, implementation, support and PCM pins remain
unchanged; current layout semantics have separate explicit tests.

### Mono-width stereo widget

`StereoLevelDisplay` is a typed dual-observation display: inherited `signal` is
left, required `right_signal` is right, and `signal_refs` exposes both in order.
The fixed-scale vertical widget occupies the same48px width as one mono LED
meter. Both actual windows must align. Standard compound/tabletop views draw two
labeled strips; compact/tiny views and flowing text retain both values explicitly.
The existing single-signal DisplayElement shape is unchanged. Parent power-display
requests can select `kind: "stereo-level"` with `path`/`port` for left and
`rightPath`/`rightPort` for right; both endpoints must belong to the selected root.

Mixer sliders already carry ranges limited to three numeric digits. The mixer
skin now measures a76px target width using the complete formatted text, including
sign and decimal, and wraps long labels while reserving meaningful units. Each
strip's controls sit abreast. This changes display geometry, not parameter values
or audio. `tests/test_stereo_level_widget.py` qualifies actual left/right lighting,
shared scale, preflight, projection, text and signed numeric containment.

### Layout tension and equipment clusters

`LayoutTension(anchor, member, TensionKind.ADJACENT)` keeps an instrument and amp
as ordered horizontal neighbors. `LayoutTension(amp, microphone)` is a soft NEAR
preference, optionally weighted. These are explicit presentation relationships,
not inferred instrument names, new audio routes or acoustic room coordinates.
The rock ensemble authors three instrument/amp pairs and four microphone anchors.
A shared microphone may name several soft anchors; mutual and longer soft cycles
are valid. Hard neighbors form disjoint directed chains, with default weight one.

JSON uses the optional `layoutTensions` array with `anchor`, `member`, `kind`
(`adjacent` or `near`) and optional numeric `weight`. It is supported in equipment
and recording descriptors and preserved through room compilation. The field is
keyword-only in Python and excluded from audio canonicalization. Existing empty
preferences and unmodified descriptors retain their audio identity; changing JSON
bytes still changes source snapshot hashes and can affect package recipe identity.
Those snapshots are never silently rewritten.

The tabletop packer measures rotated envelopes, reserves hard-neighbor rows with
its normal75px cable gutter, then scores finite candidate positions using weighted
endpoint-center distances and board height, normalized by board width. A microphone
is attracted to the amp's actual position within its group. Anchored dependents are
considered before unrelated later groups where possible. This is deterministic
one-pass greedy placement, not a physical spring simulation or a global optimum.
Weights are relative preferences, not target distances. Unconstrained studios use
the original packing code exactly. Unknown panels, contradictory hard chains,
overflow and real cable-inventory/routing failures remain preflight errors.

Diagram geometry has its own identity; combined mastering metadata and the movie
comment record it alongside the authored relationships. Sound performance IDs and
PCM remain unchanged by this layout-only field. Compound views currently reject
nonempty tensions rather than ignoring them.


For boundaryless direct capture, see the [open-space capture guide](../guides/open-space-capture.md).
For geometry compilation over verified saved mono emissions, see
[retained emission capture](../guides/retained-emission-room-capture.md).
