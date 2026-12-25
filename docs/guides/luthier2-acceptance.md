# Luthier2 acceptance stories

Generated from [authored stages](../../tests/fixtures/acceptance). Run `PYTHONPATH=src:tests python -m acceptance sync` to regenerate.

13 executable stages cover specific behaviors from 8 of 101 [historical entries](../requirements/stories/luthier2-experiments.md). Passing a stage establishes only its stated claim. Historical verdicts remain separate.

Run `PYTHONPATH=src:tests python -m acceptance run` to exercise all stages. Append a stage ID to select one.

## Preserve a cymbal strike with shorter calculation blocks

Taloneth · [`taloneth_ride_blocks`](../../tests/fixtures/acceptance/playback/010_taloneth_ride_blocks.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth plays a kick followed by a ride at two strengths, first with the normal decay and then with extra damping. He switches to shorter blocks and compares the entire recording, including the tail.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. ShortPlateConfig selects the smaller blocks.

### Validation

For velocities 0.45 and 0.70 crossed with damping 0 and 4 per second, require 2048 then 1024 frames per block, distinct render IDs and exactly equal nonzero PCM. This checks the CORE10 kit signal only. Timing remains open.

## Detect an unchanged cymbal setup

Taloneth · [`taloneth_ride_control`](../../tests/fixtures/acceptance/playback/020_taloneth_ride_control.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth plays the same kit twice with the default settings. He checks that matching sound cannot be credited to a reduction when the calculation blocks stayed the same.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. Both sessions use EquipmentStudioConfig.

### Validation

Require the same render ID and 2048 frames in both sessions, alongside nonzero identical PCM. These observations violate the shorter-block story even though its audio check would pass.

## Keep each xylophone strike intact with smaller stored responses

Taloneth · [`taloneth_bar_storage`](../../tests/fixtures/acceptance/playback/030_taloneth_bar_storage.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth plays two bars with hard rubber and rosewood mallets. He switches to compact storage and compares each complete strike against its original recording.

### Implementation

CompactBarsConfig replaces the XylophoneKernelProvider through EquipmentStudio. PlaybackSessions observes each prepared kernel's sample width before the studio plays it.

### Validation

For MIDI 69 and 76 with each mallet at velocity 0.45, require 64 then 32 bits per stored sample, distinct render IDs and exactly equal nonzero PCM. This checks CORE10 storage and sound independently of playback speed.

## Keep a prepared alternate hand available

Taloneth · [`taloneth_alternate_stick`](../../tests/fixtures/acceptance/player/taloneth_alternate_stick.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth repeats the snare and floor tom transitions with the other hand already waiting over the target. He checks which hand can perform the second strike before and after the first hand arrives.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

### Validation

Only the prepared alternate can hit early. At or after the same-hand recovery and travel boundary, both assignments must remain available. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

## Release a hand or foot exactly on time

Taloneth · [`taloneth_drum_release`](../../tests/fixtures/acceptance/player/taloneth_drum_release.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth checks whether a drummer can finish a crash choke in time to strike the snare. He then tries to play a second kick with the foot holding the hi-hat and tries again after a clutch takes over.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

### Validation

Reject the snare at frame 2399 and accept it at 2400. At frame 960 the left foot can play the kick only after the clutch transfer. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

## Reserve the right hand for the ride

Taloneth · [`taloneth_prepared_hand`](../../tests/fixtures/acceptance/player/taloneth_prepared_hand.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth places a snare before a ride that only the right hand can reach. He checks each hand choice, then tests a forced tom strike and a layout without reach information.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

### Validation

The left hand must play the snare. Forcing the right hand blocks the ride. An unreachable hand must fail while missing reach information must yield an unknown result. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

## Identify a part that needs a second drummer

Taloneth · [`taloneth_simultaneous_hits`](../../tests/fixtures/acceptance/player/taloneth_simultaneous_hits.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth lines up a snare, ride, kick and hi-hat closure. He adds a floor tom at the same instant, then makes another drummer available for that strike.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

### Validation

Expect both hand orders for four contacts, a conflict at the fifth and both orders again with the additional player. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

## Find the earliest return of a drumstick

Taloneth · [`taloneth_stick_travel`](../../tests/fixtures/acceptance/player/taloneth_stick_travel.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth asks each hand to repeat a snare stroke or reach a floor tom in four different positions. He checks the last impossible frame and the first possible frame for each distance.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

### Validation

Require minimum gaps of 480, 1680, 2880, 4080 and 1866 frames for the repeat, near, control, far and diagonal layouts. A premature second strike must fail. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

## Measure the effect of sealing the middle hole

Taloneth · [`taloneth_fingered_bore`](../../tests/fixtures/acceptance/wind/fingered_bore.json) · [AIR01 — Change fingering without rescaling the tube](../inspiration/luthier2-holes.md) · `luthier2_holes`

### Description

Taloneth keeps the tube length fixed while opening all three holes, closing them all, then closing only the middle one. He compares the first resonance and four higher resonances against independent predictions for each fingering.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics receives four BoreSection values with SidePort chimneys at 220, 280 and 340 mm.

### Validation

Match the first five strict maxima in order on the AIR01 quarter-hertz grid. Targets come from the independent nodal solver in luthier_holes_study.target at dec7828. The comparison covers peak locations only.

## Recover the direction of a displaced air jet

Taloneth · [`taloneth_jet_aim`](../../tests/fixtures/acceptance/wind/jet_aim.json) · [P69a/b — Measure jet aim independently](../inspiration/luthier2-offset.md) · `luthier2_offset`

### Description

Taloneth deflects a jet equally to either side of its starting point. He repeats the pair with the jet centered and displaced in either direction, then changes the gain to check whether the inferred aim stays correct.

### Implementation

JetAperture.transfer and JetAperture.offset_from_pair in submediant.wind_acoustics observe static deflections and infer their signed bias at known scale.

### Validation

For the P69a hyperbolic tangent response, require zero idle flow, zero even response at center and opposite even signs for opposite offsets. Recover the normalized offset within 1e−12. This excludes filter history and the cubic law.

## Keep the jet phase across short measurement blocks

Taloneth · [`taloneth_jet_phase`](../../tests/fixtures/acceptance/wind/jet_phase.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth starts a known oscillation at four different phases. He observes the first six milliseconds in one-millisecond blocks and checks both components against the original wave.

### Implementation

JetQuadrature.measure in submediant.wind_acoustics projects a known unit cosine onto a single clock across successive velocity blocks.

### Validation

Use the XA24 calibration at 1310 Hz and 48 kHz. Require all 288 samples and both coefficient errors at most 1e−10 m/s at each starting phase. This calibrates the meter only. It makes no prediction about a noisy attack.

## Reverse a pressure drop across a clamped reed

Taloneth · [`taloneth_signed_reed_flow`](../../tests/fixtures/acceptance/wind/signed_reed_flow.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth fixes the reed opening and reverses the pressure. He checks whether a series loss slows the flow equally in both directions, then repeats the measurement on a narrower and a wider opening.

### Implementation

ReedSolver.flow in submediant.wind_acoustics computes volume flow for a signed pressure drop and a quadratic series loss.

### Validation

For P74a, bracket the sum of pressure losses at density 1.2 kg/m³. Require exact reversal, so the two signed lower bounds together enforce relative error at most 1e−10. Compare zero and positive losses at each opening. Blade motion and bore loading are outside this check.

## Distinguish a wider tube from a longer one

Taloneth · [`taloneth_tube_dimensions`](../../tests/fixtures/acceptance/wind/tube_dimensions.json) · [WIND01 — Validate a passive tube](../inspiration/luthier2-bore.md) · `luthier2_bore`

### Description

Taloneth measures three ideal tubes. He doubles the radius of the first tube, then restores it and increases length by a quarter. He checks which edit shifts the resonances and which changes their strength.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics measures a cylindrical BoreSection with a resistive foot load equal to one ninth of its characteristic impedance.

### Validation

WIND01 predicts three strict peaks between 20 and 1100 Hz. Check all peak bins and the first magnitude rounded to the nearest Pa s/m³. Doubling radius quarters the magnitude. Lengthening lowers each frequency by 20%. This stage excludes file import and phase.

## Archive entries awaiting a first stage

- [ ] [H01 — Keep a short hammer impact stable](../inspiration/luthier2-experiments.md) · `luthier2_hammer`
- [ ] [F01 — Trace a construction change through the instrument](../inspiration/luthier2-experiments.md) · `luthier2_family`
- [ ] [B01 — Reduce bridge attachment cost](../inspiration/luthier2-experiments.md) · `luthier2_pin`
- [ ] [C01 — Reject contact aliasing](../inspiration/luthier2-experiments.md) · `luthier2_contact`
- [ ] [S01/S02 — Repeat a stroke after lifting the bow](../inspiration/luthier2-experiments.md) · `luthier2_rosin`
- [ ] [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`
- [ ] [P01 — Model the full width of a rib](../inspiration/luthier2-experiments.md) · `luthier2_panel`
- [ ] [W01 — Change a component mid-note](../inspiration/luthier2-experiments.md) · `luthier2_fault`
- [ ] [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`
- [ ] [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`
- [ ] [G02 — Hear saddle losses near a resonance](../inspiration/luthier2-modeler.md) · `luthier2_loading`
- [ ] [STR01 — Keep the picking hand near the saddle](../inspiration/luthier2-hand.md) · `luthier2_hand`
- [ ] [STR03 — Trace vibration into a silent string](../inspiration/luthier2-transfer.md) · `luthier2_transfer`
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
- [ ] [CORE01 — Preview overlapping bridge responses](../inspiration/luthier2-preview.md) · `luthier2_preview`
- [ ] [MOVE03 — Prepare for an accent](../inspiration/luthier2-sticking.md) · `luthier2_sticking`
- [ ] [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`
- [ ] [HIT05 — Control which partials survive damping](../inspiration/luthier2-damper.md) · `luthier2_damper`
- [ ] [MOVE05 — Check the stick after the first hit](../inspiration/luthier2-rebound.md) · `luthier2_rebound`
- [ ] [HIT09 — Distinguish delayed modal transfer from numerical drift](../inspiration/luthier2-crash.md) · `luthier2_crash`
- [ ] [HIT07 — Hear a snare respond to a nearby tom](../inspiration/luthier2-snare.md) · `luthier2_snare`
- [ ] [MOVE15 — Spot unplayable fingerings](../inspiration/luthier2-fretting.md) · `luthier2_fretting`
- [ ] [CORE04 — Separate frictional heating from torsion](../inspiration/luthier2-cold.md) · `luthier2_cold`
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
