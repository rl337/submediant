# Microphone capture and stereo equipment consoles

## Scope and ownership

This increment adds authored direct-path microphone capture, a stereo console and
component diagrams to equipment studios. The opt-in version-2 recording definition
owns room membership and acoustic arrivals; microphones own polar and response
parameters; the console owns engineering settings. Existing version-1 mono studios
and Wiggle playback keep their semantics and pins. The sample clock remains 24 kHz.
Native 48 kHz qualification, durable reopened recordings, geometric room simulation,
reflections, treatment props and the static room illustration remain later work.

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
delay. Waveform amplitude MUST scale as 1 / max(distance, 0.25 m), relative to 1 m,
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

Microphones MUST use standard nested component panels and actual observations.
Every declared acoustic arrival MUST appear exactly once as a dotted connection,
with distance/angle labeling traceable to the DSP arrival, in the routing legend
and microphone arrival panel. Acoustic links MUST be distinct from musical dashed
links and electrical cables; they MUST have no physical cable length, coils or
electrical plugs. Compact component positions MUST NOT change acoustic values or
audio. Stereo strips and master MUST expose paired actual L/R meters and independent
L/R level controls. Physical room illustration is not required by this increment.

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
  interpolation is the declared fractional-delay approximation, not an ideal delay.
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
