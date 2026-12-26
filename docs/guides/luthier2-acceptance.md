# Luthier2 acceptance stories

Generated from [authored stages](../../tests/fixtures/acceptance). Run `PYTHONPATH=src:tests python -m acceptance sync` to regenerate.

138 executable stages cover specific behaviors from 101 of 101 [historical entries](../requirements/stories/luthier2-experiments.md). Passing a stage establishes only its stated claim. Historical verdicts remain separate.

See the [partial migration checklist](luthier2-partial-migrations.md) for remaining checks within represented entries.

Run `PYTHONPATH=src:tests python -m acceptance run` to exercise all stages. Append a stage ID to select one.

## Measure reflection at a sudden bore change

Taloneth · [`taloneth_air_area_step`](../../tests/fixtures/acceptance/air/air_area_step.json) · [WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient](../inspiration/luthier2-trombone.md) · `luthier2_trombone`

### Description

Taloneth is evaluating a virtual wind instrument assembled from sections of tubing. An unexpected echo at a joint could change the pressure a player feels at the mouthpiece. He sends a pressure wave into a narrower, matching or wider section and checks how much passes through and how much returns. A matching joint should send nothing back, and widening the tube should reverse the sign of the returning pulse compared with narrowing it.

### Implementation

BoreSolver.impedance propagates through both cylinders with a matched outlet. Removing the round-trip phase in the lead gives reflected and transmitted pressure for a 1 Pa incident wave.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At 215 and 860 Hz require both complex pressure errors below 1e−10 Pa and absolute power mismatch below 1e−16 W. This isolates the one-sided stationary XA08 junction. It excludes simultaneous opposing waves and slide motion.

**Control** — Independent continuity of pressure and volume flow predicts pressure pairs (0.6, 1.6), (0, 1) and (−0.6, 0.4) at area ratios 0.25, 1 and 4. Equal area must not reflect.

## Reverse a free reed with an open side gap

Taloneth · [`taloneth_air_clearance`](../../tests/fixtures/acceptance/air/air_clearance.json) · [AIR06 — Account for flow around a reed](../inspiration/luthier2-clearance.md) · `luthier2_clearance`

### Description

Taloneth needs to decide whether a virtual reed instrument can estimate a player’s air use from the gap at the tip of the reed alone. Air can also slip around the sides of the flexible blade. At three fixed openings he compares the tip alone with all three gaps together and reverses the pressure. The extra flow should match the contribution of the side gaps in either direction.

### Implementation

ReedSolver.flow evaluates the main opening, a parallel path and the combined area independently at imposed pressure.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check the signed tip and total flow to the nearest nL/s against kinetic pressure balance. Require parallel residual at most 1e−12 m³/s. The supplied areas are inputs. This verifies static flow only and makes no claim for onset or bend.

**Control** — Freeze the tip and side areas from the AIR06 closed-form slit integral at 600 Pa for 25, 50 and 100 µm gaps. Each tip-only magnitude must differ from its full-area reference.

## Locate the effect of inlet compliance

Taloneth · [`taloneth_air_inlet`](../../tests/fixtures/acceptance/air/air_inlet.json) · [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`

### Description

Taloneth is investigating why a virtual wind instrument responds differently after a mouthpiece change. A small pocket of air at the entrance can compress and expand, changing which frequencies the tube favors even when the player keeps the same fingering. He compares the strongest and weakest responses with and without that pocket, repeating the comparison with a small vent open and closed so he can separate the two effects.

### Implementation

BoreSolver.impedance joins five cylinders and four chimney branches. ReedSolver.admittance supplies passive inlet loading with zero blade compliance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check the first two strict peaks and dips from 50.125 through 2399.625 Hz within one bin and the complex impedance at each within 1e−7 relative. This excludes partial vent opening and active oscillation.

**Control** — Frozen WIND04 nodal flow balance solves six pressures simultaneously on a 0.5 Hz grid. Keep the second and fourth holes open and the third closed. Compare zero with 5e−11 m³/Pa on the same cylinder.

## Distinguish a baffled opening from an approximate pipe end

Taloneth · [`taloneth_air_radiation`](../../tests/fixtures/acceptance/air/air_radiation.json) · [WIND08 P58a P62a P75a — Separate a bell load from microphone placement](../inspiration/luthier2-bell-load.md) · `luthier2_bell_load`

### Description

Taloneth needs to know how much length to allow when tuning a virtual pipe. Air just beyond the opening also vibrates, making the pipe behave as if it were longer. He compares an ideal opening, an opening set in a large flat plate and a plain pipe end. Measuring the returning wave tells him whether the plain-end approximation gives the length correction he needs or falls short.

### Implementation

PipeBoundary.reflection supplies the exit load. BoreSolver.impedance propagates through the 430 mm cylinder. Removing the round trip recovers the normalized resistance and reactance scaled by (ka)² and ka respectively.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Apply the WIND08 limit of 0.01 to both scaled coefficients across 96 bins. The plain end meets its approximation but misses the archived end correction. Require passive reflection and scaled inversion error at most 1e−9. No microphone comparison or physical bell fit.

**Control** — The compact piston predicts coefficients 0.5 and 8/(3π). The plain end uses half the resistance and 70 percent of piston reactance. The archived unflanged target of 0.6133 radii is a distinct adverse check.

## Reject a false improvement at zero reactance

Taloneth · [`taloneth_air_release`](../../tests/fixtures/acceptance/air/air_release.json) · [RE10 — Resolve a near-zero load](../inspiration/luthier2-bell-load.md#replay) · `luthier2_bell_load_study_refine`

### Description

Taloneth is checking the measuring tool he uses to judge how the ends of virtual wind instruments affect tuning. A tiny error introduced by the tool could look like a real change at the opening. He starts with an ideal open tube whose end cannot build up pressure, then adds a small known effect from moving air. He checks that the tool reads zero in the first case and detects the change in the second.

### Implementation

PipeBoundary.reflection supplies the exit load. BoreSolver.impedance propagates through the 430 mm cylinder. Removing the round trip recovers the normalized resistance and reactance scaled by (ka)² and ka respectively.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Across 96 bins from 22.5 to 497.5 Hz require RE10 scaled inversion errors at most 1e−9. Without bias require scaled components below 1e−9 and inlet error below 1e−10 relative. This isolates the release null without replaying the original paired report.

**Control** — Compare the ideal response with i tan(kL). Inject an imaginary load of 1e−6 times ka and require a detectable failure of the analytical zero.

## Check a valve at both fully seated positions

Taloneth · [`taloneth_air_routes`](../../tests/fixtures/acceptance/air/air_routes.json) · [AIR04 — Follow a valve through a transition](../inspiration/luthier2-valve.md) · `luthier2_valve`

### Description

Taloneth is checking a virtual instrument whose valve sends air along a short route or through a longer slide. If the joins between sections add an unintended echo, he could blame a tuning error on the length of the slide. He selects each route fully and compares the strength and timing of the returning pressure wave with those of a single straight tube of the same length. Each pair should agree.

### Implementation

BoreSolver.impedance traverses three cylinders in order. Their common 6 mm radius removes any area mismatch at the joins.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require relative complex L2 error at most 1e−9 and normalized peak magnitude above 8 on the AIR04 grid from 20.25 through 999.75 Hz. This checks endpoint controls only. The original strict peak-bin refutation and intermediate opening questions remain separate.

**Control** — A wave making a single round trip with foot reflection −0.8 predicts normalized inlet impedance at every sampled frequency. The two path lengths impose distinct phases.

## Detect leakage at the reed stop

Taloneth · [`taloneth_air_stop`](../../tests/fixtures/acceptance/air/air_stop.json) · [P71b, P74b, RE02 — Resolve progressive reed contact](../inspiration/luthier2-reed-resolution.md) · `luthier2_reed_resolution`

### Description

Taloneth wants to know why air can still pass through a virtual mouthpiece when a player blows hard enough to press the reed shut. To separate a leaking seal from a reed that never closes, he holds the blade firmly against its stop and tests two pressures. A complete seal should block all flow. Adding a small passage around the blade should restore only the flow that fits through that passage.

### Implementation

ReedSolver.flow evaluates the main opening, a parallel path and the combined area independently at imposed pressure.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At 1.15 and 1.30 times 3000 Pa require zero sealed flow and the predicted bypass flow to the nearest nL/s. Require parallel flow residual at most 1e−12 m³/s. This isolates the P74b stop condition and leaves moving contact and harmonics open.

**Control** — Compare the sealed path with a bypass of 1.5 percent of a 1 mm² resting aperture. Use the independent kinetic pressure balance at 1.2 kg/m³.

## Distinguish trapped air from blade motion

Taloneth · [`taloneth_air_storage`](../../tests/fixtures/acceptance/air/air_storage.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth is deciding whether a virtual reed instrument can use a small pocket of air in place of a moving blade. Both yield to steady pressure, but the blade can vibrate strongly near its own natural frequency. He measures how much air moves and when it moves as pressure oscillates, testing the pocket and blade separately and together. Where the responses diverge, the simpler substitute would misrepresent the mouthpiece.

### Implementation

ReedSolver.admittance adds the cone and blade responses. Each frequency also runs with the blade replaced by its equivalent static volume.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require complex error within 1e−10 on all 16 rows. With blade motion, static error must exceed 0.01 and separation must exceed unity at 900 Hz. This measures admittance only.

**Control** — The P74a reference solves displacement and velocity simultaneously at unit pressure. Normalize by angular frequency times the air compliance of 0.4 cm³. A rigid blade must agree with the static control.

## Distinguish a register vent from a flared bore

Taloneth · [`taloneth_air_vent`](../../tests/fixtures/acceptance/air/air_vent.json) · [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`

### Description

Taloneth is evaluating a virtual woodwind whose small register vent helps a player reach higher notes without changing the main fingering. He needs to know which resonances the vent changes before attributing a difference to the player’s breath. He opens and closes it on a straight tube and on a widening tube of the same length, comparing the first two peaks and dips in each pressure response with independent predictions.

### Implementation

BoreSolver.impedance joins five cylinders and four chimney branches. ReedSolver.admittance supplies passive inlet loading with zero blade compliance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check the first two strict peaks and dips from 50.125 through 2399.625 Hz within one bin and the complex impedance at each within 1e−7 relative. This excludes partial vent opening and active oscillation.

**Control** — Frozen WIND04 nodal flow balance solves six pressures simultaneously on a 0.5 Hz grid. Keep the second and fourth holes open and the third closed.

## Catch a threshold change caused by air noise

Taloneth · [`taloneth_air_interference`](../../tests/fixtures/acceptance/attack/air_interference.json) · [XA21 — Explain a noisy onset](../inspiration/luthier2-residual.md) · `luthier2_residual`

### Description

Taloneth is evaluating how a virtual flute detects the beginning of a note. A little breath noise can push a weak sound over the detection threshold or partly cancel it, so adding the two sound levels separately could mark the wrong start. He mixes weak air movement with noise that reinforces it, opposes it or has no consistent relationship to it. He checks when measuring the actual mixture changes the decision that a note has begun.

### Implementation

JetQuadrature.measure returns RMS for the dry velocity, added noise and their sum over 48 frames. Construct synthetic velocity pairs by mixing two orthogonal unit-RMS vectors at 48 kHz.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Verify every mean square and signed contribution to the nearest 1e−6 m²/s² with the threshold at 10000 such units. Require recombination error below 1e−10 m²/s². This isolates XA21 interference on synthetic velocities. External flute output and timing shifts are outside this check.

**Control** — The signed contribution is twice the mean sample product. At correlation +0.5 the sum of separate powers misses a crossing. At −0.5 the same shortcut predicts a crossing that disappears. Orthogonal streams remove the discrepancy.

## Distinguish short bursts of air with the same nominal strength

Taloneth · [`taloneth_early_turbulence`](../../tests/fixtures/acceptance/attack/early_turbulence.json) · [XA23 — Observe turbulence before onset](../inspiration/luthier2-turbulence.md) · `luthier2_turbulence`

### Description

Taloneth wants to predict when a flute note will start using only the air movement available before the note sounds. If a measurement smooths away differences between breaths, a prediction could look just as convincing with the wrong take. He measures the strength of six successive milliseconds of simulated air noise and compares each reading with the original take, another take and an average. He needs the readings to distinguish individual breaths before trusting them in a forecast.

### Implementation

JetQuadrature.measure sees six disjoint 48-frame windows from each synthetic unit-scale Gaussian velocity trace at 48 kHz. Repeat with complete windows and fragmented input. No later samples are generated.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require 288 frames per trace and maximum RMS error below 1e−10 m/s. Every shifted take must miss by over 1e−6 m/s on at least one window. Summed maximum errors must beat the seed average. This covers the XA23 RMS descriptor on synthetic inputs only. Signed means and Pajupilli onset brackets remain unverified here.

**Control** — Compare all six RMS values with direct integration of the inputs. Rotate the seed assignments by one and separately average the measured descriptors across seeds.

## Retain the sign of a weak jet component in noise

Taloneth · [`taloneth_jet_features`](../../tests/fixtures/acceptance/attack/jet_features.json) · [RE18 RE19 — Use jet phase to forecast an attack](../inspiration/luthier2-jet-phase.md) · `luthier2_jet_phase`

### Description

Taloneth is choosing what to measure in the first moments of a flute player's breath. Air moving toward the flute's edge and air moving away can be equally strong but have opposite effects on the next vibration. He reverses a short, simulated sample of noisy air velocity by changing its sign. He measures the air motion against two waves a quarter of a cycle apart. Both readings should reverse sign while the overall strength stays the same. He needs that distinction before using these readings to predict when a flute note will start.

### Implementation

JetQuadrature.measure fits 1310 Hz over a 288-frame prefix of synthetic Gaussian velocity at 48 kHz. Measure the coefficient vector length and both signed components divided by RMS.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require 288 measured frames, amplitude and RMS errors below 1e−10 m/s and normalized signed component errors below 1e−10. This tests the RE18 and RE19 feature inputs. The external timing forecasts and pooled verdicts remain unchanged.

**Control** — Solve the two-column least squares problem independently by matrix factorization. A projection assuming whole cycles must miss a coefficient by over 1e−4 m/s on each fractional-cycle trace.

## Locate the reed pressure where growth begins

Taloneth · [`taloneth_reed_threshold`](../../tests/fixtures/acceptance/attack/reed_threshold.json) · [WIND02 — Recognize a failed attack](../inspiration/luthier2-onset.md) · `luthier2_onset`

### Description

Taloneth is checking why a simulated reed instrument may stay quiet when a player blows softly. A note can build only if the reed supplies enough energy to replace what the tube loses. He raises mouth pressure in small steps and measures how the flow responds to a slight disturbance. The change from a shrinking disturbance to a growing one tells him where to start looking for a playable attack.

### Implementation

ReedSolver.flow samples a linearly closing aperture at the test pressure and ±0.03 Pa. Normalize flow by the open area times the 3000 Pa jet speed. Apply the WIND02 incremental drive of −120 times the dimensionless slope, subtract 40 per second and halve for amplitude growth.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require normalized flow error below 1e−12, slope error below 3e−9 and negative then positive growth across both the 1350–1500 Pa and 1466–1467 Pa brackets. This isolates the inward reed stability boundary. Silence, lip dynamics and register classification remain separate.

**Control** — The normalized Bernoulli curve (1−b)√b with b equal to pressure divided by closure pressure has slope (1−3b)/(2√b). The analytical growth zero is 1466.037 Pa. A fixed aperture misses the sign change.

## Check how a stronger jet compresses a returning pulse

Taloneth · [`taloneth_returned_jet`](../../tests/fixtures/acceptance/attack/returned_jet.json) · [WIND05, P67a/b, RE01 — Estimate the growth time of an attack](../inspiration/luthier2-jet-growth.md) · `luthier2_jet_growth`

### Description

Taloneth is deciding how to represent air returning to the edge of a simulated flute. A strong puff can already be deflected nearly as far as the edge allows, so treating its return like a weak puff may exaggerate the feedback that sustains a note. He compares a direct return with one deflected again at the edge, using weak and strong pulses in both directions. He checks how much of each pulse survives the second pass.

### Implementation

Use JetAperture.transfer at unit scale on the incident pulse and on 45 percent of its response. Divide each return by the signed incident response.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Match signed incident displacement and both normalized gains to the nearest part per million. This tests static deflections only. Jet travel, loop timing and the refuted ramp forecast stay archived.

**Control** — The P67b direct bypass retains 0.45 gain. The archived through gains near 0.44882 and 0.43707 distinguish nonlinear compression from that constant bypass. Reversal must preserve each gain.

## Separate pipe peaks from an imposed whistle pitch

Taloneth · [`taloneth_stopped_series`](../../tests/fixtures/acceptance/attack/stopped_series.json) · [P68a/b — Identify what selects the sounding pitch](../inspiration/luthier2-excitation.md) · `luthier2_excitation`

### Description

Taloneth is investigating why a virtual pipe might play sharp. He needs to distinguish a pipe cut to the wrong length from a source of vibration that drives it above its natural pitch. Before applying that source, he measures which frequencies two pipes closed at one end reinforce most strongly. He compares these peaks with the pitches predicted from pipe length and with a deliberately sharp source, giving him a reference for diagnosing the sounding instrument.

### Implementation

BoreSolver.impedance sweeps a cylinder with a small resistive foot load on a 2.5 Hz grid. Lengths correspond to 40 and 48 one-way frames at 48 kHz and 344 m/s.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require exactly three strict maxima between 2.5 and 1650 Hz at the analytical bins for each lightly loaded pipe. This covers the passive series, excluding driven and randomized excitation.

**Control** — Quarter-wave theory predicts odd multiples of 300 and 250 Hz. The P68a imposed pitches of 315 and 262.5 Hz must both miss the first peak.

## Locate quiet strike positions on a free bar

Taloneth · [`taloneth_bar_nodes`](../../tests/fixtures/acceptance/body/bar_nodes.json) · [MOVE22 XK12 P38a — Play several mallets without impossible hand motion](../inspiration/luthier2-grip.md) · `luthier2_grip`

### Description

Taloneth is evaluating where a player can strike a simulated xylophone bar to bring out a particular overtone. Each way the bar bends has quiet spots where the bar barely moves. If the overtone is missing everywhere, moving the mallet will never restore it. He checks that striking a quiet spot hardly excites that vibration and that moving just one percent of the bar length to either side brings it back.

### Implementation

The first four bending roots from the xylophone compiler feed the runtime shape_weight function at each node, both flanks and their reflections.

[`xylophone_compiler.py`](../../src/submediant/xylophone_compiler.py) · [`xylophone_runtime.py`](../../src/submediant/xylophone_runtime.py)

### Validation

Require squared participation below 1e-8 at all nodes and above 0.0005 on both flanks, with reflection mismatch under 1e-8. This covers the nodal part of MOVE22 only.

**Control** — Freeze the fourteen zeros of the independent centered sine or cosine plus hyperbolic beam solution from MOVE22. Offset strikes by one percent of bar length to expose a uniformly silent response.

## Reverse the drive on a unison bridge

Taloneth · [`taloneth_bridge_reciprocity`](../../tests/fixtures/acceptance/body/bridge_reciprocity.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth is evaluating a model of two strings tuned to the same note. He wants the untouched string to ring because vibration reaches it through the bridge that supports both strings. He applies the same force to each string in turn and checks that its partner responds equally in both directions. Disconnecting the strings should stop the transfer, giving him a way to spot a false response.

### Implementation

BridgeSolver.compile samples two string coordinates linked to three body coordinates. The transition and drive matrices give port velocities under unit force in either direction.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

For the exploratory reciprocity probe require cross mobility above 0.001 m/s/N with springs and below 1e-12 without. Require reciprocity within 1e-10 m/s/N and pole error under 1e-7 Hz. The other exploratory probes remain separate.

**Control** — Set both springs to zero to isolate the strings. Compare sampled frequencies to the continuous generator independently of the port measurements.

## Check what an independent plate mode can excite

Taloneth · [`taloneth_plate_transfer`](../../tests/fixtures/acceptance/body/plate_transfer.json) · [HIT09 — Distinguish delayed modal transfer from numerical drift](../inspiration/luthier2-crash.md) · `luthier2_crash`

### Description

Taloneth is trying to explain why a reference simulation of a struck plate develops a bright sound after the initial hit. He needs to know whether a model in which each vibration fades independently can explain that delayed rise. He starts only the lowest vibration at two different speeds and looks for energy in the highest one. He starts the highest one directly as a check that he could detect it.

### Implementation

BridgeSolver.compile advances three independent unit-mass coordinates using the angular frequencies and damping from HIT09. MechanicalSystem.energy tracks release for 150 ms and the third coordinate gives the upper energy fraction.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require initial error under 1e-12, no relative gain above 1e-10 per step and final fraction within 0.002 of the envelope. Direct excitation must exceed 99% upper energy. Both low releases must stay below 1e-12, exposing the linear baseline’s inability to explain the NESS rise. This excludes nonlinear transfer.

**Control** — Seed the third mode directly to show that the upper channel responds. Compare remaining energy with the exponential loss envelope and initial energy with half the squared speed.

## Compare upper modes at two mallet positions

Taloneth · [`taloneth_pulse_color`](../../tests/fixtures/acceptance/body/pulse_color.json) · [HIT02 — Change the hardness of a mallet](../inspiration/luthier2-mallet.md) · `luthier2_mallet`

### Description

Taloneth is evaluating a struck bar whose tone seems too bright. Before changing the simulated mallet, he wants to know how much of that brightness could come from where the player hits. He keeps the shape and strength of the blow the same, moves the strike toward the middle of the bar and checks whether the higher tones weaken relative to the main note.

### Implementation

Sample contact_pulse at the first four bending frequencies of a 440 Hz bar. Multiply squared spectral magnitudes by runtime shape_weight and compare the summed upper energy to the first mode at equal modal mass.

[`struck_bar_response.py`](../../src/submediant/struck_bar_response.py) · [`xylophone_compiler.py`](../../src/submediant/xylophone_compiler.py) · [`xylophone_runtime.py`](../../src/submediant/xylophone_runtime.py)

### Validation

Require 12 ms support, unit impulse within 1e-12 and spectral error below 0.001 dB. Upper energy must exceed −3 dB at 0.32 and fall below −9 dB at 0.44. This tests the fixed-pulse baseline only. Kernel support gives no contact duration.

**Control** — Use the infinite geometric series for an untapered discrete exponential as a spectral reference. Compare held-out HIT02 positions 0.32 and 0.44 at the archived 1 ms fitted pulse.

## Spot misleading changes in panel pitch order

Taloneth · [`taloneth_rib_crossings`](../../tests/fixtures/acceptance/body/rib_crossings.json) · [BODY01 — Follow the same vibration mode after an edit](../inspiration/luthier2-tracking.md) · `luthier2_tracking`

### Description

Taloneth is evaluating how a reinforcing strip changes the way a soundboard vibrates. Two vibration patterns can trade places in pitch as the strip gets wider. If he follows pitch order alone, he could credit the strip with a change that belongs to a different pattern. He widens the strip a millimetre at a time and checks how often the shape of the vibration disagrees with its place in pitch order.

### Implementation

FiniteWidthBridge assembles an unloaded panel at each width. BridgeSolver.basis exposes seven modes in frequency order. The two even longitudinal coordinates distinguish reflection sectors. Each identity combines sector and rank within that sector.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_panel.py`](../../src/submediant/luthier_panel.py)

### Validation

Match 76 and 79 mislabeled slots out of 420 at the two stations, with under 1e-10 of squared shape in the opposite sector. This checks symmetric crossings only and excludes automatic tracking of avoided crossings.

**Control** — Compare each slot with its identity at 1 mm. BODY01 independently solved the two symmetry blocks to count errors from frequency sorting.

## Follow a split bar resonance as a tube is tuned

Taloneth · [`taloneth_tube_loading`](../../tests/fixtures/acceptance/body/tube_loading.json) · [HIT06 — Hear a tube feed energy back into the bar](../inspiration/luthier2-resonator.md) · `luthier2_resonator`

### Description

Taloneth is evaluating a model of a struck bar with a tuned tube beneath it. He wants to know whether the air in the tube can push back on the bar, because that would change how he tunes the pair. He moves the tube’s tuning through the bar’s pitch and checks where the bar responds most strongly and how fast it settles. He disconnects the tube to see whether the two peaks return to one.

### Implementation

MechanicalSystem.mobility measures the driving point on a 0.125 Hz grid. BridgeSolver.compile gives the two amplitude decay rates from the sampled poles in ascending frequency order.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require the exact peak count and bins, decay errors below 0.001 per second and relative complex error under 1e-9 for five tunings and the disconnected bar. These are synthetic impedances.

**Control** — Eliminate the tube coordinate analytically for complex mobility. Use the HIT06 sampled peaks and rounded quartic decay rates as independent targets. Disconnect the tube to restore the single 440 Hz peak.

## Predict how two cavity resonances move

Taloneth · [`taloneth_vent_length`](../../tests/fixtures/acceptance/body/vent_length.json) · [BODY02 — Tune a cavity by changing neck length](../inspiration/luthier2-aperture.md) · `luthier2_aperture`

### Description

Taloneth is evaluating how to tune a hollow instrument by changing the length of its air vent. Air moving through the vent can drive the flexible front plate, so a prediction that assumes rigid walls may miss a second pitch that also shifts. He doubles the vent length at two opening sizes and compares the strongest vibration frequencies with the plate fixed and free to move.

### Implementation

FiniteWidthBridge supplies the plug mass and cavity stiffness. Scale the first panel mode to the equivalent swept area for a two-coordinate MechanicalSystem. BridgeSolver.compile gives the sampled poles for a moving plate and air plug, the isolated plug and the isolated plate.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_panel.py`](../../src/submediant/luthier_panel.py)

### Validation

Require both coupled roots and the rigid-wall resonance within 0.01 Hz and the solid within 1e-7 Hz. This undamped lumped model excludes radiation and end correction.

**Control** — Compare with the rounded BODY02 determinant roots. The fixed short neck would miss the lower root by over 30 Hz for each doubled length. Removing cavity pressure leaves the solid at 260 Hz.

## Locate slip between samples on a cold surface

Taloneth · [`taloneth_cold_crossing`](../../tests/fixtures/acceptance/bow/cold_crossing.json) · [CORE04 — Separate frictional heating from torsion](../inspiration/luthier2-cold.md) · `luthier2_cold`

### Description

Taloneth is evaluating whether a string twisting under a virtual bow changes the instant the hair starts to slip after a reversal. Two slips can fall between the same pair of recorded samples, making a real timing difference easy to miss. He keeps the contact cold, reverses at two speeds and estimates when the pulling force reaches the grip limit between samples. He compares the timing with and without twist.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Interpolate the uncapped force against the 1 N cooling friction limit at 0.09 and 0.14 m/s. Require error within 0.01 frame and zero-admittance change within 1e−8 frame. S01 remains inconclusive at whole-frame resolution.

**Control** — CORE04 at dec7828 supplied the continuous crossing at frozen zero-admittance heat for both settings. Use the implicit path as a negative control with twist and require unchanged timing without twist.

## Distribute a shared load over two strings

Taloneth · [`taloneth_double_stop`](../../tests/fixtures/acceptance/bow/double_stop.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth is checking whether a virtual bow can play two strings together without pressing on a string it has yet to reach. He needs that distinction to assess how a player can bring a second note into a sustained stroke. He rests the bow on both strings, then tilts it to leave a quarter millimetre gap over one. As he increases pressure, he checks when the second string starts sharing the force and how much each carries.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

At 0, 0.15, 0.45, 1 and 2 N require the correct contact mask above 1e−9 N, nonnegative forces, maximum force error at most 1e−9 N and imbalance at most 1e−11 N. Static supports only.

**Control** — RB01 at dec7828 enumerates contacting subsets and solves for head travel and local deflections independently. Compare the rigid allocation and include zero load.

## Preserve the full load on a single string

Taloneth · [`taloneth_single_string`](../../tests/fixtures/acceptance/bow/single_string.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth is considering a more flexible model of bow hair for passages that span several strings. Before using it, he needs to know that it preserves the player's control of pressure on a single string. He compares rigid and flexible bows resting on one string, raises the applied force from zero and checks that the string carries the full load in both cases.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

Extend RB01 to one support at 0, 0.15, 0.45, 1 and 2 N. Require the correct contact mask above 1e−9 N, force error within 1e−9 N and total imbalance within 1e−11 N. This checks static force only.

**Control** — With exactly one support, the vertical balance fixes the force independently of the compliance law. Check both rigid and flexible paths, including an unloaded bow.

## Lift the highest of three strings

Taloneth · [`taloneth_tilted_ribbon`](../../tests/fixtures/acceptance/bow/tilted_ribbon.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth is evaluating how a virtual musician can build a three-note chord by pressing a tilted bow into the strings. The bow hair initially touches only one string, and a model that distributes pressure across all three immediately would erase the player's control over when the other strings join. He increases the load in four steps and checks which strings carry force and how the bow shares it at each step.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

At 0, 0.15, 0.45, 1 and 2 N require the correct contact mask above 1e−9 N, nonnegative forces, maximum force error at most 1e−9 N and imbalance at most 1e−11 N. Static supports only.

**Control** — RB01 at dec7828 enumerates contacting subsets and solves for head travel and local deflections independently. Compare the rigid allocation and include zero load.

## Keep a four-string contact in balance

Taloneth · [`taloneth_uneven_ribbon`](../../tests/fixtures/acceptance/bow/uneven_ribbon.json) · [RB01 — Share bow load during a double stop](../inspiration/luthier2-experiments.md) · `luthier2_ribbon`

### Description

Taloneth is assessing a virtual bow laid across four strings at uneven heights. He wants to know whether a player can leave one string untouched while pressing its neighbours, since assigning pressure to that string could add an unwanted note. He gradually increases the load and compares how rigid and flexible bow hair distribute it, checking whether the widest gap remains open.

### Implementation

BowSessions resolves RibbonLoad and FlexibleRibbon through separate FamilyEquipmentConfig instances. Compare their ordered support loads under the same imposed force.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

At 0, 0.15, 0.45, 1 and 2 N require the correct contact mask above 1e−9 N, nonnegative forces, maximum force error at most 1e−9 N and imbalance at most 1e−11 N. Static supports only.

**Control** — RB01 at dec7828 enumerates contacting subsets and solves for head travel and local deflections independently. Compare the rigid allocation and include zero load.

## Keep slip timing fixed without heating

Taloneth · [`taloneth_unheated_reversal`](../../tests/fixtures/acceptance/bow/unheated_reversal.json) · [S01/S02 — Repeat a stroke after lifting the bow](../inspiration/luthier2-experiments.md) · `luthier2_rosin`

### Description

Taloneth is testing a virtual bow whose grip can change as the contact warms and cools. He needs to rule out leftover stretch from an earlier stroke before attributing a timing change to heat. He disables heating, lifts the bow for two different rests and reverses direction. He checks that lifting releases the pull and stored stretch and that waiting longer leaves the first slip at the same time.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Cover 24 S02 cases. Require the expected frame exactly, zero force and final displacement on lift, normalized cooling error at most 1e−10 and relative drive work change at most 2%. This checks prescribed motion only.

**Control** — The implicit solver must match the frozen S02 baseline at dec7828. The expected slip frame is the ceiling of the continuous force crossing at the archived recovered heat. Include zero torsional admittance.

## Resolve a fractional slip delay at matched residual heat

Taloneth · [`taloneth_warm_crossing`](../../tests/fixtures/acceptance/bow/warm_crossing.json) · [CORE04 — Separate frictional heating from torsion](../inspiration/luthier2-cold.md) · `luthier2_cold`

### Description

Taloneth is evaluating how a warm bowed string starts moving after the player reverses direction. Both cooling and string twist can shift the instant the bow loses its grip. To separate those effects, he uses the same remaining heat for each pair of strokes and estimates when the pulling force reaches the grip limit between recorded samples. He compares the timing with and without twist at two speeds.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Interpolate the uncapped force against the 1 N cooling friction limit at 0.09 and 0.14 m/s. Require error within 0.01 frame and zero-admittance change within 1e−8 frame. S01 remains inconclusive at whole-frame resolution.

**Control** — CORE04 at dec7828 supplied the continuous crossing at frozen zero-admittance heat for both settings. Use the implicit path as a negative control with twist and require unchanged timing without twist.

## Delay slip after a cooling interval

Taloneth · [`taloneth_warm_reversal`](../../tests/fixtures/acceptance/bow/warm_reversal.json) · [S01/S02 — Repeat a stroke after lifting the bow](../inspiration/luthier2-experiments.md) · `luthier2_rosin`

### Description

Taloneth is testing whether a virtual bowed string responds differently to a brief lift and a longer pause between strokes. The contact warms as the bow moves, and cooling during a pause can change how long the hair grips on the return stroke. He warms the contact, lifts for 10 or 480 milliseconds and reverses at six speeds. He checks whether the longer pause delays slipping even when the string can twist.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin through independent FamilyEquipmentConfig instances. Both advance fresh surface states at 24 kHz.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Cover 24 S02 cases. Require the expected frame exactly, zero force and final displacement on lift, normalized cooling error at most 1e−10 and relative drive work change at most 2%. This checks prescribed motion only.

**Control** — The implicit solver must match the frozen S02 baseline at dec7828. The expected slip frame is the ceiling of the continuous force crossing at the archived recovered heat. Include zero torsional admittance.

## Distinguish a broad strike from a point impulse

Taloneth · [`taloneth_drum_patch`](../../tests/fixtures/acceptance/contact/drum_patch.json) · [HIT03 — Vary the footprint of a strike](../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike) · `luthier2_head`

### Description

Taloneth is evaluating whether a virtual drum can distinguish a broad mallet from a pointed stick. Both can deliver the same total push, yet a wide tip spreads it across parts of the head that may move in opposite directions. He varies the size and location of the strike and checks which vibration patterns weaken or reverse direction. This tells him whether the model preserves the differences a drummer expects when choosing a mallet.

### Implementation

MembraneProjection returns mass-normalized sine and cosine weights for a fixed unit disk. Use two radial roots per angular order from zero through three, at 0, 0.7 and 1.4 radians.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require absolute signed errors at most 1e−8, pair energy fraction errors at most 0.01 and rotation drift at most 1e−12. At center require angular energy below 1e−6 of axisymmetric energy. This checks HIT03 projection only, outside the kit renderer.

**Control** — Integrate the normalized modes over the patch with 32 radial and 64 angular samples. The point limit catches a spurious attenuation. Off-axis signed weights expose reversed orientation even when energy agrees.

## Keep surface marks fixed through a reversal

Taloneth · [`taloneth_surface_marks`](../../tests/fixtures/acceptance/contact/surface_marks.json) · [BODY03 — Tie surface defects to distance](../inspiration/luthier2-defect.md) · `luthier2_defect`

### Description

Taloneth is checking a virtual record player for clicks that continue after the record stops. A scratch belongs to the moving surface, so a click on a fixed timer would give away the simulation when a DJ changes speed or scratches backwards. He keeps the stylus down while speeding up, stopping and reversing the surface. He checks that each mark triggers only when it passes the stylus, including on the return trip.

### Implementation

SurfaceTravel.crossings returns marks in travel order for each span of constant speed. The probe maps the signed distances to the first frame reaching each mark at 24 kHz.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require exact frame, coordinate in micrometres and direction for each crossing across all listed partitions. Count arrival and exclude departure. Continuous contact retains the final reverse mark that the archived pressure gate suppresses. This excludes switch and stylus dynamics.

**Control** — The regular marks are 1200 micrometres apart. Their intervals halve from 1200 to 600 frames at double speed. A separate six-micrometre stride crosses two marks in one frame and returns through zero.

## Catch a replaced recording before measurement

Fangore · [`fangore_capture_identity`](../../tests/fixtures/acceptance/corpus/capture_identity.json) · [REF13 and REF15 — Establish the identity of a reference](../inspiration/luthier2-archive.md) · `luthier2_reference_audit`

### Description

Fangore maintains the recordings used to judge changes to virtual instruments. If a file is replaced under the same name, two measurements can appear to show an improvement when the reference itself changed. He saves a fingerprint of the original recording, reads it back, changes one sample and also tries a recording made at the wrong rate. He checks that only the correctly prepared original can enter this comparison.

### Implementation

CorpusReader.read opens a temporary PCM16 WAV against a CorpusEntry pinned to the original file bytes. Each capture has five samples.

[`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require exact read-only PCM values scaled by 1/32768 at 24 kHz. Require the specific digest and format rejections for the altered and wrong-rate files. This tests synthetic member identity only. Private archive contents and piano tables remain unverified.

**Control** — Change one low bit at fixed length and rate. Separately pin a 48 kHz file correctly to distinguish a preparation failure from changed bytes.

## Catch an old recording in a new evaluation split

Fangore · [`fangore_reference_split`](../../tests/fixtures/acceptance/corpus/reference_split.json) · [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`

### Description

Fangore needs to know whether an instrument model works on recordings it has never been tuned against. Renaming a familiar recording could make it appear to be a fresh test and inflate confidence in the model. He gives the same audio two names and tries assigning the copy to evaluation or setting it aside for a later test. He checks that the duplicate is caught across groups and that a genuinely changed file retains its history of prior use.

### Implementation

ModelingCorpus checks the roles attached to complete WAV byte digests and round-trips accepted manifests through JSON. CorpusReader also attempts to open a reserved WAV.

[`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Reject both cross-role duplicates and the reserved read with the specified errors. Preserve every field on accepted entries. These synthetic checks cannot establish the freshness of historical splits or detect every processed derivative.

**Control** — Allow a renamed duplicate inside training. Reversing the samples preserves the amplitude histogram but changes the digest. Its declared prior exposure must survive.

## Check whether smoothing the pressure rise helps a flute entrance

Taloneth · [`taloneth_dry_attack`](../../tests/fixtures/acceptance/dry/dry_attack.json) · [XA22 — Forecast a clean onset before adding hiss](../inspiration/luthier2-dry-onset.md) · `luthier2_dry_onset`

### Description

Taloneth wants to tell a flutist when to start blowing so the note lands on the beat. Small, random differences in the first puffs of air can make a prediction follow the quirks of the practice takes. He tries a smooth trend for the time it takes pressure to rise and the delay until the note sounds. With the extra breath hiss turned off, he compares the predicted starts with new notes blown straight ahead and slightly off center. He needs both positions to work before recommending the simpler rule.

### Implementation

EnergyCrossing locates the first persistent rise in pinned Pajupilli observations at a 6 mm gap. DryTiming fits separate straight lines to median pressure and paired delay at five breath durations with two training seeds. Validate nine other durations and six new seeds per aim.

[`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Check 54 attacks per aim, including separate pressure and lag residuals. Compare median absolute errors to the nearest tenth of a microsecond on a 48 kHz clock. Pin every signed error in capture and threshold order to 0.001 frame against the archived solver at dec7828. At 10% strength require over two frames of improvement over direct interpolation, lower error than the earlier pressure forecast and at most 2 ms error. Pool the 5% and 20% readings and allow at most two frames of regression. Preserve the XA22 refutation. At 100 micrometres the gain is only 1.36 frames and the earlier pressure forecast wins.

**Control** — WindEnvelope interpolates sound alone and separately interpolates pressure and paired lag. The diagnostic replaces predicted pressure with its measured value only after forecasting. Better diagnostic timing cannot qualify the predictor.

## Check a flute entrance rule on a larger set of breaths

Taloneth · [`taloneth_dry_replication`](../../tests/fixtures/acceptance/dry/dry_replication.json) · [RE13 — Check whether an onset result repeats](../inspiration/luthier2-dry-onset.md) · `luthier2_dry_replication`

### Description

Taloneth needs to know whether a player can rely on the predicted delay between blowing and hearing a flute note. A smooth timing rule worked better for some practice breaths than for others. He keeps the rule unchanged and tests it on a larger group of new simulated notes with the added hiss switched off. He also checks all the notes together, keeping both ways of aiming the breath separate. A good average cannot justify using the rule if it consistently misses new entrances.

### Implementation

Use the same five calibration ramps, two seeds and 6 mm edge in every DryTiming fit. Read 48 kHz Pajupilli data through EnergyCrossing. Score the two earlier sets separately, then 24 fresh seeds at seven new ramps, then the union. Never center or refit on the evaluation sets.

[`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Check 54, 80, 168 and 302 attacks per aim with separate pressure and lag residuals. Compare median absolute errors to the nearest tenth of a microsecond on a 48 kHz clock. Pin every signed error in capture and threshold order to 0.001 frame against the archived solver at dec7828. At 10% strength require over two frames of improvement over direct interpolation, lower error than the earlier pressure forecast and at most 2 ms error. Pool the 5% and 20% readings and allow at most two frames of regression. Preserve the RE13 refutation. Both new and pooled samples miss the primary improvement at both aims despite passing the secondary guard.

**Control** — Keep the sound-only interpolation and the separate curved pressure and lag forecasts from WindEnvelope. The measured pressure substitution is diagnostic only. Both new and pooled comparisons must pass at both aims. The new set changes both turbulence and ramp duration.

## Test a timing correction on unfamiliar breaths

Taloneth · [`taloneth_seed_balance`](../../tests/fixtures/acceptance/dry/seed_balance.json) · [RE12 — Avoid fitting the noise seed](../inspiration/luthier2-dry-onset.md) · `luthier2_seed_clock`

### Description

Taloneth is checking a virtual flute whose notes were predicted too early on several practice takes. A fixed offset might help a player place the next entrance, but one pattern of air turbulence could dominate the correction if it was tried more often. He gives each pattern equal weight and tries the correction on new breaths with the extra hiss disabled. He compares two ways of aiming at the edge and checks whether a simpler forecast benefits just as much from the same training.

### Implementation

EnergyCrossing supplies paired pressure and sound times from Pajupilli at a 6 mm gap. DryTiming.offset takes the median signed correction across ramps within each seed and then across twelve development seeds. Validate ten unseen durations and eight new seeds per aim.

[`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Check 80 attacks per aim and both primary shifts to 0.001 frame. Compare median absolute errors to the nearest tenth of a microsecond on a 48 kHz clock. Pin every signed error in capture and threshold order to 0.001 frame against the archived solver at dec7828. At 10% strength require over two frames of improvement over direct interpolation, lower error than the earlier pressure forecast and at most 2 ms error. Pool the 5% and 20% readings and allow at most two frames of regression. Apply the same improvement and regression limits against centered sound. Preserve RE12 failure. Centering worsens the straight-line prediction at both aims and loses to centered sound off center.

**Control** — Apply the same centering procedure independently to the sound-only WindEnvelope interpolation. Retain both original forecasts and the earlier pressure and lag interpolation. Forecasts receive only the commanded ramp after calibration.

## Test a pressure forecast on unfamiliar flute breaths

Taloneth · [`taloneth_breath_curve`](../../tests/fixtures/acceptance/envelope/taloneth_breath_curve.json) · [RE05 — Predict onset on an unseen breath ramp](../inspiration/luthier2-curvature.md) · `luthier2_curvature`

### Description

Taloneth is evaluating whether a flute player needs extra pressure measurements to plan a reliable entrance. A simpler method could predict the start of a note from the sound of previous breaths alone. Using a simulated flute, he trains both methods on the same five breath speeds and compares them on new, unevenly disturbed breaths. He checks which distance from the blowing edge makes the note sound first, since getting that order wrong could make a player adjust in the wrong direction.

### Implementation

WindEnvelope.curved interpolates the early pressure crossing and growth separately, adding the median delay to audible onset. Use five RE04 training ramps at seed 17. Score 18 new paired Pajupilli RE05 attacks per hiss and aim setting at 6 and 10 mm. JetAperture checks nominal aim.

[`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Reproduce the refutation. Match published median absolute errors to the nearest microsecond from 1 ms bins. The candidate misses the 2 ms near, 1 ms far and 2 ms lead limits in every group. It reverses six of 18 orders while output timing reverses none. Require no ties or half-octave misses at 1310 Hz. This checks historical scalar observations, excluding new simulator captures and human trials. Require finite forecasts and match every signed prediction minus onset in seed then ramp order at both edges, rounded to microseconds against the archived dec7828 predictor.

**Control** — Compare against WindEnvelope.curve on sound onset alone with the same five ramps, and WindEnvelope.linear using the two endpoint pressure rises. Check signed lead against paired recorded times. Only the commanded ramp enters prediction after calibration.

## Check whether a flute timing improvement holds at both blowing distances

Taloneth · [`taloneth_pressure_growth`](../../tests/fixtures/acceptance/envelope/taloneth_pressure_growth.json) · [RE04 — Use early pressure to forecast onset](../inspiration/luthier2-envelope.md) · `luthier2_envelope`

### Description

Taloneth is helping a flutist judge how early to start blowing so a note lands on the beat. A shorter gap between the lips and the flute’s edge can change when the air starts to vibrate. He uses the pressure rise from two practice breaths to predict when a note will sound for other breaths in a flute simulation. He checks each gap separately because a better average could hide a worse prediction for the way the player holds the flute.

### Implementation

WindEnvelope.linear interpolates pressure crossings from seed 17 at 8 and 60 ms. Compare 6 and 10 mm edges against pinned Pajupilli RE04 observations at 48 kHz and 500 Pa. JetAperture checks nominal aim. Each pair shares a ramp and seed.

[`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Match published median absolute errors rounded to microseconds from 1 ms bins. Each hiss and aim group must gain over 1 ms overall, with six correct orders and no ties or half-octave misses at the fixed 1310 Hz reference. Retain the 83 µs regression at 6 mm and 6732 µs improvement at 10 mm. This replays timing from archived observations without rerunning the simulator or excitation prerequisites. Require finite forecasts and match every signed prediction minus onset in seed then ramp order at both edges, rounded to microseconds against the archived dec7828 predictor.

**Control** — WindEnvelope.integrated and JetTransit replay the RE01 proxy at convection fraction 0.175. Its AIR02 calibration is a 20 ms ramp, 8 mm gap, speed 16.72064526 m/s and onset at 24 ms. Neither predictor receives held pressure or sound onset.

## Keep the sign and scale of a bar pickup

Taloneth · [`taloneth_bar_export`](../../tests/fixtures/acceptance/export/taloneth_bar_export.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth is testing whether a saved model of a struck bar preserves the way its pickup turns vibration into an electrical signal. Losing the signal direction could cause cancellation when several pickups are mixed. He saves a bar with one vibration at 440 hertz, halves the pickup strength and then reverses its direction at full strength. After reloading each version he checks that the waveform halves or flips as intended, even when playback divides it into short blocks.

### Implementation

InstrumentCandidate JSON round trips feed fresh CandidateFactory components. Render MIDI 69 at velocity 0.3 for 480 frames and observe 5000 frames in one call and in 509- and 1021-frame blocks.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`struck_bar_response.py`](../../src/submediant/struck_bar_response.py) · [`sonic_model.py`](../../src/submediant/sonic_model.py)

### Validation

Require finite nonzero streams, peak change above 1e-8 and changed PCM16 for edits, partition error at most 1e-12 and identical rounded PCM16. Bound the scale error by 1e-12. This checks signed effective weight, without identifying physical mass.

**Control** — The unchanged pair and a fresh replay of the first export must match exactly. Linear scaling predicts half and negative unity sample by sample.

## Detect a pluck edit after exporting a guitar

Taloneth · [`taloneth_guitar_export`](../../tests/fixtures/acceptance/export/taloneth_guitar_export.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth is preparing a virtual guitar for another evaluator to replay. Where the player plucks a string changes its tone, so a saved instrument that silently reverts to the original picking point would invalidate their comparison. He saves two versions with the pluck at 20 percent of the vibrating length and one at 32 percent. He reloads each, plays the first string and checks that only the edited version changes the recording, even when played in short blocks.

### Implementation

InstrumentCandidate JSON round trips feed fresh CandidateFactory components. Render MIDI 40 at velocity 0.3 for 480 frames and observe 5000 frames in one call and in 509- and 1021-frame blocks.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require finite nonzero streams, peak change above 1e-8 and changed PCM16 for edits, partition error at most 1e-12 and identical rounded PCM16. This covers the portable XS01 path under the revised replay tolerance. The original strict study and legacy equipment matrix remain archived.

**Control** — The unchanged pair and a fresh replay of the first export must match exactly. A factory that always uses the original position would erase the edited difference.

## Detect a pluck edit after exporting a ukulele

Taloneth · [`taloneth_ukulele_export`](../../tests/fixtures/acceptance/export/taloneth_ukulele_export.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth is preparing a virtual ukulele for another evaluator to replay. Where the player plucks a string changes its tone, so a saved instrument that silently reverts to the original picking point would invalidate their comparison. He saves two versions with the pluck at 20 percent of the vibrating length and one at 32 percent. He reloads each, plays the first string and checks that only the edited version changes the recording, even when played in short blocks.

### Implementation

InstrumentCandidate JSON round trips feed fresh CandidateFactory components. Render MIDI 67 at velocity 0.3 for 480 frames and observe 5000 frames in one call and in 509- and 1021-frame blocks.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`ukulele_profile.py`](../../src/submediant/ukulele_profile.py) · [`performance_spool.py`](../../src/submediant/performance_spool.py)

### Validation

Require finite nonzero streams, peak change above 1e-8 and changed PCM16 for edits, partition error at most 1e-12 and identical rounded PCM16. This covers the portable XS01 path under the revised replay tolerance. The original strict study and legacy equipment matrix remain archived.

**Control** — The unchanged pair and a fresh replay of the first export must match exactly. A factory that always uses the original position would erase the edited difference.

## Track two exports in one ukulele slot

Taloneth · [`taloneth_ukulele_lineage`](../../tests/fixtures/acceptance/export/taloneth_ukulele_lineage.json) · [CORE07 — Know which model reached playback](../inspiration/luthier2-lineage.md) · `luthier2_lineage`

### Description

Taloneth is comparing versions of a virtual ukulele that share the same place in a studio setup. Two versions can sound identical even when their descriptions differ, so he needs a reliable way to trace a recording back to the instrument he asked for. He saves the original twice, changes only the description and then tries a different pluck position. He checks which versions have distinct identities and which changes actually affect playback.

### Implementation

PhysicalModeler.run reads a round-tripped request. CandidateFactory reloads the resulting snapshot into the same equipment slot. Compare independently specified unity-level equipment and portable MIDI 67 outputs over 5000 frames.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py) · [`ukulele_profile.py`](../../src/submediant/ukulele_profile.py) · [`ukulele_equipment.py`](../../src/submediant/ukulele_equipment.py) · [`ukulele_dsp.py`](../../src/submediant/ukulele_dsp.py)

### Validation

Require exact identity comparisons, preserved profiles and identical native and portable samples for each export. This traces CORE07 provenance. The archived selection guard is outside this check.

**Control** — Repeating the original must preserve all identities. A description edit must separate requests and candidates without changing the body profile or samples. A pluck change must separate both.

## Keep a synthesized tone consistent across audio buffers

Taloneth · [`taloneth_partitioned_tone`](../../tests/fixtures/acceptance/feedback/partitioned_tone.json) · [AIR09 — Keep feedback stable across audio blocks](../inspiration/luthier2-feedback.md) · `luthier2_feedback`

### Description

Taloneth is checking whether a musician who changes the size of the audio buffers to reduce playing delay will accidentally change the sound of a synthesizer. One oscillator bends the wave of another and also feeds part of its own recent signal back into itself. If that memory disappears whenever the computer asks for more sound, the balance of frequencies can change. He splits the same tone into large, small and irregular buffers, checks that the waves stay identical and measures how the surrounding frequencies change when he deliberately clears the memory or makes the level jump in steps.

### Implementation

OperatorPair streams a carrier at bin 223 and a modulator at bin 31 over 4096 frames. Its state retains two earlier modulator outputs weighted at 0.25 cycles each. Gain moves between 1/16 and 3/16 over alternating 64-frame ramps, advancing before each sample. Measure rectangular DFT power at offsets ±31 and ±62 relative to carrier power.

[`feedback.py`](../../src/submediant/feedback.py)

### Validation

Require byte-identical state and output paths across all four request patterns, lower mean absolute ratio error than the cleared control and less than 0.001 dB error per pattern against the pinned reference. Match both the direct wave and the uninterrupted feedback recurrence within 1e−10 per sample. Match control, continuous and held ratios to the nearest millionth of a dB from dec7828. This covers one isolated route with local parameters.

**Control** — Compare with the archived Pajupilli algorithm 5 branch from operator 6 to 5 at 066976b. An independent recurrence clears history on each request. With feedback disabled, evaluate both sines directly. Hold gain at each ramp endpoint to isolate the effect of interpolation.

## Choose whether a repeated note restarts its wave

Taloneth · [`taloneth_phase_retrigger`](../../tests/fixtures/acceptance/feedback/phase_retrigger.json) · [AIR09 — Keep feedback stable across audio blocks](../inspiration/luthier2-feedback.md) · `luthier2_feedback`

### Description

Taloneth is helping a keyboard player choose how repeated notes should begin. A synthesizer can restart its wave at the same point on every key press for a consistent attack, or let it keep moving while the player rests. He plays a steady tone, mutes it for two different lengths of time and checks where the wave resumes in each mode. This tells him whether the player can rely on the restart setting when the rhythm changes.

### Implementation

Stream 64 frames from OperatorPair with an isolated carrier advancing 223/4096 cycles per frame. Discard output during the gap. Call retrigger and read the carrier phase and first audible sample.

[`feedback.py`](../../src/submediant/feedback.py)

### Validation

Allow less than 1e−12 cycle of phase error and less than 1e−12 absolute sample error after each gap in both modes. Only the fixed-level unmodulated carrier is tested.

**Control** — Free-running phases follow elapsed frames modulo one cycle. Restarted phases must be zero. Compare the resumed sample with the sine of the independently calculated phase.

## Check whether the direction of a puff predicts a flute entrance

Taloneth · [`taloneth_jet_direction`](../../tests/fixtures/acceptance/forecast/jet_direction.json) · [RE14 RE15 — Predict onset from early air motion](../inspiration/luthier2-jet-forecast.md) · `luthier2_jet_forecast`

### Description

Taloneth is deciding whether a virtual flute needs to track the way air changes direction just after a player starts blowing. A timing estimate based only on how quickly breath pressure rises may miss why one note starts later than another. He measures the direction of air movement in each of the first six milliseconds and compares predicted note starts with measurements from unfamiliar breaths. He swaps those readings between breaths to see if the match matters and checks whether adding earlier test takes would change his decision.

### Implementation

Fit JetCorrection to 55 attacks per aim using six signed means normalized by total RMS. Remove within-ramp means and use a unit ridge penalty on the unaveraged sum of squared errors. Correct DryTiming affine estimates with training-centered inputs. Score 384 fresh breaths per aim and a pool of 686 including 302 older held takes. Use pinned Pajupilli 6 mm measurements at 48 kHz. Targets are dry onset crossings at 5%, 10% and 20% of final RMS strength.

[`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Keep the RE15 refutation. Both fresh and pooled primary medians stay below 2 ms but lose to the sound-only, paired delay and unchanged estimates at each aim. Only the pooled centered aim beats swapped inputs. Secondary error stays within two frames of sound-only. At each aim require 10% median absolute error at most 2 ms, more than two frames better than sound-only and lower than RE07. Allow at most two frames of pooled secondary loss against sound-only. Beat unchanged and swapped forecasts on both fresh and pooled rows. Match archived median absolute errors at 10% and pooled 5% and 20% to 0.1 µs in control order. Require the dec7828 SHA-256 of all signed errors rounded to microseconds as little-endian 64-bit integers in grid, ramp, seed, prediction and threshold order, fresh rows first. Each fresh aim uses 64 seeds repeated across ramps.

**Control** — Verify the historical jet measurements first. Require all prefixes to precede every crossing bracket, match hiss-on measurements within 1e−10 m/s and miss by over 1e−6 m/s after rotating seeds within each ramp and aim. Compare all six predictions in order of sound alone, balanced sound alone where applicable, paired pressure and delay, unchanged, swapped and corrected.

## Check whether a stronger initial puff helps a flute enter on time

Taloneth · [`taloneth_jet_strength`](../../tests/fixtures/acceptance/forecast/jet_strength.json) · [RE14 RE15 — Predict onset from early air motion](../inspiration/luthier2-jet-forecast.md) · `luthier2_jet_forecast`

### Description

Taloneth is evaluating whether a virtual flute player can use the strength of a breath to anticipate the start of a note. Two breaths can build at the same speed but have different tiny disturbances. If the first six milliseconds reveal whether the note will be early or late, the player might be able to enter more precisely. He adjusts a timing estimate using that early strength and repeats the test with the reading from another breath. He needs the actual breath to beat both the original estimate and the swap before recommending the change.

### Implementation

Fit JetCorrection on log RMS speed for 99 attacks per aim. Remove mean differences within each ramp and estimate the expected log strength from training ramp durations alone. Apply corrections to DryTiming predictions centered by training seed. Score 320 fresh breaths per aim at five ramps. Use pinned Pajupilli 6 mm measurements at 48 kHz. Targets are dry onset crossings at 5%, 10% and 20% of final RMS strength.

[`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Keep the RE14 refutation. At the main threshold the correction gains less than two frames over the unchanged estimate and loses to swapped breaths at both aims. At 100 µm it also exceeds the two-frame secondary loss budget against the balanced sound-only and unchanged estimates. At each aim require 10% median absolute error at most 2 ms, more than two frames better than sound-only and lower than RE07. Allow at most two frames of pooled secondary loss against sound-only. Also require more than two frames of gain over unchanged and swapped forecasts, with at most two frames of secondary loss against unchanged. Apply both sound-only limits to centered sound too. Match archived median absolute errors at 10% and pooled 5% and 20% to 0.1 µs in control order. Require the dec7828 SHA-256 of all signed errors rounded to microseconds as little-endian 64-bit integers in grid, ramp, seed, prediction and threshold order, fresh rows first. Each fresh aim uses 64 seeds repeated across ramps.

**Control** — Verify the historical jet measurements first. Require all prefixes to precede every crossing bracket, match hiss-on measurements within 1e−10 m/s and miss by over 1e−6 m/s after rotating seeds within each ramp and aim. Compare all six predictions in order of sound alone, balanced sound alone where applicable, paired pressure and delay, unchanged, swapped and corrected.

## Keep a held pair of pitches on separate strings

Taloneth · [`taloneth_alternate_courses`](../../tests/fixtures/acceptance/gesture/alternate_courses.json) · [MOVE15 — Spot unplayable fingerings](../inspiration/luthier2-fretting.md) · `luthier2_fretting`

### Description

Taloneth is checking whether a virtual guitar can offer a player another way to hold a two-note chord. Moving the hand can make the next chord easier to reach, but both notes still need a string of their own. He moves the chord from the fifth fret to the tenth on lower strings, checks that the same pitches ring together and tries assigning both notes to one string to see whether the model rejects that grip.

### Implementation

Submit simultaneous Note pairs to the injected GuitarCandidateFactory bank and inspect the resolved voices and fundamental frequencies in the admitted block.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`performance_model.py`](../../src/submediant/performance_model.py)

### Validation

Require the exact voice pair and both frequencies rounded to millihertz. Reject simultaneous occupation of string two. MOVE15 finger reach and contact pressure are outside native string validation.

**Control** — Open pitches 45 and 50 raised five semitones and pitches 40 and 45 raised ten both give MIDI 50 and 55. Standard equal temperament gives 146832 and 195998 millihertz. Both pitches fit string two separately.

## Check whether a released bass string reaches the board

Taloneth · [`taloneth_board_clearance`](../../tests/fixtures/acceptance/gesture/board_clearance.json) · [STR05 — Control fretboard contact](../inspiration/luthier2-collision.md) · `luthier2_collision`

### Description

Taloneth is evaluating a bass model for passages where a hard pluck might make the string strike the fingerboard. He needs to know when there is room for the string to swing freely before he can decide which notes need an impact sound. He pulls the string back by increasing amounts, releases it and checks when it would first reach the board, both with the board still and with it moving away.

### Implementation

Advance a single damped MechanicalSystem with BridgeSolver and compare its free displacement to a moving clearance line on the first positive lobe.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require the exact first sample at or above the line (−1 for no crossing) and peak signed excess to the nearest micrometre. This measures clearance before any reaction. STR05 impact impulse and subsequent losses stay archived.

**Control** — Sample the independent damped solution −A exp(−1.5t) [cos(wt) + 1.5 sin(wt)/w] at 24 kHz with w² = (110π)² − 1.5². Subtract the initial gap and retreat distance. A 1.03 mm release crosses only the stationary line.

## Compare the traction limit at two bow speeds

Taloneth · [`taloneth_bow_edges`](../../tests/fixtures/acceptance/gesture/bow_edges.json) · [STR06 — Distinguish slip along the bow ribbon](../inspiration/luthier2-shear.md) · `luthier2_shear`

### Description

Taloneth is checking whether a virtual bow can represent a player drawing its hair unevenly across two strings. The hair grips each string until it begins to slide, so assuming one speed across the bow could hide differences in when the strings start to slip. He compares slow, uniform and fast motion at the first string under two loads and checks whether faster hair slips sooner at each load.

### Implementation

Resolve the first string share with FlexibleRibbon on two level supports. Probe RosinContact independently at each prescribed edge or centre speed with heating and torsion disabled.

[`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py)

### Validation

Match both loads and limiting forces to the nearest micronewton, every plateau frame exactly and zero force and stretch on lift. These are separate local probes. Coupling between hair bands and the historical 0.8 friction law remain outside this check.

**Control** — STR06 gives first-string shares of 0.14625 and 0.325 N from independent support equilibrium. At each speed divide 70 percent of that share by 2000 N/m and by travel per frame, then round up.

## Find the first slip and check a clean lift

Taloneth · [`taloneth_bow_release`](../../tests/fixtures/acceptance/gesture/bow_release.json) · [STR04 — Feel the string return under the bow](../inspiration/luthier2-slip.md) · `luthier2_slip`

### Description

Taloneth is evaluating how a virtual bow starts and ends a stroke. If the hair keeps pulling after the player lifts it, the next stroke can inherit force from the previous one. He varies speed and pressure on a resting string, reverses direction in a fresh take and lifts while still moving. He checks when the grip first gives way, which way the bow pulls and whether the pull and stored stretch disappear on lift.

### Implementation

Advance RosinContact with heat gain and torsional admittance disabled. Locate the first flat interval in the force trace and continue driving without load.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

Match onset exactly from frame one, signed force and load to the nearest micronewton, then zero force throughout lift and zero stretch throughout lift. This measures first slip under imposed motion. Sustained reflected-wave regimes remain in STR04.

**Control** — At 24 kHz the cold bristle stretches by speed divided by 24000 each frame until spring force reaches 70 percent of load. Round the continuous crossing up to the first capped sample. Reversal changes the force sign.

## Move a missing harmonic with the picking hand

Taloneth · [`taloneth_moving_pick`](../../tests/fixtures/acceptance/gesture/moving_pick.json) · [MOVE13 MOVE14 — Separate pick position from pick recovery](../inspiration/luthier2-strum.md) · `luthier2_strum`

### Description

Taloneth is investigating why a high overtone disappears in a virtual guitar passage. Plucking at a point that stays still during a particular vibration can prevent that overtone from sounding, so he needs to isolate the picking hand before changing the pickup model. He varies the pluck position along each sounding length at four pitches, then moves away from the predicted quiet points to check that the missing overtones return.

### Implementation

Inspect signed velocity coefficients from GuitarPhysicsCompiler before filtering, using a normalized pickup at 18 percent of the speaking length and manually varied pluck fractions at MIDI pitches 40, 45, 52 and 64.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require targeted magnitudes below 1e−12 with fundamental above 1e−4. Require a one-fifth pluck above 1e−5 for harmonic eight and fixed-eighth controls above 1e−5 at harmonics six, five and four. This isolates MOVE13 node placement. Equal-work scaling and MOVE14 recovery are separate.

**Control** — A triangular pluck at one nth of the length has zero projection on harmonic n. At a fixed eighth only the first target should vanish. The pickup is clear of all four nodes.

## Measure beats without losing string energy

Taloneth · [`taloneth_paired_courses`](../../tests/fixtures/acceptance/gesture/paired_courses.json) · [STR07 — Retune one ringing string](../inspiration/luthier2-harp.md) · `luthier2_harp`

### Description

Taloneth is evaluating a model of two strings ringing together. A pair tuned slightly apart can seem to fade when the strings move in opposite directions, even as each string keeps vibrating. He needs to distinguish that cancellation from energy loss before adjusting the decay. He compares equal tuning with one string raised by two vibrations per second, checking when the combined motion vanishes and whether the pair retains its energy.

### Implementation

Compile two independent coordinates with BridgeSolver. Advance freely from equal displacements for two seconds and measure normalized displacement phasors using velocity for quadrature.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require no minima below half gain and gain above 0.999999999 in unison. Require all four predicted nulls on the exact frames below 1e−7 of launch. Allow 1e−9 relative energy drift throughout. STR07 pedal selection is separate.

**Control** — Equal frequencies stay in phase. A two hertz difference puts the pair half a turn apart at 0.25 s and every 0.5 s thereafter. Lossless mechanical energy is constant.

## Distinguish a pickup node from a weak pluck

Taloneth · [`taloneth_pickup_nodes`](../../tests/fixtures/acceptance/gesture/pickup_nodes.json) · [XS06 XS07 XS10 — Explain why a partial disappears](../inspiration/luthier2-polarization.md) · `luthier2_polarization`

### Description

Taloneth is investigating a missing overtone in a virtual electric guitar. The pickup senses motion across a strip of string, so opposing movements within that strip can cancel even when the player excites the overtone. To decide whether pickup placement explains the loss, he keeps the pluck fixed, moves the pickup across a point where the fourth harmonic reverses direction and widens it over a shorter wave. He checks for cancellation while the main pitch remains present.

### Implementation

Read normalized signed coefficients from GuitarPhysicsCompiler for a single string, changing only aperture position or width within each sweep.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require opposite signed fourth-harmonic gains beyond ±1e−4, an active narrow high harmonic above 1e−5 and both spatial nulls below 1e−12. Keep fundamental magnitude above 1e−4. This covers the XS10 velocity aperture on guitar only.

**Control** — The fourth harmonic changes sign across one quarter of the length. Symmetric averaging there cancels it. At the 32nd harmonic a width of 1/16 spans a full wavelength even at an antinode, while a width of 1/32 preserves a lobe.

## Keep the bow moving through a quieter note

Taloneth · [`taloneth_stroke_handoff`](../../tests/fixtures/acceptance/gesture/stroke_handoff.json) · [MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking](../inspiration/luthier2-bow-travel.md) · `luthier2_bow_travel`

### Description

Taloneth is checking the bow movements planned for a virtual cellist. A player can soften a second note within one long stroke, and an extra bow change could break the intended smooth phrase. He compares two joined notes at different strengths with versions that change strings, reverse direction or include a rest. He checks which notes share a stroke and where the plan calls for a crossing or a fresh stroke.

### Implementation

Inspect the gesture windows, directions and transition schedules from BowedPerformer.resolve_plan for two 4800-frame gates on one logical line.

[`bowed_performance.py`](../../src/submediant/bowed_performance.py) · [`bowed_plan.py`](../../src/submediant/bowed_plan.py) · [`bowed_equipment.py`](../../src/submediant/bowed_equipment.py)

### Validation

Require exact directions, half-open frame intervals and transition kinds. This preserves the native plans behind MOVE17 and MOVE18. Hair length, hand reach and flight time are outside this check.

**Control** — Two touching gates in a slur occupy one 9600-frame window regardless of velocity. A reversal needs two windows. Adjacent strings require a crossing, and a one-frame gap breaks the handoff.

## Keep the six open strings in tune

Taloneth · [`taloneth_open_tuning`](../../tests/fixtures/acceptance/guitar/open_tuning.json) · [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`

### Description

Taloneth is checking a virtual guitar that accounts for the stiffness of its steel strings. Stiffness can shift pitch, and a tuning error would undermine his comparisons of different fingerings. Before pressing any frets, he checks the main vibration frequency of all six open strings against standard guitar tuning and verifies that the pickup can sense each one.

### Implementation

ModelingRequest reads the synthetic steel-six example. GuitarPhysicsCompiler.string_modes compiles the first partial without a bridge load, using the physical course assigned to each note.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Round each frequency to the nearest millihertz and require all six reference pitches in physical order. Each pickup response must be nonzero. This checks modeled tuning before note release.

**Control** — Use the fixed MIDI pitches 40, 45, 50, 55, 59 and 64 with A4 at 440 Hz. Equal temperament supplies each target independently of wire dimensions.

## Shorten a resonant A without retuning the wire

Taloneth · [`taloneth_saddle_loss`](../../tests/fixtures/acceptance/guitar/saddle_loss.json) · [G02 — Hear saddle losses near a resonance](../inspiration/luthier2-modeler.md) · `luthier2_loading`

### Description

Taloneth is investigating why the main pitch of a virtual guitar note might fade while higher tones keep ringing. The bridge supports the strings and can draw energy from some vibrations more quickly than others. He plays the open A string with the bridge connection disabled and enabled, comparing the decay of the three lowest tones and checking that their pitches stay fixed. This helps him decide whether the bridge explains the change in tone.

### Implementation

GuitarPhysicsCompiler.string_modes compiles the steel-six request with no bridge, zero participation and the authored BridgeLoad. The observation compares amplitude decay and modal lifetimes.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Check extra decay rates of 6.318, 0.056 and 1.653 per second rounded to thousandths. Every added rate must be nonnegative, all frequencies unchanged and the fundamental lifetime shorter. This checks local power loss only.

**Control** — Set every bridge shape to zero and require exact equality with the unloaded modes. The independent G02 driven-damper comparison supplies the published open A rates.

## Hold the pick still while moving up an octave

Taloneth · [`taloneth_saddle_pluck`](../../tests/fixtures/acceptance/guitar/saddle_pluck.json) · [STR01 — Keep the picking hand near the saddle](../inspiration/luthier2-hand.md) · `luthier2_hand`

### Description

Taloneth is evaluating how a virtual guitarist's picking hand shapes the tone when the player moves up the neck. Playing an octave higher halves the length of string that vibrates, so a stationary hand can land on a quiet point for an overtone. He picks each open string 64.8 millimetres from its bridge support and repeats at the octave, keeping the hand still or halving that distance. He checks whether the fifth harmonic disappears only with the stationary hand.

### Implementation

GuitarPhysicsCompiler.string_modes compares the saddle and fractional pluck anchors on the six steel-six courses loaded by ModelingRequest. Both retain the same pickup and omit bridge loading.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require unchanged frequency and decay for every compiled mode. The fractional fifth pickup magnitude must exceed 1e-6. The stationary magnitude must exceed 1e-6 when open and fall below 1e-12 at the octave. These are normalized velocity coefficients before electronics.

**Control** — Open strings must agree exactly. At fret twelve, the stationary pick lies one fifth of the way along the speaking length, a node of the fifth harmonic. The moving pick still sits one tenth of the way along.

## Distinguish two ways of playing the same A

Taloneth · [`taloneth_same_pitch`](../../tests/fixtures/acceptance/guitar/same_pitch.json) · [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`

### Description

Taloneth is checking whether a virtual guitar preserves the player's choice of string for a note. The same A can be played on the open A string or at the fifth fret of the low E string, but the two wires bend differently and can give the note a different colour. He compares the vibration near twice the main pitch and checks whether the pickup can detect a distinct frequency for each fingering.

### Implementation

GuitarPhysicsCompiler.string_modes uses the steel-six request from ModelingRequest without bridge loading. StringCourse.partial supplies the bending contribution.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require the open A second partial at 220.032 Hz and the stopped E at 220.106 Hz to the nearest millihertz. Both must reach the pickup. This checks the synthetic scale, without testing exported audio.

**Control** — Compare the two G01 reference frequencies with the ideal harmonic at 220 Hz. A pitch-only lookup would return the same value for both fingerings.

## Suppress high-frequency leakage at equal delay

Taloneth · [`taloneth_contact_rejection`](../../tests/fixtures/acceptance/hammer/contact_rejection.json) · [C01 — Reject contact aliasing](../inspiration/luthier2-experiments.md) · `luthier2_contact`

### Description

Taloneth is choosing a filter for a piano model that calculates hammer contact more often than it records sound. When those calculations are combined into fewer samples, very high vibrations can reappear as false lower tones. He compares two filters at each calculation rate to see which better suppresses the high frequencies while preserving the lower ones and keeping the timing aligned.

### Implementation

HammerSessions resolves HammerContact and EquirippleContact through fresh configurations. Measure both coefficient sequences with the analytical response of the bin average.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`luthier_decimation.py`](../../src/submediant/luthier_decimation.py)

### Validation

On the C01 10 Hz grid through internal Nyquist, improve worst combined rejection from 14 kHz by at least 6 dB. Require FIR deviation through 8 kHz at most 0.30 dB and delay of eight output frames on both paths. The transition band and audibility are outside this check.

**Control** — Use the original windowed filter at every rate and require symmetric coefficients on both paths. Returning the original filter on both paths yields no improvement.

## Keep the entire filtered release

Taloneth · [`taloneth_contact_tail`](../../tests/fixtures/acceptance/hammer/contact_tail.json) · [C01 — Reject contact aliasing](../inspiration/luthier2-experiments.md) · `luthier2_contact`

### Description

Taloneth is checking a piano model that smooths the calculated hammer force before passing it to the string. Smoothing can spread part of the blow beyond the instant the hammer lifts. Cutting the calculation short would make the strike too weak. He compares strong filtered and unfiltered blows across the keyboard and checks that the force changes shape while the total push delivered to the string stays intact.

### Implementation

HammerSessions uses the high-rate HammerContact without filtering and the EquirippleContact path with filtering enabled. Both return mean forces at 24 kHz.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`luthier_decimation.py`](../../src/submediant/luthier_decimation.py)

### Validation

Require relative L2 distance greater than 1e−5 from each control, exactly sixteen additional bins and relative impulse error at most 1e−12 for all twelve C01 blows.

**Control** — The unfiltered force at the same clock supplies the original impulse. Compare the complete waveform separately with a raw blow padded by eight frames at both ends and the original windowed filter at equal delay.

## Hear which partials escape a stationary damper

Taloneth · [`taloneth_damper_nodes`](../../tests/fixtures/acceptance/hammer/damper_nodes.json) · [HIT05 — Control which partials survive damping](../inspiration/luthier2-damper.md) · `luthier2_damper`

### Description

Taloneth wants to find out why one overtone might keep ringing after a pianist releases a key. A pad that stops the string can miss a particular vibration if it touches a point that stays still as the rest of the string moves. He starts each vibration separately and varies pad position and pressure to see which tones fade faster and which escape the pad.

### Implementation

MechanicalSystem models four three-gram modes with a shared velocity port. BridgeSolver.compile advances the passive system over 1,200 frames with each prescribed contact resistance.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

At half, quarter and eighth length, measure the launched mode’s amplitude decay from its energy after 50 ms. Match all four open, half and full contact rates to the published thousandth per second and cap step gain at 1e−10 of initial energy. This covers a steady pad only.

**Control** — Compare with zero resistance at all three locations. A uniform loss would damp both even modes at mid-string. HIT05 provides independent continuous integration targets.

## Resolve a short felt impact without losing impulse

Taloneth · [`taloneth_felt_impact`](../../tests/fixtures/acceptance/hammer/felt_impact.json) · [H01 — Keep a short hammer impact stable](../inspiration/luthier2-experiments.md) · `luthier2_hammer`

### Description

Taloneth is choosing how to calculate the brief push of a felt piano hammer against a resting string. An inaccurate blow would give the string the wrong starting motion before its sound is even calculated. He compares soft and firm strikes at four pitches using two methods at the same time resolution. A much finer calculation shows which method better preserves both the force over time and the total push.

### Implementation

PianoHammer.contact_force_newtons supplies the original force. HammerContact.force returns the midpoint observation. Retain 342 complete bins at 24 kHz and pad silence after separation.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py)

### Validation

For each H01 impact at 96 kHz require relative force L2 error no more than half the original error and relative impulse error at most 0.0001. Both reference errors must stay below 1e−7. Exclude reflections, shifted strokes and audio quality.

**Control** — Integrate compression and accumulated impulse independently with DOP853 at relative tolerances 1e−11 and 1e−12, using frozen mass and impedance. The native force error must exceed 0.5%.

## Detect when a fresh strike cannot represent a second blow

Taloneth · [`taloneth_fresh_strike_limit`](../../tests/fixtures/acceptance/hammer/fresh_strike_limit.json) · [HIT01 — Strike a moving wire again](../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse) · `luthier2_restrike`

### Description

Taloneth is evaluating whether a piano model can treat each repeated note as a fresh strike. A string passing through its resting position may still be moving toward the hammer or away from it, changing the push it receives. He compares the resting-string prediction with reference blows in both directions to measure how much error that shortcut introduces.

### Implementation

HammerContact.force integrates the unshifted resting-wire impact. Summing the binned force and dividing by the sample rate gives impulse in newton seconds.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py)

### Validation

Require fresh impulse within 5e−11 N·s of the published HIT01 resting-wire baseline, more than 2% relative error against every negative-velocity target and more than 1% against each positive-velocity target. This documents the limitation of the reset control. The moving-wire intervention remains archived.

**Control** — Use the frozen HIT01 continuous moving-wire targets at −0.4 and +0.4 m/s. Compare the same fresh strike with both targets at each pitch.

## Separate common decay from lingering opposition

Taloneth · [`taloneth_unison_decay`](../../tests/fixtures/acceptance/hammer/unison_decay.json) · [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`

### Description

Taloneth is evaluating why two piano wires sounding one note can keep ringing after the initial sound fades. When the wires move together they push on their shared bridge, but opposing movements can cancel much of that push and slow the loss of energy. He starts the wires at equal speeds in matching and opposite directions and compares their decay at identical and slightly different tunings.

### Implementation

BridgeSolver.compile supplies the passive state transition. MechanicalSystem.energy sets the initial energy for the effective decay measurement.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require 150 ms decay rates of 9.500 and 1.500 per second at unison and 8.813 and 1.631 per second with detuning, rounded to thousandths. Limit step gain to 1e−10 of initial energy.

**Control** — Equal and opposite velocities cancel at the common port for exact unison. Detune by 0.7 Hz to break the cancellation. Use HIT04 analytical targets for both launches.

## Distinguish wire transfer from beating

Taloneth · [`taloneth_unison_transfer`](../../tests/fixtures/acceptance/hammer/unison_transfer.json) · [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`

### Description

Taloneth is checking whether a piano model can make a second wire ring when only its neighbour is struck. The wires share a bridge that drains energy, so a weakening first wire alone cannot tell him how much motion reached its partner. He starts one wire moving, measures the second wire’s share of the remaining energy and repeats with a small difference in tuning.

### Implementation

MechanicalSystem holds two three-gram oscillators. BridgeSolver.compile advances coupled velocities and displacements at 24 kHz under resistance to the sum of both velocities.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

From a 1.5 mJ launch, require 22.39% and 21.96% of the remaining energy in the receiver after 150 ms, rounded to basis points. Limit step gain to 1e−10 of initial energy. This is a passive system test, separate from piano playback.

**Control** — Zero shared resistance must leave the receiver silent in both tunings. Compare connected energy fractions to the archived HIT04 analytical solution.

## Distinguish the steel core from the winding

Taloneth · [`taloneth_wire_break`](../../tests/fixtures/acceptance/hammer/wire_break.json) · [P78a P79a P82a — Validate a wound string design](../inspiration/luthier2-piano-wire.md) · `luthier2_piano_wire`

### Description

Taloneth is evaluating a piano model where the low strings have metal wound around a steel core and the higher strings are plain steel. Treating a wound string as solid steel across its full width could make it too stiff and sharpen its overtones. He checks four keys across the change in construction, comparing how far the eighth tone rises above eight times the main frequency under each assumption.

### Implementation

PianoWire and PianoStringScale keep tuning and line density fixed for each key. The eighth partial is isolated from successive string_bridge_force responses.

[`piano_string_scale.py`](../../src/submediant/piano_string_scale.py) · [`piano_physical_observation.py`](../../src/submediant/piano_physical_observation.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

For synthetic P78a require the eighth partial to match the prescribed millicent stretches across keys 38–41, within 0.001 cent of the 65536-cell reference at each diameter. The thicker assumption adds about 13.15 and 11.74 cents on the wrapped pair. Require density errors below 1e−10 kg/m. Exclude empirical validation and winding joins.

**Control** — The two thicker controls intentionally use the equivalent mass diameter for bending. Use pinned second-difference dispersion for each authored diameter. Plain keys use the physical diameter only.

## Change core stiffness while holding line mass fixed

Taloneth · [`taloneth_wire_core`](../../tests/fixtures/acceptance/hammer/wire_core.json) · [REF09 XK04 XK05 P02c — Explain a change in piano decay](../inspiration/luthier2-piano-evidence.md) · `luthier2_piano_scale`

### Description

Taloneth is evaluating how the steel core of a wound piano string affects its tuning. A stiffer core can push upper tones sharp even when the main note stays in tune. To separate that effect from the weight of the string, he keeps the mass per unit length fixed and retunes each version to the same low A. He measures how far the eighth tone rises above eight times the main frequency.

### Implementation

PianoStringScale.properties returns density and bending stiffness. Subtract two string_bridge_force responses to isolate a single undamped partial and infer frequency from successive samples.

[`piano_string_scale.py`](../../src/submediant/piano_string_scale.py) · [`piano_physical_observation.py`](../../src/submediant/piano_physical_observation.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Match eighth-partial stretches of 1.545, 4.873 and 11.849 cents rounded to millicents. Limit pitch error to 0.0001 cent and density error to 1e−12 kg/m. Exclude bending loss, axial transfer and listening judgments.

**Control** — Keep line mass at 25 g/m. Use the pinned second-difference dispersion at 131072 cells and the frozen XK04 stretch values at three core diameters.

## Check when a pedal closes a pair of hi-hat cymbals

Taloneth · [`taloneth_moving_rims`](../../tests/fixtures/acceptance/hats/moving_rims.json) · [HIT08 — Let two cymbal rims collide](../inspiration/luthier2-hats.md) · `luthier2_hats`

### Description

Taloneth is checking whether a virtual drum kit can use a drummer’s foot movement to time a hi-hat accent. Pressing the pedal brings the upper cymbal down, but the lower cymbal may still be moving after the last beat. Ignoring that motion could make a soft closure seem forceful or trigger an accent when the rims never touch. He repeats the pedal movement while the lower rim rests, approaches or moves away. He checks when the rims meet and how much momentum they exchange, including two gestures that should produce no impact. This tells him whether the collision model can distinguish those gestures before he uses it to drive sound.

### Implementation

RimContact.motion advances two free rims by velocity Verlet for 30 ms at 96 kHz, with positive speeds downward. The initial gap is 4 mm and the effective masses are 40 and 60 g. The elastic force is 8 million times positive compression in metres raised to 1.5, in newtons. The adapter measures force timing, integrated force and momentum from the trajectory.

[`rim_contact.py`](../../src/submediant/rim_contact.py)

### Validation

Require relative changes in reference duration and impulse below 1e−6 and elastic impulse errors below 1e−6. All five impacts must separate, begin within 1 ms of prediction and transfer impulse within 5%. Additionally check contact duration within two frames to catch wrong stiffness and verify both changes in momentum at every frame against integrated force within 1e−12 N s. Two open gestures must have zero force throughout. Limit momentum drift to 1e−12 N s on all seven trajectories. This tests elastic point contact alone, without stick impact, air, tilt or sound rendering.

**Control** — Use gap divided by closing speed for first contact. Integrate relative compression with reduced mass using DOP853 at 20 and 10 µs maximum steps. Check both impulses against twice reduced mass times closing speed. The lower rim changes direction at fixed upper speed. An injected solver ignoring lower speed must fail in test_hats.

## Explain a false start in a breathy flute note

Taloneth · [`taloneth_breath_interference`](../../tests/fixtures/acceptance/hiss/breath_interference.json) · [XA21 — Explain a noisy onset](../inspiration/luthier2-residual.md) · `luthier2_residual`

### Description

Taloneth is checking why a virtual flute sometimes appears to start before a player expects to hear the note. Hiss from air striking the flute’s edge can strengthen the tone or partially cancel it. A detector that simply adds their loudness contributions might call the same entrance early or late. He compares both ways of combining the sounds with measured levels from the simulator and shifts the listening windows by half a millisecond. He needs to see which method consistently identifies a sounding note before using it to judge a player’s timing.

### Implementation

Check the crossing meter against three known offsets, 360 brackets and 64 earlier pressure and sound readings. Use 20 paired Pajupilli attacks at 6 mm, 48 kHz, aligned to the dry 10% crossing. WindHiss.energy combines normalized mean squares and twice the mean product in five windows per attack on each of two grids.

[`wind_hiss.py`](../../src/submediant/wind_hiss.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Match 58 positive and 42 negative products on the first grid, then 54 and 46. Require summed absolute errors to fall from 0.06650149 and 0.08191238 (rounded to units of 1e−8) to below 1e−10 per grid. Remove all 11 and 2 classification misses respectively. Match the largest shifts at 5%, 10% and 20% of 4.672, 48.559 and 14.737 frames to 0.001 frame. This explains captured energy and cannot establish forecast accuracy.

**Control** — Adding powers separately omits the signed product. Compare both estimates with recorded wet power and a 0.01 energy threshold. Check the separate-power timing shift against the full persistent crossing scan independently of the local windows.

## Test whether breath noise improves the timing of unfamiliar flute notes

Taloneth · [`taloneth_hiss_transfer`](../../tests/fixtures/acceptance/hiss/hiss_transfer.json) · [RE09 — Forecast hiss on new attacks](../inspiration/luthier2-hiss.md) · `luthier2_hiss`

### Description

Taloneth wants a virtual flutist to enter on the beat even when the player changes the speed or direction of a breath. Hiss can reinforce a tone or cancel part of it, but the pattern heard in one note might be misleading on the next. He learns how much the hiss moved the start of earlier notes and predicts new entrances with two different gaps between the lips and flute edge. He compares those predictions with a simpler estimate based on earlier sound levels alone. He checks each gap separately so a gain at one playing position cannot hide a worse result at the other.

### Implementation

First check the crossing meter and the signed energy diagnostic on both grids. Fit paired pressure and output delays with RampCurve at five training ramps and two seeds. For the 6 mm hiss channel only, WindHiss.predict_ms adds the separate power shift and then the interference shift to the predicted dry arrival. WindEnvelope interpolates the two median shifts separately. Keep dry and 10 mm predictions unchanged. Score eight unseen ramp durations at three new seeds, two aims and two hiss settings using pinned Pajupilli observations at 48 kHz.

[`wind_hiss.py`](../../src/submediant/wind_hiss.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py)

### Validation

Preserve the RE09 refutation across 96 pairs. Match all signed errors and primary, pooled secondary and lead medians to the nearest microsecond. All four 6 mm groups lose to matched output at 10% and exceed the two-frame secondary allowance. At 10 mm only the dry offset group misses the two-frame improvement gate. The correction beats separate power at both aims but improves the previous hiss forecast only at centered aim. Keep primary errors within 2 and 1 ms respectively, lead within 2 ms and zero ties, sign errors or half-octave misses at 1310 Hz. This replays held-out captures.

**Control** — Use matched output interpolation, the previous paired-delay prediction and the separate-power correction alone. Compare each signed forecast error with the archived solver at dec7828 in seed then ramp order. Each triple gives 5%, 10% and 20% errors in microseconds, positive for late starts.

## Spot a lost rib edit in a reduced preview

Taloneth · [`taloneth_cedar_preview`](../../tests/fixtures/acceptance/keyboard/cedar_preview.json) · [CORE08 CORE09 — Preview a construction edit quickly](../inspiration/luthier2-playback-budget.md) · `luthier2_playback_budget`

### Description

Taloneth is deciding whether builders can use a simplified guitar preview to choose the height of a reinforcing strip inside the instrument. Two versions can sound nearly identical overall even when the preview hides the small change a builder needs to hear. He raises the strip from 7 to 12 millimetres and repeats the same pluck in the full and simplified models. He compares the change in each recording to find out whether this decision requires the full model.

### Implementation

Render four fresh EquipmentStudio sessions with FamilyEquipmentConfig, 4800-frame notes and velocity 0.45. Observe the dimension passed to BridgeSolver.compile while plucking MIDI 45 on string one.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_cedar.py`](../../src/submediant/luthier_cedar.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require 19 and 16 coordinates, 64927 frames and at least one changed PCM sample in each path. Preserve the CORE08 failure with whole-signal relative L2 below 5% yet relative edit error above 25%. The historical comparison found three versus two changed samples, allowing quantization to dominate this small edit. No wall-clock claim.

**Control** — Use full-state PCM16 at both settings as independent references for the reduced paths. Compare the two difference vectors too. Check the prepared dimension and require an active edit on each path.

## Keep the effect of tuning a cello body in preview

Taloneth · [`taloneth_cello_preview`](../../tests/fixtures/acceptance/keyboard/cello_preview.json) · [CORE08 CORE09 — Preview a construction edit quickly](../inspiration/luthier2-playback-budget.md) · `luthier2_playback_budget`

### Description

Taloneth wants to let a cello builder try changes to the body in a simplified preview before committing to a design. Leaving out some vibrations could hide the effect of tuning the body even if the original note still sounds convincing. He raises one body resonance from 220 to 232 hertz and repeats the same bow stroke in both models. He compares how the recordings change to judge whether the preview preserves this particular adjustment.

### Implementation

Render four fresh EquipmentStudio sessions with FamilyEquipmentConfig, 4800-frame notes and velocity 0.45. Count prepared passive body filters during MIDI 57 on string four at bow pressure 0.6.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`bowed_dsp.py`](../../src/submediant/bowed_dsp.py) · [`bowed_equipment.py`](../../src/submediant/bowed_equipment.py) · [`bowed_performance.py`](../../src/submediant/bowed_performance.py)

### Validation

Require seven and five filters, 48960 frames and over 14000 changed samples per edit. Require whole-signal relative L2 below 5% at both settings and edit error below 25%. This checks CORE09 fidelity for one gesture. No wall-clock claim.

**Control** — Use full-state PCM16 at both settings as independent references for the reduced paths. Compare the two difference vectors too. Check the prepared dimension and require an active edit on each path.

## Separate sustained energy from clock error

Taloneth · [`taloneth_key_loss_clock`](../../tests/fixtures/acceptance/keyboard/key_loss_clock.json) · [RE08 — Check energy at a finer clock](../inspiration/luthier2-keyboard.md#replay) · `luthier2_keyboard_study_refine`

### Description

Taloneth is checking a virtual piano that sometimes cuts off a note just as the pianist presses the pedal that holds selected keys ringing. He needs to tell a missed catch from a calculation that loses energy between updates. He moves the pedal one instant later and compares the energy left after release at two calculation speeds. Agreement with the expected decay at both speeds helps him decide whether pedal timing explains the difference.

### Implementation

Use C5 sostenuto availability at release with the pedal held through the observation. Represent a single key by a critically damped MechanicalSystem started on its exponential solution. BridgeSolver advances the same decay at both clocks by scaling mass by the square of the subdivision, damping by the subdivision and initial velocity inversely.

[`piano_action.py`](../../src/submediant/piano_action.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Check initial energy within 1e−14 J and all 1201 matched samples within 1e−10 J of the exponential at one and four steps per frame. Round final energy to 0.01 microjoules. This checks constant-contact key losses only. RE08 midpoint refinement, changing sustain depth, board and pad work remain archived.

**Control** — With 1 mJ at release the analytical energy is exp(−rate × seconds) mJ. Loss is 4/s when open and 84/s under the pad. A late catch closes C4 while the undamped high key stays open. The target after 50 ms is 818.73 or 15.00 microjoules.

## Check what the score allows on a repeated key

Taloneth · [`taloneth_key_return`](../../tests/fixtures/acceptance/keyboard/key_return.json) · [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`

### Description

Taloneth is checking whether a piano score accepted by the software could actually be played. A key may be free on paper the instant a note ends, yet still be moving back into position for the next strike. He holds a higher note and tries to repeat middle C just before release, at release and around the estimated return time. He checks which repeats the score allows so he knows when a player still needs to review the fingering.

### Implementation

Submit three named key gates to validate_keyboard_notes, with first release at frame 1200. Keep the upper note held at each repeat onset.

[`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py) · [`performance_model.py`](../../src/submediant/performance_model.py)

### Validation

Reject the overlapping repeat and admit touching gates, both 1559 repeats, reset at 1560 and a later attack. This preserves the MOVE20 event-only limitation. The validator does not infer hand reach, finger substitution or reset travel.

**Control** — At 200 mm/s a 3 mm return takes 360 frames at 24 kHz. A repeat at 1559 is physically premature under that assumption. At 1199 the key is still occupied.

## Catch the last held key with sostenuto

Taloneth · [`taloneth_pedal_capture`](../../tests/fixtures/acceptance/keyboard/pedal_capture.json) · [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`

### Description

Taloneth is checking a piano passage where one lower note should keep ringing while its neighbor falls silent. The sostenuto pedal holds only notes already down when the pianist presses it, so a tiny timing change can catch the wrong chord. He moves the pedal press across two closely spaced key releases and compares the result with the ordinary sustain pedal. He checks which strings remain free to ring so he can place the pedal cue accurately.

### Implementation

Read the binary pedal intervals and per-key availability from the C5 action created by CandidateFactory. Compare silent keys on both sides of the damper boundary as well as the played keys.

[`piano_action.py`](../../src/submediant/piano_action.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py)

### Validation

Match every half-open interval exactly over 2400 frames, including continuous availability from MIDI 91 up. MOVE21 pedal travel, partial depth and foot conflicts are outside this binary action check.

**Control** — An instantaneous latch sees keys held immediately before the crossing. At 1200 it captures both lower keys, at 1201 only the second, at 1202 neither. The no-pedal case and a later sustain stroke separate selective capture from global opening.

## Engage the soft pedal on the attack frame

Taloneth · [`taloneth_soft_pedal`](../../tests/fixtures/acceptance/keyboard/soft_pedal.json) · [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`

### Description

Taloneth wants a pianist's quiet entrance to survive playback on a virtual piano. The soft pedal shifts the hammer's contact with the strings, making it important whether the pedal is down when the hammer strikes. He plays middle C while pressing or releasing the pedal around the start of the note. Comparing each recording with the ordinary strike tells him which cue changes this note and which arrives too late.

### Implementation

Render the same 600-frame strike at velocity 0.3 on fresh C5 actions with sympathetic sends disabled. Compare the complete mono output against an unpedaled take.

[`piano_action.py`](../../src/submediant/piano_action.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py)

### Validation

Require 27599 samples and both peaks above 0.01. Peak absolute difference must exceed 0.01 with the pedal held at frame 600 and equal zero otherwise. Only the binary soft shift is tested.

**Control** — The down frame is included and the up frame excluded. Late engagement cannot change a sounding strike. A blanket gain applied to every take with pedal events would change the late and released controls.

## Measure when a flute's pressure and sound reach the same fraction of their final levels

Taloneth · [`taloneth_pressure_lag`](../../tests/fixtures/acceptance/lag/crossings.json) · [XA20 — Measure the lag between pressure and output crossings](../inspiration/luthier2-lag.md) · `luthier2_lag`

### Description

Taloneth is checking whether pressure inside a virtual flute can tell a player when a note will be heard. A hiss at the blowing edge can make the recording sound early, and measuring only once a millisecond can miss a change between readings. He compares the pressure and sound with and without that hiss at three strengths. By moving the measurement windows and estimating the crossing between samples, he can tell which differences survive a finer reading before advising the player on timing.

### Implementation

EnergyCrossing interpolates adjacent energy residuals around the first persistent crossing in a scan of 48 window offsets. Pinned Pajupilli observations contain the weakest of three consecutive 1 ms windows relative to thresholds at 5%, 10% and 20% of late RMS. Compare pressure, output and output with direct edge hiss at 48 kHz.

[`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require error within 0.01 frame on analytical crossings and rounded error of at least 0.25 frame. All 360 estimates must fall inside their brackets, eliminating the original summed distance of 17446 frames. Match the largest pressure phase spread, hiss shift and near and far dry lag ranges to the nearest microsecond. XA20 measures threshold timing in existing observations. Negative lag cannot establish physical travel time.

**Control** — Use exponential energy growing by 0.02 log units per frame at three known offsets. Rounding can stay inside the bracket while missing the correct time. Match the 64 original pressure and output pairs at 10% and require unchanged pressure and nonzero sound differences under added hiss.

## Decide whether changing the delay improves flute entrances

Taloneth · [`taloneth_variable_lag`](../../tests/fixtures/acceptance/lag/variable_lag.json) · [RE07 — Allow the pressure-to-sound lag to vary](../inspiration/luthier2-lag-curve.md) · `luthier2_lag_curve`

### Description

Taloneth is deciding how a virtual flutist should time a breath to land a note on the beat. Pressure inside the flute and sound outside can reach a chosen strength at different times. He uses earlier breaths to predict that delay as the time taken to build up each breath changes, then compares the predicted entrances with a simpler estimate based on sound alone. He checks new breaths at two distances from the blowing edge, with and without added hiss. He needs to know where the extra calculation makes timing worse before relying on it in a performance.

### Implementation

EnergyCrossing reads pinned Pajupilli observations at 48 kHz. RampCurve uses WindEnvelope to interpolate median pressure times and paired delays separately at 5%, 10% and 20% strength. Train on five ramps for seeds 17 and 29. Predict all seven new ramps before scoring seeds 131, 167 and 211.

[`wind_lag.py`](../../src/submediant/wind_lag.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py)

### Validation

Preserve the RE07 refutation. In each group match all 21 pairs and median errors to the nearest microsecond. At 10 mm require over two frames of improvement. At 6 mm only centered aim without hiss clears two frames. Both hiss groups regress. Allow at most two frames of extra pooled 5% and 20% error per edge. Require no lead sign errors beyond two-frame ties and no half-octave misses at 1310 Hz. This replays scalar observations, without claiming new captures.

**Control** — First check three analytical crossing offsets within 0.01 frame and all 360 measured brackets, including 64 matches to the earlier pressure and output readings. Compare direct shape-preserving interpolation of output medians with the changing lag. Freeze signed 10% prediction errors in microseconds from the historical solver at dec7828, ordered by seed then ramp duration. Positive errors are late. Check both the 6 mm and 10 mm edge and their signed difference.

## Recognize a pitch imposed by the player

Taloneth · [`taloneth_imposed_pitch`](../../tests/fixtures/acceptance/locking/imposed_pitch.json) · [P63a, P64a — Find the source of pitch locking](../inspiration/luthier2-locking.md) · `luthier2_locking`

### Description

Taloneth is evaluating a virtual brass instrument that seems to hold a steady note. A player programmed to vibrate at exactly the right pitch could make even a poorly tuned tube look convincing. He sends the same pure tone down two tube lengths and changes how strongly the far end reflects it. He checks whether the returning wave changes while the player keeps sending the same tone. If so, hearing the intended pitch alone cannot tell him that the instrument helped the player hold it.

### Implementation

TravelingBore sends a prescribed 200 Hz sine through five equal cylinders at 24 kHz. Compare incoming and outgoing pressure at the mouth over 40 ms with two bell reflections, two lengths and two pressure levels.

[`wind_locking.py`](../../src/submediant/wind_locking.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require the dominant outgoing spectral bin at 200 Hz, the first incoming change at frame 61 or 81 and errors no greater than 1e−10 Pa for the drive, first returning wave and outgoing difference. This P63a control uses a spectrum in place of the archived register classifier.

**Control** — The return should be the delayed drive scaled by the reflection change. The initial sine sample is zero, so the first changed pressure occurs one frame after the round trip. Check the drive against the input as well as against its paired take.

## Measure the effect of a reflected pulse on the lips

Taloneth · [`taloneth_lip_echo`](../../tests/fixtures/acceptance/locking/lip_echo.json) · [P63a, P64a — Find the source of pitch locking](../inspiration/luthier2-locking.md) · `luthier2_locking`

### Description

Taloneth wants to know whether a brass model could explain how a player settles on a pitch. For the instrument to guide the lips, a pressure wave must travel to the flared end and back, then affect the next wave the player sends. He changes the reflection while keeping the initial puff fixed and tries two lip tunings on straight and widening tubes. A response that arrives at the right time and follows the lip tuning gives him a reason to study longer notes.

### Implementation

TravelingBore propagates a 1 Pa impulse in both directions through five sections. MouthResponse adds a damped oscillation at 160 or 240 Hz to the outgoing pressure. Vary the reflection from −0.8 to −0.4.

[`wind_locking.py`](../../src/submediant/wind_locking.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require both changes to begin at frame 60 or 80 at 24 kHz. Bound both eight-sample errors by 1e−10 Pa with zero-gain outgoing error above 0.09 Pa. This checks the P63a and P64a feedback path only. Sustained oscillation and pitch capture remain open.

**Control** — Use the product of junction transmissions and the analytical damped sine response as independent references. Repeat the identical impulse with zero response gain. The echo must still arrive but cannot alter the prescribed outgoing wave.

## Check whether a reflected wave drives a reed

Taloneth · [`taloneth_reed_echo`](../../tests/fixtures/acceptance/locking/reed_echo.json) · [P63a, P64a — Find the source of pitch locking](../inspiration/luthier2-locking.md) · `luthier2_locking`

### Description

Taloneth needs to tell whether a change in the shape of a woodwind tube can influence the reed at the player’s mouth. A model that lets sound travel only from the reed toward the bell would miss part of what the player feels. He sends a short pulse through straight and widening tubes, changes the reflection at the bell and tries two reed sensitivities. He checks whether the returning pressure changes what the reed sends back, so he can judge whether the model includes this interaction.

### Implementation

TravelingBore uses five cylindrical sections and a 1 Pa impulse. MouthResponse transfers either 25% or 55% of incoming pressure to the outgoing wave. Compare bell reflections of −0.8 and −0.4.

[`wind_locking.py`](../../src/submediant/wind_locking.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require first incoming and outgoing changes at frame 60 or 80 at 24 kHz, both eight-sample errors at most 1e−10 Pa and insensitive reed error above 0.09 Pa. P64a uses linear gains and excludes nonlinear reed closure or sustained notes.

**Control** — Multiply the round-trip transmission fractions calculated from neighboring cross-sectional areas. The first returned difference must equal this product times 0.4 Pa. Compare against the same launch with a reed insensitive to the return.

## Preserve pitch and reversible coupling across registers

Taloneth · [`taloneth_mixed_register`](../../tests/fixtures/acceptance/mechanical/taloneth_mixed_register.json) · [F01 — Trace a construction change through the instrument](../inspiration/luthier2-experiments.md) · `luthier2_family`

### Description

Taloneth is checking a string instrument model before using it to compare low and high notes. The strings share a vibrating body, and he wants to catch any pitch shift or one-way transfer introduced by the calculation. He checks the vibration frequencies against an independent calculation, then drives each string in turn and compares how strongly the other moves under the same force.

### Implementation

BridgeSolver.compile samples the coupled MechanicalSystem at 24 kHz. The transition eigenvalues give sampled pole frequencies. The input and transition matrices yield discrete velocity per applied force.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

For the bridge portion of F01, require pole error under 1e-7 Hz and reciprocal mismatch below 1e-10 m/s/N at 220, 360 and 800 Hz. Require measurable cross response. This covers synthetic mechanical motion only.

**Control** — Use continuous poles as the reference. A midpoint step at the same rate must shift at least one pole by over 2 Hz, as in the archived control.

## Distinguish transmission from a returning force

Taloneth · [`taloneth_return_force`](../../tests/fixtures/acceptance/mechanical/taloneth_return_force.json) · [STR03 — Trace vibration into a silent string](../inspiration/luthier2-transfer.md) · `luthier2_transfer`

### Description

Taloneth is deciding whether a string instrument model lets an unplayed string affect the note a player strikes. The two strings share a soundboard, so damping the unplayed string should also change the motion of its neighbour. He measures that change with and without the connection. He extends his search to higher pitches because the attachment can shift the strongest response beyond the original range.

### Implementation

BridgeAssembler couples two transverse string pairs to a shared soundboard. MechanicalSystem.mobility exposes the complex driving and receiving velocities per newton.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

On this two-string board, the first 320–340 Hz sweep missed the STR03 relative driver-change threshold of 1e-4 (9.42e-5). Retain it as a negative case. The uncoupled string plus attachment spring predicts a resonance near 345 Hz. Extend the sweep through 355 Hz and require the original threshold there. For both sweeps require nonzero coupling and relative reversal and reciprocity errors below 1e-6. This numerical check is separate from the historical three-coordinate guitar result.

**Control** — A detached receiver must give zero transfer. Turning the receiver through half a turn must negate the cross response while preserving both local responses.

## Separate reinforcement from added weight

Taloneth · [`taloneth_rib_bending`](../../tests/fixtures/acceptance/mechanical/taloneth_rib_bending.json) · [P01 — Model the full width of a rib](../inspiration/luthier2-experiments.md) · `luthier2_panel`

### Description

Taloneth is evaluating a soundboard model for comparing different reinforcing strips. Each strip adds weight and makes the board harder to bend. If weight alone predicts the wrong pitch, a builder could choose the wrong strip. He compares a bare panel with three reinforced versions, then keeps each strip’s weight while removing its stiffness and checks where the strongest vibration falls against an independent prediction.

### Implementation

FiniteWidthBridge integrates the rib across its width. MechanicalSystem.mobility observes a collocated normal force and velocity at the third of nine bridge pins on a six-mode plate.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_panel.py`](../../src/submediant/luthier_panel.py)

### Validation

Repeat P01 at 0.25 Hz spacing. Require stable reference peaks and relative quadrature change below 1e-10. Match the bare response within 1e-12. For each rib, halve complex error and keep the strongest peak within 0.25 Hz. Check each archived mass-only and stiff peak separately.

**Control** — Average the mass and stiffness matrices from the centerline model at 12 and 24 independent Gauss stations. For the mass-only comparison substitute the bare stiffness at fixed reinforced mass.

## Keep the first note ringing when a second note arrives

Taloneth · [`taloneth_shared_preview`](../../tests/fixtures/acceptance/mechanical/taloneth_shared_preview.json) · [CORE01 — Preview overlapping bridge responses](../inspiration/luthier2-preview.md) · `luthier2_preview`

### Description

Taloneth needs a simplified instrument preview that preserves a ringing note when a player adds a softer one. Switching to a calculation tailored to the new note could interrupt the first string’s motion and make the transition sound abrupt. He compares that switch with a preview that keeps both strings in the calculation throughout. He varies the order and delay between notes to see which preview follows the detailed model’s decay more closely.

### Implementation

BridgeSolver.basis chooses modes near both strings. BridgeSolver.project and compile produce reduced and full velocity traces on a board with two transverse coordinates per string.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

For all six CORE01 switches compare first-port velocity over the next 200 ms. Require lower relative trace and quiet-band errors than the local switch, quiet-band error below 0.009 and mass-weighted velocity jump below 1e-12. The quiet band uses Hann-windowed complex coefficients within 20 Hz of the second string.

**Control** — Compare with the full eleven coordinates. A six-mode control changes its selection from the first register to the second at the switch. The shared preview keeps the same six modes.

## Preserve vibration timing with fewer bridge supports

Taloneth · [`taloneth_sparse_bridge`](../../tests/fixtures/acceptance/mechanical/taloneth_sparse_bridge.json) · [B01 — Reduce bridge attachment cost](../inspiration/luthier2-experiments.md) · `luthier2_pin`

### Description

Taloneth wants to simplify the model of an instrument’s bridge without losing how the strings it supports drive one another. An error in timing can make two vibrations cancel when they should reinforce each other. He drives two strings a quarter cycle apart and compares the strength and timing of a third string’s motion in two directions. He tests nine support points against a denser bridge in three layouts.

### Implementation

MomentBridge fits support masses and interpolates attachments. MechanicalSystem.mobility measures the resulting complex transfer from the first normal and second lateral drives into both receiver axes.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_sparse_bridge.py`](../../src/submediant/luthier_sparse_bridge.py)

### Validation

For each B01 layout from 60 through 960 Hz in 2 Hz steps, halve both relative complex error and energy-weighted phase RMS. Keep phase RMS below one degree and preserve total bridge mass within 1e-12 kg. The relative amplitude floor for phase is 1e-5. No runtime claim.

**Control** — Use 64 uniform supports as the reference and nine uniform, linearly interpolated supports as the competing reduction. Require both control errors to be nonzero.

## Choke only the hat that reaches contact

Taloneth · [`taloneth_hat_contact`](../../tests/fixtures/acceptance/percussion/taloneth_hat_contact.json) · [MOVE12 MOVE26 — Recover between repeated strokes](../inspiration/luthier2-recovery.md) · `luthier2_recovery`

### Description

Taloneth is checking the timing of a simulated hi-hat, a pair of cymbals that close under foot pressure. If the sound stops when the foot starts moving, a player loses the ringing time before the cymbals touch. He compares closing at the pedal command with two later contact times. He checks that the ringing fades smoothly at the chosen time and that a second open hi-hat keeps ringing unchanged.

### Implementation

The injected PercussionKitFactory renders RockDrumKitDefinition outputs from MusicalPart events at 24 kHz. AcousticExcitation receives contact frames from a 4 mm gap traversed at 0.75 or 0.25 m/s after frame 600. Each hat has a 120-frame release.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`percussion_acoustics.py`](../../src/submediant/percussion_acoustics.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

At frame 720 the early choke is silent while the delayed hat still rings. At 848 or 1104 the delayed choke is silent. Check all 120 release samples against a half-cosine fade of the open take within 1e-12, with an interior peak above 1e-6. Require exact pre-closure equality and unchanged spare output, with active peaks above 1e-6. This checks MOVE12 playback for supplied contact times. Gap integration and effort recovery remain archived.

**Control** — The command-time choke must truncate the ring earlier than either contact schedule. A fully open control continues through both deadlines.

## Book a second kick after a buried or released stroke

Taloneth · [`taloneth_kick_return`](../../tests/fixtures/acceptance/percussion/taloneth_kick_return.json) · [MOVE09 — Control a second bass drum hit](../inspiration/luthier2-kick.md) · `luthier2_kick`

### Description

Taloneth needs to decide whether a drummer can play two quick bass drum hits with the same foot. Holding the beater against the drum delays its return, and the recovery time depends on how the foot rests on the pedal. He compares heel-up and heel-down timings with an immediate release and a short hold, looking for the earliest allowed second hit in each case.

### Implementation

The injected LimbPlanner checks authored LimbDemand reservations at 24 kHz across block widths 1, 127, 512 and 8192. Reservations use 2 ms forward motion, the selected hold, 26 or 40 ms recovery and 24 ms return to the rest plane.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Expect right-foot reuse at 52, 68, 66 and 82 ms respectively, preserving both events. These are prescribed cycle times. Collision with a moving head and its residual energy remain archived.

**Control** — A second kick one frame earlier must fail in each schedule.

## Distinguish a silent lift from a reopened hat strike

Taloneth · [`taloneth_pedal_lift`](../../tests/fixtures/acceptance/percussion/taloneth_pedal_lift.json) · [MOVE10 — Control hi-hat closure and release](../inspiration/luthier2-pedal.md) · `luthier2_pedal`

### Description

Taloneth is evaluating a drum kit that chooses a different hi-hat sound depending on whether its cymbals are pressed together. A stick strike at the instant the drummer lifts the pedal could sound closed if the kit handles the strike first. He compares a lift at the strike with a lift one instant later and a held pedal. He also checks that pedal motion alone stays silent in this model.

### Implementation

The injected PercussionKitFactory renders RockDrumKitDefinition outputs from MusicalPart events at 24 kHz. MusicalPart orders HatPosition and CymbalStrike events, and selected_profile chooses the voice at impact. The held comparison runs for 60 ms after closure.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`percussion_acoustics.py`](../../src/submediant/percussion_acoustics.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

Pedal motion alone must be silent. A simultaneous lift changes the struck voice by more than 1e-6 peak versus held. Both struck voices exceed 1e-6. The live model exposes discrete positions. Pedal-generated chick, pressure and splash energy remain archived.

**Control** — Lifting one frame late must match the held strike sample for sample, even though the pedal subsequently opens.

## Reserve a foot during a four-limb passage

Taloneth · [`taloneth_pedal_transfer`](../../tests/fixtures/acceptance/percussion/taloneth_pedal_transfer.json) · [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`

### Description

Taloneth is checking whether a drummer can fit in a second bass drum hit while both hands play the snare and the right foot is busy. The left foot must first finish holding the hi-hat cymbals shut. He compares a linked pedal that needs no sideways movement with a separate pedal and checks how much later the second hit becomes possible when the foot must travel.

### Implementation

The injected LimbPlanner checks authored LimbDemand reservations at 24 kHz across block widths 1, 127, 512 and 8192. StraightReach adds travel for the 90 mm transfer at 3000 mm/s after 720 frames of pressure. The linked pedal has zero separation.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The linked pedal frees at frame 720 and the separate one at 1440. Every valid path must keep both hands and the right foot assigned. This covers MOVE11 scheduling. Modal losses and joint timing estimates remain archived.

**Control** — One frame before each deadline the transfer must fail, even after the pressure hold ends on the separate pedal.

## Free the left hand for the final accent

Taloneth · [`taloneth_prepare_accent`](../../tests/fixtures/acceptance/percussion/taloneth_prepare_accent.json) · [MOVE03 — Prepare for an accent](../inspiration/luthier2-sticking.md) · `luthier2_sticking`

### Description

Taloneth is evaluating the hand assignments for a fast snare roll that ends with a strong left-hand accent. The drummer needs extra time to raise the stick for that last blow. He checks whether alternating hands leaves enough time, then gives the sixth stroke to the right hand to free the left earlier. He slows the roll to see when ordinary alternation works again.

### Implementation

The injected LimbPlanner checks authored LimbDemand reservations at 24 kHz across block widths 1, 127, 512 and 8192. StraightReach represents the extra 100 mm of lift and descent as 200 mm of travel at 2 mm/ms after 40 ms recovery and 30 ms ordinary preparation.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The final hand needs 170 ms. At 75 ms only moving stroke six to the right leaves that much time. At 90 ms strict alternation works. This checks feasibility with supplied distances. Preference optimization and lift height remain archived.

**Control** — Strict alternation at 75 ms must fail on tap7 with just 150 ms available.

## Check the disconnected tom-to-wire path

Taloneth · [`taloneth_wire_isolation`](../../tests/fixtures/acceptance/percussion/taloneth_wire_isolation.json) · [HIT07 — Hear a snare respond to a nearby tom](../inspiration/luthier2-snare.md) · `luthier2_snare`

### Description

Taloneth is checking whether a simulated drum kit can reproduce the buzz that a nearby tom sometimes sets off in the wires under a snare drum. He needs to distinguish a missing connection between the drums from a broken wire sound. He strikes the tom and listens to the isolated snare with its wires active and muted, then strikes the snare directly to check that the wires respond.

### Implementation

The injected PercussionKitFactory renders RockDrumKitDefinition outputs from MusicalPart events at 24 kHz. RockSnareDefinition routes prepared wire excitation and head resonance through SnareContactSum. Wire gain changes from unity to zero with the same event identities and seed.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`percussion_acoustics.py`](../../src/submediant/percussion_acoustics.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

A tom alone leaves exact silence on the isolated snare. Directly striking the snare produces two active heads and a wire difference above 1e-6 peak. The active tom stays bit-identical. This preserves the disconnected HIT07 baseline. Passive inter-drum transfer remains archived.

**Control** — A direct snare strike must expose the gain change so a dead wire path cannot pass the isolation test.

## Check the register during a two-finger change

Taloneth · [`taloneth_pad_order`](../../tests/fixtures/acceptance/pipe/pad_order.json) · [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`

### Description

Taloneth is helping a wind player avoid an unwanted pitch between two fingerings. One finger must uncover a hole while another covers a different hole, and the temporary combination can favor a different note. He compares opening first, closing first and moving both together. He checks which of the two lowest natural pitches lies nearer the intended 600 hertz at each intermediate fingering, giving the player a reason to try one order before another.

### Implementation

Use BoreSolver.impedance with four binary SidePorts on a 430 mm bore. Supply the three 8 ms snapshots of MOVE23 in that order, then the starting fingering. The together snapshot also represents the common destination.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Match the first two maxima on the 0.5 Hz grid exactly for all four snapshots. This tests passive fingerings only. Partial motion, breath and played register remain outside this check.

**Control** — Independent nodal admittance balance with a foot conductance nine times the bore conductance gives both peak bins. Closing first must make the upper resonance closer to 600 Hz. Jumping immediately to the destination misses both staggered cases.

## Separate flow harmonics from a steady leak

Taloneth · [`taloneth_reed_gate`](../../tests/fixtures/acceptance/pipe/reed_gate.json) · [AIR03 — Separate reed closure from leakage](../inspiration/luthier2-reed.md) · `luthier2_reed`

### Description

Taloneth is investigating whether a buzzy reed sound comes from a vibrating reed closing against its seat or from air leaking past it. The two causes would call for different adjustments. He keeps the blowing pressure steady, narrows the moving opening until it closes for half of each cycle and then lets a little air bypass it. He checks whether the leak changes the higher tones or simply raises the flow while the reed is closed.

### Implementation

ReedSolver.flow evaluates the prescribed nonnegative aperture plus leakage at 1500 Pa. Observe the normalized Fourier coefficients of one cycle and the root summed power in harmonics six through ten relative to the fundamental.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require exact closed sample counts, mean and first coefficient to the nearest nL/s and upper ratio of zero or 43557 ppm. Check both closed-flow floors. This isolates prescribed motion and leakage. AIR03 progressive contact and its refutation remain separate.

**Control** — An unclipped cosine has no upper harmonics. For a half-wave cosine the mean is 1/π, the first complex coefficient has magnitude 1/4 and even coefficients have magnitude 1/(π(n²−1)). The bypass adds a constant 750000 nL/s.

## Move a transmission notch without retuning the source

Taloneth · [`taloneth_side_notch`](../../tests/fixtures/acceptance/pipe/side_notch.json) · [AIR07 — Separate duct coupling from a pitch change](../inspiration/luthier2-tract.md) · `luthier2_tract`

### Description

Taloneth is trying to explain why a particular tone almost disappears in a model wind instrument. A closed side tube can reflect a wave that cancels sound in the main passage, so retuning the whole instrument could miss the cause. He sweeps the same range of tones through the main tube with three different side lengths and with the branch removed. He checks whether the missing tone follows the side tube.

### Implementation

BoreSolver.impedance loads an 8 mm radius duct with a matched outlet and a closed SidePort of half the radius. Remove the round trip through the lead and use pressure continuity to measure transmitted amplitude.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require nulls at 500, 400 and 250 Hz with gain below 1e−12 and peak gain above 0.99. Check midpoint gain to one part per million and power residual below 1e−12. Require disconnected minimum above 0.999999999999. AIR07 used a different lumped cavity and load.

**Control** — With no branch the whole band passes. A capped branch shorts the junction at a quarter wave. At 425 Hz continuity predicts gain equal to the reciprocal hypotenuse of one and one eighth of the tangent of branch phase.

## Check tuning along a slide movement

Taloneth · [`taloneth_slide_travel`](../../tests/fixtures/acceptance/pipe/slide_travel.json) · [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`

### Description

Taloneth is checking the tuning of a virtual brass instrument before asking a player to correct a slide gesture. As the slide lengthens the air path, the pitches that the tube naturally reinforces should fall in a predictable way. He checks the three lowest resonances at five positions along a 35 millimetre movement. These stationary readings tell him whether the instrument geometry itself could explain a tuning error.

### Implementation

Prescribe two equal cylindrical legs to BoreSolver.impedance at each mark, extending each by 8.75 mm per interval. Interpolate local maxima on a 0.5 Hz grid with the same foot resistance as the isolated valve routes.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At each mark require all three frequency estimates within 0.005 Hz and normalized peak magnitudes above 8.9. These MOVE24 snapshots exclude wave travel during motion, lip changes and tongue release.

**Control** — Odd quarter waves at 344 m/s predict a fundamental moving from 200 to 172 Hz. Substituting the final length at every mark misses all four earlier tunings.

## Check the loss of flow at a sustained outlet

Taloneth · [`taloneth_supply_drop`](../../tests/fixtures/acceptance/pipe/supply_drop.json) · [AIR05 — Share a finite air supply](../inspiration/luthier2-supply.md) · `luthier2_supply`

### Description

Taloneth wants to know why a held note might weaken when another note begins on an instrument that feeds several pipes from one air supply. Opening a second outlet can lower the pressure available to the first. He uses reported pressure drops for three kinds of air supply and compares the flow through the original opening with a steady-pressure control. The loss tells him when treating the pipes as independent would be misleading.

### Implementation

ReedSolver.flow measures each aperture and their combined area at a supplied common pressure. Set the original area for 200 mL/s at nominal pressure and the second for 100 or 300 mL/s.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require nominal flow to the nearest mL/s, original loss and extra delivery to the nearest µL/s and superposition error under 1e−7 µL/s. AIR05 peak sags are rounded inputs. This does not predict pressure or recovery time.

**Control** — Each flow scales by the square root of the remaining pressure fraction. A fixed regulator must leave the sustained flow unchanged even with full extra demand.

## Resolve resonances between two equal bins

Taloneth · [`taloneth_valve_peaks`](../../tests/fixtures/acceptance/pipe/valve_peaks.json) · [RE03 — Resolve equal-height peaks](../inspiration/luthier2-peak.md) · `luthier2_peak`

### Description

Taloneth is checking the tuning of a brass instrument whose valve sends air through a longer tube. A resonance can fall midway between two measured frequencies, making two equally strong readings look like two notes or shifting the apparent pitch. He estimates the first three peaks on both routes using neighboring readings and compares them with the pitches predicted from tube length. This helps him decide whether a small tuning discrepancy comes from the instrument or the measurement.

### Implementation

BoreSolver.impedance sweeps the two isolated routes with foot resistance one ninth of the tube impedance. The observer retains each maximum once and interpolates the neighboring magnitudes with a parabola.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require worst error below 0.005 Hz before bias and above 0.015 Hz with bias. Require raw error above 0.24 Hz, normalized peaks above 8.9 and three or one adjacent ties within 1e−10. This revisits RE03 endpoints only. AIR04 remains refuted.

**Control** — At 344 m/s a single route resonates at odd multiples of 86 divided by its length in metres. Shift the estimates by 0.02 Hz to check that the same limit catches a biased readout.

## Preserve a cymbal strike with shorter calculation blocks

Taloneth · [`taloneth_ride_blocks`](../../tests/fixtures/acceptance/playback/010_taloneth_ride_blocks.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is evaluating a virtual drum kit that prepares cymbal sounds in smaller chunks to limit how much it processes at once. He needs to know whether that change damages the long, fading ring of a ride cymbal. He plays a kick drum followed by the cymbal at two strengths, with and without extra damping. He checks that the shorter chunks were used and that the entire recording, including the fading tail, matches the original exactly.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. ShortPlateConfig selects the smaller blocks.

[`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

For velocities 0.45 and 0.70 crossed with damping 0 and 4 per second, require 2048 then 1024 frames per block, distinct render IDs and exactly equal nonzero PCM. This checks the CORE10 kit signal only. Timing remains open.

**Control** — Require a sample difference from a kick-only recording in the shared span. Check the effective chunk argument and distinct render IDs. The unchanged setup in taloneth_ride_control also matches audio.

## Detect an unchanged cymbal setup

Taloneth · [`taloneth_ride_control`](../../tests/fixtures/acceptance/playback/020_taloneth_ride_control.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is deciding what evidence to require before approving a change to how a virtual drum kit prepares cymbal sounds. Identical recordings could simply mean the kit ignored the new setting. He deliberately plays the same kick drum and ride cymbal twice using the original chunk size. The sound should match, but the unchanged processing records should show why these takes cannot establish that smaller chunks work.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. Both sessions use EquipmentStudioConfig.

[`percussion_preparation.py`](../../src/submediant/percussion_preparation.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

Require the same render ID and 2048 frames in both sessions, alongside nonzero identical PCM. These observations violate the shorter-block story even though its audio check would pass.

**Control** — Require a sample difference from a kick-only recording in the shared span. Use the default twice. Matching PCM must coexist with identical render IDs and unchanged block sizes.

## Keep each xylophone strike intact with smaller stored responses

Taloneth · [`taloneth_bar_storage`](../../tests/fixtures/acceptance/playback/030_taloneth_bar_storage.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth wants a virtual xylophone to store its prepared strike sounds more compactly without losing detail as a note fades. Using fewer bits to store each sample can change quiet sounds through rounding. He plays two bars with hard rubber and rosewood mallets, checks that the compact version really halves the bits per stored sample and compares each complete recording with the original. The delivered samples should match exactly.

### Implementation

CompactBarsConfig replaces the XylophoneKernelProvider through EquipmentStudio. PlaybackSessions observes each prepared kernel's sample width before the studio plays it.

[`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

For MIDI 69 and 76 with each mallet at velocity 0.45, require 64 then 32 bits per stored sample, distinct render IDs and exactly equal nonzero PCM. This checks CORE10 storage and sound independently of playback speed.

**Control** — The default preparation stores 64-bit kernels. Require a change in width and render ID even when PCM matches.

## Keep a prepared alternate hand available

Taloneth · [`taloneth_alternate_stick`](../../tests/fixtures/acceptance/player/taloneth_alternate_stick.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth is evaluating a drum part that moves between a snare and a floor tom faster than one hand can travel. Rejecting the passage outright would overlook a drummer who already has the other stick in position. He tries two mirror-image kit layouts and checks that the waiting hand can play the early hit and that either hand can play once the first has recovered and arrived.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Only the prepared alternate can hit early. At or after the same-hand recovery and travel boundary, both assignments must remain available. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

**Control** — Before the moving hand arrives, only the prepared alternate may strike.

## Release a hand or foot exactly on time

Taloneth · [`taloneth_drum_release`](../../tests/fixtures/acceptance/player/taloneth_drum_release.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth wants to catch impossible transitions in a drum part before handing it to a player. A hand gripping a crash cymbal to stop its ring cannot strike the snare, and a foot holding the hi-hat shut cannot play the bass drum. He checks when the snare hit becomes possible and whether a latch that holds the hi-hat closed frees the foot in time.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Reject the snare at frame 2399 and accept it at 2400. At frame 960 the left foot can play the kick only after the clutch transfer. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — The stroke one frame before release must fail even when a stroke at release succeeds.

## Reserve the right hand for the ride

Taloneth · [`taloneth_prepared_hand`](../../tests/fixtures/acceptance/player/taloneth_prepared_hand.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth is evaluating how a drum planner chooses which hand plays a note. A snare hit looks easy with either hand, but only the right hand can reach the ride cymbal that follows. He tries both assignments and checks that saving the right hand makes the passage possible. He also checks that the planner distinguishes a tom beyond reach from a kit whose distances are unknown.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The left hand must play the snare. Forcing the right hand blocks the ride. An unreachable hand must fail while missing reach information must yield an unknown result. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — A forced assignment blocks the ride. Compare it with the free assignment and the unknown layout.

## Identify a part that needs a second drummer

Taloneth · [`taloneth_simultaneous_hits`](../../tests/fixtures/acceptance/player/taloneth_simultaneous_hits.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth is checking whether a drum arrangement needs a second player. One drummer can strike the snare and ride cymbal while using both feet for the bass drum and hi-hat. He adds a floor tom hit at that same instant and checks that the planner flags the extra demand on the hands. He then assigns the tom to a second drummer to see whether the conflict clears.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Expect both hand orders for four contacts, a conflict at the fifth and both orders again with the additional player. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — Exhaust available limbs, then add a player and require both hand orders again.

## Find the earliest return of a drumstick

Taloneth · [`taloneth_stick_travel`](../../tests/fixtures/acceptance/player/taloneth_stick_travel.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth is evaluating whether a fast drum pattern stays playable when the floor tom moves farther from the snare. A stick needs time to recover even for a repeated hit, and reaching another drum takes longer. He checks both hands on mirrored kits, comparing a snare repeat with four tom positions. For each distance he tests the earliest allowed second hit and one instant before it.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Require minimum gaps of 480, 1680, 2880, 4080 and 1866 frames for the repeat, near, control, far and diagonal layouts. A premature second strike must fail. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

**Control** — Check mirrored routes against the frozen travel times, including the frame immediately before arrival.

## Identify the first return from the bridge

Taloneth · [`taloneth_bow_travel`](../../tests/fixtures/acceptance/reference/taloneth_bow_travel.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth is evaluating whether a virtual bowed string responds to where a musician places the bow. Each stroke sends a wave to the bridge, the support that carries the vibration into the instrument body. If the wave returns too soon, the bow can react to the string at the wrong moment. He doubles the bow’s distance from the bridge at three pressures and checks when the wave arrives and when its reflection first changes the signal.

### Implementation

SplitBow.render measures the incident bridge wave for a 240 Hz string at 24 kHz. Each short render starts with fresh state.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require arrivals at frames 12 and 24, first changes at 25 and 49, first velocity within 1e−13 and an identical 500-frame prefix. This verifies the IR06 timing and initial conditions only. The original complete STK captures remain private.

**Control** — The 96-frame delay splits at one eighth or one quarter. The first change follows two short trips and one tick. First amplitudes use exact rational evaluation of the STK bow table at speed 0.13.

## Reproduce each open course

Taloneth · [`taloneth_course_controls`](../../tests/fixtures/acceptance/reference/taloneth_course_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth is preparing comparison recordings for a virtual guitar. He needs a repeatable sound for every open string so that later changes in the instrument can be distinguished from differences between takes. He compares the open A string with each of the other five at equal plucking strength, then starts a fresh session. Each string should have a distinct recording and reproduce its own take exactly.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the guitar control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. Both pitch and course change here. The dry unison stage isolates course choice at fixed pitch.

## Check the source before comparing filters

Taloneth · [`taloneth_dry_unison`](../../tests/fixtures/acceptance/reference/taloneth_dry_unison.json) · [RE21 RE22 — Remove note-specific peaks from a correction](../inspiration/luthier2-smooth-transfer.md) · `luthier2_smooth_transfer`

### Description

Taloneth is deciding whether recordings of the same guitar note can be used interchangeably when evaluating a virtual instrument. A guitarist can reach the same pitch on several strings, each with a different sound. He plays that pitch on three strings at equal strength and compares the unprocessed recordings in pairs. If the differences persist when he repeats each take, he needs to keep track of the string as well as the note.

### Implementation

ReferenceVoices.pluck uses the original family bank at MIDI 52 with equal strength and speaking-length fraction. FamilyGuitarBank resolves each note by voice.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py)

### Validation

For the RE22 shared-mode assumption, require each pair to differ by more than 1e−5 relative L2 over 24000 samples and identical fresh repetitions per course. This preserves the refuted filter-transfer verdict. No external calibration is performed.

**Control** — Pair all three courses. A pitch-only render would be identical. Independently recreated sessions must reproduce each individual waveform.

## Replay a faster turntable

Taloneth · [`taloneth_speed_controls`](../../tests/fixtures/acceptance/reference/taloneth_speed_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth is preparing repeatable examples of surface noise from a virtual record player. He needs to know whether the turntable speed changes the stylus signal or whether he is simply hearing a new random pattern of dust. He starts from the same random sequence at 33⅓ and 45 revolutions per minute, then repeats both in a fresh session. The two speeds should give distinct recordings that each repeat exactly.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the surface control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. A renderer ignoring the edited control would fail the relative difference test.

## Preserve constant gain while removing narrow peaks

Taloneth · [`taloneth_stationary_level`](../../tests/fixtures/acceptance/reference/taloneth_stationary_level.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth is checking a tool that estimates how much louder one recording is than another across the range of pitches. A few strong overtones could fool the tool into recommending an unnecessary volume correction. He adds narrow peaks and dips to two known examples, one unchanged and one six decibels louder. The tool should remove those distractions while recovering each original level, even at the lowest and highest frequencies.

### Implementation

StationaryEnvelope.estimate processes a copy of the calibration ratio at 5 Hz spacing from DC through 12 kHz.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require at least 80% RMS reduction on contaminated grids, unchanged input and at most 1e−10 dB RMS residual on both the full and 175 Hz harmonic grids. REF20 measures synthetic magnitudes only.

**Control** — Use the known 0 and +6 dB targets before adding ±12 dB lines at 120, 220 or 390 Hz spacing. The raw contaminated error must exceed 2 dB RMS.

## Recover a broad spectral shape between harmonics

Taloneth · [`taloneth_stationary_shape`](../../tests/fixtures/acceptance/reference/taloneth_stationary_shape.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth wants to match the overall tone of a virtual instrument to a recording without copying the individual overtones of one particular note. He creates a smooth, known pattern of louder and quieter frequency ranges and hides it under sharp peaks and dips. He checks how closely the tool recovers the broad pattern across the spectrum and at the overtones of a different note, where a correction tied to the original note could fail.

### Implementation

StationaryEnvelope.estimate processes a copy of the calibration ratio at 5 Hz spacing from DC through 12 kHz.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require at least 80% RMS reduction on contaminated grids, unchanged input and at most 0.25 dB RMS residual on both the full and 175 Hz harmonic grids. REF20 measures synthetic magnitudes only.

**Control** — Use the known two-term sinusoidal curve before adding ±12 dB lines at 120, 220 or 390 Hz spacing. The raw contaminated error must exceed 2 dB RMS.

## Repeat a stopped cello note

Taloneth · [`taloneth_stopped_controls`](../../tests/fixtures/acceptance/reference/taloneth_stopped_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth is preparing comparison recordings to judge how a virtual cello responds as a player moves a finger along one string. If the sound changes unpredictably between takes, he cannot tell what the finger movement did. He bows D and four higher notes on the same string, then repeats the comparisons in a fresh session. Each higher note should differ from D and each recording should repeat exactly.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the cello control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. A renderer ignoring the edited control would fail the relative difference test.

## Separate key and strike changes

Taloneth · [`taloneth_strike_controls`](../../tests/fixtures/acceptance/reference/taloneth_strike_controls.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth needs dependable piano recordings to compare revisions of a virtual instrument. He could miss a broken touch response if he changed the note and the force of the strike together. Starting from middle C, he changes either the key or the force, then repeats the same gestures in a fresh session. Each edit should change the sound, and each unchanged gesture should produce the same recording again.

### Implementation

ReferenceVoiceConfig supplies dry ReferenceVoices for the piano control pair. Compare raw arrays before filtering or level matching.

[`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`luthier_reference_config.py`](../../src/submediant/luthier_reference_config.py)

### Validation

Require nonzero finite one-second signals at 24 kHz, identical fresh repeats and relative L2 change above 1e−5. This checks the native REF14/16 inputs only. Private calibration and transfer scores remain outside this test.

**Control** — A repeated identical gesture in a separate session must match sample for sample. A renderer ignoring the edited control would fail the relative difference test.

## Tell a repeated note from a spread chord

Pete · [`pete_attack_boundary`](../../tests/fixtures/acceptance/room/pete_attack_boundary.json) · [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`

### Description

Pete is setting up a virtual recording room that absorbs more reflected sound during fast passages. If the system counts the strings of one chord as separate beats, it can make a slow performance sound unexpectedly dry. He plays two strings 30 milliseconds apart, then widens the gap slightly or repeats the same string. Only the first pair should count as one chord, and the timing of the room echoes should stay fixed.

### Implementation

GroupedRoom and PerformanceRoom select absorption from a dry and lively pair. RoomCaptureCompiler compiles the direct and six reflected paths for a fixed omni microphone.

[`luthier_room.py`](../../src/submediant/luthier_room.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`room_capture.py`](../../src/submediant/room_capture.py)

### Validation

Require grouping at 30 ms on distinct strings. At 31 ms or on one repeated string require the early band gains to differ from the grouped treatment while propagation delays stay fixed.

**Control** — At one-second intervals the chord selects 0.2 absorption. Separate attacks with a short median interval select 0.65.

## Follow the null as the source moves off axis

Pete · [`pete_patch_delay`](../../tests/fixtures/acceptance/room/pete_patch_delay.json) · [BODY04 — Identify directional cancellation](../inspiration/luthier2-direction.md) · `luthier2_direction`

### Description

Pete is choosing a microphone position for an instrument whose surface vibrates in two places. Sound from the farther spot arrives later, so the two waves can partly cancel at some pitches. He wants to know whether representing both spots by a single source would conceal that effect. He places the pair at four positions relative to the microphone and compares how well each representation predicts the combined signal at three frequencies.

### Implementation

RoomCaptureCompiler supplies direct distances, gains and delays with reflections disabled. The adapter sums the two signed phasors at the microphone.

[`room_capture.py`](../../src/submediant/room_capture.py) · [`room_capture_model.py`](../../src/submediant/room_capture_model.py)

### Validation

For the stationary BODY04 geometry require relative complex error below 1e−9 against independent spherical spreading at 137, 681 and 2100 Hz and delay error below 1e−10 frame. Require lower error than the collapsed control at every frequency. Moving-source Doppler remains outside scope.

**Control** — Compare the resolved pair with a single center source driven by the sum of both velocities.

## Cancel two opposing patches on the centerline

Pete · [`pete_patch_null`](../../tests/fixtures/acceptance/room/pete_patch_null.json) · [BODY04 — Identify directional cancellation](../inspiration/luthier2-direction.md) · `luthier2_direction`

### Description

Pete is investigating a weak microphone signal in a virtual studio before he decides to turn up the gain. Two parts of an instrument can push air in opposite directions and cancel each other at the microphone. He puts two equally strong sources at the same distance from it and reverses one. Opposing motion should produce silence, while matching motion should give twice the amplitude of one source.

### Implementation

RoomCaptureCompiler supplies direct distances, gains and delays with reflections disabled. The adapter sums the two signed phasors at the microphone.

[`room_capture.py`](../../src/submediant/room_capture.py) · [`room_capture_model.py`](../../src/submediant/room_capture_model.py)

### Validation

For the stationary BODY04 geometry require relative complex error below 1e−9 against independent spherical spreading at 137, 681 and 2100 Hz and delay error below 1e−10 frame. Check the normalized amplitude to ten decimals at 2100 Hz.

**Control** — Equal distances predict zero or twice one patch by symmetry.

## Keep a rolled chord in the same room

Pete · [`pete_rolled_chords`](../../tests/fixtures/acceptance/room/pete_rolled_chords.json) · [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`

### Description

Pete is preparing a recording in a virtual room that adjusts its echoes to the pace of the music. A guitarist can sound the strings of a chord one after another without changing the tempo. Pete wants that gesture to leave the room sound consistent. He plays five chords at four tempos, comparing three staggered string attacks with one simultaneous attack per chord. The reflected sound should follow the spacing between chords in both versions.

### Implementation

GroupedRoom and PerformanceRoom select absorption from a dry and lively pair. RoomCaptureCompiler compiles the direct and six reflected paths for a fixed omni microphone.

[`luthier_room.py`](../../src/submediant/luthier_room.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`room_capture.py`](../../src/submediant/room_capture.py)

### Validation

For all twelve A01 patterns require the selected absorption to nine decimals, maximum band gain deviation below 1e−12 and delays within 1e−10 frame. This checks propagation data before microphone filtering.

**Control** — Compare with a single onset per chord. Counting individual attacks should give different wall gains above 100 ms. Single-onset controls must agree in both selectors.

## Check the drumstick after a hit

Taloneth · [`taloneth_checked_tip`](../../tests/fixtures/acceptance/stick/checked_tip.json) · [MOVE05 — Check the stick after the first hit](../inspiration/luthier2-rebound.md) · `luthier2_rebound`

### Description

Taloneth is planning a drum roll. A drummer can let the stick bounce or tighten the grip after it leaves the drumhead. Bringing the stick back sooner might help fit the next note into the roll, but a weaker second hit could spoil the accent. Taloneth compares those choices at three striking speeds while keeping the first impact identical.

### Implementation

TipFlight advances a 40 g tip at 24 kHz with restitution 0.6, downward drive 24 m/s² and drag of 0 or 12 per second after impact. Measure height, return time, both contact impulses and grip impulse up to the apex.

[`stick_motion.py`](../../src/submediant/stick_motion.py)

### Validation

At 1, 2 and 3 m/s match time within one frame, height within 1 µm and each impulse within 1 µN s. Require unchanged first impulse, lower apex, earlier return, smaller second impulse and less timing error than the free prediction in each checked case. This is a fixed plane bound without hand or head motion.

**Control** — Check free flight against a parabola. For the checked flight solve the continuous linear drag equation and find its next zero after the apex. Predict grip impulse from mass times drag rate times apex height.

## Distinguish a rimshot from two simultaneous strikes

Taloneth · [`taloneth_rim_arrival`](../../tests/fixtures/acceptance/stick/rim_arrival.json) · [MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke](../inspiration/luthier2-stroke.md) · `luthier2_stroke`

### Description

Taloneth is arranging an accent on a snare. One stick can reach the rim and head together, or a second stick can hit the rim at the same instant. That difference determines whether the other hand is free for the next note. He varies the strike position and shaft angle to find when the rim would intercept the stick first and checks how the contact patch excites the drumhead.

### Implementation

StickGeometry.rim_delay compares a radial shaft moving at 2 m/s with a rim 5.4 mm above a head of radius 180 mm. MembraneProjection projects a circular patch of radius 5% onto four angular orders with two radial roots each.

[`stick_motion.py`](../../src/submediant/stick_motion.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Match every signed delay to the rounded frame and distinguish one from two sticks even at zero delay. Match all eight signed mode pairs within 1e−8 at each slope and distance. The 18 cases predict nominal intersections before reaction forces.

**Control** — Compare with frozen plane intersection times at 24 kHz and order-20 disk quadrature. Explicit triggers alone miss all nine one-stick rim events. Repeat each approach with a separate coincident rim command.

## Check stick clearance throughout a drum stroke

Taloneth · [`taloneth_shaft_clearance`](../../tests/fixtures/acceptance/stick/shaft_clearance.json) · [MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke](../inspiration/luthier2-stroke.md) · `luthier2_stroke`

### Description

Taloneth is choosing a hi-hat stand height for a drummer playing the snare at the same time. The sticks cross when seen from above, yet one may pass safely over the other. He checks four heights with the hands crossed and again with each hand directly behind its drum. He needs to know when to change the layout to avoid a collision and how far the wrists must travel.

### Implementation

StickGeometry finds the closest points of two horizontal Shaft segments in plan and the minimum vertical separation over a linear descent lasting 1200 frames. The 300 mm sticks have 7 mm radii. Use half the hi-hat shaft bearing as the prescribed torso yaw.

[`stick_motion.py`](../../src/submediant/stick_motion.py)

### Validation

At 8, 14, 20 and 60 mm stand heights match clearance, both wrist travels and yaw within 1e−9 m or rad. Only the crossed 8 mm case overlaps. Touching at 14 mm is clear. This removes three false alarms on fixed vertical approaches and excludes arm collisions.

**Control** — A plan view flags all four crossings. Check midpoint separation for crossed paths and 180 mm lateral spacing otherwise. The smaller of stand height and 40 mm sets the minimum vertical gap.

## Trace each drum contact back to a hand command

Taloneth · [`taloneth_tap_ancestry`](../../tests/fixtures/acceptance/stick/tap_ancestry.json) · [MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke](../inspiration/luthier2-stroke.md) · `luthier2_stroke`

### Description

Taloneth hears two closely spaced drum hits and wants to decide how many hand movements to schedule. Two deliberate strokes can sound at the same times as a single stroke that rebounds. Treating each bounce as a new command could occupy a hand needed elsewhere. He compares a single hit, a grace note and accent, two independent hits, a double bounce and two kinds of buzz roll.

### Implementation

StickContacts carries TipFlight state across 127 and 512 frame blocks at 24 kHz. Commands give hand, initial frame, incoming speed in m/s and drive length in frames. A 40 g tip rebounds at 60% speed under 24 m/s² downward drive with no drag.

[`stick_motion.py`](../../src/submediant/stick_motion.py)

### Validation

Require identical block results and exact frames, gaps, overlap of adjacent 480-frame windows, contact counts and command indices in six cases. Match impulses within 1 µN s. Overlap measures timing only. The four-hit buzz and the staggered eight-hit roll must preserve their different origins.

**Control** — One contact per command misses three rolls. For speed v, contact n starts at rounded offset 3000v(1−0.6ⁿ) before the drive cutoff and has impulse 0.064v × 0.6ⁿ N s. Compare every contact with this geometric series.

## Join two pitches without a second pick

Taloneth · [`taloneth_cedar_linked_attack`](../../tests/fixtures/acceptance/strings/cedar_linked_attack.json) · [MOVE16 XS05 — Join notes without repicking](../inspiration/luthier2-legato.md) · `luthier2_legato`

### Description

Taloneth is evaluating a virtual electric guitar for a phrase a player picks just once. The finger then changes pitch while the string keeps ringing. A fresh attack at each written pitch would make a smooth gesture sound like separately picked notes. He compares a long slide, several joined slides and a bend in both directions, checking for one pick contact and continuous vibration all the way to the target pitch.

### Implementation

ExpressiveCedarBank builds Cedar release pitch knots and handling events. The observer samples pitch_phase and counts the first frame beyond each half-semitone threshold. The observer also reads contact events, terminal age and accumulated phase at every sample.

[`cedar_native.py`](../../src/submediant/cedar_native.py) · [`string_handling.py`](../../src/submediant/string_handling.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

For the native MOVE16 slide and bend controls require one pick contact, age 1230 frames, the requested terminal MIDI pitch and phase mismatch below 1e−9 rad. Hammer-ons, pull-offs and mute-position energy remain separate archived trials.

**Control** — Sum instantaneous frequencies independently at 24 kHz. A fresh attack at a segment boundary would reset the age, break phase or add an extra contact.

## Distinguish a bend from a moving finger

Taloneth · [`taloneth_cedar_slide_motion`](../../tests/fixtures/acceptance/strings/cedar_slide_motion.json) · [P30a/b — Hear each crossed fret once](../inspiration/luthier2-slide.md) · `luthier2_slide`

### Description

Taloneth is checking how a virtual electric guitar plans finger movement. A player can reach the same pitch by sliding along the string or bending it sideways, but only the slide should schedule travel along the frets. He compares a five-semitone slide with five joined steps and a bend in each direction. He checks when the pitch changes and when the model schedules finger travel so he can spot misplaced handling sounds.

### Implementation

ExpressiveCedarBank builds Cedar release pitch knots and handling events. The observer samples pitch_phase and counts the first frame beyond each half-semitone threshold.

[`cedar_native.py`](../../src/submediant/cedar_native.py) · [`string_handling.py`](../../src/submediant/string_handling.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

After the 480-frame lead, require P30 threshold frames 75, 225, 375, 525 and 675. The original single slide schedules movement once at entry and the linked slide at 150-frame intervals. This measures native handling only. The archived interior loss pulses are outside the check.

**Control** — The matched bend passes all five pitch thresholds but must schedule no movement. Freeze the native movement times separately from pitch thresholds.

## Measure natural decay before touching the string

Taloneth · [`taloneth_ringing_string_reference`](../../tests/fixtures/acceptance/strings/ringing_string_reference.json) · [STR02 — Land a finger on a ringing string](../inspiration/luthier2-landing.md) · `luthier2_landing`

### Description

Taloneth wants to measure how much a finger landing on a guitar string quiets it. Some energy disappears naturally while the string rings, and counting that loss against the finger would exaggerate its effect. He pulls an open string aside and lets it go without touching it again. At four points in the vibration he measures how much energy the vibration near twice the main pitch loses over the next three milliseconds to establish a baseline.

### Implementation

GuitarPhysicsCompiler supplies frequency and decay for the unloaded steel-six scale from ModelingRequest. A two-state matrix exponential advances the measured mode for the free-decay comparison.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py)

### Validation

Require the compiled frequency rounded to 164853 mHz. Check incoming and final energies at ages 0, 18, 36 and 54 frames to the nearest pJ. This validates the free comparator only. Finger resistance and pick separation remain archived.

**Control** — Use the closed-form free response frozen in STR02 at dec7828, with 0.1 mm initial displacement and zero initial speed. Test all four phases to expose a hidden reset to the original displacement.

## Keep both histories through a mid-note change

Taloneth · [`taloneth_switch_at_rest_of_note`](../../tests/fixtures/acceptance/strings/switch_at_rest_of_note.json) · [W01 — Change a component mid-note](../inspiration/luthier2-experiments.md) · `luthier2_fault`

### Description

Taloneth is evaluating how a virtual guitar introduces a fault such as tuning drift while a note rings. An abrupt switch can add a jump to the recording that could be mistaken for part of the fault. He plucks two strings separately, changes one property at a time and compares a gradual blend with an immediate switch. He checks how large the jump is and whether the rest of the note matches a guitar already in the changed condition.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. FaultBank switches filtered histories while SmoothSwitch supplies the weights.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

Recover the ten W01 peak step reductions to 0.01 percentage point and match the full envelope within 1e−14 full scale. Require exact tail, block, mint and seed replay. Six of ten met the original 90% target. The refutation stands, including the worsening under tuning drift on string four.

**Control** — Splice the two static histories abruptly at frame 601. Compare the scheduled output with a sine-squared envelope and replay it in 337-frame blocks.

## Check whether a switch has enough lookahead

Taloneth · [`taloneth_switch_headroom`](../../tests/fixtures/acceptance/strings/switch_headroom.json) · [RE06 — Bound the largest switch artifact offline](../inspiration/luthier2-minimax.md) · `luthier2_minimax`

### Description

Taloneth is assessing whether a guitar recording can blend into a version with a fault while the same note keeps ringing. If the two recordings differ sharply, forcing a quick blend can create a sudden jump. Before choosing a switch time, he examines the upcoming samples of both recordings to see whether a complete blend can fit within a limit on each step. He shortens the window until the available time is insufficient.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. Apply SmoothSwitch weights offline at each absolute start to two independent filtered recordings. This measures the envelope separately from scheduled playback. For each upcoming sample divide one tenth of the abrupt contribution by the absolute history difference and cap at 1/120. A zero difference admits the full cap.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

Require capacity above one at all 320 RE06 positions with 480 frames of lookahead and below one on the short control. This checks offline feasibility on live histories only. The optimizer and its achieved peak remain archived.

**Control** — With only 119 samples even a free transition has capacity below one. Check the incumbent cosine against the independently archived CORE05 relative counts.

## Find changes hidden by a single switch time

Taloneth · [`taloneth_switch_phase_grid`](../../tests/fixtures/acceptance/strings/switch_phase_grid.json) · [CORE05 — Identify clicks hidden by a single switch time](../inspiration/luthier2-fade.md) · `luthier2_fade`

### Description

Taloneth is evaluating a gradual way to introduce faults into a virtual guitar while a note rings. Two recordings can happen to match at the instant of a switch, making even an abrupt change look unusually smooth. To avoid recommending a blend on the strength of one lucky start, he tries five faults at sixteen points in the vibration of each string, early and late in the note. He counts when blending reduces the jump and when it makes the jump larger.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. Apply SmoothSwitch weights offline at each absolute start to two independent filtered recordings. This measures the envelope separately from scheduled playback. Measure the maximum absolute product of weight increment and simultaneous endpoint difference.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

At 24 kHz, all 320 cosine transitions must cover both endpoints monotonically and stay within 0.0001 full scale. Require lower worst contribution for each group and the archived counts for both 90% reductions and regressions, totaling 185 and 85 respectively. This excludes underlying waveform motion and perceived clicks.

**Control** — Use the abrupt difference at each start and the per-group counts frozen by the CORE05 comparison at dec7828. A constant endpoint or unchanged abrupt switch cannot improve the worst step.

## Check whether a longer air path delays a flute entrance

Taloneth · [`taloneth_flute_travel`](../../tests/fixtures/acceptance/transit/flute_travel.json) · [AIR02 — Predict the first sound after a breath](../inspiration/luthier2-jet.md) · `luthier2_jet`

### Description

Taloneth is checking when a virtual flute will sound after a player begins blowing. A musician needs that delay to place the first note on the beat. It seems reasonable to allow more time for air to cross a wider gap between the lips and the flute edge. He sets the timing from one breath and compares that rule with a fixed delay on six other breaths, with and without added hiss. He checks which rule comes closer and whether the wider gap actually makes the note start later.

### Implementation

JetClock uses half the pressure rise time plus an offset and the travel time from JetTransit. Set the offset on the 20 ms, 8 mm observation alone. Read each independently labeled hiss setting from the pinned Pajupilli observations. The measured speed at half pressure is an input.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

In each group require six held attacks, three earlier long-gap observations against zero predicted and no pitch errors over half an octave. Check the offset and every absolute timing error rounded to microseconds. Preserve the AIR02 refutation. Median error increases from 6.000 to 7.201 ms instead of falling by over 1 ms. The two hiss settings have identical rounded observations and do not double the independent sample count.

**Control** — Keep the calibration pitch and a constant 14 ms offset for the fixed prediction. The recorded onset order at 6 and 10 mm checks the sign of the travel effect independently of the pooled error.

## Identify a breath before the flute begins to sound

Taloneth · [`taloneth_jet_prefix`](../../tests/fixtures/acceptance/turbulence/prefixes.json) · [XA23 — Observe turbulence before onset](../inspiration/luthier2-turbulence.md) · `luthier2_turbulence`

### Description

Taloneth wants to know whether a flute simulator can distinguish two breaths that build at the same speed. A timing forecast would be useless to a player trying to enter on the beat if it depended on hearing the note first. He measures the direction and strength of tiny air disturbances during the first six milliseconds of each breath. He looks for the same pattern in a second run with added hiss, then deliberately pairs different breaths. He checks that only the right pair matches and that the measurements end before the earliest sign of the note.

### Implementation

JetSignature converts dry velocity sums and squared sums from six successive 48-frame windows at 48 kHz into signed means and RMS speeds. Match the Pajupilli 6 mm observations by grid, aim, seed and ramp. Compare the cutoff separately with the left ends of the pressure, dry sound and hiss-on sound crossing brackets at 5%, 10% and 20%.

[`wind_turbulence.py`](../../src/submediant/wind_turbulence.py)

### Validation

Require all 714 pairs across 92 conditions to agree within 1e−10 m/s. Every rotated match must miss by over 1e−6 m/s and all 12 groups must improve over their average. The earliest brackets begin at frames 364, 521 and 476, leaving at least 76 frames after the cutoff. This checks measurement on the original development set. It cannot establish predictive accuracy.

**Control** — Use independent hiss-on means and RMS speeds. Within each aim and ramp, rotate the breaths by one position and compare with the average dry signature. Keep separate totals for each grid and aim.

## Keep an organ tone turning across overlapping keys

Taloneth · [`taloneth_tonewheel_contacts`](../../tests/fixtures/acceptance/wheel/tonewheel_contacts.json) · [AIR08 — Share rotating tone sources](../inspiration/luthier2-wheel.md) · `luthier2_wheel`

### Description

Taloneth is testing a virtual organ for a player who holds one key while tapping another. Inside the organ, spinning wheels generate tones even when no keys are down. At the ends of the keyboard two keys can connect to the very same wheel. Restarting that wheel for the second key could make the held tone fade unexpectedly. A little sound also leaks in from a neighboring wheel, whose pitch depends on where it sits. Taloneth varies the delay between keys and checks both sounds against uninterrupted rotation through the overlap and release. This tells him whether the player can rely on a steady held tone.

### Implementation

TonewheelBank reads 24 wheels at 24 kHz, starting at 110 Hz and ascending in equal semitones. Drawbar offsets of −12, 0 and 12 fold by octave into slots 12–35. The leakage donor is seven slots ahead cyclically. Mix gains 1 and 0.7 with 0.02 leakage per contact. Open the second gate at frame 11, 43 or 127 and close it 512 frames later.

[`tonewheel.py`](../../src/submediant/tonewheel.py)

### Validation

Match six carrier and donor addresses. At ages 0, 31 and 511 frames per gate beat reset in all 18 overlaps, with errors below 1e−9 rad and 1e−9 dB. Match reset peaks to a microradian and a millionth of a dB. Keep both complex signals within 1e−9 of the analytical sum across every frame, including release. This checks a synthetic bus before any organ effects.

**Control** — Use fixed wiring addresses and direct complex exponentials at absolute time. Restarting the second tone and its donor on contact gives the archived phase and level errors. Moving the donor to the next pitch would give the wrong route even at unchanged level.

## Distinguish a shared organ drive from a wobbling wheel

Taloneth · [`taloneth_tonewheel_ripple`](../../tests/fixtures/acceptance/wheel/tonewheel_ripple.json) · [AIR08 — Share rotating tone sources](../inspiration/luthier2-wheel.md) · `luthier2_wheel`

### Description

Taloneth is deciding how to imitate the slight pitch drift of an aging electric organ. Its spinning wheels generate different pitches. If the drive speeds up and slows down, several tones should move together, while a fault on one wheel should leave other tones alone. A model that applies one wobble everywhere could make a whole chord sway when the player expects a single unsteady note. Taloneth compares two distant wheels under both faults and checks how closely their timing changes follow each other before choosing which controls to offer.

### Implementation

TonewheelBank integrates sinusoidal speed ripple at sample midpoints over one second at 24 kHz. Read wheels 12 and 35 without leakage. Subtract uniform phase after unwrapping. Use 0.015 rad phase amplitude on both wheels.

[`tonewheel.py`](../../src/submediant/tonewheel.py)

### Validation

Require correlation above 0.999 for the common 5 Hz drive and absolute correlation below 0.001 for 3 Hz and 7 Hz local faults. Each deviation must have standard deviation over 0.001 rad and differ from the analytical ripple by less than 1e−7 rad. This isolates timing and excludes pickup amplitude changes.

**Control** — Compare the measured phase deviations with integrated sine curves at the commanded rates. Varying the two rates independently catches an implementation that always applies the same drive to both wheels.

## Measure the effect of sealing the middle hole

Taloneth · [`taloneth_fingered_bore`](../../tests/fixtures/acceptance/wind/fingered_bore.json) · [AIR01 — Change fingering without rescaling the tube](../inspiration/luthier2-holes.md) · `luthier2_holes`

### Description

Taloneth is checking whether a virtual woodwind gives the player distinct tuning choices. Opening a finger hole changes how far a pressure wave travels even though the instrument stays the same length. He tries three holes open, all closed and only the middle one closed. He compares the five lowest resonances in each case with independent predictions so that a plausible lowest note cannot hide a mistake in the higher notes.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics receives four BoreSection values with SidePort chimneys at 220, 280 and 340 mm.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Match the first five strict maxima in order on the AIR01 quarter-hertz grid. Targets come from the independent nodal solver in luthier_holes_study.target at dec7828. The comparison covers peak locations only.

**Control** — Use peak locations frozen from the independent nodal solution across different fingerings.

## Recover the direction of a displaced air jet

Taloneth · [`taloneth_jet_aim`](../../tests/fixtures/acceptance/wind/jet_aim.json) · [P69a/b — Measure jet aim independently](../inspiration/luthier2-offset.md) · `luthier2_offset`

### Description

Taloneth is evaluating how a virtual flute directs a player’s breath across the blowing edge. He needs to tell an off-center stream of air from a change in how strongly the stream responds. He nudges the stream equally in both directions at several starting positions and repeats the test at a different sensitivity. The paired responses should reveal the original aim, including which side of the edge the stream favored.

### Implementation

JetAperture.transfer and JetAperture.offset_from_pair in submediant.wind_acoustics observe static deflections and infer their signed bias at known scale.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

For the P69a hyperbolic tangent response, require zero idle flow, zero even response at center and opposite even signs for opposite offsets. Recover the normalized offset within 1e−12. This excludes filter history and the cubic law.

**Control** — Give the estimator only the scale and the measured pair. Use the centered jet as a null control.

## Keep the jet phase across short measurement blocks

Taloneth · [`taloneth_jet_phase`](../../tests/fixtures/acceptance/wind/jet_phase.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth wants to compare the first moments of a flute player’s breath. The air can already be moving in either direction when a recording begins, and a meter that loses track of timing between short recordings could reverse that interpretation. He feeds the meter a known oscillation starting at four points in its cycle and checks that it recovers the correct motion from six consecutive one-millisecond pieces.

### Implementation

JetQuadrature.measure in submediant.wind_acoustics projects a known unit cosine onto a single clock across successive velocity blocks.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Use the XA24 calibration at 1310 Hz and 48 kHz. Require all 288 samples and both coefficient errors at most 1e−10 m/s at each starting phase. This calibrates the meter only. It makes no prediction about a noisy attack.

**Control** — Compare measured quadrature with the analytic sine and cosine coefficients at each starting phase.

## Reverse a pressure drop across a clamped reed

Taloneth · [`taloneth_signed_reed_flow`](../../tests/fixtures/acceptance/wind/signed_reed_flow.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth is testing how a virtual reed mouthpiece resists airflow. A pressure wave returning toward the player can reverse the flow, and a model that always pushes air forward would give the wrong response. He fixes the opening at several widths, reverses the pressure and adds resistance. The flow should change direction without changing magnitude on reversal, and the resistance should slow it equally both ways.

### Implementation

ReedSolver.flow in submediant.wind_acoustics computes volume flow for a signed pressure drop and a quadratic series loss.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

For P74a, bracket the sum of pressure losses at density 1.2 kg/m³. Require exact reversal, so the two signed lower bounds together enforce relative error at most 1e−10. Compare zero and positive losses at each opening. Blade motion and bore loading are outside this check.

**Control** — Use the signed analytical pressure-loss bounds, including a no-loss reference and reversed pressure.

## Distinguish a wider tube from a longer one

Taloneth · [`taloneth_tube_dimensions`](../../tests/fixtures/acceptance/wind/tube_dimensions.json) · [WIND01 — Validate a passive tube](../inspiration/luthier2-bore.md) · `luthier2_bore`

### Description

Taloneth needs to choose which dimension to change when tuning a virtual wind instrument. A stronger pressure response can make a resonance more prominent without changing its pitch. He doubles the radius of an ideal tube, then restores the radius and adds a quarter to the length. He checks that the wider tube weakens the pressure peaks while the longer tube moves them to lower frequencies.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics measures a cylindrical BoreSection with a resistive foot load equal to one ninth of its characteristic impedance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

WIND01 predicts three strict peaks between 20 and 1100 Hz. Check all peak bins and the first magnitude rounded to the nearest Pa s/m³. Doubling radius quarters the magnitude. Lengthening lowers each frequency by 20%. This stage excludes file import and phase.

**Control** — Doubling the radius must quarter the peak magnitude. Compare the resonance bins to the frozen tube predictions.

## Archive entries awaiting a first stage

Every historical entry has a first stage. See the [partial migration checklist](luthier2-partial-migrations.md) for outstanding comparisons.
