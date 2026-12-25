# Luthier2 acceptance stories

Generated from [authored stages](../../tests/fixtures/acceptance). Run `PYTHONPATH=src:tests python -m acceptance sync` to regenerate.

30 executable stages cover specific behaviors from 19 of 101 [historical entries](../requirements/stories/luthier2-experiments.md). Passing a stage establishes only its stated claim. Historical verdicts remain separate.

Run `PYTHONPATH=src:tests python -m acceptance run` to exercise all stages. Append a stage ID to select one.

## Locate slip between samples on a cold surface

Taloneth · [`taloneth_cold_crossing`](../../tests/fixtures/acceptance/bow/cold_crossing.json) · [CORE04 — Separate frictional heating from torsion](../inspiration/luthier2-cold.md) · `luthier2_cold`

### Description

Taloneth reverses at the two original stroke speeds on a cold surface. He checks the exact boundary at fifteen samples and whether string twist changes the timing between samples.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Interpolate the uncapped force against the 1 N cooling friction limit at 0.09 and 0.14 m/s. Require error within 0.01 frame and zero-admittance change within 1e−8 frame. S01 remains inconclusive at whole-frame resolution.

**Control** — CORE04 at dec7828 supplied the continuous crossing at frozen zero-admittance heat for both settings. Use the implicit path as a negative control with twist and require unchanged timing without twist.

## Distribute a shared load over two strings

Taloneth · [`taloneth_double_stop`](../../tests/fixtures/acceptance/bow/double_stop.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth places the bow on two strings, then tilts it to leave a quarter millimetre gap. He increases the force and checks when the second string begins to carry load.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

At 0, 0.15, 0.45, 1 and 2 N require the correct contact mask above 1e−9 N, nonnegative forces, maximum force error at most 1e−9 N and imbalance at most 1e−11 N. Static supports only.

**Control** — RB01 at dec7828 enumerates contacting subsets and solves for head travel and local deflections independently. Compare the rigid allocation and include zero load.

## Preserve the full load on a single string

Taloneth · [`taloneth_single_string`](../../tests/fixtures/acceptance/bow/single_string.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth lowers the bow on one string. He increases the force from zero and checks that the string still carries all the load after switching to a flexible bow.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

Extend RB01 to one support at 0, 0.15, 0.45, 1 and 2 N. Require the correct contact mask above 1e−9 N, force error within 1e−9 N and total imbalance within 1e−11 N. This checks static force only.

**Control** — With exactly one support, the vertical balance fixes the force independently of the compliance law. Check both rigid and flexible paths, including an unloaded bow.

## Lift the highest of three strings

Taloneth · [`taloneth_tilted_ribbon`](../../tests/fixtures/acceptance/bow/tilted_ribbon.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth starts with one string touching the bow. He increases the load in four steps and checks which higher strings have joined the contact.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

At 0, 0.15, 0.45, 1 and 2 N require the correct contact mask above 1e−9 N, nonnegative forces, maximum force error at most 1e−9 N and imbalance at most 1e−11 N. Static supports only.

**Control** — RB01 at dec7828 enumerates contacting subsets and solves for head travel and local deflections independently. Compare the rigid allocation and include zero load.

## Keep a four-string contact in balance

Taloneth · [`taloneth_uneven_ribbon`](../../tests/fixtures/acceptance/bow/uneven_ribbon.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth spans four strings at different heights. He checks that the widest gap can stay open even when its neighbours carry load.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

At 0, 0.15, 0.45, 1 and 2 N require the correct contact mask above 1e−9 N, nonnegative forces, maximum force error at most 1e−9 N and imbalance at most 1e−11 N. Static supports only.

**Control** — RB01 at dec7828 enumerates contacting subsets and solves for head travel and local deflections independently. Compare the rigid allocation and include zero load.

## Keep slip timing fixed without heating

Taloneth · [`taloneth_unheated_reversal`](../../tests/fixtures/acceptance/bow/unheated_reversal.json) · [S01/S02 — Repeat a stroke after lifting the bow](../inspiration/luthier2-experiments.md) · `luthier2_rosin`

### Description

Taloneth disables heating and reverses after two different rests. He checks that lifting clears the stored deflection and the extra wait leaves slip timing unchanged.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Cover 24 S02 cases. Require the expected frame exactly, zero force and final displacement on lift, normalized cooling error at most 1e−10 and relative drive work change at most 2%. This checks prescribed motion only.

**Control** — The implicit solver must match the frozen S02 baseline at dec7828. The expected slip frame is the ceiling of the continuous force crossing at the archived recovered heat. Include zero torsional admittance.

## Resolve a fractional slip delay at matched residual heat

Taloneth · [`taloneth_warm_crossing`](../../tests/fixtures/acceptance/bow/warm_crossing.json) · [CORE04 — Separate frictional heating from torsion](../inspiration/luthier2-cold.md) · `luthier2_cold`

### Description

Taloneth uses measured residual heat after each lift to set the same external cooling limit for both force traces. He checks when reverse force reaches the cooling limit with and without string twist.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Interpolate the uncapped force against the 1 N cooling friction limit at 0.09 and 0.14 m/s. Require error within 0.01 frame and zero-admittance change within 1e−8 frame. S01 remains inconclusive at whole-frame resolution.

**Control** — CORE04 at dec7828 supplied the continuous crossing at frozen zero-admittance heat for both settings. Use the implicit path as a negative control with twist and require unchanged timing without twist.

## Delay slip after a cooling interval

Taloneth · [`taloneth_warm_reversal`](../../tests/fixtures/acceptance/bow/warm_reversal.json) · [S01/S02 — Repeat a stroke after lifting the bow](../inspiration/luthier2-experiments.md) · `luthier2_rosin`

### Description

Taloneth warms the contact, lifts the bow for 10 or 480 milliseconds, then reverses at six speeds. He checks that a longer rest delays slipping even when the string can twist.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Cover 24 S02 cases. Require the expected frame exactly, zero force and final displacement on lift, normalized cooling error at most 1e−10 and relative drive work change at most 2%. This checks prescribed motion only.

**Control** — The implicit solver must match the frozen S02 baseline at dec7828. The expected slip frame is the ceiling of the continuous force crossing at the archived recovered heat. Include zero torsional admittance.

## Keep the six open strings in tune

Taloneth · [`taloneth_open_tuning`](../../tests/fixtures/acceptance/guitar/open_tuning.json) · [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`

### Description

Taloneth checks each open string on the steel guitar before comparing different fingerings. He wants to know that allowing a stiff core to bend has preserved the intended tuning.

### Implementation

ModelingRequest reads the synthetic steel-six example. GuitarPhysicsCompiler.string_modes compiles the first partial without a bridge load, using the physical course assigned to each note.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Round each frequency to the nearest millihertz and require all six reference pitches in physical order. Each pickup response must be nonzero. This checks modeled tuning before note release.

**Control** — Use the fixed MIDI pitches 40, 45, 50, 55, 59 and 64 with A4 at 440 Hz. Equal temperament supplies each target independently of wire dimensions.

## Shorten a resonant A without retuning the wire

Taloneth · [`taloneth_saddle_loss`](../../tests/fixtures/acceptance/guitar/saddle_loss.json) · [G02 — Hear saddle losses near a resonance](../inspiration/luthier2-modeler.md) · `luthier2_loading`

### Description

Taloneth plays open A with the bridge disconnected and then connected. He checks whether the fundamental fades faster than the neighboring partials without the pitch moving.

### Implementation

GuitarPhysicsCompiler.string_modes compiles the steel-six request with no bridge, zero participation and the authored BridgeLoad. The observation compares amplitude decay and modal lifetimes.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Check extra decay rates of 6.318, 0.056 and 1.653 per second rounded to thousandths. Every added rate must be nonnegative, all frequencies unchanged and the fundamental lifetime shorter. This checks local power loss only.

**Control** — Set every bridge shape to zero and require exact equality with the unloaded modes. The independent G02 driven-damper comparison supplies the published open A rates.

## Hold the pick still while moving up an octave

Taloneth · [`taloneth_saddle_pluck`](../../tests/fixtures/acceptance/guitar/saddle_pluck.json) · [STR01 — Keep the picking hand near the saddle](../inspiration/luthier2-hand.md) · `luthier2_hand`

### Description

Taloneth picks each open string 64.8 mm from the saddle, then plays the octave. He compares leaving his hand in place with moving it halfway toward the saddle.

### Implementation

GuitarPhysicsCompiler.string_modes compares the saddle and fractional pluck anchors on the six steel-six courses loaded by ModelingRequest. Both retain the same pickup and omit bridge loading.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require unchanged frequency and decay for every compiled mode. The fractional fifth pickup magnitude must exceed 1e-6. The stationary magnitude must exceed 1e-6 when open and fall below 1e-12 at the octave. These are normalized velocity coefficients before electronics.

**Control** — Open strings must agree exactly. At fret twelve, the stationary pick lies one fifth of the way along the speaking length, a node of the fifth harmonic. The moving pick still sits one tenth of the way along.

## Distinguish two ways of playing the same A

Taloneth · [`taloneth_same_pitch`](../../tests/fixtures/acceptance/guitar/same_pitch.json) · [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`

### Description

Taloneth plays the open A string and then stops the low E string at fret five. He checks that their second partials still reveal which wire he chose.

### Implementation

GuitarPhysicsCompiler.string_modes uses the steel-six request from ModelingRequest without bridge loading. StringCourse.partial supplies the bending contribution.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require the open A second partial at 220.032 Hz and the stopped E at 220.106 Hz to the nearest millihertz. Both must reach the pickup. This checks the synthetic scale, without testing exported audio.

**Control** — Compare the two G01 reference frequencies with the ideal harmonic at 220 Hz. A pitch-only lookup would return the same value for both fingerings.

## Preserve pitch and reversible coupling across registers

Taloneth · [`taloneth_mixed_register`](../../tests/fixtures/acceptance/mechanical/taloneth_mixed_register.json) · [F01 — Trace a construction change through the instrument](../inspiration/luthier2-experiments.md) · `luthier2_family`

### Description

Taloneth checks for a pitch shift when a low and high string share three body resonances. He swaps the driving and listening ends to check that the vibration travels equally well both ways.

### Implementation

BridgeSolver.compile samples the coupled MechanicalSystem at 24 kHz. The transition eigenvalues give sampled pole frequencies. The input and transition matrices yield discrete velocity per applied force.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

For the bridge portion of F01, require pole error under 1e-7 Hz and reciprocal mismatch below 1e-10 m/s/N at 220, 360 and 800 Hz. Require measurable cross response. This covers synthetic mechanical motion only.

**Control** — Use continuous poles as the reference. A midpoint step at the same rate must shift at least one pole by over 2 Hz, as in the archived control.

## Distinguish transmission from a returning force

Taloneth · [`taloneth_return_force`](../../tests/fixtures/acceptance/mechanical/taloneth_return_force.json) · [STR03 — Trace vibration into a silent string](../inspiration/luthier2-transfer.md) · `luthier2_transfer`

### Description

Taloneth excites a string beside a silent partner. He damps the silent string to see whether it affects the first, then reverses the receiving direction and disconnects the partner. He repeats the sweep beyond the original range to include the resonance shifted by the attachment spring.

### Implementation

BridgeAssembler couples two transverse string pairs to a shared soundboard. MechanicalSystem.mobility exposes the complex driving and receiving velocities per newton.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

On this two-string board, the first 320–340 Hz sweep missed the STR03 relative driver-change threshold of 1e-4 (9.42e-5). Retain it as a negative case. The uncoupled string plus attachment spring predicts a resonance near 345 Hz. Extend the sweep through 355 Hz and require the original threshold there. For both sweeps require nonzero coupling and relative reversal and reciprocity errors below 1e-6. This numerical check is separate from the historical three-coordinate guitar result.

**Control** — A detached receiver must give zero transfer. Turning the receiver through half a turn must negate the cross response while preserving both local responses.

## Separate reinforcement from added weight

Taloneth · [`taloneth_rib_bending`](../../tests/fixtures/acceptance/mechanical/taloneth_rib_bending.json) · [P01 — Model the full width of a rib](../inspiration/luthier2-experiments.md) · `luthier2_panel`

### Description

Taloneth pushes on a bare panel and repeats the sweep with three different ribs. He keeps the weight of each rib in place while removing its bending resistance, then checks how far the strongest resonance moves.

### Implementation

FiniteWidthBridge integrates the rib across its width. MechanicalSystem.mobility observes a collocated normal force and velocity at the third of nine bridge pins on a six-mode plate.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_panel.py`](../../src/submediant/luthier_panel.py)

### Validation

Repeat P01 at 0.25 Hz spacing. Require stable reference peaks and relative quadrature change below 1e-10. Match the bare response within 1e-12. For each rib, halve complex error and keep the strongest peak within 0.25 Hz. Check each archived mass-only and stiff peak separately.

**Control** — Average the mass and stiffness matrices from the centerline model at 12 and 24 independent Gauss stations. For the mass-only comparison substitute the bare stiffness at fixed reinforced mass.

## Keep the first note ringing when a second note arrives

Taloneth · [`taloneth_shared_preview`](../../tests/fixtures/acceptance/mechanical/taloneth_shared_preview.json) · [CORE01 — Preview overlapping bridge responses](../inspiration/luthier2-preview.md) · `luthier2_preview`

### Description

Taloneth strikes one string hard and then a second string softly. He reverses their order and varies the delay to see whether the simpler preview preserves the first string’s decay when the second note starts.

### Implementation

BridgeSolver.basis chooses modes near both strings. BridgeSolver.project and compile produce reduced and full velocity traces on a board with two transverse coordinates per string.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

For all six CORE01 switches compare first-port velocity over the next 200 ms. Require lower relative trace and quiet-band errors than the local switch, quiet-band error below 0.009 and mass-weighted velocity jump below 1e-12. The quiet band uses Hann-windowed complex coefficients within 20 Hz of the second string.

**Control** — Compare with the full eleven coordinates. A six-mode control changes its selection from the first register to the second at the switch. The shared preview keeps the same six modes.

## Preserve vibration timing with fewer bridge supports

Taloneth · [`taloneth_sparse_bridge`](../../tests/fixtures/acceptance/mechanical/taloneth_sparse_bridge.json) · [B01 — Reduce bridge attachment cost](../inspiration/luthier2-experiments.md) · `luthier2_pin`

### Description

Taloneth drives two strings a quarter cycle apart and watches a third string move in both directions. He moves the strings to three different layouts to check whether nine support points can follow a denser bridge.

### Implementation

MomentBridge fits support masses and interpolates attachments. MechanicalSystem.mobility measures the resulting complex transfer from the first normal and second lateral drives into both receiver axes.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_sparse_bridge.py`](../../src/submediant/luthier_sparse_bridge.py)

### Validation

For each B01 layout from 60 through 960 Hz in 2 Hz steps, halve both relative complex error and energy-weighted phase RMS. Keep phase RMS below one degree and preserve total bridge mass within 1e-12 kg. The relative amplitude floor for phase is 1e-5. No runtime claim.

**Control** — Use 64 uniform supports as the reference and nine uniform, linearly interpolated supports as the competing reduction. Require both control errors to be nonzero.

## Preserve a cymbal strike with shorter calculation blocks

Taloneth · [`taloneth_ride_blocks`](../../tests/fixtures/acceptance/playback/010_taloneth_ride_blocks.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth plays a kick followed by a ride at two strengths, first with the normal decay and then with extra damping. He switches to shorter blocks and compares the entire recording, including the tail.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. ShortPlateConfig selects the smaller blocks.

[`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

For velocities 0.45 and 0.70 crossed with damping 0 and 4 per second, require 2048 then 1024 frames per block, distinct render IDs and exactly equal nonzero PCM. This checks the CORE10 kit signal only. Timing remains open.

**Control** — Require a sample difference from a kick-only recording in the shared span. Check the effective chunk argument and distinct render IDs. The unchanged setup in taloneth_ride_control also matches audio.

## Detect an unchanged cymbal setup

Taloneth · [`taloneth_ride_control`](../../tests/fixtures/acceptance/playback/020_taloneth_ride_control.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth plays the same kit twice with the default settings. He checks that matching sound cannot be credited to a reduction when the calculation blocks stayed the same.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. Both sessions use EquipmentStudioConfig.

[`percussion_preparation.py`](../../src/submediant/percussion_preparation.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

Require the same render ID and 2048 frames in both sessions, alongside nonzero identical PCM. These observations violate the shorter-block story even though its audio check would pass.

**Control** — Require a sample difference from a kick-only recording in the shared span. Use the default twice. Matching PCM must coexist with identical render IDs and unchanged block sizes.

## Keep each xylophone strike intact with smaller stored responses

Taloneth · [`taloneth_bar_storage`](../../tests/fixtures/acceptance/playback/030_taloneth_bar_storage.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth plays two bars with hard rubber and rosewood mallets. He switches to compact storage and compares each complete strike against its original recording.

### Implementation

CompactBarsConfig replaces the XylophoneKernelProvider through EquipmentStudio. PlaybackSessions observes each prepared kernel's sample width before the studio plays it.

[`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

For MIDI 69 and 76 with each mallet at velocity 0.45, require 64 then 32 bits per stored sample, distinct render IDs and exactly equal nonzero PCM. This checks CORE10 storage and sound independently of playback speed.

**Control** — The default preparation stores 64-bit kernels. Require a change in width and render ID even when PCM matches.

## Keep a prepared alternate hand available

Taloneth · [`taloneth_alternate_stick`](../../tests/fixtures/acceptance/player/taloneth_alternate_stick.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth repeats the snare and floor tom transitions with the other hand already waiting over the target. He checks which hand can perform the second strike before and after the first hand arrives.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Only the prepared alternate can hit early. At or after the same-hand recovery and travel boundary, both assignments must remain available. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

**Control** — Before the moving hand arrives, only the prepared alternate may strike.

## Release a hand or foot exactly on time

Taloneth · [`taloneth_drum_release`](../../tests/fixtures/acceptance/player/taloneth_drum_release.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth checks whether a drummer can finish a crash choke in time to strike the snare. He then tries to play a second kick with the foot holding the hi-hat and tries again after a clutch takes over.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Reject the snare at frame 2399 and accept it at 2400. At frame 960 the left foot can play the kick only after the clutch transfer. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — The stroke one frame before release must fail even when a stroke at release succeeds.

## Reserve the right hand for the ride

Taloneth · [`taloneth_prepared_hand`](../../tests/fixtures/acceptance/player/taloneth_prepared_hand.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth places a snare before a ride that only the right hand can reach. He checks each hand choice, then tests a forced tom strike and a layout without reach information.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The left hand must play the snare. Forcing the right hand blocks the ride. An unreachable hand must fail while missing reach information must yield an unknown result. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — A forced assignment blocks the ride. Compare it with the free assignment and the unknown layout.

## Identify a part that needs a second drummer

Taloneth · [`taloneth_simultaneous_hits`](../../tests/fixtures/acceptance/player/taloneth_simultaneous_hits.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth lines up a snare, ride, kick and hi-hat closure. He adds a floor tom at the same instant, then makes another drummer available for that strike.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Expect both hand orders for four contacts, a conflict at the fifth and both orders again with the additional player. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — Exhaust available limbs, then add a player and require both hand orders again.

## Find the earliest return of a drumstick

Taloneth · [`taloneth_stick_travel`](../../tests/fixtures/acceptance/player/taloneth_stick_travel.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth asks each hand to repeat a snare stroke or reach a floor tom in four different positions. He checks the last impossible frame and the first possible frame for each distance.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Require minimum gaps of 480, 1680, 2880, 4080 and 1866 frames for the repeat, near, control, far and diagonal layouts. A premature second strike must fail. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

**Control** — Check mirrored routes against the frozen travel times, including the frame immediately before arrival.

## Measure the effect of sealing the middle hole

Taloneth · [`taloneth_fingered_bore`](../../tests/fixtures/acceptance/wind/fingered_bore.json) · [AIR01 — Change fingering without rescaling the tube](../inspiration/luthier2-holes.md) · `luthier2_holes`

### Description

Taloneth keeps the tube length fixed while opening all three holes, closing them all, then closing only the middle one. He compares the first resonance and four higher resonances against independent predictions for each fingering.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics receives four BoreSection values with SidePort chimneys at 220, 280 and 340 mm.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Match the first five strict maxima in order on the AIR01 quarter-hertz grid. Targets come from the independent nodal solver in luthier_holes_study.target at dec7828. The comparison covers peak locations only.

**Control** — Use peak locations frozen from the independent nodal solution across different fingerings.

## Recover the direction of a displaced air jet

Taloneth · [`taloneth_jet_aim`](../../tests/fixtures/acceptance/wind/jet_aim.json) · [P69a/b — Measure jet aim independently](../inspiration/luthier2-offset.md) · `luthier2_offset`

### Description

Taloneth deflects a jet equally to either side of its starting point. He repeats the pair with the jet centered and displaced in either direction, then changes the gain to check whether the inferred aim stays correct.

### Implementation

JetAperture.transfer and JetAperture.offset_from_pair in submediant.wind_acoustics observe static deflections and infer their signed bias at known scale.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

For the P69a hyperbolic tangent response, require zero idle flow, zero even response at center and opposite even signs for opposite offsets. Recover the normalized offset within 1e−12. This excludes filter history and the cubic law.

**Control** — Give the estimator only the scale and the measured pair. Use the centered jet as a null control.

## Keep the jet phase across short measurement blocks

Taloneth · [`taloneth_jet_phase`](../../tests/fixtures/acceptance/wind/jet_phase.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth starts a known oscillation at four different phases. He observes the first six milliseconds in one-millisecond blocks and checks both components against the original wave.

### Implementation

JetQuadrature.measure in submediant.wind_acoustics projects a known unit cosine onto a single clock across successive velocity blocks.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Use the XA24 calibration at 1310 Hz and 48 kHz. Require all 288 samples and both coefficient errors at most 1e−10 m/s at each starting phase. This calibrates the meter only. It makes no prediction about a noisy attack.

**Control** — Compare measured quadrature with the analytic sine and cosine coefficients at each starting phase.

## Reverse a pressure drop across a clamped reed

Taloneth · [`taloneth_signed_reed_flow`](../../tests/fixtures/acceptance/wind/signed_reed_flow.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth fixes the reed opening and reverses the pressure. He checks whether a series loss slows the flow equally in both directions, then repeats the measurement on a narrower and a wider opening.

### Implementation

ReedSolver.flow in submediant.wind_acoustics computes volume flow for a signed pressure drop and a quadratic series loss.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

For P74a, bracket the sum of pressure losses at density 1.2 kg/m³. Require exact reversal, so the two signed lower bounds together enforce relative error at most 1e−10. Compare zero and positive losses at each opening. Blade motion and bore loading are outside this check.

**Control** — Use the signed analytical pressure-loss bounds, including a no-loss reference and reversed pressure.

## Distinguish a wider tube from a longer one

Taloneth · [`taloneth_tube_dimensions`](../../tests/fixtures/acceptance/wind/tube_dimensions.json) · [WIND01 — Validate a passive tube](../inspiration/luthier2-bore.md) · `luthier2_bore`

### Description

Taloneth measures three ideal tubes. He doubles the radius of the first tube, then restores it and increases length by a quarter. He checks which edit shifts the resonances and which changes their strength.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics measures a cylindrical BoreSection with a resistive foot load equal to one ninth of its characteristic impedance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

WIND01 predicts three strict peaks between 20 and 1100 Hz. Check all peak bins and the first magnitude rounded to the nearest Pa s/m³. Doubling radius quarters the magnitude. Lengthening lowers each frequency by 20%. This stage excludes file import and phase.

**Control** — Doubling the radius must quarter the peak magnitude. Compare the resonance bins to the frozen tube predictions.

## Archive entries awaiting a first stage

- [ ] [H01 — Keep a short hammer impact stable](../inspiration/luthier2-experiments.md) · `luthier2_hammer`
- [ ] [C01 — Reject contact aliasing](../inspiration/luthier2-experiments.md) · `luthier2_contact`
- [ ] [W01 — Change a component mid-note](../inspiration/luthier2-experiments.md) · `luthier2_fault`
- [ ] [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`
- [ ] [HIT01 — Strike a moving wire again](../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse) · `luthier2_restrike`
- [ ] [HIT03 — Vary the footprint of a strike](../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike) · `luthier2_head`
- [ ] [STR02 — Land a finger on a ringing string](../inspiration/luthier2-landing.md) · `luthier2_landing`
- [ ] [STR04 — Feel the string return under the bow](../inspiration/luthier2-slip.md) · `luthier2_slip`
- [ ] [HIT02 — Change the hardness of a mallet](../inspiration/luthier2-mallet.md) · `luthier2_mallet`
- [ ] [AIR02 — Predict the first sound after a breath](../inspiration/luthier2-jet.md) · `luthier2_jet`
- [ ] [AIR03 — Separate reed closure from leakage](../inspiration/luthier2-reed.md) · `luthier2_reed`
- [ ] [WIND02 — Recognize a failed attack](../inspiration/luthier2-onset.md) · `luthier2_onset`
- [ ] [AIR04 — Follow a valve through a transition](../inspiration/luthier2-valve.md) · `luthier2_valve`
- [ ] [STR07 — Retune one ringing string](../inspiration/luthier2-harp.md) · `luthier2_harp`
- [ ] [CORE07 — Know which model reached playback](../inspiration/luthier2-lineage.md) · `luthier2_lineage`
- [ ] [AIR07 — Separate duct coupling from a pitch change](../inspiration/luthier2-tract.md) · `luthier2_tract`
- [ ] [AIR08 — Share rotating tone sources](../inspiration/luthier2-wheel.md) · `luthier2_wheel`
- [ ] [MOVE10 — Control hi-hat closure and release](../inspiration/luthier2-pedal.md) · `luthier2_pedal`
- [ ] [HIT08 — Let two cymbal rims collide](../inspiration/luthier2-hats.md) · `luthier2_hats`
- [ ] [AIR06 — Account for flow around a reed](../inspiration/luthier2-clearance.md) · `luthier2_clearance`
- [ ] [AIR09 — Keep feedback stable across audio blocks](../inspiration/luthier2-feedback.md) · `luthier2_feedback`
- [ ] [BODY01 — Follow the same vibration mode after an edit](../inspiration/luthier2-tracking.md) · `luthier2_tracking`
- [ ] [BODY02 — Tune a cavity by changing neck length](../inspiration/luthier2-aperture.md) · `luthier2_aperture`
- [ ] [BODY03 — Tie surface defects to distance](../inspiration/luthier2-defect.md) · `luthier2_defect`
- [ ] [BODY04 — Identify directional cancellation](../inspiration/luthier2-direction.md) · `luthier2_direction`
- [ ] [AIR05 — Share a finite air supply](../inspiration/luthier2-supply.md) · `luthier2_supply`
- [ ] [RE03 — Resolve equal-height peaks](../inspiration/luthier2-peak.md) · `luthier2_peak`
- [ ] [STR05 — Control fretboard contact](../inspiration/luthier2-collision.md) · `luthier2_collision`
- [ ] [STR06 — Distinguish slip along the bow ribbon](../inspiration/luthier2-shear.md) · `luthier2_shear`
- [ ] [HIT06 — Hear a tube feed energy back into the bar](../inspiration/luthier2-resonator.md) · `luthier2_resonator`
- [ ] [MOVE03 — Prepare for an accent](../inspiration/luthier2-sticking.md) · `luthier2_sticking`
- [ ] [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`
- [ ] [HIT05 — Control which partials survive damping](../inspiration/luthier2-damper.md) · `luthier2_damper`
- [ ] [MOVE05 — Check the stick after the first hit](../inspiration/luthier2-rebound.md) · `luthier2_rebound`
- [ ] [HIT09 — Distinguish delayed modal transfer from numerical drift](../inspiration/luthier2-crash.md) · `luthier2_crash`
- [ ] [HIT07 — Hear a snare respond to a nearby tom](../inspiration/luthier2-snare.md) · `luthier2_snare`
- [ ] [MOVE15 — Spot unplayable fingerings](../inspiration/luthier2-fretting.md) · `luthier2_fretting`
- [ ] [CORE05 — Identify clicks hidden by a single switch time](../inspiration/luthier2-fade.md) · `luthier2_fade`
- [ ] [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`
- [ ] [WIND05, P67a/b, RE01 — Estimate the growth time of an attack](../inspiration/luthier2-jet-growth.md) · `luthier2_jet_growth`
- [ ] [P71b, P74b, RE02 — Resolve progressive reed contact](../inspiration/luthier2-reed-resolution.md) · `luthier2_reed_resolution`
- [ ] [P30a/b — Hear each crossed fret once](../inspiration/luthier2-slide.md) · `luthier2_slide`
- [ ] [P68a/b — Identify what selects the sounding pitch](../inspiration/luthier2-excitation.md) · `luthier2_excitation`
- [ ] [RE04 — Use early pressure to forecast onset](../inspiration/luthier2-envelope.md) · `luthier2_envelope`
- [ ] [WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient](../inspiration/luthier2-trombone.md) · `luthier2_trombone`
- [ ] [P63a, P64a — Find the source of pitch locking](../inspiration/luthier2-locking.md) · `luthier2_locking`
- [ ] [MOVE09 — Control a second bass drum hit](../inspiration/luthier2-kick.md) · `luthier2_kick`
- [ ] [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`
- [ ] [MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking](../inspiration/luthier2-bow-travel.md) · `luthier2_bow_travel`
- [ ] [MOVE13 MOVE14 — Separate pick position from pick recovery](../inspiration/luthier2-strum.md) · `luthier2_strum`
- [ ] [RE05 — Predict onset on an unseen breath ramp](../inspiration/luthier2-curvature.md) · `luthier2_curvature`
- [ ] [RE06 — Bound the largest switch artifact offline](../inspiration/luthier2-minimax.md) · `luthier2_minimax`
- [ ] [MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke](../inspiration/luthier2-stroke.md) · `luthier2_stroke`
- [ ] [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`
- [ ] [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`
- [ ] [XA20 — Measure the lag between pressure and output crossings](../inspiration/luthier2-lag.md) · `luthier2_lag`
- [ ] [RE07 — Allow the pressure-to-sound lag to vary](../inspiration/luthier2-lag-curve.md) · `luthier2_lag_curve`
- [ ] [MOVE12 MOVE26 — Recover between repeated strokes](../inspiration/luthier2-recovery.md) · `luthier2_recovery`
- [ ] [MOVE16 XS05 — Join notes without repicking](../inspiration/luthier2-legato.md) · `luthier2_legato`
- [ ] [WIND08 P58a P62a P75a — Separate a bell load from microphone placement](../inspiration/luthier2-bell-load.md) · `luthier2_bell_load`
- [ ] [XA21 — Explain a noisy onset](../inspiration/luthier2-residual.md) · `luthier2_residual`
- [ ] [RE09 — Forecast hiss on new attacks](../inspiration/luthier2-hiss.md) · `luthier2_hiss`
- [ ] [REF09 XK04 XK05 P02c — Explain a change in piano decay](../inspiration/luthier2-piano-evidence.md) · `luthier2_piano_scale`
- [ ] [MOVE22 XK12 P38a — Play several mallets without impossible hand motion](../inspiration/luthier2-grip.md) · `luthier2_grip`
- [ ] [XS06 XS07 XS10 — Explain why a partial disappears](../inspiration/luthier2-polarization.md) · `luthier2_polarization`
- [ ] [XA22 — Forecast a clean onset before adding hiss](../inspiration/luthier2-dry-onset.md) · `luthier2_dry_onset`
- [ ] [RE12 — Avoid fitting the noise seed](../inspiration/luthier2-dry-onset.md) · `luthier2_seed_clock`
- [ ] [RE13 — Check whether an onset result repeats](../inspiration/luthier2-dry-onset.md) · `luthier2_dry_replication`
- [ ] [REF13 and REF15 — Establish the identity of a reference](../inspiration/luthier2-archive.md) · `luthier2_reference_audit`
- [ ] [XA23 — Observe turbulence before onset](../inspiration/luthier2-turbulence.md) · `luthier2_turbulence`
- [ ] [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`
- [ ] [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`
- [ ] [RE14 RE15 — Predict onset from early air motion](../inspiration/luthier2-jet-forecast.md) · `luthier2_jet_forecast`
- [ ] [CORE08 CORE09 — Preview a construction edit quickly](../inspiration/luthier2-playback-budget.md) · `luthier2_playback_budget`
- [ ] [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`
- [ ] [RE21 RE22 — Remove note-specific peaks from a correction](../inspiration/luthier2-smooth-transfer.md) · `luthier2_smooth_transfer`
- [ ] [P78a P79a P82a — Validate a wound string design](../inspiration/luthier2-piano-wire.md) · `luthier2_piano_wire`
- [ ] [RE18 RE19 — Use jet phase to forecast an attack](../inspiration/luthier2-jet-phase.md) · `luthier2_jet_phase`
- [ ] [RE08 — Check energy at a finer clock](../inspiration/luthier2-keyboard.md#replay) · `luthier2_keyboard_study_refine`
- [ ] [RE10 — Resolve a near-zero load](../inspiration/luthier2-bell-load.md#replay) · `luthier2_bell_load_study_refine`
- [ ] [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`
- [ ] [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`
