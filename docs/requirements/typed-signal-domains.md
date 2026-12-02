# Typed signal, logic and musical ports

## Scope and status

This is the agreed nominal typing rule for a planned opt-in strict signal profile.
The current renderer still uses generic AUDIO sample ports and does not implement
this distinction or general Logic/Music-output routing. Existing graph meanings, serialized values and approved audio
pins remain unchanged. Physical acoustic/electrical terminology beyond the two
agreed domains is discussed as a proposal in the design, not silently fixed here.

The user's model defines **Waveform** as an unamplified low-level signal requiring
amplification, and **Audio** as the amplifier output domain. These are product type
names; they do not change the general mathematical meaning of a waveform.

Every declared port has its own input/output direction, payload category/schema
and timing contract. The planned categories include Logic, Music, sampled
Waveform/Audio and reusable recorded Performance. A component exposes only the
inputs and outputs its function actually provides.

## Requirements

### SIG-01: Exact nominal domain matching

A strict sampled-signal port MUST declare its nominal domain. A Waveform output
MUST NOT connect to an Audio input; an Audio output MUST NOT connect to a Waveform
input. Compatibility MUST use declared types, not sample magnitude, buffer shape,
Python duck typing, filenames or the fact that both use floating-point arrays.
Gain changes, silence and clipping MUST NOT silently change a signal's type.

Domain compatibility MUST be checked separately from transport/value category,
direction, sample clock, ordered channel layout and representation. Matching the
domain alone MUST NOT authorize an otherwise incompatible connection.

### SIG-02: Explicit amplification and preserved-domain processing

An amplifier/preamp converting Waveform to Audio MUST declare that input/output
contract and have an identified implementation. Waveform-domain filters or effects
MAY precede the amplifier, provided their input and output preserve Waveform.
Other effects MUST likewise declare the domains they accept and produce. Reusing
DSP arithmetic across domains MAY share implementation helpers, not erase the
instantiated equipment's port contract.

A declared amplifier MAY have unity or zero gain at a particular setting. No
amplitude threshold or numerical gain test defines the domain conversion. An
unexplained cast or relabeling adapter MUST NOT substitute for a declared converter.
A composite MUST preserve the actual type-changing device in its implementation.

### SIG-03: Validation through complete equipment trees

Exact domain checks MUST apply before DSP at external cables, internal connections,
summing inputs and parent/child boundaries. Summing MUST combine only compatible
domains and sample formats. An exposed parent port MUST NOT conceal an unsupported
conversion or incompatible child port. A type-changing primitive MAY legitimately
have different input and output domains; its cables still obey exact matching.

Preflight failure MUST identify the source and target paths/ports, expected and
actual contracts, and any missing required conversion. Invalid routing MUST fail
before synthesis/capture or accepted output publication. No hidden amplifier,
automatic coercion or inferred speaker may be inserted merely to make a graph pass.

### SIG-04: Calibration and observations

Nominal domain tags MUST NOT claim calibrated volts, watts, pressure, impedance,
reference level or clipping thresholds. Those require a separate explicit
calibration contract. Existing normalized samples remain normalized samples.
A sample of 0.1 MUST NOT be interpreted as 0.1 volts without such calibration.

Supported observation widgets MAY inspect Waveform and Audio independently, with
the actual source domain and available scale identified. Drawing a waveform,
normalizing a plot or changing its display size MUST NOT convert the signal.
DisplayKind.WAVEFORM remains a visualization kind, distinct from the new nominal
Waveform signal domain. Retained sample artifacts MUST preserve domain/profile
provenance rather than infer it from WAV/NPY encoding or rendered amplitude.

### SIG-05: Recorded performances and compatibility

The recorded Performance contract (PERF) is a reusable recorded-data value category,
not a synonym for Waveform or Audio. A strict mastering Performance MUST resolve
to a selected compatible Audio bus. Wrapping saved Waveform samples in a Performance
MUST NOT bypass amplification requirements; raw retained Waveform sources remain
available for explicit further processing.

The existing PortKind.PERFORMANCE carries resolved musical performance events. It
MUST NOT be reinterpreted as recorded Performance input. The existing ACOUSTIC
diagram connection classification MUST NOT by itself establish a pressure-signal
port domain. New strict capabilities and adapters MUST be explicitly versioned;
legacy generic AUDIO ports MUST NOT be silently reclassified. Legacy/Wiggle
behavior, existing capture packages and approved hashes MUST remain unchanged.
Unsupported strict/legacy combinations MUST fail with the missing capability
identified rather than pretend their physical contracts have been verified.

### SIG-06: Planned acceptance

Qualification MUST cover same-domain connections and both forbidden cross-domain
directions, including nested converters, parent passthroughs and mixed-domain sums.
Cases MUST include silence, small signals, large signals, unity/zero amplifier gain,
wrong clocks/layouts and observation invariance. A saved Waveform passed directly
to an Audio/recorded-mastering input MUST fail; a qualified explicit amplification
path MUST pass. Preflight failures MUST leave execution counters and previous
outputs unchanged. Existing legacy audio/diagram fixtures remain regression gates.
No current test pass establishes implementation of these planned strict rules.

### SIG-07: Complete input and output contracts

Every exposed and internal port in the strict profile MUST declare input/output
direction, payload category, compatible schema/version and timing contract.
Sampled signals additionally retain domain/clock/channel/representation contracts.
Logic and Music MUST have first-class output contracts as well as input contracts.
A component MAY expose any appropriate combination: for example, a Music producer,
a Music consumer, or a Music-to-Music transformer. It need not expose every kind
or both directions when its implementation does not provide them.

Logic, Music, sampled signals and recorded Performance MUST NOT be implicitly
interchanged. Matching a broad category MUST NOT bypass schema/timing compatibility.
The same strict checks MUST apply to external, internal and parent/child wiring.
An undeclared output or unsupported producer/consumer capability MUST fail preflight,
not be accepted merely because a diagram can draw the cable.

### SIG-08: Logical state and trigger semantics

Each Logic port MUST distinguish a persistent Boolean state/gate from a trigger
occurrence. State/gate ports MUST declare their initial state and transition time
base; trigger ports MUST declare occurrence/timestamp semantics. A held true value
MUST NOT silently become repeated trigger occurrences. Gate/trigger interpretation
MUST NOT be inferred from a one-frame value, a floating-point0/1 buffer, note
velocity or the display used to draw it. A Boolean configuration field MUST NOT
silently become a routed control port; such exposure must be explicitly declared.

State/trigger adaptation MUST use an explicit identified operator and timing policy.
Logical AND/OR/NOT or event-merging behavior MUST belong to declared components;
multiple cables MUST NOT imply Boolean arithmetic or numeric summation. A controlled
processor MAY consume Logic alongside Waveform/Audio on distinct declared ports.
The control connection MUST NOT be treated as sampled sound or change its type.
A comparator or detector MAY explicitly produce Logic from an accepted sampled
input with declared thresholds/units and event/state behavior; this MUST NOT become
an implicit signal-to-Boolean cast.

### SIG-09: Musical producers, consumers and transformations

A Music port MUST specify its accepted/produced musical-event schema and timing,
including relevant note/strike/articulation/control and instrument-family semantics.
Raw authored events and resolved performance events MAY belong conceptually to
Music, but MUST remain distinct contracts. Interpretation between them MUST be
explicit; the existing PortKind.PERFORMANCE event meaning remains unchanged.

A sequencer/generator MAY output Music; an instrument MAY consume compatible Music;
a transposer or event transformer MAY declare Music input and Music output. Routing
MUST use the actual produced events. It MUST NOT silently substitute parent notes,
a default score or invented events. A Logic-trigger-to-note operator MUST explicitly
declare its event construction parameters and timing; a Logic wire alone MUST NOT
satisfy a Music input. Musical event merging/voice-ID collisions MUST have declared
handling rather than inherit audio-summing behavior.

### SIG-10: Deterministic timing, observation and qualification

Logical/musical producers and operators MUST declare deterministic ordering and
collision behavior for simultaneous events, state initialization, time boundaries
and reset/replay. No single universal note-on/off precedence is imposed here.
Fan-out MUST preserve payloads and event identities; fan-in MUST require declared
combination semantics. Qualified runtimes MUST deliver the same logical/musical
behavior across supported block sizes without repeated held-state triggers or
lost/duplicated boundary events. Event counts/rates, storage and evaluation work
MUST have explicit bounds before a routing profile is qualified.

Logic observations MUST identify state versus triggers; Music observations MUST
identify actual produced/consumed events on their own time base. Displays and saved
observations MUST preserve those meanings rather than fabricate audio traces.
Planned cases MUST include logical state/trigger mismatch, held gates, exactly-once
boundary triggers, explicit trigger-to-note generation, Music producer→consumer,
Music→Music transformation, incompatible raw/resolved schemas, simultaneous-event
merge policies, fan-out, reset/replay, block-size parity and zero execution on
invalid wiring. Current musical-input helpers MUST NOT be cited as proof of general
Music-output or Logic routing support.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
Design: [typed signal domains](../architecture/typed-signal-domains.md).
Stories: [connect compatible signals](stories/connect-compatible-signals.md).
Related: [recorded performances](recorded-performance-composition.md).
