# Bowed instruments and passage interpretation

This initial capability is opt-in cello synthesis and a constant-tempo authored
study. The bowed-family research is evidence, not an engine specification.

## BOW-01: Independent equipment and empirical profiles

Bowed equipment MUST compose independently of the guitar-specific base. Cello
MUST declare four physical strings with separate identities and tuning. Logical
part voices, physical strings, note events and stroke groups MUST remain distinct.
Unsupported playing assignments MUST fail before DSP; the initial renderer
supports at most two adjacent simultaneously bowed strings sharing a stroke.
This is a renderer capability, not a universal rule about cello technique.

Profiles MUST be immutable validated data with source pins and stated scope.
Fitted spectral corrections MUST NOT be described as a nonlinear friction or
structural model. Cello body settings MUST NOT silently become violin/viola
presets. Arco and pizzicato MUST excite the same configured cello family.

## BOW-02: Interpretation before synthesis

Songs MAY declare typed half-open beat-scoped phrase directions, target parts,
intensity and ramps. Beat-scoped phrases MUST specify constant tempoBpm; absolute
positions round once to the nearest frame with half upward. Invalid targets,
empty/out-of-score spans, excess ramps and same-part overlap MUST fail.

Awkward-v1 and GOAT-v1 are versioned editorial profiles. Ordinary playing remains
expressive. Interpretation MUST be a constructor-injected service and produce a
separate immutable performance plan and trace. The source score MUST remain
unchanged. DSP MUST receive resolved techniques/numeric contours, not editorial
label branches. Instrument families without an interpretation MUST retain the
annotation and explicitly report it as uninterpreted, preserving their audio.

Contours MUST apply inside held notes without retriggering, stop at their scoped
boundaries and preserve authored timing, pitch and true rests. Explicit bends
MUST suppress conflicting derived pitch modulation while allowing color/pressure
interpretation. Explicit vibrato MUST replace derived vibrato. Open strings MUST
NOT acquire finger vibrato. Already resolved notes MUST NOT be reinterpreted.

All normal audio/video compilation MUST use the injected interpreter. Lower-level
compilation without it MUST reject bowed/directed input. An unresolved bowed
score MUST fail in the waveform component rather than render a second behavior.
Interpretation algorithms and effective controls MUST participate in render pins;
inactive interpretation MUST preserve existing guitar identities and waveforms.

## BOW-03: Continuity and state

Same-string slurs MUST carry phase and excitation continuity through changing
pitches without inventing a sustained glissando. Crossings MUST preserve separate
string states and provide a finite energy handoff. On-string reversals MUST NOT
require silence. Off-string strokes MAY deliberately attenuate between notes.
Stroke direction, physical occupancy and shared groups MUST be validated.

Pitched sound, bow bite, body-only response and final instrument output MUST be
separately observed from the WAV-producing execution. This research profile's
passive body MUST receive only the pitched feed through its declared 1 kHz low
pass. It MUST produce silence from a cleared silent input and decay after drive
stops. Its state MUST persist through notes, rests and render blocks; room remains
separate. Tail cutoff MUST be bounded and checked for negligible final energy.

Source generation and control evaluation MUST use bounded current spans. RNG,
phase and filter state MUST persist without whole-note arrays or growing history.
Partition tests MUST cover tiny/odd/default blocks and exact quantized PCM. Full
exports MUST verify ALAC sample equality, frame timing and audible AAC playback.
Existing guitar, Pocket and imported single/album pins MUST remain unchanged.

## BOW-04: Study and evidence

The original approximately one-minute cello study MUST exercise exposed Awkward
and committed GOAT passages, connected scales/arpeggios, string crossings,
detached/bouncing strokes, register shifts, adjacent double stops, pizzicato and
selected late vibrato. Explicit source music/techniques MUST remain song data.

Reference comparison MUST distinguish performed music from isolated calibration,
preserve source/license/digest provenance, freeze fitting controls before held-out
scoring, and report negative or inconclusive results. A recording of one cello
in one room MUST NOT establish universal physical parameters or interpretation
of emotional directions. Downloaded audio, renders and caches stay in build/.

Workflow: [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).

## BOW-05: Shaped bow amplitude

Relative bow amplitude MUST be typed immutable ranged data, distinct from velocity,
editorial pressure/color and passive resonance. Shapes MUST declare 2–16 strictly
ordered relative-time knots spanning 0–1, with amplitude levels in 0–1. The source
MUST evaluate resolved absolute stroke clocks in bounded processing spans.

Explicit shared strokes MUST share one contour across note changes, crossings
and double stops. A single explicit override governs that stroke; identical
explicit overrides are allowed and conflicting ones MUST fail. Stroke IDs are
scoped to a performed part/instrument. Stroke validation MUST reject discontinuous
intervals, mixed pluck/bow membership and incompatible directions. A reversal MAY
start a new contour while its waveform handoff stays continuous.

The multiplier MUST affect pitched excitation and bow bite together. It MUST NOT
attenuate already stored body/room energy or replace the fitted pizzicato decay.
A flat shape MUST remain available and reproduce the previous waveform exactly.
The shaped fallback is an authored performance choice, not a measured force law;
explicit musical shapes MAY swell late, settle, taper or sustain differently.
Tests MUST cover short/long strokes, scoped overrides, block invariance, outgoing
handoffs, zero strength and meaningful isolated sustained-note amplitude change.

This amplitude implementation's examples, presets and verification MUST use
original music, synthetic probes and independently authored control curves.
External listening references MAY be briefly acknowledged in documentation;
the repository MUST NOT elaborate this reference into a transcription, derived
performance dataset, reconstruction tool, or recording-dependent benchmark.
Flat and shaped controls MUST be compared at unchanged render gain. Analysis
normalization MUST NOT be applied to delivered PCM.


## BOW-06: Composed sources and resolved control plans

Each physical bowed string MUST execute real harmonic, contact-noise and mix
children declared in the same graph that drives observations and panels. Harmonic
phase and contact RNG/filter state MUST be independently owned typed runtime
objects. Passive body state MUST persist independently of note/stroke lifetimes.
The shared lifecycle MUST dispose typed state on completion, cancellation and
failure, preserving the original render exception if disposal also fails.

Resolved performance inputs MUST be distinct from authored music and audio.
Bowed schemas MUST validate typed shared stroke gestures, per-string pitch/bend/
vibrato events and transition schedules before DSP. Shared gestures MUST retain
one clock across notes, crossings and double stops; pitch MUST remain string-local.
Stable IDs and value consistency MUST govern references after copying. Invalid
links, orphan crossing flags, conflicts, overlapping physical occupancy and
rest-spanning gestures MUST fail. Event tuple order MUST NOT change sound.

Songs MAY author bow `colorCurve` and `contactCurve`, with 2–16 strictly ordered
relative-time knots spanning 0–1. Positions use three decimal places. Color uses
the existing bounded [-12,12] color-control convention at one decimal place;
contact is a dimensionless [0,2] multiplier at two decimal places. Curves MUST be
immutable typed values, evaluated in bounded current blocks. Explicit shared-stroke
overrides MUST agree and take precedence over injected performer defaults.

Effective color MUST add instrument, note, stroke-curve and active editorial
terms and saturate to [-12,12] at harmonic evaluation. Its existing transfer law
is amplitude gain `10**(color*log2(harmonic)/80)`; these authored control units MUST
NOT be represented as measured bow force or a physical dB-per-octave law. Contact
MUST multiply the existing bite drive exactly once, independently of pitched
excitation. Outgoing authored curve values MUST be frozen for handoff while
editorial scope remains evaluated at the current absolute frame.

Default color/contact curves MUST be neutral (0 and 1). Extraction MUST preserve
the original short float64 oracle, full original composition WAV and existing
stems before introducing intentional voicing changes. New source/body factories
MUST be constructor injected through Config and their implementation identities
MUST affect render identity. Tests MUST cover actual factory substitution, curve
independence, shared clocks, transitions, copying, invalid inputs, block partitioning,
cleanup and tails. Complete audio/video checks MUST use real newly declared signals.
Tabletop layout MUST honor declared child rows without hiding components or
expanding canvas limits to accommodate an unbounded single row.


## BOW-07: Automatic performance modes

The performance configuration MUST provide `non-expressive`, `normal`, `awkward`
and `goat` modes, distinct from versioned authored phrase directions. Global mode
ownership and native non-bowed interpretations follow
[PFI-01–05](performance-interpretation.md); the optional bowed alias is compatibility input. Normal MUST
remain the default and preserve existing WAV behavior. Mode selection MUST be a
typed injected option, supported by equipment sessions and audio/full-video CLI
execution, without changing song data or replacing studio calibration.

Non-expressive MUST disable added automatic expression, including phrase-profile
interpretation and injected expressive fallback curves. It MUST use flat fallback
amplitude, zero fallback color, unit fallback contact and no derived vibrato.
It MUST preserve explicit authored velocity, pressure, tone, bends, vibrato,
amplitude/color/contact curves, stroke/articulation and timing. Physical attacks,
releases, handoffs, deterministic contact noise, body and room responses MUST
remain active. Source annotations MUST remain intact and suppressed interpretation
MUST be traced. This mode means automatic expression off, not authored expression
removed or constant-volume audio.

Awkward and GOAT MUST provide baseline numeric voicing on resolved stroke clocks
(or note clocks for events without a bow gesture), not an entire-composition clock.
Local phrase profiles MUST blend from that baseline using their ramped intensity,
without double-applying expression or introducing zero-weight boundary jumps.
Zero-intensity phrases MUST retain baseline behavior. Explicit note pitch controls
MUST retain their existing precedence. DSP MUST consume numeric plans and MUST NOT
branch on performance-mode names.

The selected mode/options and interpretation version MUST affect active render
identity and traces. Unsupported instruments MUST retain their audio and report
uninterpreted nonnormal modes. A mode flag on the imported Wiggle profile MUST
fail clearly. Audio-only and video plans MUST resolve the same controls and WAV.
Tests MUST cover authored-control preservation, Normal pins, non-expressive
neutralization, zero/partial/full local weights and ramp boundaries, shared clocks,
block partitioning, real CLI behavior, identity and unsupported families. A mode
comparison SHOULD use original unmarked material so local directions do not hide
the differences between baseline modes.

## BOW-08: Continuous slurred vibration

An explicitly selected continuous bowed source MUST retain one carrier phase,
actual frequency and effective harmonic drive per physical string across linked
arco notes, including bow-direction changes. It MUST morph from the currently
active coefficients when a second transition interrupts the first. Real rests,
pizzicato and independent physical strings MUST retain their articulation and
ownership; continuity MUST NOT mean a constant-volume performance.

A studio MAY select bounded entry portamento for linked slurs. This policy MUST
compose with the incoming authored bend/vibrato trajectory, anchoring its first
frequency to the previous actual frequency and resolving toward the authored
trajectory. This explicitly selected source policy is distinct from automatic
editorial pitch, whose existing authored-control precedence remains unchanged.
Transitions MUST use absolute frames, bounded state and instantaneous Nyquist
protection without repeatedly masking stored coefficients. Algorithm/options
identity MUST reach render pins. Existing default source and frozen baselines
MUST remain available. Acceptance covers wide intervals, bow reversals, rapid
interrupted transitions, authored pitch, low-register harmonic capacity, real
rests, independent strings and exact processing-partition agreement.

See the equipment-development skill and `tests/test_bowed_continuity.py`.

## BOW-09: Opt-in physics-guided family candidates

Playable physics-guided violin, viola and cello candidates MUST preserve resolved
musical performance and use constructor-injected graph components. Shared source
algorithms MUST retain distinct family coefficients. Scratch tonal/body priors
MUST be independent of fitted empirical family profiles; reused contact and
performance primitives and unidentified coefficients MUST be explicit.
Prescribed periodic excitation MUST NOT be described as a solved friction model
or recovered physical dimensions. Resonance MUST execute in a separately observed
persistent body stage with a declared dry/body mixture and bounded tails.

Scratch and extended comparisons MUST retain original and fitted snapshots,
freeze all candidates before scoring, preserve reference exposure and qualification
failures, and report sparse-register extrapolation. Musical auditions MUST preserve
authored score and numeric controls, disclose any gain adjustments, and verify
original baseline replay. Candidate production MUST NOT automatically replace
installed instruments. See [the guide](../guides/playable-bowed-physics.md) and
`tests/test_bowed_physics.py` for acceptance.

## BOW-10: Explicit geometry hypotheses

Offline geometry adapters MUST use strict versioned descriptions with units,
source evidence, nominal estimates and bounded authored ranges. Comparable
specimens and manufacturer reference dimensions MUST NOT be presented as measured
properties of a recording's instrument. Reference geometry assigned to an existing
sonic model MUST be identified as an authored calibration convention.

A compiler MUST declare its equation, approximations, active and inactive fields,
resolved model identity and baseline identity. Unsupported physical mechanisms
MUST NOT silently affect audio. The body-similarity adapter MUST alter only body
frequency scale, preserve source/contact/decay/gain parameters, embed reference
geometry exactly and reject runtime-bound violations without clamping. Unchanged
modal decay MUST NOT be described as preserved modal Q.

Experiments MUST preserve baseline, nominal and selected snapshots; preflight
candidates before audio access; select only on registered training IDs; verify
baseline per-recording replay; freeze all selections before scoring; and preserve
historical exposure. Unidentified specimens MUST remain distinct from named
instrument hypotheses. Completing a geometry trial MUST NOT promote its model or
turn a selected dimension into a measurement.

Acceptance: `tests/test_bowed_geometry.py`, the `bowed-geometry` commands and
[the geometry guide](../guides/bowed-geometry-hypotheses.md). Workflow:
[equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md).

## BOW-11: Geometry-first reduced-order trials

A geometry-first candidate MUST compile its declared physical description before
sample fitting and MUST NOT borrow fitted family spectra or body modes. Its
plate/cavity approximation, material assumptions, mode inventory and coupling
weights MUST be explicit. A correction fitted to effective stiffness MUST NOT be
reported as a recovered material measurement. Air and structural modes MUST remain
separately derived; omitted coupling, arching and back/soundpost physics MUST be
reported.

Physical units, stiffness positivity and contact occupancy across the supported
register MUST be validated. Nominal stopped-string geometry MAY affect excitation,
but MUST NOT be described as a continuous solution during prescribed pitch curves.
Pizzicato position MUST be independent of the fitted bow position. Complete strict
runtime snapshots MUST replay without physical compilation, source files or corpus
access. New factory dispatch MUST preserve older model PCM exactly.

Controlled comparisons MUST register identical training IDs, qualification,
objective and per-arm evaluation caps. Incremental initialization and subsequent
geometry selection MUST both count toward its budget. Historical models trained
with other data or budgets MUST be labeled separately. All family/arm selections
MUST freeze before validation, and previously examined validation MUST remain
retrospective. Budget equality MUST NOT be used to claim convergence or isolate
initialization when the source/body laws also differ.

Acceptance: `tests/test_geometry_first_bowed.py`, `bowed-end-to-end` commands and
[the end-to-end guide](../guides/bowed-end-to-end-comparison.md). Follow the
[equipment development workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).

## BOW-12: Model-owned effective pressure response

An experimental bowed model MAY own an explicit pressure-response description
mapping normalized performance pressure to attack timing, sustain response,
harmonic color and contact strength. These coefficients MUST be validated immutable
model data and included in portable snapshots and identities. They MUST NOT be
presented as recovered force units or a solved friction law. Runtime evaluation
MUST be constructor-injected and shared by tonal and contact sources.

The existing pressure envelope MUST be applied exactly once; additional exponents
MUST be labeled as deltas. Neutral response MUST preserve old audio exactly,
including linked notes, pizzicato and tails. The reference-pressure setting SHOULD
embed existing audio exactly when the reference attack time is unchanged. Existing
nonparticipating models and their implementation identities MUST remain unchanged.
Unsupported factories MUST NOT silently discard a declared response extension.

Attack, sustain, color and contact response MUST affect excitation before passive
resonance, independently of final output gain. Contact-only changes MUST leave
pitched excitation unchanged. Shared amplitude MUST still apply exactly once to
both sources. Pressure bounds and resulting response extrema MUST be checked before
DSP; existing harmonic-color saturation remains authoritative.

Handoffs MUST state which values are frozen and which remain live. This effective
response freezes the outgoing pressure-shaped attack/base and evaluates outgoing
sustain/contact pressure factors once at the current time. Harmonic interpolation
MUST use already shaped coefficients without applying the response twice. Processing
partition, independent instances, native-studio export and serialized replay MUST
remain deterministic.

Acceptance: `tests/test_bowed_pressure.py`, the standalone runtime probe and
`instrument_study.py bowed-pressure run/audit/summary`. See the
[pressure-response guide](../guides/bowed-pressure-response.md) and the
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).

## BOW-13: Independent contact-texture hypotheses

Contact studies with unknown bow diversity MUST fit independently per recording and
mechanism before deriving shared model parents. Fully resolved portable snapshots
MUST retain every selected arm; poor results MUST NOT be hidden or promoted.
Frozen tonal/body seeds MUST be distinguished from complete from-scratch models.
Target-derived expression MUST be identical across arms and labeled conditional
reconstruction. Original and retagged incumbents MUST remain separate.

The protocol MUST freeze note-group splits, complete-window support, objective
version, parameter bounds, budgets and random seeds before fitting. All selections
MUST freeze before validation audio is scored. Available notes and unique duration
MUST accompany overlapping snippet counts. Harmonic and low-bite power guards MUST
be explicit, with units; unqualified selections MUST fail rather than completing
through a numeric penalty. Component losses and every evaluation seed MUST remain
visible, including a seed unused in fitting. Validation MUST NOT reselect models.

Production contact state and cached fitting bases MUST agree. Combine complex
spectra before powers. Linked attack continuation, pressure-free outgoing bases,
single live pressure application, finite RNG edge cases, native block partitioning,
and fresh-process serialized playback MUST be verified. Shared timbre diagnostics
MUST remain separate from any newly versioned fitting objective. Unknown physical
force, bow, rosin, geometry and corpus provenance MUST remain explicit.

Acceptance: `tests/test_bowed_texture.py`, `tests/test_bowed_texture_fit.py`,
`tests/runtime_bowed_texture_probe.py` and the `bowed-texture` lifecycle commands.
See [independent texture studies](../guides/independent-bowed-texture.md) and the
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).

An explicitly opted-in pulse-copy hypothesis MAY additionally interpret the
contact curve above neutral as a pitched-drive pulse gate. Ordinary BOW-06 contact
semantics MUST remain unchanged. The model MUST declare the cloned signal,
placement, rate and amplitude fraction. It MUST preserve the original drive and
add the modulated copy before passive body resonance; existing body memory MUST
NOT be amplitude-modulated. Zero clone strength and neutral contact MUST reproduce
the old signal exactly. Shared gesture clocks MUST survive slurs and crossings;
original contact-noise output and pizzicato MUST remain unchanged. Authored rate
comparisons MUST retain a steady-copy control with matching cycle mean and common
listening gain. Such a listening trial MUST NOT be described as recovered friction
or an optimized independent fit. Acceptance: `tests/test_bowed_pulse.py` and
`tests/runtime_bowed_pulse_probe.py`.

Pulse mix searches MUST freeze gain/rate/curve candidates, zero baseline, ordering,
tie policy and guards before fitting. Affine caches MUST use raw native waveforms
and complex spectra before power, with intermediate-gain and selected native
replay checks. Boundary minima MUST NOT be labeled established optima. The selected
steady control MUST share its gate and cycle mean. Harmonic-error regressions MUST
remain visible even when combined error and guards pass.

A missing-resonance diagnostic MUST distinguish harmonic-number balance from
absolute-frequency balance and use available per-waveform pitch trajectories.
Overlapping masks MUST merge for total coverage; unresolved individual harmonic
attribution MUST be explicit. First16, higher-harmonic and off-harmonic energy MUST
remain distinct. Overlapping windows MUST NOT inflate independent support counts.
Actual model stems MAY be exported, but their correlated RMS values MUST NOT be
interpreted as additive acoustic-energy fractions or as measured source/body
components of the recording. Acceptance: `tests/test_bowed_voicing.py` and the
registered `bowed-pulse-grid` native/cache verification.
