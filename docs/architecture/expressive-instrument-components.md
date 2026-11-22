# Expressive instrument components

Status: implemented for the cello family. This follows the object-model
direction established after the [layer measurements](bowed-layer-balance.md).
`BowedStringAudio` now composes real harmonic, contact-noise and mix children.

## Graph and ownership

A bowed instrument contains physical-string voice composites, an instrument body,
and output routing. Each voice contains independently observable harmonic and
contact-noise sources. Instrument-owned routing chooses what drives the body.

```mermaid
flowchart LR
    P[Resolved performance plan] -. events and gestures .-> H[Harmonic source per string]
    P -. events and gestures .-> N[Contact-noise source per string]
    H --> D[Pitched sum]
    N --> W[Contact-noise sum]
    D --> B[Persistent body resonator]
    D --> M[Instrument mix and output]
    W --> M
    B --> M
    M --> R[Studio routing and room]
```

Dashed edges represent typed plan input; solid edges represent audio. Pitched-only
body drive describes the current cello model, not a universal resonator rule.
A different instrument can route additional excitation into its body.

The useful reusable components are partial generators, filtered noise sources,
curve evaluation, gain, resonator/filter banks, and sums. Bowed and plucked
instruments can compose these mechanisms with different excitation models.
Shared inheritance should express genuine common contracts; guitar-specific
voicing fields do not become requirements for every stringed instrument.
This is an empirical synthesis model, not a physical bow-friction simulation.

## Three distinct parts of the resolved performance

`BowedPerformancePlan` owns the typed records compiled by `BowedPerformer.resolve_plan()`; `resolve()` retains the resolved-note adapter used by the equipment planner:

- `StrokeGesture`: identity, absolute start/stop, direction, amplitude contour,
  spectral-color contour and contact/noise-drive contour. A shared gesture has
  one clock through connected note changes and string crossings.
- `StringEvent`: physical string, event interval, pitch/bend/vibrato trajectory,
  and gesture reference. Articulation currently remains on the validated
  `PerformedBowedNote` adapter. A double stop has different string events
  and pitches under the same gesture. Pitch is not owned by the shared stroke.
- `TransitionSchedule`: incoming/outgoing event references, overlap interval and
  transition kind. Sources follow the same transition timing and the versioned
  fixed handoff law while
  retaining their own phase, noise history and appropriate gain behavior.

Use validated parameter-specific curve types: amplitude, spectral tilt with
explicit units, bounded dimensionless contact drive, pitch offsets and frequency.
A generic collection of arbitrary float curves is insufficient. Store compact
segments and references, evaluating only the current block. Define instrument
preset, performer interpretation and explicit authored override precedence once
in the resolver, with effective values available for observation and identity.

The plan contains no mutable oscillator, RNG or filter state. The resolver can
compile transition timing but cannot predict outgoing oscillator phase or stored
resonance; the executing components retain those values.

## Definition, plan and executing instance

Keep immutable configured definitions, immutable resolved performance data, and
fresh mutable runtime instances distinct. Each runtime component owns a typed
state object: oscillator phases and handoff snapshots, noise RNG/filter delays,
or body filter state. Do not exchange state through ad hoc dictionaries or reset
passive filters at note boundaries. Retain the bounded block/history/spool
lifecycle, and make typed state cleanup part of that contract.

The instrument factory composes these components. Studio pyiv Config hooks select
concrete resolver, source and resonator implementations; constructors receive
resolved collaborators and typed definitions. Songs supply music and gestures;
studios supply compatible instruments and equipment. Shared mechanisms do not
require every oscillator to perform a global dependency lookup.

## Performance input and future modulation

The current executor passes Note-based musical events. The internal
`PortKind.PERFORMANCE` contract distinguishes resolved performance data from authored
`MUSICAL` events and `AUDIO` signals. Its marker is instrument-neutral; bowed
components validate the stricter gesture/event/transition schema before DSP.

Precompiled gestures do not require an audio-rate control-stream scheduler.
Introduce typed control-stream ports when a component actually generates
modulation for another component, or live/feedback-dependent control is added.
That capability would need its own units, scheduling, history, identity and
observation rules. It is not implied by this plan-input decomposition.

## Rendering and acoustic behavior

Each real child component declares its controls, outputs and panel. Parent
parameter forwarding and visibility policies still govern presentation. Rendering
uses the same executed signals and declared graph; the panel must not merely draw
fictional children around DSP that remains opaque in one implementation.

Amplitude, excitation spectrum and noise drive have distinct responsibilities.
The body ratio emerges from its drive and history. Tone changes can alter level;
a level-compensation policy needs explicit definition and measurement rather than
an assumed constant-loudness property. Physical labels such as bow pressure or
contact position need documented empirical mappings before claiming realism.

## Extraction and checks

1. Specify the three plan records and resolved-performance input contract.
2. Extract harmonic and contact-noise execution from the fused source into real
   children with typed state and shared transition schedules. Use current PCM and
   all internal stems as extraction evidence before changing acoustic behavior.
3. Add independently authored color/contact trajectories and instrument-specific
   control mappings. Version intentional acoustic changes and their expectations.
4. Repeat original isolated/context probes and the complete composition, including
   audio/video observation and timing verification.

Check shared strokes, unequal note durations, crossings, adjacent double stops,
explicit overrides, outgoing endpoint controls and editorial scope. Test tiny/odd
blocks, phase/RNG continuity, silent contact drive, persistent body/room tails,
bounded memory, failure cleanup, exact stem reconstruction and actual Config
substitution. Keep the legacy Wiggle profile and unrelated instruments covered.

The design was reviewed by the architectural advisor. Important corrections were
accepted: pitch belongs to per-string events rather than shared strokes; runtime
state stays in executing components; and body excitation routing is configured
per model. Node-generated/live modulation is outside the immediate use case and
would motivate a separate control-stream design when required.

Independent document/source review found no substantive inconsistencies. Before
extraction, specify transition-reference validation, override conflicts among
simultaneous events sharing a gesture, and typed-state cleanup semantics replacing
the current default `state.clear()`. These are enforced by plan validation, physical-string occupancy checks and the
`ComponentState.close()` lifecycle. The dictionary cleanup adapter remains for
existing components outside this extraction.


## Authoring and injection

Songs can declare `bow.colorCurve` and `bow.contactCurve` as records containing
`points`, each with relative `at` and `level`. See the complete original
[control study](../../examples/performance/bow-color-and-contact.song.json).
Color uses legacy color-control units (one unit is 0.25 dB per harmonic octave in
the current transfer function), not measured bow force. Contact is a dimensionless
multiplier. Explicit values on a shared stroke must agree; one explicit curve
applies to all its events. Otherwise constructor-injected performer defaults apply.
Effective instrument/note/stroke/editorial color adds and saturates at [-12,12].
Outgoing authored color/contact is frozen at its endpoint for handoffs; editorial
scope continues to be checked at the current absolute frame.

`EquipmentStudioConfig` exposes `get_bowed_harmonic_factory_class()`,
`get_bowed_contact_factory_class()` and `get_bowed_body_factory_class()`. Their
implementation IDs participate in the composed factory identity. New typed states
own phase/handoff, RNG/noise-filter, and body filter data separately. Static gain
and source algorithms remain empirical; independent curves enable authored tonal
motion without claiming a fitted pressure-to-tone or bow-friction law.

```sh
python -m submediant audio examples/performance/bow-color-and-contact.song.json build/bowed-hierarchy/demo.wav --studio studios/cello-room.equipment.json --binding examples/performance/grain-and-ember.binding.json --video build/bowed-hierarchy/demo.mp4 --fps 12
```


## Verified result

The default extraction preserves the complete original minute WAV and all 28
pre-existing float64 signals exactly; the expanded graph observes 40 signals.
Full video acceptance covers 61.969167 seconds, 744 frames and exact decoded
lossless PCM. The original control study is 9.969167 seconds including tail and
120 frames, with independently verified lossless PCM and AAC playback. The full
325-test suite passes with four skipped; independent review has no remaining
material findings. See [review evidence](../inspiration/cello-implementation-review.md).

Automatic interpretation is now selectable through four
[performance modes](performance-modes.md), separately from authored gesture controls.

The violin/viola/cello audition is now the
[accepted musical baseline](accepted-bowed-baseline.md). Its settings and local
source snapshot are frozen for later comparison with physical-learning candidates.
