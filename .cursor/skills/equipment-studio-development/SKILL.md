---
name: equipment-studio-development
description: Build or modify note-driven equipment studios, composite instruments, musical bindings, amp/room processors, or recursively preserved equipment panels in Submediant.
---

# Develop musical equipment studios

Read [EQP-01 through EQP-20](../../../docs/requirements/equipment-performance.md)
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
block scratch, active kernel/state and event metadata. The current logical song
limit remains 90 seconds; this no longer licenses whole-duration DSP arrays.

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
