# Explicit signal roles and conversion equipment

The core agreed rule is **Waveform → amplifier → Audio**. Waveform is the user's
nominal type for unamplified low-level signals. Audio is the amplifier-output type.
A cable connects matching domains; an actual equipment stage crosses a boundary.
The same floating-point representation does not make these domains interchangeable.

This is planned contract work, not an implemented runtime migration. Normative
constraints are [SIG-01–10](../requirements/typed-signal-domains.md).

## Three separate questions

A connection has a value category (Logic, Music, sampled signal or reusable
recorded Performance), a signal domain, and a sample format (clock, channels,
representation). They answer different questions and need separate validation.
A stereo 24kHz Audio buffer is not a low-level Waveform merely because it is quiet.
A stored recording does not become compatible by being put in a file or wrapper.

An effect can preserve Waveform before an amplifier, or preserve Audio afterward.
The equipment instance declares which. Unity gain is a legitimate amplifier setting;
the contract does not infer amplification from a gain value greater than one.
Normalized buffers carry no calibrated voltage/pressure meaning without an explicit
reference and transfer calibration. These new types make no such calibration claim.

## Logic and Music in both directions

Every port declares direction and payload contract independently. Our planned
catalogue includes Logic (state/gate or trigger), Music (a specified musical event
schema), sampled Waveform/Audio, and recorded Performance. A sequencer can have
Music output; an instrument Music input; a transposer Music input and output.
A device does not acquire extra ports simply because the category exists.

For example, **Logic trigger → configured note sequencer → Music → instrument
Waveform → amplifier Audio** is a chain of explicit operations. A gated amplifier
instead has a separate Logic control input alongside its Waveform input. The gate
is not another signal to add numerically to the waveform.

A persistent gate and an occurrence trigger need different initial/time behavior.
A held true state must not retrigger at every processing block. Logic operators
combine states deliberately; trigger/event mergers declare collision behavior.
Likewise, Music transformers must declare which event schema they produce and
consume. Raw notes and resolved performer events are not automatically equivalent.
Musical hi-hat/choke control events retain their musical schema; being control-like
does not automatically turn them into Logic.

Clock/timebase, simultaneous-event ordering, reset and block-boundary behavior are
part of each qualified operator contract. Exact runtime mechanics and limits need
prototype fixtures rather than an assumed universal event priority. Observation
widgets display real state/edges or musical events while preserving their type.
Static Boolean settings remain settings unless a routed port is explicitly exposed.

## Proposed physical boundary interpretation

The pending terminology choice is whether Audio means amplified electrical signal
or the sound emitted by an amplifier/speaker together. The following is the proposed
separate electrical/acoustic interpretation, not an already selected extra domain:

**Pickup Waveform → amplifier Audio → speaker AcousticSound → room/microphone
Waveform → mic preamp Audio → stereo console → recorded Performance → mastering.**

Here AcousticSound denotes the pressure signal in the room. Acoustic instruments
can radiate it directly, so a drum/violin does not need a fictitious electrical
amplifier. A combined amp/speaker may be one visible component, with the conversion
stages retained internally and its exposed output declared acoustic.

Microphone preamplification can be external or inside the console channel. An
Audio-only console input accepts the preamp's Audio output. A console offering a
Waveform microphone input needs the declared internal preamp before its Audio bus.
This preserves the familiar microphone-to-console cable without hiding the
conversion. Shure's [mic/line-level explanation](https://www.shure.com/en-US/insights/whats-the-difference-between-line-and-mic-levels)
describes why microphone and instrument signals need appropriate preamplification.
These product domain names remain our abstraction rather than industry definitions.

If Audio is instead chosen to mean audible acoustic output from a combined
amp/speaker, the pressure boundary and electrical mixer-level naming need revision
before freezing that physical schema. The exact Waveform/Audio mismatch rule stays
in force either way. Detailed mic/instrument/line/speaker sublevels, impedance and
calibration require their own qualified scope; no general interchangeability is
implied by postponing them.

## Existing implementation and migration gates

Current component validation already checks declared internal port kinds, but
instrument/pickup, amplifier, cabinet, microphone and mixer sample ports are all
AUDIO. External recording validation and block executors specifically select AUDIO
ports. Adding an enum member alone would not implement a functioning strict graph.
Current musical input helpers and parent-note routing do not provide a general
sequencer→Music-output→instrument execution path. There is no implemented general
Logic-port runtime. The new catalogue is an explicit implementation target.

PortKind.PERFORMANCE currently means resolved musical events used by bowed
instruments; it is not the new reusable recorded Performance. ACOUSTIC currently
labels derived diagram connections, while their underlying sample ports remain
AUDIO. DisplayKind.WAVEFORM means a plot and is not a signal-level type.

Keep those historical meanings/pins. Introduce an opt-in strict profile with typed
factory capabilities, validated converters, compatible execution/observation/storage
and explicit interchange identity. Do not simply rename all existing AUDIO ports.
The current amp-as-room-emitter abstraction also needs a deliberate migration if
speaker output is made a separate acoustic domain; no legacy amplifier should be
silently relabeled a calibrated pressure source. First speaker/cabinet models must
state their authored approximation and qualification rather than claim measurement.

Prototype the electrical/acoustic boundary after the terminology choice, then
freeze concrete Python types/enum/schema. Test complete valid and invalid nested
paths, retained-domain fidelity and unchanged legacy audio before declaring support.

[Independent review record](typed-signal-domains-review.md).
