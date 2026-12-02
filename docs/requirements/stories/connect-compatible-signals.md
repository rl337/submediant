# Connect compatible signal types

Status: product rules and planned validation. The strict signal profile is not
implemented; the electrical/acoustic terminology choice is still proposed.

Story ID: `signal_waveform_requires_amplification`

Persona: [Fangore](../../personas.md#fangore--integration-developer) — studio author.

I cannot accidentally plug an unamplified pickup or generator signal into a port
expecting amplified audio. I can process that low-level signal first, then route it
through an explicit amplifier. Quietness or file format does not change its type.

Acceptance: Waveform-to-Audio and Audio-to-Waveform cables fail before execution;
an identified amplifier path passes. Unity/zero gain and silence keep their declared
domains. Filters preserve their selected domain and do not act as hidden casts.
Touchpoints: future strict component/port contract, factories, graph validation,
execution and retained-signal metadata. Planned validation: domain/format matrix,
execution counters, source paths and output preservation (SIG-01–04).

Story ID: `signal_nested_conversion_is_visible`

Persona: [Fangore](../../personas.md#fangore--integration-developer) — equipment designer.

I can package conversion equipment inside a larger device without losing its
signal contract. Invalid internal connections are rejected just like external
cables, and the parent cannot pretend its input has another type.

Acceptance: complete matching contracts through parent/child passthroughs and sums;
type-changing primitives remain present. A hypothetical microphone-input console
must retain its declared preamp if that physical interpretation is selected.
Touchpoints: ComponentDefinition/internal wiring, future strict equipment profiles,
recursive execution and view projections. Planned validation: nested mismatch,
converter, summing and hidden-boundary cases (SIG-02/03).

Story ID: `signal_recorded_type_survives_storage`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — producer reusing a recording.

Saving low-level signal samples does not let me bypass the equipment they need.
My reusable recorded performances describe the actual compatible audio they carry,
and I can still reopen older productions under their original contracts.

Acceptance: raw Waveform retention stays distinct from a mastering-ready Audio bus;
a recorded wrapper is not a type converter. Old musical-event ports and approved
legacy graphs keep their meanings and audio. Plots do not alter signal domains.
Touchpoints: future recorded Performance resolver, source/capture readers, strict
sample metadata and legacy adapters. Planned validation: saved-domain roundtrip,
invalid mastering input and unchanged fixture pins (SIG-04–06).

Conditional acoustic stories remain in the design proposal until the meaning of
Audio versus emitted room sound is selected. They must not force an electrical
amplifier onto an acoustic instrument or claim an unmodeled speaker conversion.

Story ID: `signal_logic_controls_without_becoming_sound`

Persona: [Fangore](../../personas.md#fangore--integration-developer) — equipment designer.

I can use a logical gate to control a processor and distinguish its held state from
a trigger. I can connect explicit logic operators without accidentally summing
Boolean values as audio or repeating a trigger at every processing block.

Acceptance: declared state/trigger semantics, initialization, timing, reset and
operator collision policy. Controlled equipment exposes distinct control/signal
ports. Gate/trigger adaptation is explicit and required inputs remain typed.
Touchpoints: future Logic payload contracts, scheduler, control-aware processors
and observation displays. Planned validation: held-state/boundary triggers,
conversion/fan-in negatives and block-size parity (SIG-07/08/10).

Story ID: `signal_music_has_outputs_and_inputs`

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — composer building a reusable instrument rig.

I can connect a sequencer's music output to an instrument and place a transposer
between them. A trigger can create a note through a configured sequencer, while
the resulting music stays distinct from sound and from a saved recording.

Acceptance: real produced events, compatible schemas/time bases, explicit raw-to-
resolved interpretation, deliberate merge behavior and valid parent boundaries.
A logical trigger alone cannot satisfy the instrument's Music input. Existing
musical-input support is not claimed as general output routing.
Touchpoints: future typed Music producer/consumer and interpreter contracts;
existing performance models and block routing are migration touchpoints.
Planned validation: generator→transformer→instrument, schema/timing mismatches,
actual event observations and deterministic replay (SIG-07/09/10).

See [typed signal requirements](../typed-signal-domains.md) and
[the design](../../architecture/typed-signal-domains.md).
