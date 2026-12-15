---
name: equipment-studio-development
description: Build or modify note-driven equipment studios, composite instruments, musical bindings, amp/room processors, recursively preserved equipment panels, intentional representations, schematic symbols, or independent production visualization modes in Submediant.
---

# Develop musical equipment studios

For native ukulele changes follow
[UKU requirements](../../../docs/requirements/ukulele-equipment.md) and
[recording calibration](../../../docs/guides/ukulele-recording-calibration.md).
Preserve physical reentrant string order and exact unbent audio. For authored
bends retain onset modes, coefficients and damping; use absolute-age discrete
phase, preflight the complete curve against retained-mode limits, hold its final
pitch through release and charge curve work to the existing budget. This models
phase following, not changing tension. Run the bend, equipment and string-model
tests. Keep complete Lanterns production sources in local-music and renders in
build. Register calibration with explicit score-directory and baseline-WAV inputs;
freeze their raw bytes, distinguish caller pairing from render proof and require
hash-matched overrides. On interruption inspect the ownership record and use the
recover action; preserve unrelated files, changed evidence and published baselines.
Run registration/recovery tests, calibration tests and documentation checks.

For microphone capture/stereo boards, read [REC-01–07](../../../docs/requirements/recording-capture.md)
and [the recording guide](../../../docs/architecture/recording-studios.md). Use the
opt-in version-2 RecordingStudioDefinition and one authored distance/angle per
room emitter/microphone. Validate the complete derived routing before DSP; preserve
signed polar rear lobes, inverse-distance amplitude, fractional travel delay and
full finite filter tails. Route mono captures through independent real L/R console
buses, with actual paired meters. Draw acoustic paths dotted with capture labels,
without physical cable metadata. Test awkward block sizes, stereo interleaving,
room isolation, Config substitution and failed publication. Preserve mono pins and
the historical per-drum console fixture; the current rock example uses one whole-kit
microphone. Verify full stereo ALAC equality and the AAC derivative. Do not claim
48 kHz, durable captures or the static room illustration from the direct-capture
increment. For geometric capture follow REC-08–10: explicitly compile a complete
immutable single-room scene into version-3 full-precision paths, keeping version-2
direct capture intact. Validate exact placements and preflight full tails before
DSP; apply signed polar response independently to each image path. Use six effective
broadband absorption values and bounded order0–3 images; distinguish image cells
even when boundary hit counts coincide. Describe version-1 scenes as broadband
early-reflection models. Describe source height as elevation. Compare unchanged source PCM/direct paths, serialize/reload
capture and verify awkward-block equality, actual Config overrides and failure
cleanup. Run scripts/check_room_comparison.py; retain common-gain masters and
labeled listening derivatives with authored preset provenance. Temporary readers still expire on result close.

For bandlimited microphone propagation follow REC-11. Select microphone model 2
explicitly (studio format version is separate); preserve default/omitted model 1
and its pins. Use the dedicated bandlimited factory hooks. Qualify 65-tap Kaiser
sinc gain/phase through 11 kHz at 24 kHz, with a declared 32-sample algorithmic
latency and conservative 64-sample FIR tail beyond floor(travel). Normalize each
fractional kernel, never the aggregate room IR. Test signed/near-cancelling paths,
integer and boundary fractions, independent time-domain samples, guard-band limits
and awkward block rendering. Reject mixed latency profiles and unaligned DI feeds;
keep physical delays distinct. Validate and retain new packages' hashed capture-timing
snapshots; never retrofit old captures or silently rebuild changed-runtime packages.
Keep old/new renders separate for listening comparisons.

For durable recording packages follow [PRD-01–05](../../../docs/requirements/production-packages.md)
and [the package guide](../../../docs/architecture/production-packages.md). Keep input
snapshots/capture recipe separate from published immutable mix revisions. Use explicit
inventory roles, subjects, parents, ordered layouts, extents and hashes; never infer
semantics from filenames. Retain float64 captures and route the existing mono strip
DSP into named buses with bounded non-pickle mapped reads. Prove zero capture on
remix and console parity. Serialize build/clean/verify, publish immutable outputs and
switch the manifest last; journal only owned pending files. Reject corrupt inputs,
path/symlink escapes and changed runtimes; clean only listed artifacts and retain
expected hashes. Verify delete/rebuild, lock/failure/recovery boundaries, unavailable
meter values, backend identity and analytic loudness/LFE/intersample fixtures. Label
listening derivatives and master-input buses; do not claim release mastering or
Dolby delivery from this foundation.

For static room schematics follow REC-13. Use physical scene positions and heights,
explicit vertical axes and all six boundary labels. Validate the complete compiled
recording against scene/compiler before drawing; embed scene/capture/view identities
and approximation provenance. Keep Pillow lazy, DSP unexecuted, source paths
protected and image publication atomic. Use generic markers where physical props
are unauthored; do not call a schematic a realistic room illustration.

For reusable performances follow [TAKE-01–05](../../../docs/requirements/retained-performances.md)
and [the retained-performance guide](../../../docs/architecture/retained-performances.md).
Keep source takes separate from capture/mix packages; bind explicit source roles,
clocks, extents, hashes and source processing. Retain full visible samples with a
bounded slice inventory, owned reopened readers and failure cleanup. Never reuse
old microphone/console observations for changed audio. Recapture only microphone
block graphs from saved signals; preserve travel delay and align explicit DI only
for scheduling latency. Preflight retention/spool budgets. Prove fresh-process
zero-source execution, live parity, source immutability and clean/rebuild with
scripts/check_retained_performance.py. Import only a verified selected mix for
mastering; upstream audio and original runtimes may be absent. Reject ambiguity,
corrupt selected PCM, lineage/timing changes and unsafe paths. Recompute retained-
capture settings parents; preserve production-v1's opaque settings parent with an
explicit recorded_only provenance status, without inferring historical IDs. Current source and
capture execution remains qualified at24k; a48k field does not qualify synthesis.

For post-mix mastering follow [MST-01–06](../../../docs/requirements/mastering-station.md)
and [the station guide](../../../docs/architecture/mastering-station.md). Import a
verified retained float mix without capture-runtime dependence; preserve source
and recipe/provenance in a separate immutable mastering bundle. Reuse the shared
lock/path/publication/recovery primitives, with the correct manifest decoder.
Keep EQ optional and dynamics explicitly maximum-channel linked. Verify actual
sample-aligned gain reduction, attack/release and bypass; retain stage observations.
Qualify the complete oversampled limiter/SRC/PCM24 chain against backend and
independent true-peak references. Prioritize ceiling over an authored loudness goal.
Record scheduling compensation, preserved capture timing and finite tail padding;
verify impulses and terminal flush. Apply specified seeded TPDF once at final24-bit
conversion, decode/recheck output, and retain same-clock level-matched comparisons.
Reject unqualified surround before processing. Keep source bandwidth, initial
qualification and human listening acceptance explicit; do not claim Dolby delivery.

For unified modeling follow [PMO-01–05](../../../docs/requirements/physical-modeler.md)
and [the modeler guide](../../../docs/guides/physical-modeler.md). Use explicit
family hypotheses and supported named fitting methods. Seed/derive immutable
resolved snapshots; never mutate the parent instrument or infer geometry from
compiled audio parameters. Keep corpora separate, roles/exposure explicit and
reserved files unopened. Report starting/overridden/fitted comparisons, actual
call budgets, unavailable diagnostics and unknown measurements/licensing. Validate
fresh standalone components, sparse-pitch rejection, independent playback and
native-conversion capabilities. Use exclusive experiment directories and audit
completion hashes. Building a candidate does not accept, place, promote or commit
it. Extend via typed Config hooks; migrate specialized methods with parity tests.

For marimba sonic-profile revisions follow BAR-06 in
[struck-bar requirements](../../../docs/requirements/struck-bar-transfer.md).
Ship one current profile for both JSON and Python construction, with no runtime
version selector. Preserve superseded models in research archives and Git history,
not package data. Update current examples without adding compatibility branches.
Register fitting masks, parameter eligibility and numerical promotion guards;
preserve failed candidates and label all previously examined data as development.
Verify every new pin, block/spool equality, installed-wheel playback of the sole
current profile, and same-gain full-tail auditions. Record accepted metric
tradeoffs and leave xylophone findings explicit rather than changing its profile
as a side effect of marimba work.

For every subsequent instrument-model comparison, follow
[SPC-05](../../../docs/requirements/spectral-analysis.md) and
[the shared diagnostic guide](../../../docs/guides/instrument-timbre-diagnostics.md).
Use the Config-injected InstrumentTimbreAnalyzer in report construction, outside
optimizer residuals. Supply the same onset convention, frequency anchor and
observation support to both clips. Declare harmonic or inharmonic ratios; omit
them for broadband-only diagnostics rather than guessing. Review attack brightness,
band trajectories, decay slopes and unavailable reasons alongside eleven-band
shares. Keep weak/unresolved bands and repeat-attack limitations explicit; do not
infer a unique physical cause or perceptual loudness equality. Preserve frozen
reports and add a separately identified sidecar for previously opened data.
New model families must wire this reporting service into their evaluation path,
and prove its use with synthetic signals and Config substitution tests.

For native ukulele follow [UKU-01–05](../../../docs/requirements/ukulele-equipment.md)
and [the staged plan](../../../docs/guides/ukulele-implementation-plan.md). Keep
the guitar hierarchy unchanged. Derive endpoint drive without the displacement
observation factor; keep physical dimensions unknown. Reuse explicit up/down
strums in physical string order, validate frets and unsupported gestures, and
apply expression once. Count every release tail, preflight work/headroom, and
never silently steal old rings. Preserve absolute-age arithmetic and fixed order
across blocks; maintain the separate bounded body filter through note-offs.
Test analytic force coefficients, dense retriggers, causal prefixes, all string
signals, body tails, independent instances, actual injected identities and skin
invariance. Inspect the original fingerpicking/strum/solo video, full ALAC/CLI
parity, neutral/body comparisons and wheel isolation. Keep synthetic diagnostics
separate from licensed-reference fitting and listening acceptance.

For the first ukulele string probe follow
[PLK-01–03](../../../docs/requirements/plucked-string-probe.md) and
[the guide](../../../docs/guides/ukulele-string-probe.md). Keep it separate from
native guitar/mallet definitions. Validate triangular displacement and release
from rest, preserve signed coefficients and fixed gain, and distinguish observed
displacement from bridge force/radiation. Preflight the whole modal inventory and
audition before DSP. Use Config-injected compiler/renderer/options, strict portable
models, real override identity tests and reload parity. Report pruning, taper,
relative-band coverage and unknown measurements/licensing. Do not claim a native
or calibrated ukulele from the open-string experiment.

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

For ukulele recording calibration (UKU-06), snapshot the native prior and original
demo, pin reference bytes/license/processing, and register splits and the complete
protocol before decoding. Prove calibration/native parity and string-assignment
invariance. Keep recording filters in analysis only; predeclare unknown-phase
sensitivity. Use absolute/relative eleven-band shares and early temporal evidence,
fixed body-weight total and fixed output force scale. Bound decode before allocation
and count actual Jacobian renders. Select converged development candidates only,
then exclusively open test data without retuning. Preserve failed slots and the
exact prior fallback. Render the same musical score at common gain, label optional
level matching, and keep fitted output opt-in with unknown physical dimensions.
Use `ukulele-fit fetch/register/fit/evaluate/audition`; see
[calibration guide](../../../docs/guides/ukulele-recording-calibration.md).

For PMO-06 two-path guitar experiments, preserve exact native Cedar graph parity
and use grid-aware fitting for quantized controls. Keep independent normalized
string/velocity-pickup hypotheses explicit about per-note aperture/position and
unknown body geometry. Register pitch-group splits before decoding, freeze both
models and training-only listening gains before evaluation, and preserve all
priors/results. Run guitar candidate math/block/native-prefix tests and fresh-process
playback probes. Use `cedar-study` subcommands and keep candidates unparented;
search completion is not convergence, and same-specimen holdouts are not new
instrument validation. See the physical-modeler requirements and guide.

For PMO-07 handling observations, declare outer surface separately from core/gauge
and effective roughness. Keep contact, open-note rattle and recent same-string
fretted movement distinct. Measure recency from previous note-off and schedule
inferred movement at the incoming onset. Use explicit seed plus musical coordinates,
never incidental note IDs or global RNG state. Preflight combined work/headroom and
all tails; verify tiny/odd blocks, rename/insertion/prefix invariance, zero levels,
strict optional profiles and actual injected-backend identity. Preserve dry pins.
Audition dry, combined and isolated handling at the same frozen gain; distinguish
this authored pickup-domain approximation from solved friction or recorded evidence.

For PMO-08 sympathy experiments, use explicit sparse ResonanceProfile routes and
separate typed availability controls; bind the latter into the render identity.
Validate string fretting against availability, including mute-fade completion;
never infer reopening from note-off or exclude plucked open receivers. Use the
actual guitar pre-electrical, uke endpoint or bar output stage and apply downstream
filtering once. Count all source/receiver/filter tails and history/work/headroom.
Test finite convolution, each mode's quiescent reset, re-excitation, tiny blocks,
control boundaries and untouched native pins. Keep weak observation coupling
separate from future energy-conserving/backreacting physics. Use shared timbre
and coherent-output diagnostics, and label native xylophone source probes as such.


For PMO-09 native Cedar, use the packaged accepted profile and semantic plucked
role. Reject obsolete recipe controls, retain archival playback through explicit
generic voicings, and apply training gain once. Verify accepted PCM with
`instrument_study.py cedar-release audition`, native phase/short-chain/availability
and spool tests, loud-score rejection and full non-Cedar regression. Preserve the
ordinary branch exactly; integrate expressive discrete phase from bounded pitch
segments, retaining slide excitation and terminal release. Record anticipatory
availability controls and keep actual string drive displays. For the next guitar,
use `solid-guitar register/prepare/fit`; register before decoding, distinguish
flatwound source metadata from roundwound priors, and leave evaluation unopened
until both starts and training-only gains are frozen.


For PMO-10 physics-first migration, run `physics-hierarchy audit` before proposing
parents. Distinguish native acceptance, historical selection, authored priors and
calibrated candidates; never select a profile merely by filename recency. Use
`extract-magnetic` and `resolve` for pinned structural templates, retaining original
artifact hashes and proving exact profile reconstruction. Keep model family,
template lineage and equipment placement separate. Do not unify parameters with
different units or observations, or mistake fixed study settings for learned
constants. Preserve accepted PCM/backend pins and standalone playback. Introduce
shared numeric constraints only as a new registered experiment with independent
fits, held-out evidence and explicit regressions. See the physics hierarchy design.

### Physics template workflow (PMO-11)

Use `instrument_study.py modeler from-template`, `audit-template`, and
`build-template` for verifiable parent-to-candidate lineage. Ordinary build
provenance text is not an audited parent chain. Keep magnetic and endpoint/body
contracts distinct. Use `physics-hierarchy reconcile-ukulele` to preserve the
historical prior/experimental-fit decision. `extract-bars` snapshots atomic native
profiles; `audition-bar` verifies unit pins with their native renderer. Marimba can
feed the float modeler; integer xylophone request conversion must explicitly fail.
Never infer dimensions or promote fits from template membership. Record evaluation
regressions by register and preserve frozen training-only gains and unopened groups.

For PMO-12 pooled numerical experiments, use `shared-guitar register/fit/score` in
an exclusive build directory. Register full starts and exact grouped splits;
retain retrospective exposure and equal pitch/specimen weighting. Freeze both
constrained and independent arms before scoring. Check the nesting replay and
report optimizer gaps, start variation, per-pitch regressions and actual costs.
Do not promote the pooled slope or open reserved audio from this development run.

For parameterized physics reuse, follow [physics-parent-extraction](../physics-parent-extraction/SKILL.md).

For PMO-14 coordinated trials, follow the multi-family-physics-trials guide and
`physics-batch register/run`. Freeze the complete adapter implementation before
registration; keep failures immutable. Report scratch prior/fit and native prior/
extended fit separately. Use family-specific supports and actual native baseline
parity. Do not count short cello sustains as attack/release validation, isolated
hat states as choking validation, or bass sample labels as measured wood geometry.

For BOW-09 playable family trials, use `bowed-physics register/fit` and the
playable-bowed-physics guide. Keep physical source parameters separate from the
persistent passive body; preserve complete extended snapshots and independent
scratch coefficients. Reuse continuous gesture execution and disclose retained
contact laws, normalized excitation, imposed pluck-position coupling and unknown
physics. Freeze all paths before evaluation; preserve unqualified references in
separate frozen-model reporting recovery without refitting. Georgia auditions
must replay the original pin, preserve resolved controls and gains, and preflight
full-duration work/tails. Verify all fitted parameters reach DSP, held color
curves and slurs partition exactly, and every serialized model plays without
corpus access. Do not promote from a sparse retrospective fit.

For BOW-10 maker-informed geometry, use `bowed-geometry register/fit/evaluate/summary`
and [the geometry guide](../../../docs/guides/bowed-geometry-hypotheses.md).
Separate documented specimen identity, comparable dimensions and authored ranges.
Use typed injected compilers; mark unsupported fields inactive. The first adapter
changes body frequency scale only via an explicitly approximate uniform-similarity
law; preserve source/contact/decay/gain fields and exact reference embedding.
Preflight every candidate, reject invalid scales without clamping, pin parent
completion relationships and all inputs, replay per-recording training baselines,
and keep baseline/nominal/selected snapshots. Freeze all families and paths before
retrospective scoring; never attribute Iowa maker evidence to TinySOL specimens.
Report zero-body-gain insensitivity, boundary selections, inactive string length
and nonunique dimensions. Verify serialized playback and exact block/export parity
without promoting a candidate.

For BOW-11 geometry-first trials, use `bowed-end-to-end register/fit/evaluate/summary/audition`
and [the end-to-end guide](../../../docs/guides/bowed-end-to-end-comparison.md).
Compile independent plate and cavity modes from strict SI-converted descriptions;
record authored material/shape/decay/coupling assumptions separately from sourced
length estimates. Validate reciprocal orthotropic stiffness, contact occupancy,
fixed mode inventory and a separate pluck prior. Keep prescribed pitch contours
and note-level geometry distinct. Verify analytic scaling, old-model dispatch
parity, complete standalone snapshots and slur/crossing/bend/pizzicato exports.
Register common training data and objective-call caps; count incremental stages
and cache hits honestly. Freeze all nine selections before retrospective scoring,
keep historical fits outside budget-matched claims, replay their per-recording
losses, and report source-specific and per-dynamic regressions. Preserve reserved
samples and existing native instruments.

For source/body ablations under BOW-11, use `bowed-ablation` and
[the factorial guide](../../../docs/guides/bowed-source-body-ablation.md).
Separate fixed donor swaps from freshly fitted combinations. Transfer only body
modes/scale/gain; verify common non-body profile fields and source ownership.
Keep factor-specific priors/bounds, training IDs/weights and budgets fixed across
counterpart cells. Require exact endpoint parameters/PCM and historical loss
replay, freeze every cell before scoring, and report both directional simple
effects and interaction on common recording groups. Describe approach packages,
co-adaptation, retrospective exposure and recording dependence; do not interpret
loss interaction as measured physical coupling or promote a winner automatically.

For finer bowed contact laws, use `bowed-contact` and
[the contact guide](../../../docs/guides/bowed-contact-laws.md). Use common priors,
bounds and a fixed body; separate position and footprint scaling, preflight every
mixed-law corner/register, and verify common pizzicato PCM exactly. Preserve
prior/refit contrasts separately. Audit all corpus metadata fields, missingness,
units, session attribution and already-opened file annotations; classify physical,
performance, observation and provenance evidence. Never treat microphone distance
as bow position, dynamics as calibrated force, or instance IDs as independent
specimens without evidence. Keep unknown/private fields explicit and reserved
audio unopened. Report conditional errors by recorded factors before choosing
future model extensions.

For latent bow-position calibration use `bowed-position` and
[the profiling guide](../../../docs/guides/bowed-position-profiling.md). Reprofile
positions for each shared training candidate; do not freeze initial estimates as
measurements. Bound candidate grids and actual renders, include the default first,
and retain full loss curves/boundary/ambiguity reports. Freeze all shared models
before validation adaptation. Report fixed, same-clip conditional and early-half
calibrated/late-half scores separately; disclose full-clip F0/onset conditioning.
Do not assign bow positions to pizzicato, call profile minima physical measurements,
or accept a model merely because same-clip adaptation lowers its loss. Keep latent
recording controls out of the portable model's unchanged default performance.

For short recorded bowed-performance comparisons use the
[URMP phrase guide](../../../docs/guides/urmp-bowed-phrases.md) and `instrument_study.py
urmp-phrases`. Freeze annotation-only excerpt selection before candidate listening;
keep reference-conditioned pitch/timing identical across candidates. Log inferred
fingering and all overlap compatibility adjustments; preserve original annotations.
Keep unknown gestures/specimens/recording chain explicit. Retain raw diagnostics,
one-gain-per-clip listening normalization, full-prefix tails, exact compiled-studio
block replay and completion hashes. A three-phrase pilot is not corpus-wide model
acceptance and does not authorize training on the reference phrases.

For all subsequent instrument-model reports follow SPC-06 and the
[energy/expression guide](../../../docs/guides/performance-energy-expression.md).
Use the Config-injected shared energy analyzer; keep compact summaries by default
and dense trajectories explicit. Provide note spans when known, distinguish missing
from empty annotations, and keep rest/overlap/silence/support qualifications visible.
Energy residuals are diagnostic, not optimizer coordinates or inferred player intent.
When mapping reference expression onto playback, freeze the same controls for every
candidate, retain raw/control/compression evidence and listening gains, and label
same-reference errors as reconstruction. Preserve historical reports and unchanged
flat audio; verify real compiled-studio block parity.

For reference-conditioned bowed texture analysis follow SPC-07 and the
[bow-bite guide](../../../docs/guides/bow-bite-analysis.md). Use BowBiteConfig and its
injected analyzer; retain continuous absolute/relative brightness, off-harmonic
share and normalized flux. Treat tags as modest navigation aids, with contributing
terms, baseline support and spectral resolution. Check gain/AM/vibrato controls,
full-window overlap and pitch/bandwidth availability. Preserve per-note absolute
texture and source-time tags in a new pinned sidecar. Compare conditions using
eligible duration and retain subtle/middle/strong/untagged listening examples.
Probe pressure, contact, tone and position independently; do not call the current
pressure multiplier a friction solver or identify physical force from noise.

For model-owned bowed pressure follow BOW-12 and the
[pressure guide](../../../docs/guides/bowed-pressure-response.md). Keep normalized
performance pressure separate from immutable model response coefficients and final
gain. Use the shared injected evaluator; label exponent deltas and authored laws.
Prove old/neutral/reference-pressure parity, contact-only tonal invariance and
single amplitude application. Check response extrema at the full clipped pressure
range, not just audition values. Verify frozen outgoing attack versus live outgoing
sustain/contact response, interrupted handoffs, tiny-block studio replay and fresh
JSON playback. Report raw levels, matching gains, actual response values and color
saturation. Compare individual response terms before a combined hypothesis; do not
promote or call it calibrated friction based on an authored pressure sweep.

For independent bowed contact fitting follow BOW-13 and the
[independent texture guide](../../../docs/guides/independent-bowed-texture.md).
Keep per-recording/per-mechanism snapshots independent before parent extraction.
Freeze target-derived gestures and tonal/body seeds, retaining both incumbents.
Register grouped full-support windows, bounds, budgets and training/evaluation
seeds. Reject unqualified selected arms explicitly; retain failure evidence.
Combine native waveform/complex bases before power and verify full-graph parity,
linked attacks, pressure-free handoffs, zero RNG draws and fresh JSON playback.
Report every arm, component loss, seed, guard unit and unique support duration.
Do not identify a bow, infer force, or promote common coefficients from a lower
conditional error on one recording per instrument.

For the BOW-13 additive pulse-copy audition, use `instrument_study.py bowed-pulse
audition/audit` and the bowed-pulse-copy guide. Preserve original pitched drive,
add the attenuated tremolo clone before body resonance, and leave contact noise
unchanged. Check exact neutral/pizzicato parity, shared slur/crossing clocks,
cycle mean/sidebands, native block replay and standalone snapshots. Retain a
mean-equivalent steady clone and common-gain audio. Label authored rates and
finite-gate alias limitations; do not promote from audition scores.

For pulse gain/rate/curve searches, register the complete grid and zero baseline,
retain independent family selections, count unique cases, and freeze all selections
before retrospective scoring. Prove native affine-cache waveform/objective parity
at intermediate gains; deliver fresh native audio. Compare the selected periodic
copy with its matching steady-mean control, report component regressions and
boundary minima, and do not infer a common bow law from shared search boundaries.
For perceived missing resonance, compare note-balanced harmonic and absolute-band
shares using each waveform's pitch trajectory. Merge masks for total coverage,
mark unresolved individual harmonics, retain higher harmonics separately, and
report unique support and actual body/drive stems without interpreting correlated
RMS as energy fractions. See the bowed-pulse-copy guide.

For SPC-08 paired frequency ablation use `instrument_study.py frequency-residual
run/audit` and the frequency-residual guide. Pin the existing comparison, apply
identical masks with fixed gains/support, and retain reference-energy fraction,
discrepancy fraction and retained-signal error separately. Keep full-phrase and
note-contained weights distinct; verify complementary masks and STFT reconstruction.
Report low-energy ratios as unavailable while preserving excess energy. Deliver
both missing/excess magnitude-difference auditions with their own source phases,
common listening gain and explicitly labeled boosts. Do not claim waveform
subtraction isolates model error, that inverse-STFT residuals reconstruct the
recording, or that moving-sweep audio supplies fixed-cutoff statistics.


For SPC-09 paired static reports use the injected ReferenceBandAnalyzer. Fit the
reference once, preserve full DC–Nyquist coverage and freeze edges for candidates.
Publish resolved counts and actual achieved quantiles; never split a bin to fake
resolution. Preserve absolute historical objectives. For diagnostic removal use
`instrument_study.py reference-bands run/audit`, rank framewise error rather than
static share equality, retain full-domain evidence and use one declared removal
order across models. Include weak-tail excess relative to full reference energy.
Keep schema-origin and snippet observations separate and reject protocol mismatch.
See the reference-energy-bands guide; do not infer physical causes from these scores.

For physical-model fitting, performance-conditioned comparisons and spectral
revalidation, follow `../luthier-modeling/SKILL.md` and LUT-01–04. New paired
reports lead with SPC-09 percentile bands; fixed eleven-band objectives below
remain historical reproduction contracts, not the default new reporting view.

For the existing full-detail technical mastering view follow MST-07. Normalize documented finite
CompressionRatio presets into existing numeric settings; infinity directs callers
to PeakLimiter. Keep the rendering-only projection out of executable equipment.
Append a reserved six-panel bottom row with actual console L/R cables; preserve
legacy equipment packing and fail on insufficient canvas. Capture bounded real
native-clock stereo envelopes during the single mastering execution, keeping
source observations alive through encoding. Label10ms envelopes,10Hz gain reduction,
unavailable silence and fixed whole-track statistics. Preserve capture timing,
compensate processing scheduling and include declared tails. Verify one synthesis,
one master, original input identity and decoded movie/PCM24 equality with
scripts/check_mastering_view.py; do not imply historical instrument replay.

For compact recording panels (REC-05), share the microphone presentation helper,
not an acoustic model. Preserve the complete arrival/sum/capsule component tree
and use the checked exposed-interface projection; show one actual mono output
scope plus plain source/distance/incidence/response/latency summaries. Label
geometric direct-path rounding and reflected counts separately. Keep dotted
external acoustic paths. Arrange console input strips in authored horizontal
order with actual paired meters and master controls alongside; preserve complete
child/bus accounting. Fail explicit overflow rather than shrinking/wrapping.
Check maximum arrivals/long labels, exact WAV/render-ID/observation parity and
readable proof frames with test_recording_panel_layout.py and check_mastering_view.py.

For REC-12 use StereoLevelDisplay's two typed signal_refs at every boundary.
Preserve the existing single-signal canonical shape; don't duplicate mono samples
or independently normalize stereo bars. Validate both refs and extents before DSP,
retain subtype/right endpoint through parent selection and JSON, and render both
in standard/compact/tiny/text paths. Match one mono LED width and fixed scale.
Mixer three-digit layouts must measure full signed/decimal text and units, wrap
labels readably and place controls abreast. Test left-only/right-only lighting,
missing right refs, projections, dual text and numeric containment. Mastering
panels show their own operation (EQ, actual GR, constant gain, conversion policy);
only final output carries general stereo levels and fixed track statistics.

For EQP-23 tabletop tensions, use explicit typed root-panel relationships:
ordered ADJACENT chains and weighted NEAR preferences. Reject invalid endpoints,
duplicates, hard cycles/branching, weighted-hard links and overflow before DSP;
allow soft cycles/shared anchors. Score the actual member positions in rotated
hard groups, not group centers; balance attraction with board height and retain
normal clearance/real cable checks. Keep the unconstrained packing path exact.
Preserve relationships through JSON/room compilation, exclude this field only
from audio canonicalization and record resulting diagram identity in view/movie
metadata. Source snapshot hashes still change with JSON bytes. Prove determinism,
empty-layout parity, grouped-anchor geometry, invalid inventories/widths/cables
and exact audio parity; inspect the real ensemble before delivery.

For compact mastering cards in that technical view, use two columns for settings/statistics and the
stage readout. Measure/wrap actual text without clipping or shrinking values;
retain the output stereo meter footprint. Keep header/cable lanes outside the
card contents and verify column containment, routed stereo leads and a real
mastered movie with unchanged decoded PCM.


For planned intentional production visualizations follow
[RPF-01–12](../../../docs/requirements/rendering-profiles.md) and
[the implementation audit/decisions](../../../docs/architecture/production-visualization.md).
Identify actual instruments, environment, capture and output; include mixing,
effects and mastering only when used. Microphone, DI and digital capture are valid
explicit alternatives. Do not invent geometry or processing. Keep the existing
EQP technical panel family and MST-07 six-stage technical view/fixtures compatible.

For the implemented bounded V1 slice, use `EquipmentViewConfig` and
`EquipmentViewRenderer` over an open retained result; read
[the prototype guide](../../../docs/architecture/equipment-representations-v1.md).
Keep numeric READOUT/KNOB/SLIDER semantics, model-derived versus measured plots,
scoped inner/outer boundary occurrences and explicit repeated-instance route maps.
Use configured-font native-size qualification; portable SVG typography is not yet
qualified. Run `scripts/check_equipment_views.py` with audio execution forbidden,
compare retained hashes and retain view coverage/identity metadata. Unsupported
families, missing/closed samples and measured overflow must fail or take only
explicit alternatives. Keep the provisional API separate from legacy movie boards.

Choose among seven independent representation families with measured readable
bounds, applicable ports/observations and explicit abstraction. Reuse semantic IDs,
not DSP nodes, across views. Use first-class monochrome schematics and typed-anchor
bindings; validate family inheritance, labels and topology-derived crossings/dots.
Distinguish electrical/bus/acoustic/Music/control/value links without implying type
conversion. Follow the researched vocabulary and retain asset/source provenance.

Keep six named purpose presets compositional: objective and authored musical
participant inventory remain independent of scratch/release mode and injected
size/projection/layout. A kit does not count as several participants. Plan
eight independently renderable modes and a shown/abstracted/omitted/unavailable
coverage record. Author complete-purpose or explicitly partial coverage; qualify
native-size flat frames and ordinary spherical viewports, seams, dwell and finite
angular capacity. Use authored pages/allowed abstraction rather than shrink-to-fit.
Design maximal360 regions while testing flat content units early.

Use [the six-purpose stories](../../../docs/requirements/stories/production-video-purposes.md)
and [V2 observation plan](../../../docs/architecture/production-observation-plan.md).
Release covers all applicable modes inside the video; a mode label is insufficient.
Record applicability/reason separately from unavailable evidence, explicit abstraction,
interval/region and data lineage. Scratch targets cheap visual work and useful
purpose-specific diagnostics, without lowering audio fidelity or reference-metric
precision. Report acquisition, analysis and render/encode cost separately. Retain
release-ready union data even for initial scratch views; scratch-only promotion
must capability-check and fail or use explicit alternatives, never rerun audio.
References are optional; comparisons keep source/mix controls, changed variables,
A/B identity, audition gain/alignment and raw measurements explicit (RPF-12).

Preregister a bounded reusable observation union independently of original visible
placements. Retain sufficient samples/aggregates, settings/events/initial states,
clocks/latency/tails and selected branch provenance; preflight disk and memory.
Do not derive full scopes/FFT from insufficient envelopes. A visual request must
execute zero synthesis/capture/mix/master; missing data permits only an explicit
alternative or failure. Additional collection is a separate production revision.
Preserve old package hashes and storage/encoding lifetimes. Keep physical sound
coordinates separate from panel poses. Recheck YouTube360 delivery rules and
qualify actual orientation-aware playback before claiming target support. Dolby
and album packaging are deferred. Use the V0–V6 stories and negative acceptance
cases before freezing public schema or footprints.


For reusable recorded-audio values and cross-room assembly follow
[PERF-01–08](../../../docs/requirements/recorded-performance-composition.md).
Keep the Performance/resolver API marked planned until prototyped. Distinguish
selected bus, editable recording tracks, source take, authored score and temporary
result. The mastering rack accepts typed Performance; injected resolution/compositing
precedes post-mix DSP. Preserve legacy adapters and lineage verification grades.
Require explicit selections/placements/gains/matrices, common clocks and deterministic
sum order; allow repeated leaves, reject cycles and bound resources. Preserve full
tails by default, disclose explicit stored-sample trims and use only explicit
nonnegative integer scheduling padding; never remove physical delay or round
unsupported alignment. Wet recordings do not pass through a room again. Distinguish
master rebuild from resolved audio versus composite rebuild needing leaf bytes and
recipe. Prove each separately; cleanup never deletes parents. Show each room and
map member observations to the delivered composite timeline. For the padded booth,
use authored high broadband absorption with recording-owned placements; compare
unchanged emissions/direct paths and reduced reflection gains against hard walls.
Room-membership separation is not measured soundproofing or transmission physics.


For the planned strict signal profile follow [SIG-01–10](../../../docs/requirements/typed-signal-domains.md).
Match Waveform/Audio exactly across external/internal cables, sums and parent/child
boundaries before DSP; validate clock/layout separately. Require declared conversion
equipment, never infer domains from amplitude, gain, filenames or array shape.
Permit same-domain effects and legitimate unity/zero amplifier gain. Keep normalized
samples uncalibrated unless an explicit physical-reference contract exists. Plots
may inspect signals but do not convert them. Do not confuse DisplayKind.WAVEFORM
with the new domain, existing musical-event PortKind.PERFORMANCE with recorded
Performance, or diagram ACOUSTIC edges with pressure ports. Preserve legacy AUDIO
semantics/pins through explicit versioned capability boundaries. Keep the extra
electrical/acoustic interpretation marked proposed until selected; then qualify
speaker, microphone and preamp conversions without inventing amps for acoustic
instruments. Prototype complete typed execution/observations/storage before claiming
support; an enum addition alone is insufficient. Cover both mismatch directions,
nested/hidden conversions, saved raw input, silence and sample-format mismatches.

For Logic/Music ports in that profile, declare directions, schema and timing for
outputs as well as inputs. Keep persistent Boolean state/gates distinct from trigger
occurrences, including initialization, time boundaries and reset. Never coerce0/1
sample buffers or static Boolean settings into routed Logic. Require declared logic
operators, event merging and explicit trigger-to-note conversion; a gated amplifier
has separate control/signal ports. Music producers and transformers must route actual
produced events with accepted schema/family/timebase, not substitute parent notes.
Preserve raw versus resolved musical contracts and recorded Performance distinctions.
Declare deterministic collisions/fan-in while fan-out preserves event identity; do
not impose a universal note priority. Qualify held-state/boundary-trigger behavior,
reset and block-size parity with bounded event work before claiming runtime support.
Existing musical input helpers do not demonstrate music-output or Logic execution.

For implemented V2a observation planning use
[the logical compiler guide](../../../docs/architecture/observation-planning-v2a.md).
Author stage/branch/subject data obligations independently of display layout.
Require all applicable release-intent view obligations, even for a scratch render;
keep baseline graph/settings/event/state requests explicit. Match actual observed
signal units/fidelity and preserve multi-input timing/semantic channel distinctions.
Use named missing/pending obligations rather than fake zero data or implicit audio
execution. The catalogue and inventory are declarations until V2b/c qualifies their
producers/artifacts; no V2a result qualifies a movie or rewrites legacy packages.


For the implemented V2b–d bounded recording profile, use
[durable observations and independent replay](../../../docs/architecture/observation-bundles-v2.md).
Prepare `EquipmentObservationRecorder` before the normal execution; declare hidden
signals independently of widgets. Retain stage-local immutable fragments and actual
parent identities. Source identity includes the authored/resolved performance, not
only gear. Use `ObservationBundleService` for verified bounded private readers and
`RetainedEquipmentView` for renderer data; never reconstruct a DSP session to view
observations. Keep the analysis cache separately owned and disposable. Preserve
normal/authored/declared provenance distinctions and actual native clocks/tails.
Run the focused observation tests and fresh-process replay proof for changes to
this boundary. Qualified release data does not qualify an all-mode release video;
unsupported instruments, legacy migration and new numerical algorithms need fixtures.


For mandatory per-view component detail (RPF-07), read
[the exposure API](../../../docs/architecture/component-exposure.md). Require one
`EquipmentViewRequest.family`; never silently accept an old families tuple or choose
a fallback. Require `GraphLayout` for graphs, validate nested overrides and preserve
inner/outer occurrence identities. Every component gets a complete seven-family
contract through the injected `ComponentRepresentationLayouts` service. Keep view
choices out of audio definitions/canonical identity. Render true absence for atomic
internals/undeclared numeric settings, and require explicit model versus retained
waveform/spectrum plot meaning. Missing observations and unreadable regions fail.
Run the component-exposure inventory/matrix and retained replay proofs; use generic
truthful faces without claiming bespoke artwork or a modeled transfer function.


For RPF-13 static plates, use [the scheduler guide](../../../docs/architecture/static-presentation-plates.md).
Keep `StaticPlatePlan`/integer holds and injected `FlatPlateOutput` independent of
audio definitions. Require explicit during-audio, silent-intro or picture-only-outro placement and exact
sample conversion; trailing context starts after the full performance/tail at a hold
boundary, with positive authored outro frames separate from rounding and no appended PCM; preserve full PCM and final partial video frame. Render each
plate once from retained observations, label static measurement windows, and require
room/capture/audio ancestry. Never rebuild sessions or run the room compiler to draw
a plate. Use configured rasterizer/encoder hooks, bound Pillow/cut assets and full
scheduled audio/verification volume, verify decoded PCM/cut frames and stage one
complete new output directory. Run static plate tests and the fresh-process proof;
record Sharp/resvg qualification separately and keep all-mode release scope explicit.


For accepted Cedar instrument studies, use `cedar-electric-guitar` and the native
release unchanged; `cedar-room` is the older generic preset. See the
[Cedar jazz example](../../../examples/performance/cedar-jazz/README.md). Preflight
actual per-string/dry/sympathetic retention; inject any larger record bound locally
and use it for reading, rather than raising defaults. Optional recorder video is
staged until normal observations succeed and currently accepts unmastered plans
only. Protect final video aliases of all authored inputs/cover art before staging.
For RPF-07 port subsets, select only actual declared endpoints, retain order, reject
hidden routed endpoints and record semantic omissions. Preserve raw signals/audio.
Qualify native Cedar signal parity and new media publication failures, then verify
final decoded PCM, frame/cut images and separately labeled AAC preview levels.

For RPF-14 viewer-facing performances, default to the compact native equipment
board with every performing instrument visible together. Keep actual amps/capture/
console and selected mastering, with the mastering row below the equipment. Focused
diagnostic pages belong to experiments/inspection or supplemental views. Select
readable native representations and an explicit packing order/header clearance;
never shrink the finished board. Preserve all typed endpoints, actual observations
and native cable validators. Account for omitted diagnostic music cards and moved
routing legends. Reuse retained mixes for explicitly selected child masters; do not
change dynamics merely to animate equipment. Verify native whole-board proof frames,
actual stage clocks, complete tails and decoded master PCM. See the
[gallery implementation](../../../docs/architecture/production-purpose-gallery.md).

For retained mastering clocks, express every ObservationTimeline integer in its
production_rate and retain native clocks in sample windows. Convert each stage's
latency and own tail with exact rational arithmetic; reject unrepresentable frame
quantities. Never silently rewrite old bundles. Publish a separate correction with
explicit old/new identities, unchanged parent/execution provenance and verified
identical payload/audio hashes; metadata repair does not require rerendering audio.
Run test_master_observation_clocks plus cold frame/media proofs.

For EQP-24, route the native piano through its mono output. Use the resolved note
sequence when painting the 88-column LCD in either panel layout. Verify held
chords, preview rows and equal audio across layouts and rendering paths.

For REC-14, serialize the compiled banded fields and preserve model 1 and 2
propagation. Check deterministic block rendering and include the room field in
the extended tail budget. Label authored and measured room parameters accurately.
