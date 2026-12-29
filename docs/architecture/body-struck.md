# ARCH01 · Struck bodies and percussion

Review of `0fee026` and the bar preparation change in ARCH01. The useful common
lifecycle is **preparing a pinned bank for one render**. A shared strike does
not imply a shared body. For instance, a closed piano damper changes the
future state of a receiver. A cymbal choke windows an already prepared hit.
Treating them both as a release envelope would change the piano.

## Clock and ownership

[EquipmentStudioConfig](../../src/submediant/equipment_studio.py) supplies
factories and preparation policies. [CandidateConfig](../../src/submediant/instrument_candidate.py)
supplies the portable renderer, playback limits and factory. Share these
services, keep each performance's notes, arrays, caches and histories local.
Equipment uses [24,000 frames/s](../../src/submediant/component_model.py),
absolute frame indices and half-open block windows. The DSP produces floating
point signals. Observe each component before studio mixing and PCM conversion.
Offline measurements below use the solver's own grid, physical units and
observation point. They do not automatically become equipment inputs.

## Keyboard and tuned metal

- **One piano strike.** [PianoFactory](../../src/submediant/piano_equipment.py)
  receives `CandidatePlaybackOptions`. Its `PianoAudio` specializes
  [PedalStruckStringKeyboard](../../src/submediant/piano_action.py), which
  extends [CoupledStruckStringKeyboard and StruckStringKeyboard](../../src/submediant/struck_string_keyboard.py).
  These layers own action, coupling and key validation respectively.
  `CandidateFactory` selects by action and mechanics, so independent keys and
  effective board models still work without a physical panel.
- **Contact and force.** The action resolves key gates including silent keys,
  pedal intervals, una corda at onset and undamped intervals before synthesis.
  With radiation selected, `_physical_bridge` resolves tuning, strike position
  and T60 in seconds. With a string scale, `_wire_bridge` resolves length (m),
  linear density (kg/m), tension (N), stiffness and unison offsets (cents).
  The [hammer](../../src/submediant/piano_hammer.py) sees the combined
  impedance (kg/s). Each wire takes its impedance share of force (N).
  [string_bridge_force](../../src/submediant/piano_physical_observation.py)
  sums signed endpoint reactions of forced stiff modes below the cutoff.
  Keep optional mobility loading distinct from observation. The packaged
  [C5](../../src/submediant/data/piano/c5.json) sets `load_bridge` false.
- **Body and taps.** Integrated damper contact accumulates seconds of loss.
  `_routes` selects receivers and `_receiver` carries complex mode state across
  opening and closing. The dry signal drives them *before* key-up noise is
  added to the direct path. Both paths independently convolve with the
  [panel kernel](../../src/submediant/piano_panel_radiation.py) from delayed
  pressure transfer, or use the effective board path. Planning includes
  receiver and board tails. Blocks slice complete direct and sympathetic
  arrays. Candidate playback exposes a sympathetic tap. Native playback scales
  their sum once and exposes only `out`. Closing `PianoRenderState` drops both.
- **Offline boundaries.** [WireConfig](../../src/submediant/wire_mechanics.py)
  supports segmented wire tuning and drive. [PianoPortsConfig](../../src/submediant/piano_ports.py)
  extends [FeltContactConfig](../../src/submediant/felt_contact.py) for
  moving ports and distributed wire patches. Measure energy (J) per mode
  after prescribed loading. Keep velocity/force, pressure/velocity and
  output/pressure ratios on one window with a shared phase reference.
  [PianoSupportConfig](../../src/submediant/piano_support.py) separates panel
  shear, control stops and housing radiation. Preserve local motion alongside
  pressure when comparing panels. [TineResponseConfig](../../src/submediant/tine_response.py)
  separates strike curve, tine bank, magnetic pickup and delayed feedback.
  Here excursion is in mm and pickup level is observed in dB.
  A pickup and a far-field pressure observer require different calibration.
  These studies have no automatic route into the C5 preset.

## Mallet bars

[BarGeometryConfig](../../src/submediant/bar_geometry.py) fits undercut beam
modes. [BarBendingConfig](../../src/submediant/bar_bending.py) supplies thick
bar and grid alternatives. [MalletConfig](../../src/submediant/mallet_contact.py)
resolves separation with modal mass (kg) and participation.
[BarImpactConfig](../../src/submediant/bar_impact.py) exposes contact force
and bar motion. Keep those observations separate from the effective audible
response. A fitted signed amplitude cannot identify a material or strike force.

A separate [MalletArrangementConfig](../../src/submediant/mallet_recipe_compiler.py)
path injects a performer into the compiler. A resolved strike becomes an
impulse and a modal recipe with pitch ratios and brightness-dependent gains.
The [fitted profile bridge](../../src/submediant/fitted_mallet_bridge.py)
also targets the modal VM. Keep that approximate lowering distinct from the
floating-point response used during [offline calibration](../../src/submediant/bar_auto_modeler.py).

For a candidate note, [StruckBarRenderer](../../src/submediant/struck_bar_response.py)
takes a unit impulse through normalized contact (time constant in seconds),
parallel tapered sinusoidal kernels (Hz, signed amplitude, T60 seconds) and
a sum. Retain the contact, modes, samples and graph identity.
`CandidateBarBank` renders only used pitches from its sparse model and
overlaps kernels by velocity. Keep its event, gesture, work and headroom
checks separate from equipment inventory validation.

**Adopted in ARCH01.** At the review revision, both equipment banks performed
the same preparation sequence. [PreparedBarBank](../../src/submediant/prepared_bar_bank.py)
owns provider planning, ordering by `(start_frame, pitch, id)`, rejecting
truncated natural rings before preparation and producing render-local note
and kernel state. Leaf hooks resolve hit length and invoke the appropriate
provider. Keep the following differences in the leaves.

| Device | Preparation and verification | Output arithmetic |
| --- | --- | --- |
| [Xylophone](../../src/submediant/xylophone_dsp.py) | Pitch and mallet select a recipe. Check sample and work limits, verify PCM16 WAV digest, then divide by 32767. | Multiply by velocity × level per strike, then sum pitch buses in inventory order. Preserve the independent whole-array oracle. |
| [Marimba](../../src/submediant/marimba_dsp.py) | Pitch selects an effective response. Bound temporary cost too. Verify finite, in-range samples against little-endian float64 SHA-256 before retaining read-only kernels. | Accumulate velocity-weighted strikes chronologically into total and per-bar outputs, then apply level. |

**Next DI change.** At `0fee026`, `MarimbaResponseRenderer` creates its own
`StruckBarRenderer`. Supply that dependency through the studio configuration,
preserving direct callers, the adapter and renderer identities, and rejection
of incompatible prepared samples. Verify replacement through a complete
studio resolution. A second duplication is `contact_pulse` in the
[study graph](../../src/submediant/mallet_response_graph.py). Preserve the
independent oracle until boundary-length and sample parity have another
independent check. Neither issue needs a larger inheritance tree.

## Drums, cymbals and other struck surfaces

[PercussionConfig](../../src/submediant/percussion_config.py) injects
`PreparationOptions → AcousticPreparation → AcousticVoiceFactory →
PercussionKitFactory`. The [factory](../../src/submediant/percussion_factory.py)
selects calibrated rock-kit or legacy playback. A third route is the
separately authored drum kit.

1. **Calibrated strike.** [AcousticExcitation](../../src/submediant/percussion_acoustics.py)
   plans matching hits in event order. A cymbal uses full hat-position and
   choke context to choose its profile and span. The first intersecting block
   requests a prepared hit keyed by event, profile, velocity and articulation.
   Randomness derives from kit seed, piece and event. [AcousticPreparation](../../src/submediant/percussion_preparation.py)
   dispatches probe, dense plate, membrane, kick and snare models into contact,
   resonance, wash and wire arrays. Its modal chunk size is independent of
   the output block size. Read offsets in frames since impact, apply choke,
   zone weights and piece level. Snare contact sums head and excitation and
   retains a noise output. Other pieces sum their parts. `KitBus` collects
   pieces. These signals already include effective coloration. There is no
   separate pressure solve. Discard a hit after its span and close the
   preparation store on release, including interrupted consumption.
2. **Legacy strike.** [Percussion DSP](../../src/submediant/percussion_dsp.py)
   computes pitched membrane decay and noise, wire response or cymbal voice.
   [Block functions](../../src/submediant/percussion_blocks.py) repeat parts
   of that math with hit-relative offsets and wire input history. Keep the
   whole-render oracle independent. Any shared coefficient builder must
   preserve history, random draw order, pitch drop and decay in seconds.
3. **Authored note.** [DrumKitFactory](../../src/submediant/equipment_dsp.py)
   creates a `DrumGenerator` per voice. Matching pitches drive a swept tone
   (Hz) and seeded noise with an envelope over gate plus decay frames.
   `SumAudio` combines voices. There is no head or wire state to inherit.

Offline, [KickConfig](../../src/submediant/kick_motion.py) studies pedal and
head motion. [DrumDriveConfig](../../src/submediant/drum_drive.py) separates
pedal impact, chamber coupling and port work. A beater speed (m/s) drives
the coupled heads. Integrate force (N) times velocity (m/s) over the
specified sampling interval to compare work (J) at each port.
[HeadWaveConfig](../../src/submediant/head_waves.py) exposes ringing modes,
sheet response and phase. [TransferConfig](../../src/submediant/percussion_transfer.py)
separates head/wire coupling, modal pairs and plate transfer.
[CymbalMotionConfig](../../src/submediant/cymbal_motion.py) separates annular
restraint, impact and pressure decay. [RimContactConfig](../../src/submediant/rim_contact.py)
instead tracks two free rims with a gap (m), masses (kg) and contact
stiffness (N/m^1.5). Keep both velocities when comparing the collision
against a hat control transition. [GongMotionConfig](../../src/submediant/gong_motion.py)
isolates stress and harmonic exchange. These are comparison paths outside
the calibrated hit dispatcher. Before routing one into a voice, specify
which profile term it replaces and compare contact, modal motion and emitted
signal separately to avoid counting a resonance twice.

## Struck vessels

[VesselStudyConfig](../../src/submediant/luthier_vessels.py) already has a
narrow parent for a bounded mono drive, modal filter bank and finite tail
in amplitude T60 multiples. [CanContactConfig](../../src/submediant/luthier_can_contact.py)
substitutes the contact renderer, with an area-normalized pulse and seeded
burst for an enabled can. Inspect ring and burst separately. Each call
starts with fresh filter history. This is an offline structural response,
distinct from the [liquid cavity calculation](../../src/submediant/vessel_liquids.py)
and from kit playback.

## Verification order

1. Test typed resolution and substitute providers, preparation budget failure,
   short tails, interrupted preparation and a clean second render. Compare
   repeated and simultaneous notes across whole, alternate block and spooled
   renders, including individual bar outputs. Use [xylophone](../../tests/test_xylophone_equipment.py),
   [marimba](../../tests/test_marimba_equipment.py) and [compact provider](../../tests/test_luthier_compact_playback.py)
   tests. Compact float32 storage and smaller modal chunks have distinct identities.
2. Before changing a force or observation seam, hold all other coefficients
   fixed. Compare [piano action](../../tests/test_piano_action.py), [panel
   radiation](../../tests/test_piano_panel_radiation.py) and [port](../../tests/test_piano_ports.py)
   observations independently. Check silent gates, reopening and tail support.
3. For percussion, verify [planning and cache release](../../tests/test_percussion_planning_cache.py)
   across a choke boundary, then compare [head](../../tests/test_head_waves.py)
   and [plate](../../tests/test_cymbal_motion.py) observables before changing
   the calibrated voice. No deferred acoustic experiment was rerun here.

On the review revision, 103 of 108 focused tests passed on Linux x86-64.
The five marimba errors rejected a prepared float64 digest before playback,
even with NumPy 2.5.5 and SciPy 1.18.1. This predates the extraction.
Use the qualified macOS ARM CI job to verify those pins. Keep the digest
check intact.
