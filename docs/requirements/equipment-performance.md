# Musical performances in equipment studios

## Motivation and ownership

A musical song contains parts and note events. A performance binding assigns
parts to equipment in a reusable studio. The studio owns equipment models,
connections, acoustic response and skin. This profile is separate from verified
Wiggle playback; imported baked graphs are not reverse-engineered into notes.

## Requirements

### EQP-01: Components and instruments

Components MUST be immutable typed definitions with typed musical/audio ports,
children and explicit internal connections. Instruments MUST accept musical
input and contain a waveform generator. Internal components MAY accept both
music and audio; their visibility MUST NOT imply external patchability.
The first implementations MUST include a string generator, internal finger-slide
component and a composed synthesized drum kit. Equipment definitions and
mutable performance instances MUST be separate. This is an authored sound
model, not a claim of measured real-instrument or named-studio fidelity.

### EQP-02: Musical input and bindings

The version-1 profile MUST use mono 24 kHz sample-frame timing. Notes MUST have
IDs unique within their part, exact integer start/duration frames (no booleans),
MIDI pitch 0–127, finite velocity 0–1 and a local voice ID. Same-voice overlap
MUST fail; polyphony across voices is allowed. Ordering MUST be by start frame,
voice ID and note ID. The authored duration MUST be explicit and contain all
notes. A slide MUST name the immediately preceding note ID on the same part/voice,
with its end exactly at the destination start and a different pitch; missing or
invalid predecessors MUST fail. Slide destinations MUST last at least two
frames. The glide spans the first min(960, duration) samples, inclusive from
the source's terminal bent pitch to the destination's effective bent pitch at
the glide's final frame; afterwards its authored bend curve applies unchanged.
Other voices MUST NOT affect a slide. String
phase/envelope MUST continue at a slide handoff. Pitch bends MUST be ordered
unique frame offsets within a note with finite semitone values from -12 to 12;
interpolation is linear, with zero bend initially unless an offset-zero point
is provided. Finger lift MUST add only a quiet configured open-string residual
on fretted notes, suppressed for slide handoffs and stopped by the next same-
voice note. Harmonic layers at 2×, ½×, 4× and ¼× MUST be configurable. String
partials MUST fade from 90% to 98% of Nyquist, becoming zero above that; a
fundamental reaching Nyquist MUST be rejected before rendering. Song parts
MUST declare instrument-family
requirements. Bindings MUST explicitly assign every part to a compatible
instrument; missing/duplicate bindings and unsupported kit notes MUST fail
before execution. Concurrent parts MUST NOT share one instrument instance in
this first profile. The same song MUST run unchanged in two equipment studios.

### EQP-03: Equipment and routing

The audio-port routing below describes the existing equipment profiles. The planned
opt-in strict profile follows [SIG-01–10](typed-signal-domains.md) for separate
Waveform/Audio domains and explicit conversions; it does not redefine legacy ports.

A studio MUST support configured instrument, amp, cabinet, room and mixer
instances. External connections MUST reference declared exposed audio ports,
carry explicit finite gains and form an acyclic graph. Musical ports MUST NOT
accept audio connections. Disconnected equipment and endpoints MUST fail
validation. Duplicate cable endpoint pairs and unconnected required internal
inputs/composite outputs MUST fail. A clean amp MUST support low/high cuts;
its finite causal phase response is part of the model, with no scheduling
delay. Fan-in is summed at the named input. Version 1 has mono audio,
zero added scheduling latency and finite declared release/response tails propagated
through the routing graph; output MUST retain the entire master tail. The
propagated tail MUST be at most 96,000 frames beyond the authored duration;
excess MUST fail preflight, never truncate. Declared tails include any
deliberate finite filter-state cutoff.
Feedback MAY exist inside a validated processor; external feedback is excluded.
Room response MUST be separate from background ambience (not implemented here).

### EQP-04: Injection, state and identity

Equipment factories, routing renderer, layout and video services MUST use pyiv
Config/constructor injection. A new Config and injector MUST be created per
session. Runtime components MUST receive resolved collaborators, not injectors.
Every render MUST start fresh device state. A device factory MAY compose internal
components through ordinary constructors; every primitive need not be injectable.
Output identity MUST include song, studio, binding, model versions, effective
injected factory/renderer implementation identities and format. Implementations
with different algorithms MUST declare different implementation IDs.
Built-in implementations use deterministic fixed seeds. An optional expected WAV
hash MUST be tied to that complete render identity, not solely to a song.

### EQP-05: Panels and observations

The compound-panel geometry, per-component compartments and complete display
coverage below govern the existing full-detail technical rendering family. New
intentional representations follow [RPF-01–10](rendering-profiles.md), including
explicit shown/abstracted/omitted/unavailable coverage and complete underlying
graph/provenance accounting. They MUST NOT quietly weaken the technical family's
checks or change its legacy fixtures. A new schematic may abstract descendants;
it MUST NOT claim their individual displays or topology were shown. Rendering
configuration and representation selection MUST NOT change audio execution.

Every declared panel element MUST have a stable component-instance path and a
resolved typed signal or setting reference. Recursive aggregation MUST preserve
all declarations, including internal slide/generator/kit components, through
visible content or explicit policy-hidden records (EQP-11). Layout MUST
expand or explicitly page; truncation and silently missing elements are errors.
Each top-level device MUST render as one compound panel. Each composite MUST
place its children in one rounded enclosure, separated by straight white
dividers. Its own controls MUST remain outside that child enclosure. Every
component MUST retain a distinct titled compartment and declared displays,
including components with no controls. Nested composites repeat this rule.
Actual connections crossing a divider MUST receive a directional marker;
unconnected neighbors MUST retain only their divider. Wire crossings MUST NOT
imply junctions or sums. Routes MUST avoid unrelated compartments and controls.
Arrows MUST represent only actual scoped internal connections, exposed audio
routes and musical part bindings. Adjacent unconnected components MUST NOT
have an invented arrow. Internal arrows MUST remain within their parent panel.
Group titles/ports MUST match the model; anchors MUST lie on their own boundary.
Every cable MUST have the correct direction/gain and distinct readable routing
labels or legend entries, including dry/room fan-out. Layout MUST expand the
compound panels to retain every declaration. Limits are
256 visible displays, 4096 declared display records and 4096 parameter records, 4096 observed
signals, 3840 pixels per canvas dimension, 24 devices, 128 external routes,
16 parts, 8192 total notes/strike/control events (4096 per part), 240 authored
seconds plus at most 4 seconds of source, early-path and processing tail. Banded
room fields may extend the total tail to at most 8 seconds. The renderer uses
disk-backed observations as specified in EQP-14. Oversized model, display,
route and duration inputs MUST fail before DSP. The batch reference renderer
MAY retain its separate 90-million-sample allocation guard.
Placement coverage, titles and display references MUST equal the declared
element set before audio executes. Panels MUST
observe the same execution that produces audio. Node/technique, equipment,
room-return and master observations MUST remain distinguishable, with sample
clock and read-only sample access. A skin changes appearance, never display coverage.

### EQP-06: Outputs and compatibility

Normal `audio` execution MUST accept the new song with explicit studio and
binding files, and MAY produce a full video from the same audio execution.
Audio-only runs MUST NOT require Pillow or FFmpeg. Alias protection and staged
WAV/video failure preservation MUST match STD-06, including binding/descriptor
inputs. Every started encoder MUST be reaped on failure. Publication replaces
each destination atomically, not as a two-file transaction. WAV audio is signed
16-bit. Every routed and recorded waveform MUST be finite; nonfinite input or
DSP results MUST fail without publishing media. Master magnitude above 1 MUST
fail rather than saturate. Conversion MUST use round-to-nearest, ties-to-even
on master * 32767, encoded as little-endian signed 16-bit. Video audio MUST decode
sample for sample to that WAV. Export MUST use lossless ALAC at mono 24 kHz;
compare the entire decoded s16le stream, including its sample count, with the
WAV payload. No resampling, timestamp trimming or codec-padding removal may
hide a discrepancy. Frame count is checked independently as
ceil(samples*fps/24000).
Legacy songs/albums/excerpts MUST retain their existing APIs, pins and behavior.

### EQP-07: Cabinet resonance and amplitude decay

Cabinet body modes MUST be typed data with integer frequency 20–999 Hz, amplitude
T60 0.02–1 seconds, and resonant gain 0–2. Each finite mode kernel MUST be a
causal sinusoid multiplied by exp(-ln(1000) * t / T60), faded to zero over its
final 5 percent, then normalized independently. Its stated response gain is
the magnitude of the completed, faded kernel's discrete-time frequency response
at the configured modal frequency. Zero gain MUST produce zero modal output. A mode's
tail MUST be ceil(T60 * 24000) - 1 frames. Dry filtering MUST remain separate
from the modal sum; no whole-cabinet normalization may attenuate dry gain.
With no modes, the existing FIR response/output samples and tail metadata
(len(taps) - 1) MUST remain identical. Model
identity, frequencies, T60 and gains MUST be visible; filter, modal outputs and
summing stages MUST correspond to actual processing and observations. An
'authored cedar-style' name MUST NOT imply measured wood/acoustic fidelity.

Guitar pluck strength/decay and harmonic damping MUST be validated model-owned
parameters: strength s in [0, 0.8], pluck decay tau_p in [0.01, 1] seconds,
harmonic decay tau_h in [0, 10] seconds (zero disables damping). Define
P(age) = 1 - s + s * exp(-age / tau_p). An ordinary note's amplitude is
level * velocity * attack * exp(-t / body_decay) * P(t), where attack is
min(1, (offsetFrames + 1) / 100). At a slide handoff, amplitude is
previous_terminal_amplitude * exp(-t / body_decay) * P(age0 + t) / P(age0),
where age0 is the existing excitation age. Harmonic ratio r is additionally
scaled by exp(-max(0, r - 1) * age / tau_h) when damping is enabled. A slide MUST preserve excitation age, amplitude and harmonic
history, rather than retriggering a fresh pluck. Level displays MUST use fixed
references across time: raw waveform, RMS bar/history over -60..0 dBFS and a
numerical peak/RMS readout. Display smoothing MUST NOT change the audio.
Sustained-note tests MUST establish falling RMS and faster upper-partial decay;
modal tests MUST establish frequency, gain and decay slope, not just nonzero
samples. The decay oracle uses a 330 Hz, T60=0.4-second mode: compare RMS of
kernel samples [960,1680) and [5760,6480) at 24 kHz. Their 0.2-second separation
is exactly 66 cycles, both windows precede the final taper, and their ratio
MUST equal 10^(-3 * 0.2 / 0.4) within 1e-9. Test pluck/harmonic continuity on a
slide with nonzero pluck strength and damping, as well as the zero/default case.

### EQP-08: Device skins and physical numeric controls

An independently patchable equipment definition MAY declare a typed skin.
Resolution MUST be device override, then render-level fallback, then studio
default. All internal component groups MUST inherit the root device's resolved
skin; internal skin fields are unsupported and MUST be rejected. Visual nesting MUST NOT create new independent overrides or external ports.

SkinDefinition MUST include a typed rendering family. Equipment painting MUST
invoke the selected family's injected renderer for groups, controls, signal
displays, ports and connections; a palette alone is not a rendering strategy.
The generic diagram painter MUST require the explicit diagnostic skin. The
guitar family MUST provide glossy wood/binding, distinct nested sub-panels,
knobs and sliders, and geometric seven-segment numeric readouts. Materials MAY
be generated procedurally but MUST remain deterministic and behind content.

Numeric settings MUST have typed value/unit metadata. Adjustable controls MUST
have a declared kind and meaningful model bounds; those bounds MUST share their
source with model validation. A plain numeric readout MUST NOT invent a control
range. Declared parameter values MUST remain exact, including sign and decimal
precision; insufficient space MUST fail preflight rather than truncate.
NumericDisplay is for declared parameters; result-derived metric strings are
separate summaries, not parameter text. RMS uses one decimal dB. Peak uses
three fixed decimals for zero or [0.001,1000), and three-decimal scientific
notation outside that interval. Metrics reserve at most seven dB characters
and ten peak characters before DSP; stable RMS scaling MUST avoid overflow.
Standard dynamic metrics use this bounded envelope. Compact/tiny metrics use
the explicit three-digit RMS-percent policy in EQP-09. Insufficient metric space MUST fail preflight, and direct
board creation MUST recheck the selected renderer against the compiled layout.
Widget coordinates/minima are integer pixels including labels, borders and
padding; dimensions round upward where needed. Waveform, history, RMS bar,
numeric readout and optional VU content regions MUST be disjoint and remain
inside their approved rectangle. Decorations may occupy backgrounds only.

Layout MUST measure widgets using the selected renderer before DSP, including
render-level fallback changes. Skin factories/painters MUST use Config and
constructor injection; board constructors MUST NOT create hidden injectors.
No Pillow import may be required for skin selection or size measurement.
Mixed skins MUST preserve all panel/connection declarations and actual signal
references. Internal connection painting is owned by its enclosing root device;
external audio by its source device, and musical bindings by their target. Changing only skins MUST leave WAV bytes unchanged. Legacy Wiggle
painters MUST reject unsupported families before playback; existing Atomcore
and LED City behavior MUST remain compatible.

### EQP-09: Ranged values, six strings and cumulative presentation

Configurable numeric equipment values MUST be immutable RangedInteger or
RangedFixedFloat objects carrying bounds, units, exact fixed-point precision
and one-to-three-digit capacity. Fixed-point values MUST store integer ticks.
The decimal point and sign do not consume digits; removable leading/trailing
zeros MAY be omitted to fit. Validate the whole supported range. Authored
values with excess precision, booleans, nonfinite inputs or incompatible range
specifications MUST fail; construction MUST NOT silently round. JSON ingress
uses base DSP units; exact power-of-ten conversion MAY select display units
(e.g. 4800 Hz becomes 4.8 kHz; 4801 Hz fails a 0.1 kHz specification).
Computed DSP coefficients/samples, timing/frame counts, indices/counts, seeds,
note/event contracts and legacy Wiggle data are outside this parameter change.
DSP MUST explicitly extract primitive values at its boundary.

The legacy guitar MUST contain six separately routed string composites. New
concrete stringed instruments MUST declare and validate their own string count
as specified in EQP-15. Every string MUST have its
own generator, slide and finger-lift processors and observed signals. Shared
neck/bridge volume and tone controls MUST process the summed strings, with a
real additive pickup sum. Volume 10 is unity; tone 10 is bypass. No automatic
normalization is permitted. Active tone filtering MUST retain its finite tail; muted paths MUST NOT extend
the output merely because their tone setting differs. New
algorithms MUST change their implementation ID; prior new-equipment PCM pins
are not promised across this version change.

Presentation MUST be STANDARD, COMPACT or TINY. An owner's explicit compact
children declaration increments inherited presentation once: standard becomes
compact; compact/tiny becomes tiny. Intermediate standard declarations preserve
inherited presentation. Count declarations, not tree depth. The declaration
MUST NOT affect the owner's own controls. Two or more compact declarations
MUST saturate at tiny. Skins MUST own all three presentations:

- Standard uses the selected skin's normal controls and signal displays.
- Compact retains labels and two/three-digit seven-segment readouts without
  knobs, faders or large plots. Point/sign are excluded from the digit count.
- Tiny renders only name and value (including units) together as ordinary text.
  It MUST preserve readable text, wrapping instead of truncation.

All modes MUST preserve exactly the same component/display identities, values,
units, signal sources, ports and real connections. Enclosure/divider, packing,
containment and routing rules apply in every mode. Compaction MUST NOT hide a
component or aggregate its declarations away. The guitar's root controls stay
standard. The string bank explicitly adds a compact-children declaration so
its six string composites and processors can use the text aggregation in
EQP-10. This declaration is model data, not a layout heuristic.
Compact/tiny signals MUST show actual frame RMS in percent of full scale:
two decimals up to 9.99, one decimal up to 99.9, otherwise integer up to 999.
Quantization is explicit ties-to-even; readings above 999 use `---` overrange,
never silent clipping. These summaries MUST NOT alter the underlying samples.

### EQP-10: Flowing text aggregation

A tiny leaf panel MUST render as rich text. A nonstandard composite whose
children all qualify as text panels MUST aggregate recursively into one
wrapped text block. Standard controls MUST remain in their standard layout;
aggregation MUST NOT add compact declarations or change execution. Parent
titles and own values MUST remain present. The enclosure/divider rules in
EQP-05 apply outside these text blocks; inside them, titled text fragments
replace separate rectangles and `|` replaces the organizational divider.

Labels and component titles MUST be bold; values and units MUST be normal
weight. Text MUST wrap at spaces, never split a word or truncate it. An
unbreakable word that does not fit MUST fail preflight with a clear error.
A pipe MUST remain with the preceding content rather than orphan at line start.
Sibling leaf text panels MUST be joined by ` | `. A parent combining these
inline groups MUST join children with a newline. A parent combining groups
that contain structural newlines MUST join children with a double newline.
For mixed children, use the highest structural level; further levels saturate
at double newlines. Soft wrapping caused by available width MUST NOT change
these structural separators.

Text MUST be compiled to typed words/breaks with component/display references
and fragment rectangles. Every non-hidden title and declared field MUST remain
visibly represented; EQP-11 is the sole explicit suppression exception. Bounding rectangles MAY overlap for wrapped text siblings;
actual text fragments MUST NOT overlap. Exact group/display identity, numeric
values, units and signal sources MUST remain unchanged. Invalid or replaced
text tokens/fragments MUST fail validation before DSP.

Every non-hidden connection MUST appear exactly once in either a routed cable
or an explicit textual source.port/target.port link. EQP-11 defines the only
exception for hidden implementation wiring. Textual links MUST retain
the original scoped connection identity. Text arrows MUST distinguish audio
(`->`) and musical (`~>`) links. A pipe MUST NOT imply signal flow. Connections
entering/leaving a text block MUST retain distinct declared boundary ports;
internal text fragments MUST NOT create new independent sockets.

Requested-video preflight MUST measure with the selected painter's actual
regular/bold fonts and paint with those same fonts. Audio-only planning MUST
remain independent of Pillow/FFmpeg. Conservative pure metrics MAY be used
for that plan; direct board creation MUST revalidate actual glyph bounds.
Dynamic readings MUST reserve their maximum-width slots before DSP, including
all supported digits, decimal and overrange forms. Painting new readings MUST
NOT reflow, overwrite cached zero values or alter observations/audio.

### EQP-11: Parent-controlled hidden tiny detail

A component MAY own a typed DescendantVisibility policy with optional
`mute_tiny_from_depth`. The default MUST be None (no hiding). A configured
relative depth MUST be an integer 2–7, rejecting booleans; this follows the
existing maximum component path depth of eight. Depth two means grandchildren;
parents MAY choose a larger depth for further descendants. This is visual
hiding, never an audio mute.

Derive effective presentation modes from the original, complete tree. A policy
MUST hide only subtrees whose entire effective presentation is TINY and whose
root is at or beyond the configured relative depth. It MUST NOT hide the
controlling parent, its immediate children, or STANDARD/COMPACT subtrees as a
whole. Hiding MUST NOT recompute or expand presentation modes. The first
applicable ancestor policy MUST own the hidden subtree; records MUST be
disjoint, deterministic and retain original paths, definitions and controllers.

Each nearest visible parent MUST show a summary with hidden component and field
counts. The rendering SHOULD use one summary rather than repeating hidden
component titles. Full hidden paths/titles MUST remain in projection metadata.
Settings/readouts of visible children MUST remain intact. Separators MUST be
derived from the visible text hierarchy, independently of the original mode
calculation and soft wrapping.

Visible and policy-hidden component/display identity sets MUST be disjoint and
their union MUST equal the full declarations. The same rule applies to real
connection identities. Only wiring wholly within a hidden implementation,
including its internal attachment to the retained parent's declared interface,
MAY be recorded as hidden-internal. Existing exposed parent ports and routes
MUST remain represented. A dependency between a hidden child and a still-visible
sibling MUST NOT silently disappear: preserve an explicit boundary projection,
or reject the unsupported partial projection. Summary markers MUST NOT create
new patchable sockets or imply audio summing.

Derive the expected projection independently of the injected layout and compare
it before DSP. Missing/replaced records, extra omissions, altered counts or
missing visible summaries MUST fail validation. Direct board creation MUST
recheck the policy and complete visible-plus-hidden display accounting.
The declared display limit includes both visible and hidden fields.

Execution MUST still use the complete original graph, notes, parameters and
signal capture. Enabling/disabling this policy MUST leave WAV bytes, all
captured signal paths and samples unchanged. Skin selection MUST NOT change
which identities the policy hides. An empty policy MUST restore full detail.
For guitar data, `stringDetail: {"muteTinyFromDepth": 2}` owns the policy on the
string bank: six strings' tuning/output summaries and bank routes remain;
each string's generator, slide and lift implementation detail may hide.

### EQP-12: Compact tabletop hardware presentation

Studios MAY select typed `layoutStyle: "tabletop"`; `compound` remains the
existing detailed layout. Tabletop placement MUST use each selected skin's
measured widgets and variable-sized module bounds, not a shared maximum width.
A deterministic packing algorithm MAY prioritize signal order; it need not be
globally optimal. Modules MUST receive small deterministic positive/negative
angles. One authoritative pose MUST transform the entire panel, controls,
sockets and plug axes. Rotated module envelopes MUST fit the reserved tabletop
area without overlaps, including connector clearance. The jewel case/legend
column MUST remain reserved throughout packing/routing.

Reuse physical cable and 1/4-inch plug primitives through the selected skin.
Only real exposed routes MUST receive physical cables. Internal component links
MUST remain inside their containing module. Route physical curves through
reserved gutters, then validate every flattened segment against rotated module
bounds expanded for jacket/clearance. Incident modules MAY be approached only
through their socket corridors. Actual plug-tip endpoints MUST match the same
pose used for painting. Unsupported placements MUST fail before DSP; do not
shrink below widget minima or allow cables to obscure controls. Musical event
cables MUST remain visually distinguishable from audio cables.

A guitar MAY select `showComponents: false` to render its exposed interface and
selected readouts. This presentation projection MUST reject hiding standard
child controls; the current compact/tiny implementation interior is eligible.
Record all omitted component/display/connection identities without adding
hidden-detail text to the normal surface. Preserve exposed ports and actual
execution. This temporary view selection MUST NOT be treated as a parameter
binding mechanism. It supersedes depth hiding for the checked-in tabletop demos.

`stringLeds: true` MUST surface six separately labeled LED strips on the guitar.
Each MUST read the actual corresponding string composite output (generator,
slide and lift included) from the WAV-producing execution, not MIDI/note
activity or copies of the summed output. Use fixed -60..0 dBFS RMS scaling;
never auto-normalize each strip. Keep the four guitar knobs and main signal
display on the surface. Rendering alone MUST change no audio or signal samples.
All hardware painting MUST remain selected-skin-owned and constructor-injected.

### EQP-13: Fretting-pressure articulation

Authored pitch bends MUST remain timed `bends` points in the musical note data.
The instrument MAY add a separate, parameterized pressure envelope to fretted
notes. `pressureCents` MUST be a ranged 0–20 cent value at 0.1-cent precision;
`pressureSettleMs` and `pressureLiftMs` MUST be ranged integers 5–150 ms. Default
pressure depth MUST be zero for compatibility. Checked-in demos MAY select a
subtle six-cent depth with 35 ms settle and 25 ms lift.

The pressure offset MUST start flat, ease smoothly to zero, and ease flat again
at finger lift. Add it to the authored bend curve before frequency/phase
integration. Exclude open strings. Slides MUST preserve effective pitch/phase:
skip a new attack dip on slide destinations and the release dip on their
sources. `fingerLift: false` MUST suppress the lift dip. On short notes,
overlapping settle/lift curves MUST stay within the configured depth. Preserve
per-string isolation and all existing envelope/harmonic/tail behavior. Change
the guitar factory implementation ID when introducing this articulation.

### EQP-14: Disk-backed performance captures

Normal equipment WAV/video export MUST retain observations in one global cache
of at most 30 million float64 samples, spilling older chunks to private temporary
files. An extent MUST contain at most one million samples. Cache limits apply
across signals, not per signal. Incoming windows MUST be coalesced into extents
of the configured chunk size (limited by cache capacity), with a partial extent
allowed at signal end. Disk eviction MUST write complete extents rather than
individual incoming samples or undersized processing windows. Small configured caches MUST force real eviction
and exact read-back. Service-owned SpoolOptions and the executor MUST be injectable
through EquipmentStudioConfig. Resource tuning MUST NOT change sound identity.

Normal export MUST use the bounded block lifecycle in EQP-20. The independent
whole-array renderer MAY remain as a test oracle, with its existing allocation
guard. Both paths MUST preserve execution order, zero padding, signal identities,
valid lengths and quantization. Custom composites MUST provide an explicit
compatible execution plan or fail rather than bypassing overridden processing.
Effective injected leaf factories MUST execute.

Video/history and final WAV writing MUST consume bounded slices. Readers MUST
NOT implicitly materialize entire captures through NumPy conversion. Successful
results MUST own their temporary files and provide close/context-manager cleanup;
reads after close MUST fail. Disk, validation and export failures MUST clean the
store and preserve staged-export guarantees in EQP-06. Extent metadata MUST be
bounded. Tests MUST prove exact WAV equality on acceptance fixtures and bounded
per-signal numerical error under eviction,
nondefault filters, custom factories and failure cleanup. Acceptance MUST measure
batch/spool peak memory in separate processes and compare full-minute hashes.

### EQP-15: String-owned synthesis and instrument families

The following recipe-specific ownership/topology rules apply to the legacy generic
guitar, simple electric and bass implementations. Current physical Cedar follows
PMO-09 in [physical-modeler.md](physical-modeler.md): it shares the semantic
plucked-instrument role, owns the packaged effective model, and exposes actual
string drive plus level instead of obsolete recipe controls. Its native default
level MUST be 0.5; exact accepted audition replay MUST explicitly use level 1.


A string MUST have one immutable validated definition owning its open pitch
and synthesis voicing: envelopes, partial levels, pressure, slide and lift
response. Instrument tuning MUST derive from those strings, not an independent
second value. The runtime MUST provide an abstract GuitarString contract and a
shared synthesized implementation supplied by a Config-injected string factory.
Each string/performance MUST receive a fresh execution instance. The effective
string-factory implementation identity MUST participate in render identity.

The 4x overtone and 1/4x subharmonic MUST be optional through explicit ranged
levels; zero MUST disable their synthesis work. Synthesis MUST use procedural
waveforms and MUST NOT require recorded instrument samples. Preserve the
existing partial ordering, phase and deterministic noise behavior. Added layers
MUST retain headroom checking rather than automatic normalization.

The definition hierarchy MUST separate abstract stringed instruments, electric
and bass roles, abstract cedar/solid-wood bass families and concrete models.
Abstract families MUST NOT instantiate incomplete models. Concrete models MUST
declare their string count and own a matching consecutive string-ID collection.
Bass families MUST NOT hard-code four strings; a future concrete five-string
model MUST be possible, including MIDI 23 open B. Construction, musical binding,
observation and LED selection MUST use the actual validated strings. Missing
voices MUST fail before DSP. Builtin concrete examples MUST include four-string
cedar/solid-wood basses and six-string cedar/simple electric guitars.

Cedar models SHOULD default to richer enabled 4x/1/4x layers. The simpler bass
and electric models SHOULD share darker voicing, greater pressure detuning and
more lift resonance. These are authored defaults, not universal claims about
materials or fixed hidden parameters. A one-pickup bass MUST have one actual
pickup path and two effective controls; unsupported bridge settings MUST fail.
Family finish/skin work is separate from the string synthesis contract.

The legacy flat guitar constructor/JSON MUST resolve once to complete owned
string definitions and retain exact PCM and observations. Compatibility
properties MAY read that resolved data; flat parameters MUST NOT remain a
parallel authoritative DSP model. New string records MUST validate unknown
fields, values, precision, voice count and identity. Model/factory identity MAY
change for this representation migration; prior legacy Wiggle pins MUST remain.

### EQP-16: Parent-owned parameter and power projection

Parameter owners MUST declare immutable typed slots, direct-child published
aliases and ranged values independently of display text. Parent bindings MUST
resolve to effective typed equipment definitions before factory construction.
Factories and panel generation MUST consume that same effective stage. The
normal path MUST inject ParameterResolver through Config; its implementation
identity MUST participate in the pin. Raw and effective definitions are successive
stages, not separate authoritative DSP parameter stores.

Unbound slots MUST retain their child controls. A binding MUST remove the child
control and MAY expose one named parent control; a hidden binding MUST publish
no alias. Higher parents MUST traverse published aliases. Conflicting assignments,
unknown paths, partial fan-out, mismatched units/ranges/precision and incompatible
fan-out defaults MUST fail. Resolution MUST retain leaf identity, binding owner,
exposure, requested value, forwarding origins and previous ownership. Resolved
controls MUST equal their effective DSP values. Typed reconstruction MUST NOT
use arbitrary string-path setattr or infer slots from NumericDisplay text.

Parents MAY independently select power_displays using typed DisplayElement /
SignalRef records. Those requests MUST reference their own component tree and
MUST NOT alter audio. Empty implementation groups MAY collapse only after all
parameters have been explicitly bound/hidden and signal displays omitted. An
unbound visible control MUST NOT disappear through aggregation. The existing
legacy flat guitar view without bindings MAY retain its bounded presentation
adapter; modern family definitions MUST use resolved ownership.

### EQP-17: Reusable hardware families

Skin precedence MUST be instance override, family choice, render fallback,
studio default. Cables MUST NOT propagate skins. Amp, mixer, drum-machine and
white-resin render families MUST use injected selected-skin painters and measure
their real widgets before DSP. Amps MUST share a matte textured black material,
amp knobs/seven-segment readouts and an analog output meter driven by actual
samples. Drum-machine panels MUST share this hardware material while rendering
distinct per-piece activity pads. Bass/simple-electric resin panels MUST use a
glossy refrigerator-white finish and real string output strips.

Concrete guitar and bass amp families MUST share processing and skin while
fixing their own low/high cuts: 70/4800 Hz and 30/3200 Hz respectively. Fixed cuts
MUST remain validated and recorded but normally hidden; conflicting serialized
or programmatic settings MUST fail. The generic configurable legacy amp remains
supported. Every amp instance MUST own independent runtime state.

The channel mixer MUST expose independent actual input channels, trim, three
functional EQ bands, faders and actual channel/master meters. Channel strips
MUST have straight white separators and a shared rounded enclosure, with parent
controls outside it. Parent-bound static EQ values MAY be hidden. Audio summing
order and finite EQ tails MUST remain explicit. The Numark image is visual
inspiration, not a hardware-emulation claim. Tabletop content width MAY be
validated studio data. Cable escape MUST clear rotated padded bounds and final
flattened paths MUST avoid unrelated modules and musical-input cards.

### EQP-18: Articulated procedural percussion

Percussion MUST have typed strike events independent of pitched-note duration:
piece ID, stable event ID, frame and velocity. Cymbal strikes MUST additionally
declare bell/bow/edge. Hi-hat open/closed position MUST persist and affect existing
rings. Supported cymbal chokes MUST target a piece and use a declared finite
release. Position/choke controls MUST precede same-frame strikes; equal-priority
events MUST preserve authored order. Same-piece strikes MAY overlap naturally.
Polyphony MUST be bounded using the same voice-lifetime policy as DSP, including
closed-hat decay and choke release. No voice stealing or convenient truncation
may hide an excess or shorten a declared tail.

The model MUST include abstract tuned drums, abstract snares with resonant-head
and wire/contact contributions, abstract cymbals with parameterized excitations,
and a coupled two-plate hi-hat. Observations MUST represent actual computed
contributions; a joint fitted hat response MUST NOT be presented as independently
measured top/bottom plate signals. Concrete rock pieces MUST include kick,
high/low/floor tom, snare, hi-hat, crash and ride. Snare ghost/accent articulation
MUST be independent of strike strength. Piece tuning, coefficients and finite
lifetimes MUST be validated immutable data, not song-name DSP branches.
Synthesis MUST be deterministic and procedural, without recorded-hit playback.

The default Rock model MUST use version-two coherent acoustic algorithm/profile
pairs adapted from the checked-in Dot study. Full-precision fitted coefficients
MUST remain separate from ranged user controls and carry source/provenance pins.
Unmeasured floor-tom transpositions and alternate strike-zone voicings MUST be
identified as authored adaptations. Explicit serialized modelVersion 1 MUST
retain its previous algorithm. A versioned Pocket adapter MUST preserve existing
note duration, tuning, RNG, output length and exact WAV. Historical Pocket
cymbal strikes map to bow; unsupported new articulation MUST fail.

The kit MUST expose each named piece after the shared kit-level setting.
An aggregate output MAY remain for compatibility and sends; its original
summation arithmetic MUST remain unchanged. Per-piece gains MUST share one
resolved parameter source. Actual piece, wire/contact, hat ring/wash, amp-return
and master signals MUST come from the WAV-producing execution.

A fixed natural-hit preparation stage MAY retain bounded algorithm scratch for
whole-hit calibration/FFT excitation. Its injectable options MUST preflight a
conservative per-algorithm bound independent of song duration and polyphony;
the default allowance is 32 MiB. It MUST prepare sequentially and spool generated
contributions with batched checked writes, retaining only bounded playback
windows in RAM. Future chokes MUST NOT alter calibration or earlier samples.
Cancellation and errors MUST remove private preparations. This exception does
not permit whole-song/whole-note arrays in normal streaming execution.

### EQP-19: Authored rock ensemble acceptance

A checked-in 80-second song MUST use explicit up/down strum data, lead noodling,
a progression-following bass part, drum-fill intro, rock backbeat and closing
fill, plus an eight-bar lead rest with a melodic bass feature and restrained
rhythm accompaniment. The lead MUST return after the feature. Strum expansion MUST validate direction, spread, strings, pitches, bounds
and same-string overlap. It MUST occur at the musical-data boundary, not through
song-specific DSP. Instruments MUST join after the count-in. The reusable studio
MUST route guitar/bass through their own amp families. The historical mono fixture
(`studios/session-ensemble-mono.equipment.json`) MUST retain separate console
channels for every drum/cymbal and its observed room return/master; aggregate and
individual dry outputs MUST NOT be accidentally mixed in that arrangement.
The current microphone/stereo recording example MUST instead follow
[REC-01 through REC-07](recording-capture.md), using one aggregate kit emitter,
one dedicated kit microphone and four microphone console strips.

Normal audio/video execution MUST use spooled storage and one execution per
export. Acceptance MUST verify finite unclipped WAV, all distinct stems, intro
silence on guitars/bass, entire decoded ALAC PCM equality, exact video frame
count and timed proof frames, and a non-silent AAC playback derivative. Media,
caches, proofs and reports MUST remain ignored build artifacts. Full tests,
Pocket parity and original Wiggle single/album pins MUST pass.

### EQP-20: Scoped history and bounded block DSP

Every built-in waveform component MUST inherit the common AudioComponent block
contract. Per-input lookback defaults to zero. Runtime instances MUST persist
across blocks; algorithm state (phase, RNG, envelopes, convolution kernels) MUST
be separate from retained audio history. Generators MUST produce current spans,
including long notes, without allocating a whole-note waveform. The bounded
natural-hit calibration exception in EQP-18 is permitted; its playback MUST still
produce current blocks.

Normal export MUST execute bounded blocks in the existing dependency order.
Offline node-major execution MAY retain upstream recordings on disk. History
leases MUST share the spool backing rather than duplicate complete recordings.
Absolute reads MUST reject lookahead, undeclared history, expired/released
buffers and invalid clocks before reading storage. Known pre-start/end regions
MAY be zero-padded; unavailable valid data MUST fail. Large historical reads
MUST be tiled. All output ports and original signal lengths MUST be preserved.
Parent nesting alone MUST NOT impose history retention on descendants.

The shared cache budget MUST include unfinished route and output pages.
Cached and pending pages MUST reuse fixed-capacity backing storage; public
observation arrays MUST remain unchanged after that storage is recycled.
Writes MUST remain batched. History, block and extent sizes MUST be independently
owned service options, injected through Config. Final PCM, observer capture and
processing-history lifetimes MUST remain distinct. Exceptions, cancellation and
encoder failures MUST release leases, staging pages, algorithm state and private
files. Unsupported custom whole-array overrides MUST fail before any DSP runs;
they MUST NOT silently inherit a different block algorithm.

Tests MUST establish an independent pre-refactor waveform baseline before
changing execution, record/fix discovered pre-existing defects separately, and
freeze the oracle hashes. The same timing/routing assertions MUST then run on
blocks around impulses, notes, bends/slides, chokes, releases, unequal branch
ends, nested fan-out and serial delays. Tests MUST cover stale windows, eviction,
cleanup, long-source allocation and partial FFT partitions. Exact arithmetic
paths MUST remain exact; FFT operation-order differences MAY use at most 2e-12
absolute error with zero relative tolerance. Acceptance fixtures MUST retain
exact quantized PCM/WAV across tested block sizes. Renderer profile identity
MUST describe the new execution implementation; old pins MUST NOT be rewritten
to conceal drift. Imported Wiggle execution remains unchanged.

Memory acceptance MUST measure short and long runs separately from video and
report retained-cache capacity separately from process peak memory. Fixed block
scratch space, active kernel/state storage and bounded event/extent metadata
MUST be included in the explanation; a cache bound MUST NOT be presented as a
total-process memory ceiling.

## Acceptance

- `tests/test_tabletop_equipment.py` MUST cover pose/socket alignment at both
  angle signs, actual cable clearance, real per-string signals, unchanged audio
  across layouts, pressure boundaries and composition with authored bends.
- `tests/test_panel_visibility.py` MUST cover default full detail, depth/type
  validation, unchanged audio/signals, original-mode eligibility, overlapping
  policies, preserved boundary routes, exact accounting and rejected omissions.
- `tests/test_text_flow.py` MUST cover separator levels, space-only wrapping,
  bold/normal runs, substituted fonts, overlong words, fixed dynamic slots,
  entering/leaving routed links and exact text/diagram coverage.
- `tests/test_compact_panels.py` MUST cover propagation/saturation, unchanged
  coverage, parent-control separation and real divider markers on wrapped grids.
- `tests/test_six_string_guitar.py` MUST cover isolated strings, additive pickups,
  volume/tone bypass and finite tone tails.
- `tests/test_device_skins.py` MUST cover root inheritance, fallback precedence,
  actual factory/painter use, distinct render families, numeric precision,
  oversized selected-skin preflight and unchanged audio.
- Focused unit tests MUST cover invalid notes/ports/cycles/bindings, instrument
  invariants, same-voice slide behavior, tails, repeated/session isolation,
  real injected factory use and rejected incomplete layouts.
- Tests MUST distinguish generator, slide, lift, amp, room and master signals
  by their actual samples; reject unresolved/replaced display sources, verify
  read-only buffers and unchanged references/coverage under skin changes.
- One short checked-in musical score MUST run with two checked-in studios and
  separate bindings. Outputs MUST differ while the score bytes remain identical.
- Both full videos MUST preserve declared panels and decoded PCM, and their
  report MUST record render/WAV identities, samples and frame counts.
- Run the complete existing suite; rerun the canonical legacy single and album
  audio pins. All generated media/reports/caches MUST stay under ignored build/.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).
Design and commands: [equipment studios](../architecture/equipment-studios.md).

### EQP-21: Separate patch terminals and standard-length cables

Each exposed tabletop connection MUST have its own visible terminal at both ends,
including fan-in to a shared logical input and fan-out from a shared output.
These terminals MUST preserve the underlying logical endpoints and DSP routes.
Allocation MUST be deterministic and reserve room for unused visible ports.
Sockets, plugs and cable endpoints MUST share the module pose transform.

Cable-to-cable overlaps, crossings and shared runs MAY occur. Each wire MUST
have a deterministic, distinguishable jacket color within its scene; overlaps
MUST NOT create logical junctions. Cables MUST NOT pass over or underneath any
component footprint, including source and target components except their narrow
connector corridors. Validate actual curved centerlines with clearance for jacket,
outline and shadow, not just route waypoints. Existing internal flow diagrams
retain their scoped connection contract.

A constructor-injected cable policy MUST provide a positive ordered nominal
length inventory, one illustrative scene scale and a length tolerance. Audio leads MUST have fixed quarter-circle terminal bends aligned with the jack
normal, followed by a tangent continuation into the routed body. The destination
terminal MUST be constructed outward and reversed. Drape and slack fitting MUST
preserve these terminal shapes. Musical/performance links MUST instead use
orthogonal schematic paths without coils or physical length metadata. Their
dash phase MUST use accumulated distance across corners and reach the plug. Each
physical audio cable MUST match an inventory length measured on the actual painted
centerline between its plug tips. Excess MUST be part of that continuous path,
using curved coils in available space. Long spans SHOULD have modest smooth
curvature and continuous entry/exit tangents; tight clearances MAY retain flat
feeders. Coils SHOULD allow mildly oval shapes rather than rigid perfect circles.
Successive turns SHOULD differ in radius
so stored slack is visible. Decorative disconnected coils and per-cable scale
changes MUST NOT substitute for actual slack geometry. Length labels MUST disclose
the illustrative scale; the scene is not a measured physical installation.

Tabletop module and outer padding SHOULD use approximately one-third of the
former dedicated-lane layout. Widget minima, socket spacing, component clearance,
readable legends and the reserved cover area MUST remain intact. Coils MUST NOT
require a permanent bottom slack strip or force all cables into neat parallel runs.
An infeasible bounded route/coil search MUST fail explicitly before DSP.

Acceptance covers shared-port fan-in/fan-out, rotated sockets, unused ports,
corrupt allocations and lengths, permitted overlapping cables with distinct colors,
curved component avoidance, multi-turn coils, impossible inventories, deterministic
enumeration, injected policy, compact scenes and unchanged audio.
Video identity MUST distinguish the resulting geometry without changing WAV pins.

### EQP-22: Layout-only rows and columns

Components MAY declare a typed, nested `arrangement` independent of the audio
component tree. `RowContainer` MUST stack rows top-to-bottom; `ColumnContainer`
MUST place columns left-to-right. The existing `ChildLayout.COLUMN` convention
MUST retain its meaning for declarations without an arrangement.

`DisplayItem` and `ChildPanelItem` MUST reference every owning display and direct
child exactly once. Unknown, duplicated, missing, untyped and excessive-depth
references MUST fail before DSP. All direct child references MUST belong to one
child-only `ChildPanels` region, rendered with the existing rounded enclosure
and straight sibling dividers. Parent controls MAY surround that region through
nested containers, and MUST remain outside its enclosure. Containers MUST NOT
create component paths, ports, signals, parameter ownership, compact declarations,
skins, DSP nodes or connections.

Both compound and tabletop layouts MUST use selected-skin measurements, preserve
natural sizes and declared order, and reject canvas overflow without silently
wrapping or shrinking. Empty regions resulting from authorized visibility
projection MUST consume no space. Parameter projection MUST transform references
alongside explicitly removed or surfaced fields, retaining exact effective
coverage; it MUST NOT conceal an authored invalid reference. Text aggregation
MUST preserve any retained explicit arrangement below it. Layout-only changes
MUST preserve audio and observations; resulting diagram geometry MUST participate
in video identity, including orientation even when geometry is unchanged. Existing
hidden-detail summaries MUST remain visible exactly once beneath arranged content,
measured by the selected skin and outside the child enclosure. Vertical LED displays MUST be measured and painted by the
selected skin, observing the same signal as horizontal displays.

The compact string-family interface MUST preserve declared string order and
pickup count. Bowed per-string strips MUST observe the existing bank outputs
before the common body response with fixed meter scaling. Output, pitched, bite
and body diagnostics MUST remain distinct unless explicitly excluded by the
owner's power projection. Full child-panel declarations and inherited family
skins MUST remain intact. Parent projection MUST precede arrangement so hidden
power displays are not reintroduced.

Acceptance: `tests/test_string_panel_arrangement.py` covers four/six-string
families, bowed full/hidden views, power projection, and exact signal/audio
identity preservation. The accepted trio WAV remains pinned separately.
`tests/test_panel_arrangement.py` covers both layout paths, nested
geometry, surrounding controls, child enclosures, bounded validation, projection,
compact inheritance, real string/bar outputs and exact WAV/observation parity.
See [panel arrangements](../architecture/panel-arrangements.md) and the
[equipment development skill](../../.cursor/skills/equipment-studio-development/SKILL.md).

### EQP-23: Authored tabletop layout tensions

A studio MAY declare immutable typed relationships between its final visible
root equipment panels. ADJACENT MUST mean an ordered horizontal neighbor pair,
with the member to the anchor's right and normal layout-owned cable clearance.
Hard relationships MUST form disjoint directed chains; unknown endpoints, self
links, duplicate/conflicting directed relationships, hard cycles/branches and
infeasible widths MUST fail before DSP. NEAR MUST be a bounded weighted soft
preference, with valid mutual/longer cycles and multiple anchors. Nondefault
weights on hard relationships MUST be rejected rather than ignored.

Packing MUST use actual rotated footprints and actual endpoint positions within
hard groups when scoring soft proximity. It MUST remain bounded/deterministic,
balance compactness against relative attraction, preserve nonoverlap and validate
real cable routes afterward. Soft preferences MUST NOT claim pixel-distance or
global-optimality guarantees. Unconstrained layouts MUST use the existing packing
path unchanged. Relationship fields MUST NOT alter acoustic room positions,
routing, synthesis scheduling or audio canonical identity. Changed resolved
geometry MUST change diagram identity; movies/view metadata MUST record that
identity. Authored source snapshot hashes/provenance MUST retain their normal
rules even when only presentation JSON changes.

The first implementation supports tabletop root panels. Unsupported presentation
styles MUST fail explicitly. Relationships MUST survive descriptor decoding and
room-capture compilation. Validation: `tests/test_layout_tension.py` and the real
ensemble mastering export, including audio parity and movie decode checks.

Story: [Keep recording equipment together](stories/cluster-recording-equipment.md).

### EQP-24 — Native grand piano and key display

The native grand piano MUST expose one mono audio output and a key activity display
with 88 chromatic columns from A0 through C8. The display MUST support one, two or
three rows. The bottom row shows held keys with brightness driven by strike
velocity. Additional rows show upcoming strikes in successive time windows. The
display MUST use the resolved performance in both panel layouts and preserve the
audio when its row count or layout changes.

Acceptance is covered by `tests/test_piano_equipment.py`.
