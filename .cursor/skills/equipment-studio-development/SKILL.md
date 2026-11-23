---
name: equipment-studio-development
description: Build or modify note-driven equipment studios, composite instruments, musical bindings, amp/room processors, or recursively preserved equipment panels in Submediant.
---

# Develop musical equipment studios

For marimba follow BAR-06 in [struck-bar requirements](../../../docs/requirements/struck-bar-transfer.md)
and [current marimba](../../../docs/guides/current-marimba.md). Ship one current
profile for JSON and Python, without a runtime version selector or packaged
legacy profiles. Keep superseded evidence in research archives and Git history.
Verify all current pins, block/spool determinism and a clean wheel containing
only the current profile. Never regenerate an obsolete profile during packaging.
Keep accepted metric tradeoffs and unknown measurements/licensing explicit.

For the experimental JSON auto-modeler follow
[AMO-01–04](../../../docs/requirements/auto-modeler.md) and
[the tool guide](../../../docs/guides/auto-modeler.md). Keep physical requests,
offline calibration and runtime response artifacts separate. Read geometry from
the request; reject unsupported physics, dimensions and pitches. Require explicit
priors, hashed bounded clips and provenance. Count actual residual renders, support
cancellation and retain the exact prior when fitting cannot improve it. Archive
code/environment and bind report/model identities without a circular digest.
Verify fresh-process playback with no reference/solver access or optimization
execution. Report existing transitive SciPy dependencies honestly; do not refactor
shared runtime imports merely to strengthen a research portability claim.

For cross-pitch diagnostics, register the split and law before fitting, retain
measured-frequency conditioning and earlier geometry/data exposure, and count
actual renders rather than optimizer iterations. Verify constant-law embedding
and bounded interpolation. Do not choose geometry from an unfitted-mode search;
retain shared matches, ambiguity and unobserved peaks. Use explicit MusicalSong
notes for sonic-model auditions, preflight all work before DSP, preserve repeated
rings and full tails, and compare identical scores/gain without normalization.
Keep source-measure mapping and newly authored cadences/rolls separate.

For struck-bar family transfer, follow [BAR-01–05](../../../docs/requirements/struck-bar-transfer.md).
Keep concrete modal responses separate from candidate ratio priors; use fitted
participation amplitudes when geometry is unknown. Preserve historical renderers
and test compatibility across their branches, mallets, pruning and tails. Freeze
source/code/protocol/environment and all candidates before exclusive holdout access.
Include late decay, relative coverage, absolute level and bound contacts; never
change the selected candidate after test results. Keep coupling and licensing gaps
explicit and treat new VM/native promotion as separately validated work.

For effective geometry inversion, freeze peak assignments before expanding shape
families and archive prior code/results. Separate normalized shape from arbitrary
length/thickness/material scale. Preserve missing modes, all searched families,
optimizer bounds, multi-start minima, mesh checks and sensitivity. Test free rigid
motion, analytic beam roots and finer-mesh inverse recovery. Label representative
selection as a preference and recordings already examined as in-sample; do not
claim unique dimensions or complete acoustic fidelity from a modal-ratio fit.

For native xylophone integration, follow [XYL-01–04](../../../docs/requirements/xylophone-equipment.md)
and [the rendering guide](../../../docs/architecture/xylophone-equipment.md).
Keep packaged recipes independent of research imports, verify every prepared PCM
pin and preflight aggregate sample/work budgets. Prepare only used pitches per
render; release kernels on failure/cancellation. Test all 38 unit strikes, real
factory substitution, phrase velocity exactly once, natural tails, simultaneous
attack/ring limits, forced spool eviction and fixed-order block equality. Verify
skin/interface projection preserves all signals and WAV. Run the mixed native
ensemble CLI/video proof and isolated wheel smoke test; retain licensing and
physical-measurement gaps. Never regenerate fitting evidence to bless integration.

For the opt-in offline mallet-to-recipe adapter, also read
[MAL-01 through MAL-05](../../../docs/requirements/mallet-performance.md).

Read [EQP-01 through EQP-21](../../../docs/requirements/equipment-performance.md)
and the relevant model/lifecycle section of [the design](../../../docs/architecture/equipment-studios.md).

- Keep musical data, part-to-device bindings, configured equipment definitions
  and per-render device state separate. Preserve the legacy Wiggle execution
  profile; baked graph pitches cannot be structurally converted into notes.
- An instrument accepts music and contains a generator. Components may accept
  music/audio/both. Keep internal musical/waveform connections explicit, and
  expose only the declared external ports. Visibility does not create sockets.
- Use EquipmentStudioConfig hooks for concrete factory algorithms. Factories
  receive typed owning definitions and create fresh instances per render.
  Internal components use typed constructors. Change implementation IDs when
  algorithms change; effective implementation identity participates in pins.
- Validate musical voice/gesture relationships, ports, complete bindings,
  routing and tail/allocation bounds before DSP. Distinguish a processing tail
  from scheduling latency. Check high-note/bending partials against Nyquist.
- Compose one compound panel per device, with shared rounded child enclosures and straight white sibling dividers.
  Keep parent controls outside their child enclosure. Arrows represent real scoped musical/audio links only; adjacency
  does not imply a connection. Validate exact edge coverage, titles, ports,
  boundary anchors and readable fan-out legends before DSP.
- Compose panels recursively with stable instance paths. Validate exact display
  coverage, titles, kinds, sources and space; do not turn omissions into layout
  defaults. Scope/technique/master displays must consume distinct actual signals
  from the execution that produced the WAV. Rebase nested observation paths.
- Test a real injected factory, a second studio for unchanged song data,
  same-voice technique boundaries, incomplete wiring/panels, read-only signal
  ownership and failure cleanup. Run the full suite and equipment verification
  command in the design guide. Recheck legacy pins after shared-path edits.

Cabinet modal gains normalize each response independently, preserving dry gain;
T60 determines finite tails. Test frequency/gain/decay, not just nonzero output.
Preserve excitation age and amplitude through slides when adding pluck or
harmonic damping. Use fixed-reference level histories to show note decay.

For mallet arrangements, reuse the shared passage types rather than copying an
instrument family's interpretation into another. Keep explicit score notes and
source measures separate from resolved immutable strike controls. Use injected
MalletPerformer/owning options; compile only numeric strengths and upper-mode
balance to the VM. Preserve source pitch, onset, duration, rests and strike count.
Do not add ornaments from labels, bend wooden-bar pitch, or recolor existing
rings when a new phrase begins. Check half-open frame scopes, part targets,
zero intensity, quantized-zero ramps, collapsed spans and same-part overlaps.
Non-expressive preserves authored velocities; global modes supply baselines and
local profiles blend from them. Test ID independence and at most two attack
events per frame separately from natural ringing and physical playability.

Preflight aggregate asset/frame/work/placement limits before DSP, not just
per-recipe bounds or per-bundle counts. Test 96→97 assets through ordinary
Studio replay, excessive overlapping headroom, actual Config substitution and
late-direction causality. Preserve integer coefficient pins, mode-specific
identities and one comparison master gain; do not auto-normalize comparisons.
Use `python3 scripts/instrument_study.py log-cabin check` for the full source and
WAV pins. Describe the historical theme, modern edition and authored coda
accurately; preserve the frozen fitting archive and unresolved measurement terms.

For skins, resolve device override > family choice > render fallback > studio default, then
inherit through that device's internal tree. Use typed render-family bindings
and injected skin factories, not a palette-only painter or skin-name branch.
Query selected-renderer widget sizes before DSP. Numeric control bounds come
from the same parameter definitions as validation; do not infer adjustable
ranges by parsing strings. Preserve signs/digits/units and reject insufficient
space. Verify a real mixed-skin render and unchanged WAV bytes (EQP-08).

For per-studio appearance use typed SkinDefinition. New physical geometry uses
an injected layout/board service while retaining declaration coverage. Do not
claim measured real-place/equipment fidelity from an authored preset.

When delivering browser/in-app previews, retain the verified ALAC/WAV masters
and provide an AAC-LC playback copy using the guide command. Verify that copy's
audio track and decoded levels; do not assume sample-exact ALAC means browser
playback works. Label the AAC derivative separately from the lossless evidence.

For ranged equipment parameters use IntegerRange/FixedRange and immutable
RangedInteger/RangedFixedFloat. Reject excess authored precision instead of
rounding; convert explicitly at DSP boundaries. Verify unit conversion, full
range capacity, pickup summing/tails and six separately observed string voices.

For compact/tiny panels count explicit ancestor compact declarations, not depth:
zero standard, one compact (labels/seven-segment), two or more tiny (name/value
text). Owners keep their own inherited mode; normal declarations preserve it.
Keep exact display/group/edge coverage and selected-skin measurement. Test
intermediate normal nodes, saturation, parent controls outside enclosures and
true divider crossings on wrapped grids. Never invent a connection from
adjacency or turn a wire crossing into a junction. Keep readable text in tiny.

For all-tiny/text subtrees, compile typed rich-text runs and fragments (EQP-10).
Keep labels/titles bold, values normal, and wrap only at spaces. Derive pipe,
newline and double-newline separators from structural levels, never soft wraps.
Keep standard parent controls and every semantic ID. Preserve internal wiring
as explicit scoped textual links, with disjoint complete text/cable coverage;
`|` is organizational. Measure the selected regular/bold fonts during requested
video preflight, reserve dynamic value slots, and keep audio-only planning free
of Pillow. Test mixed levels, orphan pipes, long words, font substitution,
actual signal updates and entering/leaving links before inspecting full renders.

For parent-requested hidden tiny detail (EQP-11), use typed DescendantVisibility,
never audio mute or layout omission. Default off; depth2 starts at grandchildren.
Derive eligibility from original modes and let the first applicable ancestor own
hidden subtrees. Compile and validate complete disjoint visible/hidden identity
sets, retain a count summary per nearest visible parent, and preserve exposed
interfaces/routes. Reject unsupported partial boundary projections. Count complete metadata toward 4096 records and visible widgets toward 256. Compare every signal array and WAV with policy on/off;
keep full-detail tests, and reject injected extra omissions or removed summaries.

For the one-minute Porchlight demo, keep routine tests on the short technique
fixture. Exercise the complete minute explicitly in each studio, sequentially,
and release result buffers between runs. Use spooled normal exports (EQP-14); retain the 90-million-sample guard only
for explicit batch-oracle renders. Do not make normal song execution depend
on a user-facing budget setting. Verify
chord-tone arpeggios, blues pitches, final bend/tail, full decoded PCM and AAC
playback, including a proof frame during the ending bend.

For tabletop hardware (EQP-12), measure selected-skin compact widgets, pack
variable-sized modules and use one pose for paint, sockets and normals. Reuse
physical cable/plug primitives and validate actual flattened curves with jacket
clearance, including own socket corridors and the reserved cover/input areas.
Keep explicit interface projection separate from parameter binding. Drive six
string LED strips from actual string outputs with fixed dBFS scaling.

For fretting pressure (EQP-13), keep it instrument-owned and additive to authored
JSON bends. Preserve open strings and slide continuity; bound short-note curves
and disable lift sag for fingerLift false. Test real phase integration as well
as the helper curve. Default zero preserves prior behavior; presets opt in.
Do not claim disk streaming from these UI/articulation changes.

For spooled exports (EQP-14), keep one shared 30-million-sample cache and extents
no larger than one million samples; use constructor-injected SpoolOptions.
Coalesce incoming windows before spilling; write full effective chunks and the
final partial chunk. Force eviction with single-sample/uneven input windows in
a regression, checking physical write sizes and exact disk read-back.
Keep the whole-array process() oracle independent. Normal exports use EQP-20:
shared AudioComponent block contracts, default-zero per-input lookback,
persistent state, absolute checked history leases and streamed output pages.
Never fall back to whole-array processing for unsupported custom overrides.
Preflight all effective factory instances before DSP. Preserve node/connection
order and each observation's valid length. Large histories live in the shared
spool and are read in tiles; retained observer archives remain separate from
execution leases. Bound input reads and long-note generation as well as outputs.

Before refactoring execution, run characterization edges on the old path, fix
and record pre-existing failures, and freeze waveform/WAV hashes. Keep those
pins; exercise the same assertions across tiny/odd/default blocks. Test initial
padding, final partial blocks, serial delays, shared branches/nested aliases,
FFT support, note/slide/choke boundaries, released/expired windows, arbitrary
output counts, disk failures and early cancellation. Count unfinished staging
pages against the same cache. Verify actual page reuse, not only counters. Test allocator fragmentation,
partial commits, coalescing, stale/double releases, spill failure, short system
writes, and public copies surviving reuse of the same arena addresses.
Use rtol=0 and atol<=2e-12 only for demonstrated floating-operation differences;
retain exact PCM/WAV checks. Run `python scripts/check_audio_blocks.py` and
`python scripts/check_performance_spool.py`, then full video verification.
Measure process peaks independently of the encoder, separating cache capacity,
block scratch, active kernel/state and event metadata. The logical song
limit is 240 authored seconds plus at most four seconds of processing tail, with
8192 total note/strike/control events and 4096 per part. These are admission
bounds, not allocation sizes. Test late absolute frames, exact tail boundaries,
total/per-part event counts and fixed scratch; normal exports still use the
unchanged shared spool cache and bounded current blocks.

For string families (EQP-15), keep StringVoicing/GuitarStringDefinition as the
single synthesis owner. Derive tuning/count-dependent graphs and bindings from
the complete strings. Abstract electric/bass/body families stay incomplete;
concrete models declare count and data. Reuse the Config-injected string factory
and fresh common runtime; include its identity in pins. Preserve the flat legacy
adapter's PCM and every signal exactly. Test zero-layer work skipping, per-string
settings, five-string bass extensibility, real factory injection, four/six LEDs,
strict wire records and one-pickup controls. Family presets are adjustable
defaults; do not describe them as hidden fixed bindings or measured wood physics.

For parent ownership (EQP-16), resolve typed direct-child aliases before creating
DSP, rebuild the owning definitions and pass the effective studio to video.
Keep forwarding/provenance explicit; verify two-level and fan-out ownership,
actual factory receipt, display/DSP equality and independent power selection.
Never hide an unbound control or treat NumericDisplay as the parameter catalog.
The flat legacy guitar's no-binding view is an explicit remaining adapter.

For hardware families (EQP-17), use the inherited skin choice below explicit
instance overrides. Keep fixed amp cuts in effective data/provenance. Verify
independent channels, EQ/fader effects, real meters, white resin and black drum
pads. Reserve safe header-card gutters and adapt escape rays to rotated bounds;
validate complete flattened cables. Use studio layoutWidth, not song-name cases.

For percussion (EQP-18), use typed strikes/position/choke events, persistent hat
state, controls-before-strikes ordering and natural overlapping rings. Share
preflight/DSP voice lifetimes; test same-frame closure/new strike, causal prefixes,
piece-local chokes and actual head/wire/contact/ring/wash observations. Preserve
Pocket through the duration-preserving legacy path; historical cymbals are bow.
Default Rock v2 uses coherent Dot algorithm/profile pairs; explicit serialized v1
retains the former sound. Keep full-precision pinned profiles separate from ranged
controls, distinguish ghost/accent from strength, and label unmeasured adaptations.
A joint hat fit does not identify separate measured plate signals. Use injected
PreparationOptions/AcousticPreparation for sequential natural-hit calibration,
preflight conservative per-algorithm scratch (default 32 MiB), spool contributions
with checked batched writes, and play bounded blocks. Test workspace rejection,
causal choke prefixes, block invariance and cancellation cleanup. Validate all
source identities and tails before DSP.

For the ensemble (EQP-19), run `python scripts/check_session_ensemble.py` with
FFmpeg on PATH. Verify the authored 80 seconds, the eight-bar bass feature, lead-channel silence
after its normal release and deliberate reentry, all stems, ALAC PCM, frame clock,
proofs and AAC playback. Keep generated outputs in build. Add strums to musical
data and validate their expansion/overlap; do not synthesize music by song name.

For per-piece drum routing, preserve the aggregate's original arithmetic and
expose post-kit-level outputs through a single published fan-out gain binding.
Test each output against its raw piece times kit level, aggregate against the
original-order sum, and actual post-fader channel stems against routing gains.
Do not route aggregate and individual dry outputs together in this ensemble.

For quiet percussion sources, use the console's explicit inputDb preamp stage
(±24 dB at 0.1 dB precision), then calibration trim/EQ/fader. Keep it represented
in the same parameter plan and meter the actual post-fader signal. Verify
preamp gain and source gains without normalizing or altering old Pocket DSP.

For reference fitting, follow [the jazz procedure](../../../docs/architecture/jazz-percussion-fitting.md).
Separate source/license provenance, attack alignment, band-masked mixed-loop
features and bounded control optimization from runtime DSP. Freeze and quantize
controls before scoring a separate held-out arrangement with new seeds. Report
bleed, codec, boundary-saturated parameters and attack-only limitations; do not
claim isolated live-kit or long-tail validation from mixed programmed previews.

For bowed equipment and passage directions, read
[BOW-01 through BOW-04](../../../docs/requirements/bowed-performance.md) and
[the cello design](../../../docs/architecture/bowed-performance.md). Keep cello
beside the guitar family; resolve typed editorial spans once through injected
performers, retain source notes and trace unsupported families. Test held-note
ramps, explicit bend/vibrato precedence, physical occupancy, shared strokes,
phase/RNG continuity, cross-string handoffs, passive body/noise isolation and
exact PCM across processing partitions. Keep body/room state separate and check
rest energy and finite cutoff. Do not promote mechanical hypotheses or copy
cello profiles onto other bowed instruments without evidence. Run the full
study and decoded-video checks, plus frozen guitar/Pocket/imported audio pins.

For sustained-note fill (BOW-05), compile typed relative amplitude knots into
one absolute clock per explicit bow stroke. Do not restart a shared slur/crossing
at each pitch. Resolve explicit-shape precedence and reject conflicting shapes,
rest-spanning groups or mixed pluck/bow membership. Shape pitched/bite drive
together; preserve passive rings and pizzicato. Compare flat and shaped renders
at the same gain, and retain exact flat waveform evidence. Use the original
étude and synthetic probes for this amplitude feature. Keep its listening
reference as a brief acknowledgment, not a transcription, derived performance
dataset, reconstruction tool or recording-dependent benchmark.

For frequency-balance diagnostics, follow
[SPC-01–04](../../../docs/requirements/spectral-analysis.md). Use eleven-band
shares of windowed spectral energy, common 24 kHz inputs, channel-power averaging
and a conserving partition. Gate quiet windows for display only; aggregate all
band powers before normalizing composition totals. Test equal-RMS timbre changes,
Parseval, stereo phase, gain/gate invariance and read partitions. Keep analysis
constructor-injected, independent of synthesis profiles and generic across input
recordings. Mark quiet percentages undefined and disclose temporal smoothing,
endpoint supports, bandwidth and register/arrangement confounding.
For offline array analysis, report float encoding/digest separately from WAV
bytes and verify equivalence on exactly decoded PCM.


For composed bowed excitation (BOW-06), use real harmonic/contact/mix children and
an explicit resolved-performance input. Compile typed shared gestures separately
from string-local pitch events and transition schedules. Check value-based IDs,
override conflicts, dangling links/crossings, occupancy and tuple-order invariance.
Evaluate parameter-specific color/contact curves only for the current block,
saturate effective legacy color once, and apply contact once to noise only.
Preserve outgoing authored endpoint controls and current editorial scope. Use
neutral curves for extraction pins, typed phase/RNG/body state with single-owner
cleanup, and Config-selected source/body factories whose identities reach pins.
Run the short float64 oracle, whole original minute/stem hashes and a serialized
curved-control video. Honor child GRID/COLUMN declarations in tabletop packing;
verify complete panels, routed edges and real signal observations after extraction.


For performance modes (BOW-07), select the typed PerformanceMode through owning
BowedInterpretationOptions, EquipmentStudio.session or --performance-mode. Preserve
studio calibration when replacing the eagerly configured pyiv options binding
before injection. Normal retains prior PCM; non-expressive disables automatic
fallback/phrase expression while retaining all explicit note controls and physical
response. Compile Awkward/GOAT baselines on gesture clocks; blend local phrase
targets with ramped intensity and leave zero-strength phrases unchanged. Trace
suppressed/uninterpreted cases and include mode in identity. Test partial weights,
continuity, shared clocks, authored bends/vibrato/curves, unsupported audio and
CLI restrictions. Run `scripts/check_performance_modes.py --video` on the original
unmarked study to verify distinct modes, default-Normal equality, audio/video WAV
parity, full frame clocks, decoded ALAC and AAC playback.

For instrument-relative directions (PFI-01–05), read
[the contract](../../../docs/requirements/performance-interpretation.md) and
[the adapter design](../../../docs/architecture/instrument-relative-directions.md).
Resolve neutral PerformanceOptions once in Config, reject conflicting explicit bowed
aliases and preserve other calibration on session override. Use injected native
attack performers: guitar/bass velocity, percussion strike velocity, unchanged
hat/choke/articulation/zone data. Keep bowed interpretation unchanged. Count one
accent per simultaneous onset; resolve deterministic phrase progress/patterns,
half-open ramps and zero intensity before DSP. Never add pitch or timing jitter
by guessing instrumental intent. Reject already resolved attacks and preflight
the resolved kit events, permitting proper DrumStrike subclasses but not cymbals
on drums. Verify neutral/no-direction hashes and explicit musical controls.
For baked chip graphs use the explicit typed timeline authoring adapter, complete
source mappings and frame scopes. Verify the exact source and original WAV pin,
retain assets/timing/room/gain modes, and compute fresh pins only through the named
offline candidate path. Reload and verify serialized variants through normal
playback/full video. Test zero/fractional gains, corrupt originals, candidate
independence, alias protection and Config overrides. Describe onset loudness
adaptation accurately; retained placement envelopes are not continuous controls.

For dense full-length percussion, resolve immutable hit/profile/control spans once
per component-owned render state, preserving original hit order and complete
hat/choke context. Cache metadata, not natural-hit arrays; waveform preparation
stays lazy and bounded. Avoid eager `setdefault` expressions that recompute whole
histories on every block. Freeze pre-change float64 oracles and exercise several
blocks, inactive windows, controls, empty caches and fresh states before optimizing.

For opt-in continuous bowed sources (BOW-08), use ContinuousBowedConfig and typed
owning options. Carry one physical-string phase, actual frequency and effective
pre-mask harmonic coefficients through linked arco handoffs, including interrupted
morphs and bow reversals. Compose bounded log-frequency entry glide with authored
pitch only under the explicitly selected slur policy. Keep real rests, pizzicato,
independent crossing strings and default source pins. Test low-register 65-partial
capacity, wide-interval cancellation, reversal dynamics, rapid glides, exact block
partitions and actual Config-selected export; do not claim physical energy conservation.

For physical patch cables (EQP-21), allocate typed PatchSocket records per
connection/end; preserve logical endpoints, unused ports and 24px socket spacing.
Route wires independently with loose Bézier curves and permit cable overlaps.
Use deterministic scene-distinct jacket colors with hash-collision handling.
Keep module/outer padding near one-third of the dedicated-lane layout while
preserving widget minima and the cover/legend. Use Config-owned CablePolicy for
stock lengths and one illustrative scale. Fit tangent-aligned nested oval coils on free feeder sections, preferring the
original 24px radius and varying turn radii so length remains visible. Use modest
two-cubic feeder drape with endpoint tangents preserved, falling back toward zero
only where clearance requires it. Fix the insertion point and feeder geometry
before solving radius from the same unit polygon that is scaled for painting. Validate the actual painted path, including
jacket/shadow clearance, against every rotated component footprint: no hiding
wires underneath panels. Keep narrow terminal corridors only. Do not add a
permanent slack strip, inter-cable avoidance, disconnected coils or per-wire
scales. Verify overlap acceptance, distinct jacks/colors, length, smooth coils,
rotated obstacles, compact scenes, bounded failures, policy injection and unchanged
WAV; version diagram metadata separately.

Separate semantic musical/performance links from audio cables. Use orthogonal
schematic routes, no coils/stock lengths, and distance-based dashes with a solid
terminal tail. Audio jacks get fixed outward strain relief, a 90-degree turn following the adjoining span and tangent continuation; reverse the destination terminal. Protect these
pieces from drape/coil fitting and include their lengths in the total. Constrain
body departure/arrival so it cannot reverse immediately after the arc. Rotate
from the actual jack normal, keep vertical-jack lateral behavior deterministic,
and test endpoint tangents, protected shape, dash subdivision invariance and
clearance of the whole assembly.

For layout-only containers (EQP-22), use typed RowContainer (vertical rows),
ColumnContainer (horizontal columns), DisplayItem and ChildPanelItem declarations
on ComponentDefinition.arrangement. Put child references in one child-only
ChildPanels region; surround it with parent controls through nested containers.
Preserve exact references through parameter projection and explicit visibility;
never turn containers into DSP nodes, paths, ports, compact ancestors or skins.
Use the common measured plan in compound and tabletop layouts, preserve natural
sizes and reject overflow rather than wrapping/shrinking. Protect arranged
subtrees from ancestor text collapse; retain hidden-detail summaries exactly once
below arranged content, measured through the skin and outside the enclosure.
Include orientations explicitly in diagram identity while excluding them from
audio identity. Measure and paint vertical LEDs through the
selected skin. Run test_panel_arrangement.py, verify unchanged WAV/observations,
then inspect a real guitar/xylophone frame and run the full suite. See
[the arrangement guide](../../../docs/architecture/panel-arrangements.md).

For string-family arrangements, reuse the shared guitar/bass declaration for
four/six strings and one/two pickup columns. Arrange bowed strips from the actual
pre-body string-bank outputs; keep level/color and body-gain/bite controls grouped
and all four aggregate diagnostics distinct below. Apply ownership/power projection
first and retain its surviving aliases; preserve full-detail child enclosures and
family skins. Run test_string_panel_arrangement.py in both layout styles, compare
all signal arrays and audio identity, and verify the accepted trio WAV pin. Inspect
actual bowed, wood and white-resin proof frames under ignored build paths.

For native effective marimba (BAR-06), package the frozen 24-pitch response and
canonical float64LE pins without reference audio. Keep profile loading lazy and
offline fitting/FEM imports outside runtime. Inject the response renderer,
kernel provider, bounded preparation options and factory; identity includes the
resolved backend. Preflight before any DSP, retain immutable per-execution kernels,
and test failure/cancellation cleanup. Reuse NAVY and the xylophone's shared
vertical readout bank after projection, observing actual per-bar outputs.
Preserve chronological strike accumulation and post-sum gain to retain the
accepted Bach PCM. Check all pins, odd-block/spool signal parity, expression once,
skin/visibility invariance, installed-wheel isolation and legacy xylophone pins.
Render and inspect the ordinary serialized marimba and mixed mallet videos;
verify full ALAC audio and frame counts. Keep numerical environment qualification,
unresolved dataset licensing and unknown physical measurements explicit.
