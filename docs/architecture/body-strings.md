# ARCH01 · Plucked and bowed strings

Reviewed at `0fee026`. See the [hierarchy](physics-instrument-hierarchy.md)
for the distinction between instrument identity and a simulation backend.
The main boundary here is **what crosses the bridge**. A ukulele sends a
scaled endpoint slope, a Cedar study observes velocity, and the default
bowed body receives pitched audio. Connecting these by port name alone
would change the experiment.

## Playback routing and lifetime

[EquipmentStudioConfig](../../src/submediant/equipment_studio.py) binds the
factories. [EquipmentFactories](../../src/submediant/equipment_dsp.py) dispatches
by definition. A MIDI pitch resolves to Hz, event times are frame offsets
on the 24,000 Hz `RATE` clock, and equipment ports carry scaled audio.
The factory may survive many renders. The plan, histories and mutable filter
delays belong to each execution. Rendering a smaller window must preserve
absolute note age, the original release endpoint and any earlier ringing.

| Gesture and owner | One pass from excitation to output |
| --- | --- |
| Guitar and bass · `GuitarFactory(GuitarStringFactory)` | A picked note reaches `GuitarInstrument` and its string bank. `SynthesizedGuitarString` uses the string generators, slide and finger-lift resonance. `PickupTone` filters the neck and optional bridge paths (64 taps, bypass at 10). This is a synthesis and tone control path. Both four-string Cedar and solid wood bass definitions take the general stringed route. A Cedar name alone does not select the six-string solver. |
| Six-string Cedar · [PhysicalCedarFactory](../../src/submediant/cedar_native.py) | `NativeCedar` uses `ExpressiveCedarBank` over the handling and [physics banks](../../src/submediant/guitar_candidate.py). Compiler and candidate options resolve pluck modes, the handling renderer adds player motion, the magnetic pickup observes velocity and the electrical FIR shapes it. Pre-electrical per-string drives also feed sparse sympathetic receivers. Preserve per-string, dry, sympathetic and combined ports, execution budgets and headroom checks. Rebuilding the plan after a scan must give the same tails. |
| Ukulele · [UkuleleFactory](../../src/submediant/ukulele_dsp.py) | Injected `UkuleleStringCompiler` resolves a triangular pluck's endpoint derivative with contact width, force scale and harmonic loss. `UkuleleStringBank` evaluates damped motion from rest at absolute ages. Bending advances phase in radians from a semitone trajectory and keeps onset modes fixed. The four courses drive the authored body. Unknown tension/length prevents calling this input newtons. |
| Arco or pizzicato · [BowedInstrumentFactory](../../src/submediant/bowed_dsp.py) | [BowedPerformer](../../src/submediant/bowed_performance.py) resolves string, pitch, envelope, placement and direction. The [component graph](../../src/submediant/bowed_equipment.py) takes per-string harmonic sound and, for arco, contact noise. Only summed pitch drives the body. Pitch, bite and body are added before the definition level. Check the individual taps as well as the final output. |

`UkuleleBodyFactory.kernel` adds a dry impulse and damped sines with the
last 5% tapered, each L1-normalized before weighting. The immutable kernel must
satisfy the combined L1 bound (1 plus 1e-12). `UkuleleBody` rechecks injected
kernels at state creation. The scheduler supplies `body_frames - 1` preceding
input samples for block convolution. Whole renders use `finite_convolve`.
A recursive resonator with matching Hz and amplitude T60 in seconds would
lose the finite support, taper, normalization and history contract.

## Bowed body ownership

The injected harmonic, contact and body factories all contribute to backend
identity. [FamilyEquipmentConfig](../../src/submediant/luthier_equipment.py)
can supply `SurfaceContactFactory` with rosin and ribbon collaborators.
Changing bite there does not feed a mechanical reaction back to the string.
[ReferenceVoiceConfig](../../src/submediant/luthier_reference_config.py)
also composes a stroke for comparisons. Keep source and performer choices
independent of the body provider.

| Owner and selection | State and observable |
| --- | --- |
| `PassiveBowedBody` via `BowedBodyFactory` | A second-order 1 kHz low-pass feeds parallel resonators. Sum in declaration order and apply body gain. `BodyState` starts with zero feed memory and two delays per mode, carries across blocks and closes on release. |
| [FeedBody](../../src/submediant/luthier_body_feed.py) via `BodyFeedRuntimeConfig` | Passive child varying drive filtering, bypass and gain. Keep the existing modes and their state allocation. |
| [ReducedBowedBody](../../src/submediant/luthier_body_response.py) via `BodyResponseRuntimeConfig` | Scales the passive result and appends signed modes driven by the **original** pitch input. Their delay pairs follow the base pairs. `apply` returns the body contribution. `transfer` includes the unity dry path. |
| [HollowBowedBody](../../src/submediant/luthier_hollow_body.py) via `HollowBodyRuntimeConfig` | Reduced child wrapping the parent state and cavity SOS memory. Add the cavity response to the original drive scaled through the direct correction `(direct_gain - 1) * x` and the reduced result. |
| [GeometryBowedBody](../../src/submediant/luthier_geometry_body.py) via `GeometryBodyRuntimeConfig` | Another reduced child. Its wrapper adds modal and crossover memory. The compiler predicts 1 m monopole pressure from volume acceleration. Low-pass the difference between scaled pressure and dry plus reduced audio, then mix into the body. Pressure-to-audio scale is uncalibrated. Preserve the exact zero-mix bypass. |

Two small changes adopted in ARCH01 address repetition at the reviewed
revision. Frozen `CenteredBodyMode` owns the common coefficient law.
With θ = 2πf/RATE and r = 10^(-3/(RATE T60)), the denominator is
`[1, -2r cos(θ), r²]`. Scale `[1, 0, -1]` by signed gain divided by
the unscaled magnitude at θ. Keep validation in `BodyMode` (30–4000 Hz,
0.02–0.65 s, gain 0–1) and `ResponseMode` (100–4000 Hz, 0.02–0.2 s,
gain −0.5 to 0.5). `PassiveBowedBody` owns fresh allocation using
`state_mode_count`, which the reduced child extends. Cavity and geometry
wrappers still own their extra memory and cleanup. Preserve constructor
fields, floating-point order, filter drive points and factory identities.

## Offline models and optional playback

* [PluckedStringConfig](../../src/submediant/plucked_string_model.py)
  compiles a ukulele request with pluck and observation fractions. The
  displacement response has nodes at both ends. A point observation
  contributes a second sine and the coefficients fall as 1/n². Both
  ukulele routes prune at 0.98 Nyquist and use harmonic T60 and motion from
  rest at RATE. Sharing the observation would silence the endpoint drive.
* [FamilyBindings](../../src/submediant/luthier_family_config.py) supplies
  [HardwareModes and GuitarBridge](../../src/submediant/luthier_strings.py).
  A saddle change alters the pickup modes. At onset, excite two coordinates
  per course with scaled velocity and update frequency and loss for the
  changed strings. The injected assembler builds the board and strings,
  the solver advances full or projected state at RATE, and the port
  projection observes velocity. Open strings initialize unplayed coordinates.
  Keep displacement and velocity across fret changes, including external
  work from changed stiffness. The six-channel gated response is computed
  for the render and sliced across blocks. Excitation scale is authored.
  The candidate `FamilyGuitarBank` adds this before electrical filtering
  and excludes handling. Optional [BridgeCedar](../../src/submediant/luthier_cedar.py)
  adds the filtered sum to sympathetic and combined output, preserves dry
  and excludes bends and slides. Reusing a mixer here would change ports.
* [HarpConfig](../../src/submediant/harp_motion.py) moves a pedal on an
  eligible ringing course by stepping midpoint stiffness at RATE. Each
  course keeps its own displacement and velocity given mass in kg and
  tuning in Hz. Separately, [StringReleaseConfig](../../src/submediant/string_release.py)
  observes force in N and velocity in m/s at the supplied clock.
  [StringPortsConfig](../../src/submediant/string_ports.py) supplies
  `BridgeTransfer` to the [harp port study](../inspiration/luthier2-string-ports.md).
  At 48 kHz the summed and position-weighted drives each convolve with
  their measured response, sum and truncate to the drive length. The
  16-mode PMS left output before wood knock is in engine units. Marker
  channels locate strike and nail events independently of audio. The
  pedal state and measured receiver remain separate offline capabilities.
* [ResponseConfig](../../src/submediant/string_response.py) isolates
  pickup aperture, string translation relative to the mount (m/s) and
  propagation delay rounded to frames at RATE. Its midpoint bridge offers
  a separate integration check. [PluckTransferConfig](../../src/submediant/pluck_transfer.py)
  isolates pick equilibrium and pole flux. These observations do not
  automatically replace the Cedar electrical chain.
* [BowMotionConfig](../../src/submediant/bow_motion.py) and
  [BowReturnConfig](../../src/submediant/bow_return.py) isolate returning
  waves, twist and pressure at RATE. For a contact-linearized alternative,
  [BowUpdateConfig](../../src/submediant/bow_update.py) supplies a tangent
  to `ModalBow`. Tension in N, density in kg/m³ and dimensions in m set
  the spectrum. At the supplied Hz clock, subtract bow speed in m/s from
  contact velocity, solve the midpoint increment and record displacement
  and velocity from zero or copied initial state. The trace ends before
  radiation. A [spatial stop](../../src/submediant/bow_spatial.py) and
  [cello bridge envelope](../../src/submediant/cello_motion.py) likewise
  have their own integration clocks and state.
* [SpatialBodyCompiler](../../src/submediant/luthier_spatial_body.py)
  can render modal drive through distance-dependent kernels (343 m/s)
  at RATE. [BodyAssembler](../../src/submediant/luthier_body_assembly.py)
  compares crossover methods and delay. Keep those observations and
  [oversampling](../../src/submediant/luthier_oversampled_body.py) outside
  the live geometry wrapper. Frequency-domain delay compensation in a
  study cannot remove causal latency during playback.

## Next moves and checks

1. Keep centered coefficients and delay allocation with the bowed model.
   Compare resolved definitions, signed coefficients, filter memory,
   dry-plus-body impulse transfer and audio across fresh renders, alternate
   block sizes and substituted factories. Include both wrapped children.
2. Keep `HardwareBank` and
   `FamilyGuitarBank` on the existing shared `HardwareModes.resolve` provider,
   pinning event order, note lengths and each mix port in
   `test_cedar_native` and `test_luthier_family_body`. Leave scheduling
   and mixing with each consumer.
3. If consolidating ideal-string math, isolate frequency pruning and loss
   in a plucked-string calculation supplied to both compilers. First freeze
   pruned indices, nodes, absolute bend phase and unbent samples. Keep
   pickup, displacement and endpoint observations with their instruments.
   Keep reference captures and event assertions in the acceptance layer.

Baseline check on Linux x86-64, Python 3.13.18, NumPy 2.5.5, one OpenBLAS
thread, before extraction. **99 of 100 tests passed** across 21 focused
modules. The sole failure was [the frozen unbent sample digest](../../tests/test_ukulele_bends.py)
(`2a47c6…` versus `5c0bb5…`). Disabling X86_V4 changed the observed digest
again (`fbcfa6…`), demonstrating CPU dispatch sensitivity. The fixture is
unchanged. CI targets macOS ARM only. This baseline is separate from the
post-extraction preservation check and does not change any experiment verdict.

Reproduce the focused selection from the repository root with the project
test environment active.

```sh
PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 python -m unittest \
  test_bowed_dsp test_luthier_body_feed test_luthier_body_response \
  test_luthier_geometry_body test_luthier_hollow_body test_luthier_spatial_body \
  test_luthier_oversampled_body test_luthier_family_body test_cedar_native \
  test_guitar_candidate test_guitar_families test_ukulele_bends \
  test_plucked_string_model test_harp_motion test_string_ports test_string_release \
  test_bow_motion test_bow_return test_cello_motion test_bow_update test_string_response
```
