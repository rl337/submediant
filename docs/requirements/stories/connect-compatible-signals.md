# Connect compatible signal types

Status: product rules and planned validation. The strict signal profile is not
implemented; the electrical/acoustic terminology choice is still proposed.

Story ID: `signal_waveform_requires_amplification`

Persona: [Fangore](../../personas.md#fangore--integration-developer) — studio author.

When I wire a virtual studio, a guitar pickup and a mixer output can both look
like streams of numbers. The pickup still needs amplification. If the studio
accepts either signal everywhere, I could finish a session with a missing
stage and a misleading sound. I want the studio to flag a direct connection
from the pickup or a raw signal generator to an input that requires amplified
sound. I would process the weak signal, add the amplifier and check that the
connection then works regardless of file format or volume.

Acceptance: Waveform-to-Audio and Audio-to-Waveform cables fail before execution;
an identified amplifier path passes. Unity/zero gain and silence keep their declared
domains. Filters preserve their selected domain and do not act as hidden casts.
Touchpoints: future strict component/port contract, factories, graph validation,
execution and retained-signal metadata. Planned validation: domain/format matrix,
execution counters, source paths and output preservation (SIG-01–04).

Story ID: `signal_nested_conversion_is_visible`

Persona: [Fangore](../../personas.md#fangore--integration-developer) — equipment designer.

I am building a reusable device that turns a weak instrument signal into
usable audio. Someone tracing a fault needs to find the amplifier even when I
package it inside a larger piece of equipment. I would try the same
incompatible cable inside and outside the device. I expect both attempts to
identify the mismatch and the outer label to tell me what the input really
accepts.

Acceptance: complete matching contracts through parent/child passthroughs and sums;
type-changing primitives remain present. A hypothetical microphone-input console
must retain its declared preamp if that physical interpretation is selected.
Touchpoints: ComponentDefinition/internal wiring, future strict equipment profiles,
recursive execution and view projections. Planned validation: nested mismatch,
converter, summing and hidden-boundary cases (SIG-02/03).

Story ID: `signal_recorded_type_survives_storage`

Persona: [Bob](../../personas.md#bob--listener-and-remixer) — producer reusing a recording.

I am reopening a session to finish a mix. A raw pickup take and a finished
audio track can both be saved as samples, but only one is ready to send
straight to mastering. I need the saved recording to tell me which path to
use. I would check that reopening a raw signal still requires the same
equipment, that a finished mix remains ready to use and that older sessions
keep their original connections.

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

I want a switch to open a processor for exactly as long as I hold it. If a
held instruction is mistaken for a series of new presses, the effect can
restart repeatedly. If it reaches a speaker as sound, it can add a click. I
would hold the switch across several updates, then send a single brief
trigger. I would check that the processor distinguishes the two and that
neither instruction gets mixed into the sound.

Acceptance: declared state/trigger semantics, initialization, timing, reset and
operator collision policy. Controlled equipment exposes distinct control/signal
ports. Gate/trigger adaptation is explicit and required inputs remain typed.
Touchpoints: future Logic payload contracts, scheduler, control-aware processors
and observation displays. Planned validation: held-state/boundary triggers,
conversion/fan-in negatives and block-size parity (SIG-07/08/10).

Story ID: `signal_music_has_outputs_and_inputs`

Persona: [Wiggle Mouse](../../personas.md#wiggle-mouse--producer-and-original-creator) — composer building a reusable instrument rig.

I want to try a melody in a different key without rewriting its notes. The
equipment between my score and my instrument must carry the pitches and timing
of the notes, since a simple start signal cannot tell the instrument what to
play. I would put a pitch changer between the device that plays my score and
the instrument. I would check that the notes change key and that a simple
trigger only produces a note when a device is set up to translate it into one.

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
