# Luthier2 acceptance stories

Generated from [authored stages](../../tests/fixtures/acceptance). Run `PYTHONPATH=src:tests python -m acceptance sync` to regenerate.

66 executable stages cover specific behaviors from 44 of 101 [historical entries](../requirements/stories/luthier2-experiments.md). Passing a stage establishes only its stated claim. Historical verdicts remain separate.

Run `PYTHONPATH=src:tests python -m acceptance run` to exercise all stages. Append a stage ID to select one.

## Measure reflection at a sudden bore change

Taloneth · [`taloneth_air_area_step`](../../tests/fixtures/acceptance/air/air_area_step.json) · [WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient](../inspiration/luthier2-trombone.md) · `luthier2_trombone`

### Description

Taloneth connects a narrow, matching or wide outgoing tube to the same lead and checks the pressure that returns to the player.

### Implementation

BoreSolver.impedance propagates through both cylinders with a matched outlet. Removing the round-trip phase in the lead gives reflected and transmitted pressure for a 1 Pa incident wave.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At 215 and 860 Hz require both complex pressure errors below 1e−10 Pa and absolute power mismatch below 1e−16 W. This isolates the one-sided stationary XA08 junction. It excludes simultaneous opposing waves and slide motion.

**Control** — Independent continuity of pressure and volume flow predicts pressure pairs (0.6, 1.6), (0, 1) and (−0.6, 0.4) at area ratios 0.25, 1 and 4. Equal area must not reflect.

## Reverse a free reed with an open side gap

Taloneth · [`taloneth_air_clearance`](../../tests/fixtures/acceptance/air/air_clearance.json) · [AIR06 — Account for flow around a reed](../inspiration/luthier2-clearance.md) · `luthier2_clearance`

### Description

Taloneth compares flow through the tip alone with flow through both the tip and sides at three prescribed clearances. He reverses the pressure to check the direction.

### Implementation

ReedSolver.flow evaluates the main opening, a parallel path and the combined area independently at imposed pressure.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check the signed tip and total flow to the nearest nL/s against kinetic pressure balance. Require parallel residual at most 1e−12 m³/s. The supplied areas are inputs. This verifies static flow only and makes no claim for onset or bend.

**Control** — Freeze the tip and side areas from the AIR06 closed-form slit integral at 600 Pa for 25, 50 and 100 µm gaps. Each tip-only magnitude must differ from its full-area reference.

## Locate the effect of inlet compliance

Taloneth · [`taloneth_air_inlet`](../../tests/fixtures/acceptance/air/air_inlet.json) · [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`

### Description

Taloneth adds air storage at the inlet without moving a finger. He compares each peak and dip against the unloaded tube, first with a shut vent and then with an open vent.

### Implementation

BoreSolver.impedance joins five cylinders and four chimney branches. ReedSolver.admittance supplies passive inlet loading with zero blade compliance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check the first two strict peaks and dips from 50.125 through 2399.625 Hz within one bin and the complex impedance at each within 1e−7 relative. This excludes partial vent opening and active oscillation.

**Control** — Frozen WIND04 nodal flow balance solves six pressures simultaneously on a 0.5 Hz grid. Keep the second and fourth holes open and the third closed. Compare zero with 5e−11 m³/Pa on the same cylinder.

## Distinguish a baffled opening from an approximate pipe end

Taloneth · [`taloneth_air_radiation`](../../tests/fixtures/acceptance/air/air_radiation.json) · [WIND08 P58a P62a P75a — Separate a bell load from microphone placement](../inspiration/luthier2-bell-load.md) · `luthier2_bell_load`

### Description

Taloneth compares the same tube with an ideal opening, a baffle and a plain end. He checks whether the approximate plain end can meet the intended acoustic length correction.

### Implementation

PipeBoundary.reflection supplies the exit load. BoreSolver.impedance propagates through the 430 mm cylinder. Removing the round trip recovers the normalized resistance and reactance scaled by (ka)² and ka respectively.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Apply the WIND08 limit of 0.01 to both scaled coefficients across 96 bins. The plain end meets its approximation but misses the archived end correction. Require passive reflection and scaled inversion error at most 1e−9. No microphone comparison or physical bell fit.

**Control** — The compact piston predicts coefficients 0.5 and 8/(3π). The plain end uses half the resistance and 70 percent of piston reactance. The archived unflanged target of 0.6133 radii is a distinct adverse check.

## Reject a false improvement at zero reactance

Taloneth · [`taloneth_air_release`](../../tests/fixtures/acceptance/air/air_release.json) · [RE10 — Resolve a near-zero load](../inspiration/luthier2-bell-load.md#replay) · `luthier2_bell_load_study_refine`

### Description

Taloneth measures a pressure release through a short tube. He deliberately adds a tiny reactive bias to see whether the measurement can distinguish it from numerical noise.

### Implementation

PipeBoundary.reflection supplies the exit load. BoreSolver.impedance propagates through the 430 mm cylinder. Removing the round trip recovers the normalized resistance and reactance scaled by (ka)² and ka respectively.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Across 96 bins from 22.5 to 497.5 Hz require RE10 scaled inversion errors at most 1e−9. Without bias require scaled components below 1e−9 and inlet error below 1e−10 relative. This isolates the release null without replaying the original paired report.

**Control** — Compare the ideal response with i tan(kL). Inject an imaginary load of 1e−6 times ka and require a detectable failure of the analytical zero.

## Check a valve at both fully seated positions

Taloneth · [`taloneth_air_routes`](../../tests/fixtures/acceptance/air/air_routes.json) · [AIR04 — Follow a valve through a transition](../inspiration/luthier2-valve.md) · `luthier2_valve`

### Description

Taloneth switches between the short bypass and the long slide. He checks the complete complex response against one straight pipe of the same total length.

### Implementation

BoreSolver.impedance traverses three cylinders in order. Their common 6 mm radius removes any area mismatch at the joins.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require relative complex L2 error at most 1e−9 and normalized peak magnitude above 8 on the AIR04 grid from 20.25 through 999.75 Hz. This checks endpoint controls only. The original strict peak-bin refutation and intermediate opening questions remain separate.

**Control** — A wave making a single round trip with foot reflection −0.8 predicts normalized inlet impedance at every sampled frequency. The two path lengths impose distinct phases.

## Detect leakage at the reed stop

Taloneth · [`taloneth_air_stop`](../../tests/fixtures/acceptance/air/air_stop.json) · [P71b, P74b, RE02 — Resolve progressive reed contact](../inspiration/luthier2-reed-resolution.md) · `luthier2_reed_resolution`

### Description

Taloneth holds the reed shut and applies two pressures at and above the stop. He adds a small bypass and checks whether flow resumes without lifting the blade.

### Implementation

ReedSolver.flow evaluates the main opening, a parallel path and the combined area independently at imposed pressure.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At 1.15 and 1.30 times 3000 Pa require zero sealed flow and the predicted bypass flow to the nearest nL/s. Require parallel flow residual at most 1e−12 m³/s. This isolates the P74b stop condition and leaves moving contact and harmonics open.

**Control** — Compare the sealed path with a bypass of 1.5 percent of a 1 mm² resting aperture. Use the independent kinetic pressure balance at 1.2 kg/m³.

## Distinguish trapped air from blade motion

Taloneth · [`taloneth_air_storage`](../../tests/fixtures/acceptance/air/air_storage.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth pairs equal static volumes of air and blade compliance. He probes either branch alone, both together and neither, then checks the calculated response near blade resonance.

### Implementation

ReedSolver.admittance adds the cone and blade responses. Each frequency also runs with the blade replaced by its equivalent static volume.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require complex error within 1e−10 on all 16 rows. With blade motion, static error must exceed 0.01 and separation must exceed unity at 900 Hz. This measures admittance only.

**Control** — The P74a reference solves displacement and velocity simultaneously at unit pressure. Normalize by angular frequency times the air compliance of 0.4 cm³. A rigid blade must agree with the static control.

## Distinguish a register vent from a flared bore

Taloneth · [`taloneth_air_vent`](../../tests/fixtures/acceptance/air/air_vent.json) · [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`

### Description

Taloneth opens a register vent while holding the other fingers still. He repeats the test on a widening tube of the same length and compares the first two peaks and dips.

### Implementation

BoreSolver.impedance joins five cylinders and four chimney branches. ReedSolver.admittance supplies passive inlet loading with zero blade compliance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check the first two strict peaks and dips from 50.125 through 2399.625 Hz within one bin and the complex impedance at each within 1e−7 relative. This excludes partial vent opening and active oscillation.

**Control** — Frozen WIND04 nodal flow balance solves six pressures simultaneously on a 0.5 Hz grid. Keep the second and fourth holes open and the third closed.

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

## Suppress high-frequency leakage at equal delay

Taloneth · [`taloneth_contact_rejection`](../../tests/fixtures/acceptance/hammer/contact_rejection.json) · [C01 — Reject contact aliasing](../inspiration/luthier2-experiments.md) · `luthier2_contact`

### Description

Taloneth compares the original and alternate filters at each available hammer clock. He checks the lowest and highest frequencies separately and keeps both paths aligned.

### Implementation

HammerSessions resolves HammerContact and EquirippleContact through fresh configurations. Measure both coefficient sequences with the analytical response of the bin average.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`luthier_decimation.py`](../../src/submediant/luthier_decimation.py)

### Validation

On the C01 10 Hz grid through internal Nyquist, improve worst combined rejection from 14 kHz by at least 6 dB. Require FIR deviation through 8 kHz at most 0.30 dB and delay of eight output frames on both paths. The transition band and audibility are outside this check.

**Control** — Use the original windowed filter at every rate and require symmetric coefficients on both paths. Returning the original filter on both paths yields no improvement.

## Keep the entire filtered release

Taloneth · [`taloneth_contact_tail`](../../tests/fixtures/acceptance/hammer/contact_tail.json) · [C01 — Reject contact aliasing](../inspiration/luthier2-experiments.md) · `luthier2_contact`

### Description

Taloneth repeats a strong blow at low, middle and high pitches. He compares each filtered trace with the unfiltered blow and checks that no impulse is cut off at release.

### Implementation

HammerSessions uses the high-rate HammerContact without filtering and the EquirippleContact path with filtering enabled. Both return mean forces at 24 kHz.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`luthier_decimation.py`](../../src/submediant/luthier_decimation.py)

### Validation

Require relative L2 distance greater than 1e−5 from each control, exactly sixteen additional bins and relative impulse error at most 1e−12 for all twelve C01 blows.

**Control** — The unfiltered force at the same clock supplies the original impulse. Compare the complete waveform separately with a raw blow padded by eight frames at both ends and the original windowed filter at equal delay.

## Hear which partials escape a stationary damper

Taloneth · [`taloneth_damper_nodes`](../../tests/fixtures/acceptance/hammer/damper_nodes.json) · [HIT05 — Control which partials survive damping](../inspiration/luthier2-damper.md) · `luthier2_damper`

### Description

Taloneth launches each partial alone and changes both pad location and pressure. He checks whether a pad at a node leaves that partial ringing.

### Implementation

MechanicalSystem models four three-gram modes with a shared velocity port. BridgeSolver.compile advances the passive system over 1,200 frames with each prescribed contact resistance.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

At half, quarter and eighth length, measure the launched mode’s amplitude decay from its energy after 50 ms. Match all four open, half and full contact rates to the published thousandth per second and cap step gain at 1e−10 of initial energy. This covers a steady pad only.

**Control** — Compare with zero resistance at all three locations. A uniform loss would damp both even modes at mid-string. HIT05 provides independent continuous integration targets.

## Resolve a short felt impact without losing impulse

Taloneth · [`taloneth_felt_impact`](../../tests/fixtures/acceptance/hammer/felt_impact.json) · [H01 — Keep a short hammer impact stable](../inspiration/luthier2-experiments.md) · `luthier2_hammer`

### Description

Taloneth strikes four pitches softly and firmly on a resting wire. He changes the integration method at the same clock rate and checks how closely the shape and area of each force trace match a finer calculation.

### Implementation

PianoHammer.contact_force_newtons supplies the original force. HammerContact.force returns the midpoint observation. Retain 342 complete bins at 24 kHz and pad silence after separation.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py)

### Validation

For each H01 impact at 96 kHz require relative force L2 error no more than half the original error and relative impulse error at most 0.0001. Both reference errors must stay below 1e−7. Exclude reflections, shifted strokes and audio quality.

**Control** — Integrate compression and accumulated impulse independently with DOP853 at relative tolerances 1e−11 and 1e−12, using frozen mass and impedance. The native force error must exceed 0.5%.

## Detect when a fresh strike cannot represent a second blow

Taloneth · [`taloneth_fresh_strike_limit`](../../tests/fixtures/acceptance/hammer/fresh_strike_limit.json) · [HIT01 — Strike a moving wire again](../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse) · `luthier2_restrike`

### Description

Taloneth repeats a blow just as the wire crosses its resting position. He checks whether the resting-wire calculation misses the impulse measured for each direction of travel.

### Implementation

HammerContact.force integrates the unshifted resting-wire impact. Summing the binned force and dividing by the sample rate gives impulse in newton seconds.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py)

### Validation

Require fresh impulse within 5e−11 N·s of the published HIT01 resting-wire baseline, more than 2% relative error against every negative-velocity target and more than 1% against each positive-velocity target. This documents the limitation of the reset control. The moving-wire intervention remains archived.

**Control** — Use the frozen HIT01 continuous moving-wire targets at −0.4 and +0.4 m/s. Compare the same fresh strike with both targets at each pitch.

## Separate common decay from lingering opposition

Taloneth · [`taloneth_unison_decay`](../../tests/fixtures/acceptance/hammer/unison_decay.json) · [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`

### Description

Taloneth starts both wires at equal speed. He reverses the second launch and checks whether the same bridge lets the opposing motion ring longer.

### Implementation

BridgeSolver.compile supplies the passive state transition. MechanicalSystem.energy sets the initial energy for the effective decay measurement.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require 150 ms decay rates of 9.500 and 1.500 per second at unison and 8.813 and 1.631 per second with detuning, rounded to thousandths. Limit step gain to 1e−10 of initial energy.

**Control** — Equal and opposite velocities cancel at the common port for exact unison. Detune by 0.7 Hz to break the cancellation. Use HIT04 analytical targets for both launches.

## Distinguish wire transfer from beating

Taloneth · [`taloneth_unison_transfer`](../../tests/fixtures/acceptance/hammer/unison_transfer.json) · [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`

### Description

Taloneth starts one wire moving while its neighbor rests. He connects the wires through a loss port and repeats the comparison with a slightly detuned neighbor.

### Implementation

MechanicalSystem holds two three-gram oscillators. BridgeSolver.compile advances coupled velocities and displacements at 24 kHz under resistance to the sum of both velocities.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

From a 1.5 mJ launch, require 22.39% and 21.96% of the remaining energy in the receiver after 150 ms, rounded to basis points. Limit step gain to 1e−10 of initial energy. This is a passive system test, separate from piano playback.

**Control** — Zero shared resistance must leave the receiver silent in both tunings. Compare connected energy fractions to the archived HIT04 analytical solution.

## Distinguish the steel core from the winding

Taloneth · [`taloneth_wire_break`](../../tests/fixtures/acceptance/hammer/wire_break.json) · [P78a P79a P82a — Validate a wound string design](../inspiration/luthier2-piano-wire.md) · `luthier2_piano_wire`

### Description

Taloneth compares four keys across a synthetic scale break. He tests whether treating the outside diameter as solid steel would overstate the stretch of the wrapped pair.

### Implementation

PianoWire and PianoStringScale keep tuning and line density fixed for each key. The eighth partial is isolated from successive string_bridge_force responses.

[`piano_string_scale.py`](../../src/submediant/piano_string_scale.py) · [`piano_physical_observation.py`](../../src/submediant/piano_physical_observation.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

For synthetic P78a require the eighth partial to match the prescribed millicent stretches across keys 38–41, within 0.001 cent of the 65536-cell reference at each diameter. The thicker assumption adds about 13.15 and 11.74 cents on the wrapped pair. Require density errors below 1e−10 kg/m. Exclude empirical validation and winding joins.

**Control** — The two thicker controls intentionally use the equivalent mass diameter for bending. Use pinned second-difference dispersion for each authored diameter. Plain keys use the physical diameter only.

## Change core stiffness while holding line mass fixed

Taloneth · [`taloneth_wire_core`](../../tests/fixtures/acceptance/hammer/wire_core.json) · [REF09 XK04 XK05 P02c — Explain a change in piano decay](../inspiration/luthier2-piano-evidence.md) · `luthier2_piano_scale`

### Description

Taloneth retunes a low A after each core change. He listens for increasing stretch of the eighth partial without a change of mass.

### Implementation

PianoStringScale.properties returns density and bending stiffness. Subtract two string_bridge_force responses to isolate a single undamped partial and infer frequency from successive samples.

[`piano_string_scale.py`](../../src/submediant/piano_string_scale.py) · [`piano_physical_observation.py`](../../src/submediant/piano_physical_observation.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Match eighth-partial stretches of 1.545, 4.873 and 11.849 cents rounded to millicents. Limit pitch error to 0.0001 cent and density error to 1e−12 kg/m. Exclude bending loss, axial transfer and listening judgments.

**Control** — Keep line mass at 25 g/m. Use the pinned second-difference dispersion at 131072 cells and the frozen XK04 stretch values at three core diameters.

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

## Identify the first return from the bridge

Taloneth · [`taloneth_bow_travel`](../../tests/fixtures/acceptance/reference/taloneth_bow_travel.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth moves the bow twice as far from the bridge. He repeats the stroke at three pressure settings and checks when the first reflected wave changes the signal.

### Implementation

SplitBow.render measures the incident bridge wave for a 240 Hz string at 24 kHz. Each short render starts with fresh state.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require arrivals at frames 12 and 24, first changes at 25 and 49, first velocity within 1e−13 and an identical 500-frame prefix. This verifies the IR06 timing and initial conditions only. The original complete STK captures remain private.

**Control** — The 96-frame delay splits at one eighth or one quarter. The first change follows two short trips and one tick. First amplitudes use exact rational evaluation of the STK bow table at speed 0.13.

## Reproduce each open course

Taloneth · [`taloneth_course_controls`](../../tests/fixtures/acceptance/reference/taloneth_course_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth plucks open A and compares it with the five other open strings at the same strength. He repeats both sounds in a fresh session to check that the difference is reproducible.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the guitar control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. Both pitch and course change here. The dry unison stage isolates course choice at fixed pitch.

## Check the source before comparing filters

Taloneth · [`taloneth_dry_unison`](../../tests/fixtures/acceptance/reference/taloneth_dry_unison.json) · [RE21 RE22 — Remove note-specific peaks from a correction](../inspiration/luthier2-smooth-transfer.md) · `luthier2_smooth_transfer`

### Description

Taloneth stops three guitar strings at the same pitch. He checks whether the unfiltered signals still reveal which string was played, then repeats each pairing.

### Implementation

ReferenceVoices.pluck uses the original family bank at MIDI 52 with equal strength and speaking-length fraction. FamilyGuitarBank resolves each note by voice.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py)

### Validation

For the RE22 shared-mode assumption, require each pair to differ by more than 1e−5 relative L2 over 24000 samples and identical fresh repetitions per course. This preserves the refuted filter-transfer verdict. No external calibration is performed.

**Control** — Pair all three courses. A pitch-only render would be identical. Independently recreated sessions must reproduce each individual waveform.

## Replay a faster turntable

Taloneth · [`taloneth_speed_controls`](../../tests/fixtures/acceptance/reference/taloneth_speed_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth changes the platter from 33⅓ to 45 rpm while holding the random seed fixed. He repeats both sounds in a fresh session to check that the difference is reproducible.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the surface control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. A renderer ignoring the edited control would fail the relative difference test.

## Preserve constant gain while removing narrow peaks

Taloneth · [`taloneth_stationary_level`](../../tests/fixtures/acceptance/reference/taloneth_stationary_level.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth starts with flat and boosted responses. He adds narrow errors to both and checks that the gain survives even at the band edges.

### Implementation

StationaryEnvelope.estimate processes a copy of the calibration ratio at 5 Hz spacing from DC through 12 kHz.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require at least 80% RMS reduction on contaminated grids, unchanged input and at most 1e−10 dB RMS residual on both the full and 175 Hz harmonic grids. REF20 measures synthetic magnitudes only.

**Control** — Use the known 0 and +6 dB targets before adding ±12 dB lines at 120, 220 or 390 Hz spacing. The raw contaminated error must exceed 2 dB RMS.

## Recover a broad spectral shape between harmonics

Taloneth · [`taloneth_stationary_shape`](../../tests/fixtures/acceptance/reference/taloneth_stationary_shape.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth hides a smooth response under alternating peaks and dips. He checks the recovered response across the full spectrum and on a separate harmonic grid.

### Implementation

StationaryEnvelope.estimate processes a copy of the calibration ratio at 5 Hz spacing from DC through 12 kHz.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require at least 80% RMS reduction on contaminated grids, unchanged input and at most 0.25 dB RMS residual on both the full and 175 Hz harmonic grids. REF20 measures synthetic magnitudes only.

**Control** — Use the known two-term sinusoidal curve before adding ±12 dB lines at 120, 220 or 390 Hz spacing. The raw contaminated error must exceed 2 dB RMS.

## Repeat a stopped cello note

Taloneth · [`taloneth_stopped_controls`](../../tests/fixtures/acceptance/reference/taloneth_stopped_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth keeps the bow on one string and moves up one to four semitones from D. He repeats both sounds in a fresh session to check that the difference is reproducible.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the cello control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. A renderer ignoring the edited control would fail the relative difference test.

## Separate key and strike changes

Taloneth · [`taloneth_strike_controls`](../../tests/fixtures/acceptance/reference/taloneth_strike_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth strikes middle C, then changes the key or the strike strength one at a time. He repeats both sounds in a fresh session to check that the difference is reproducible.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the piano control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. A renderer ignoring the edited control would fail the relative difference test.

## Tell a repeated note from a spread chord

Pete · [`pete_attack_boundary`](../../tests/fixtures/acceptance/room/pete_attack_boundary.json) · [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`

### Description

Pete plays a second note on a different string exactly at the grouping limit, then later or on the same string. He wants a repeated attack to start its own group.

### Implementation

GroupedRoom and PerformanceRoom select absorption from a dry and lively pair. RoomCaptureCompiler compiles the direct and six reflected paths for a fixed omni microphone.

[`luthier_room.py`](../../src/submediant/luthier_room.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`room_capture.py`](../../src/submediant/room_capture.py)

### Validation

Require grouping at 30 ms on distinct strings. At 31 ms or on one repeated string require the early band gains to differ from the grouped treatment while propagation delays stay fixed.

**Control** — At one-second intervals the chord selects 0.2 absorption. Separate attacks with a short median interval select 0.65.

## Follow the null as the source moves off axis

Pete · [`pete_patch_delay`](../../tests/fixtures/acceptance/room/pete_patch_delay.json) · [BODY04 — Identify directional cancellation](../inspiration/luthier2-direction.md) · `luthier2_direction`

### Description

Pete moves a stationary pair to four positions around the centerline. He checks how the two arrival distances change cancellation at three frequencies.

### Implementation

RoomCaptureCompiler supplies direct distances, gains and delays with reflections disabled. The adapter sums the two signed phasors at the microphone.

[`room_capture.py`](../../src/submediant/room_capture.py) · [`room_capture_model.py`](../../src/submediant/room_capture_model.py)

### Validation

For the stationary BODY04 geometry require relative complex error below 1e−9 against independent spherical spreading at 137, 681 and 2100 Hz and delay error below 1e−10 frame. Require lower error than the collapsed control at every frequency. Moving-source Doppler remains outside scope.

**Control** — Compare the resolved pair with a single center source driven by the sum of both velocities.

## Cancel two opposing patches on the centerline

Pete · [`pete_patch_null`](../../tests/fixtures/acceptance/room/pete_patch_null.json) · [BODY04 — Identify directional cancellation](../inspiration/luthier2-direction.md) · `luthier2_direction`

### Description

Pete places two patches equally far from the microphone. He reverses one and checks for silence, then restores its direction and checks for double amplitude.

### Implementation

RoomCaptureCompiler supplies direct distances, gains and delays with reflections disabled. The adapter sums the two signed phasors at the microphone.

[`room_capture.py`](../../src/submediant/room_capture.py) · [`room_capture_model.py`](../../src/submediant/room_capture_model.py)

### Validation

For the stationary BODY04 geometry require relative complex error below 1e−9 against independent spherical spreading at 137, 681 and 2100 Hz and delay error below 1e−10 frame. Check the normalized amplitude to ten decimals at 2100 Hz.

**Control** — Equal distances predict zero or twice one patch by symmetry.

## Keep a rolled chord in the same room

Pete · [`pete_rolled_chords`](../../tests/fixtures/acceptance/room/pete_rolled_chords.json) · [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`

### Description

Pete repeats five chords at four tempos. He spreads each attack across three strings and checks that the room still follows the time between chords.

### Implementation

GroupedRoom and PerformanceRoom select absorption from a dry and lively pair. RoomCaptureCompiler compiles the direct and six reflected paths for a fixed omni microphone.

[`luthier_room.py`](../../src/submediant/luthier_room.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`room_capture.py`](../../src/submediant/room_capture.py)

### Validation

For all twelve A01 patterns require the selected absorption to nine decimals, maximum band gain deviation below 1e−12 and delays within 1e−10 frame. This checks propagation data before microphone filtering.

**Control** — Compare with a single onset per chord. Counting individual attacks should give different wall gains above 100 ms. Single-onset controls must agree in both selectors.

## Join two pitches without a second pick

Taloneth · [`taloneth_cedar_linked_attack`](../../tests/fixtures/acceptance/strings/cedar_linked_attack.json) · [MOVE16 XS05 — Join notes without repicking](../inspiration/luthier2-legato.md) · `luthier2_legato`

### Description

Taloneth changes the pitch of a stopped string in each direction. He checks that a long slide, shorter linked slides and a bend each carry one attack through to the last frame.

### Implementation

ExpressiveCedarBank builds Cedar release pitch knots and handling events. The observer samples pitch_phase and counts the first frame beyond each half-semitone threshold. The observer also reads contact events, terminal age and accumulated phase at every sample.

[`cedar_native.py`](../../src/submediant/cedar_native.py) · [`string_handling.py`](../../src/submediant/string_handling.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

For the native MOVE16 slide and bend controls require one pick contact, age 1230 frames, the requested terminal MIDI pitch and phase mismatch below 1e−9 rad. Hammer-ons, pull-offs and mute-position energy remain separate archived trials.

**Control** — Sum instantaneous frequencies independently at 24 kHz. A fresh attack at a segment boundary would reset the age, break phase or add an extra contact.

## Distinguish a bend from a moving finger

Taloneth · [`taloneth_cedar_slide_motion`](../../tests/fixtures/acceptance/strings/cedar_slide_motion.json) · [P30a/b — Hear each crossed fret once](../inspiration/luthier2-slide.md) · `luthier2_slide`

### Description

Taloneth travels five semitones up and down a string in one slide and in five linked steps. He repeats the same pitches by bending and checks whether finger movement is still scheduled.

### Implementation

ExpressiveCedarBank builds Cedar release pitch knots and handling events. The observer samples pitch_phase and counts the first frame beyond each half-semitone threshold.

[`cedar_native.py`](../../src/submediant/cedar_native.py) · [`string_handling.py`](../../src/submediant/string_handling.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

After the 480-frame lead, require P30 threshold frames 75, 225, 375, 525 and 675. The original single slide schedules movement once at entry and the linked slide at 150-frame intervals. This measures native handling only. The archived interior loss pulses are outside the check.

**Control** — The matched bend passes all five pitch thresholds but must schedule no movement. Freeze the native movement times separately from pitch thresholds.

## Measure natural decay before touching the string

Taloneth · [`taloneth_ringing_string_reference`](../../tests/fixtures/acceptance/strings/ringing_string_reference.json) · [STR02 — Land a finger on a ringing string](../inspiration/luthier2-landing.md) · `luthier2_landing`

### Description

Taloneth releases an open string from rest and listens to the second partial. He measures the energy lost over three milliseconds at four different ages before attributing any extra loss to a landing finger.

### Implementation

GuitarPhysicsCompiler supplies frequency and decay for the unloaded steel-six scale from ModelingRequest. A two-state matrix exponential advances the measured mode for the free-decay comparison.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require the compiled frequency rounded to 164853 mHz. Check incoming and final energies at ages 0, 18, 36 and 54 frames to the nearest pJ. This validates the free comparator only. Finger resistance and pick separation remain archived.

**Control** — Use the closed-form free response frozen in STR02 at dec7828, with 0.1 mm initial displacement and zero initial speed. Test all four phases to expose a hidden reset to the original displacement.

## Keep both histories through a mid-note change

Taloneth · [`taloneth_switch_at_rest_of_note`](../../tests/fixtures/acceptance/strings/switch_at_rest_of_note.json) · [W01 — Change a component mid-note](../inspiration/luthier2-experiments.md) · `luthier2_fault`

### Description

Taloneth plucks two open strings separately. While each note rings he changes one property at a time, then checks the transition and the tail against independent recordings of both conditions.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. FaultBank switches filtered histories while SmoothSwitch supplies the weights.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

Recover the ten W01 peak step reductions to 0.01 percentage point and match the full envelope within 1e−14 full scale. Require exact tail, block, mint and seed replay. Six of ten met the original 90% target. The refutation stands, including the worsening under tuning drift on string four.

**Control** — Splice the two static histories abruptly at frame 601. Compare the scheduled output with a sine-squared envelope and replay it in 337-frame blocks.

## Check whether a switch has enough lookahead

Taloneth · [`taloneth_switch_headroom`](../../tests/fixtures/acceptance/strings/switch_headroom.json) · [RE06 — Bound the largest switch artifact offline](../inspiration/luthier2-minimax.md) · `luthier2_minimax`

### Description

Taloneth gathers both recordings before choosing a switch time. He totals the weight that could move while staying under the step limit, then shortens the available window until a full transition is impossible.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. Apply SmoothSwitch weights offline at each absolute start to two independent filtered recordings. This measures the envelope separately from scheduled playback. For each upcoming sample divide one tenth of the abrupt contribution by the absolute history difference and cap at 1/120. A zero difference admits the full cap.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

Require capacity above one at all 320 RE06 positions with 480 frames of lookahead and below one on the short control. This checks offline feasibility on live histories only. The optimizer and its achieved peak remain archived.

**Control** — With only 119 samples even a free transition has capacity below one. Check the incumbent cosine against the independently archived CORE05 relative counts.

## Find changes hidden by a single switch time

Taloneth · [`taloneth_switch_phase_grid`](../../tests/fixtures/acceptance/strings/switch_phase_grid.json) · [CORE05 — Identify clicks hidden by a single switch time](../inspiration/luthier2-fade.md) · `luthier2_fade`

### Description

Taloneth tries the same five faults at sixteen phases of each ringing string, early and late in the note. He checks whether a small absolute step can still be larger than the abrupt switch.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. Apply SmoothSwitch weights offline at each absolute start to two independent filtered recordings. This measures the envelope separately from scheduled playback. Measure the maximum absolute product of weight increment and simultaneous endpoint difference.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

At 24 kHz, all 320 cosine transitions must cover both endpoints monotonically and stay within 0.0001 full scale. Require lower worst contribution for each group and the archived counts for both 90% reductions and regressions, totaling 185 and 85 respectively. This excludes underlying waveform motion and perceived clicks.

**Control** — Use the abrupt difference at each start and the per-group counts frozen by the CORE05 comparison at dec7828. A constant endpoint or unchanged abrupt switch cannot improve the worst step.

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

- [ ] [HIT03 — Vary the footprint of a strike](../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike) · `luthier2_head`
- [ ] [STR04 — Feel the string return under the bow](../inspiration/luthier2-slip.md) · `luthier2_slip`
- [ ] [HIT02 — Change the hardness of a mallet](../inspiration/luthier2-mallet.md) · `luthier2_mallet`
- [ ] [AIR02 — Predict the first sound after a breath](../inspiration/luthier2-jet.md) · `luthier2_jet`
- [ ] [AIR03 — Separate reed closure from leakage](../inspiration/luthier2-reed.md) · `luthier2_reed`
- [ ] [WIND02 — Recognize a failed attack](../inspiration/luthier2-onset.md) · `luthier2_onset`
- [ ] [STR07 — Retune one ringing string](../inspiration/luthier2-harp.md) · `luthier2_harp`
- [ ] [CORE07 — Know which model reached playback](../inspiration/luthier2-lineage.md) · `luthier2_lineage`
- [ ] [AIR07 — Separate duct coupling from a pitch change](../inspiration/luthier2-tract.md) · `luthier2_tract`
- [ ] [AIR08 — Share rotating tone sources](../inspiration/luthier2-wheel.md) · `luthier2_wheel`
- [ ] [MOVE10 — Control hi-hat closure and release](../inspiration/luthier2-pedal.md) · `luthier2_pedal`
- [ ] [HIT08 — Let two cymbal rims collide](../inspiration/luthier2-hats.md) · `luthier2_hats`
- [ ] [AIR09 — Keep feedback stable across audio blocks](../inspiration/luthier2-feedback.md) · `luthier2_feedback`
- [ ] [BODY01 — Follow the same vibration mode after an edit](../inspiration/luthier2-tracking.md) · `luthier2_tracking`
- [ ] [BODY02 — Tune a cavity by changing neck length](../inspiration/luthier2-aperture.md) · `luthier2_aperture`
- [ ] [BODY03 — Tie surface defects to distance](../inspiration/luthier2-defect.md) · `luthier2_defect`
- [ ] [AIR05 — Share a finite air supply](../inspiration/luthier2-supply.md) · `luthier2_supply`
- [ ] [RE03 — Resolve equal-height peaks](../inspiration/luthier2-peak.md) · `luthier2_peak`
- [ ] [STR05 — Control fretboard contact](../inspiration/luthier2-collision.md) · `luthier2_collision`
- [ ] [STR06 — Distinguish slip along the bow ribbon](../inspiration/luthier2-shear.md) · `luthier2_shear`
- [ ] [HIT06 — Hear a tube feed energy back into the bar](../inspiration/luthier2-resonator.md) · `luthier2_resonator`
- [ ] [MOVE03 — Prepare for an accent](../inspiration/luthier2-sticking.md) · `luthier2_sticking`
- [ ] [MOVE05 — Check the stick after the first hit](../inspiration/luthier2-rebound.md) · `luthier2_rebound`
- [ ] [HIT09 — Distinguish delayed modal transfer from numerical drift](../inspiration/luthier2-crash.md) · `luthier2_crash`
- [ ] [HIT07 — Hear a snare respond to a nearby tom](../inspiration/luthier2-snare.md) · `luthier2_snare`
- [ ] [MOVE15 — Spot unplayable fingerings](../inspiration/luthier2-fretting.md) · `luthier2_fretting`
- [ ] [WIND05, P67a/b, RE01 — Estimate the growth time of an attack](../inspiration/luthier2-jet-growth.md) · `luthier2_jet_growth`
- [ ] [P68a/b — Identify what selects the sounding pitch](../inspiration/luthier2-excitation.md) · `luthier2_excitation`
- [ ] [RE04 — Use early pressure to forecast onset](../inspiration/luthier2-envelope.md) · `luthier2_envelope`
- [ ] [P63a, P64a — Find the source of pitch locking](../inspiration/luthier2-locking.md) · `luthier2_locking`
- [ ] [MOVE09 — Control a second bass drum hit](../inspiration/luthier2-kick.md) · `luthier2_kick`
- [ ] [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`
- [ ] [MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking](../inspiration/luthier2-bow-travel.md) · `luthier2_bow_travel`
- [ ] [MOVE13 MOVE14 — Separate pick position from pick recovery](../inspiration/luthier2-strum.md) · `luthier2_strum`
- [ ] [RE05 — Predict onset on an unseen breath ramp](../inspiration/luthier2-curvature.md) · `luthier2_curvature`
- [ ] [MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke](../inspiration/luthier2-stroke.md) · `luthier2_stroke`
- [ ] [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`
- [ ] [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`
- [ ] [XA20 — Measure the lag between pressure and output crossings](../inspiration/luthier2-lag.md) · `luthier2_lag`
- [ ] [RE07 — Allow the pressure-to-sound lag to vary](../inspiration/luthier2-lag-curve.md) · `luthier2_lag_curve`
- [ ] [MOVE12 MOVE26 — Recover between repeated strokes](../inspiration/luthier2-recovery.md) · `luthier2_recovery`
- [ ] [XA21 — Explain a noisy onset](../inspiration/luthier2-residual.md) · `luthier2_residual`
- [ ] [RE09 — Forecast hiss on new attacks](../inspiration/luthier2-hiss.md) · `luthier2_hiss`
- [ ] [MOVE22 XK12 P38a — Play several mallets without impossible hand motion](../inspiration/luthier2-grip.md) · `luthier2_grip`
- [ ] [XS06 XS07 XS10 — Explain why a partial disappears](../inspiration/luthier2-polarization.md) · `luthier2_polarization`
- [ ] [XA22 — Forecast a clean onset before adding hiss](../inspiration/luthier2-dry-onset.md) · `luthier2_dry_onset`
- [ ] [RE12 — Avoid fitting the noise seed](../inspiration/luthier2-dry-onset.md) · `luthier2_seed_clock`
- [ ] [RE13 — Check whether an onset result repeats](../inspiration/luthier2-dry-onset.md) · `luthier2_dry_replication`
- [ ] [REF13 and REF15 — Establish the identity of a reference](../inspiration/luthier2-archive.md) · `luthier2_reference_audit`
- [ ] [XA23 — Observe turbulence before onset](../inspiration/luthier2-turbulence.md) · `luthier2_turbulence`
- [ ] [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`
- [ ] [RE14 RE15 — Predict onset from early air motion](../inspiration/luthier2-jet-forecast.md) · `luthier2_jet_forecast`
- [ ] [CORE08 CORE09 — Preview a construction edit quickly](../inspiration/luthier2-playback-budget.md) · `luthier2_playback_budget`
- [ ] [RE18 RE19 — Use jet phase to forecast an attack](../inspiration/luthier2-jet-phase.md) · `luthier2_jet_phase`
- [ ] [RE08 — Check energy at a finer clock](../inspiration/luthier2-keyboard.md#replay) · `luthier2_keyboard_study_refine`
- [ ] [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`
- [ ] [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`
