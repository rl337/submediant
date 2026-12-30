# Luthier2 acceptance stories

Generated from [authored stages](../../tests/fixtures/acceptance). Run `PYTHONPATH=src:tests python -m acceptance sync` to regenerate.

The suite contains 491 stages. New claims account for 219 stages. Historical comparisons account for 272 stages from 101 of 101 [historical entries](../requirements/stories/luthier2-experiments.md). Passing a stage establishes only its stated claim. Historical verdicts remain separate.

See the [partial migration checklist](luthier2-partial-migrations.md) for review status and evidence limits.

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

Taloneth is checking the measuring tool he uses to judge how the ends of virtual wind instruments affect tuning. A tiny error introduced by the tool could look like a real change at the opening. He starts with an ideal open tube whose end cannot build up pressure, then adds a small known effect from moving air. He checks that the tool reads zero in the first case and detects the change in the second. He repeats the measurement for a plain pipe and an opening set into a flat plate to ensure the same tool still distinguishes real changes.

### Implementation

PipeBoundary.reflection supplies the exit load. BoreSolver.impedance propagates through the 430 mm cylinder. Removing the round trip recovers the normalized resistance and reactance scaled by (ka)² and ka respectively. WindRadiation.observe repeats all three boundary sweeps and the adapter directly inverts the pressure and flow transfer.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`wind_radiation.py`](../../src/submediant/wind_radiation.py)

### Validation

Across 96 bins from 22.5 to 497.5 Hz require RE10 scaled inversion errors at most 1e−9. Without bias require scaled components below 1e−9 and inlet error below 1e−10 relative. Retain the original strict reductions in the pinned report. Require lower resistance error on all three loads and lower reactance error on nonzero loads, both within 0.01. Keep original and current release reactance errors within 1e−9. Limit reflection magnitude to 1 + 1e−12. This tests numerical resolution only.

**Control** — Compare the ideal response with i tan(kL). Inject an imaginary load of 1e−6 times ka and require a detectable failure of the analytical zero. Verify the digest of the original paired WIND08 report and compare each boundary with its fixed-load errors.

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

At 1.15 and 1.30 times 3000 Pa require zero sealed flow and the predicted bypass flow to the nearest nL/s. Require parallel flow residual at most 1e−12 m³/s. This isolates the P74b stop condition before the separate moving reed and harmonic comparisons.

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

## Distinguish pressure recovery from a gain in energy

Taloneth · [`taloneth_diffuser_pressure`](../../tests/fixtures/acceptance/air/diffuser_pressure.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth sees a higher pressure farther along the widening passage of a virtual reed instrument. He wants to know whether the model is creating energy or the air is simply slowing down. He compares pressure readings at five positions for two flow rates, first with a smooth lossless passage and then with resistance. He needs a way to identify real losses before using pressure readings to tune the instrument.

### Implementation

ReedSolver.diffuser returns static pressure rise and total pressure loss in a passage whose radius increases linearly from 1 to 2 mm. Impose steady flows of 20 and 40 cm³/s. Compare zero and 0.6 local dynamic heads of loss per unit fractional length.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across 20 taps match both pressures within 1e−9 Pa. Require increasing static pressure in every case, increasing total loss with resistance and loss within 1e−9 Pa of zero otherwise. No transient flow or measured bore is involved.

**Control** — Integrate the static pressure gradient and total loss independently. Treating a static rise as a negative loss must give a worse estimate at all four nonzero taps on each branch.

## Test whether retuning can stand in for a changed bassoon bore

Taloneth · [`taloneth_reed_spacing`](../../tests/fixtures/acceptance/air/reed_spacing.json) · [P74a P75b P84a — Separate reed motion from bore geometry](../inspiration/luthier2-reed-geometry.md) · `luthier2_reed_geometry`

### Description

Taloneth is designing a virtual bassoon. A narrow inlet, a wider return bend and longer passages to the finger holes can all shift its lowest resonance. Retuning a plain tube to match that resonance might still leave the upper notes out of tune. He changes the sections separately and together, repeats the comparison with a finger hole open and closed, and checks how the higher resonances line up before deciding whether to simplify the bore.

### Implementation

BoreSolver.impedance propagates pressure and flow along six cylindrical sections with two side holes over 2.4 m. Compare a uniform tube, a narrower inlet, a wider return, longer chimneys and all changes together at 4096 frequencies from 20.125 Hz in 0.25 Hz steps.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Keep relative complex error within 1e−8 and all five peaks within 0.25 Hz. Require neutral agreement within 1e−8 and strictly lower complex and higher-peak pitch errors than retuning in every changed case. The unfolded model excludes bend losses and measured instruments.

**Control** — Independently solve the flow balance at seven junctions. Scale the uniform response to match only the first peak. Check its mean absolute error for peaks two through five against the archived hundredths of a cent.

## Separate bellows direction from the effect of opening a second rank

Taloneth · [`taloneth_bellows_turn`](../../tests/fixtures/acceptance/airpaths/bellows_turn.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears an accordion hesitate when the player reverses the bellows. A second set of reeds also makes the sound pulse because its tuning differs slightly. He wants to know whether the changed response comes from the reeds selected by direction or from the extra air they draw together. He compares one and two sets under steady regulation before letting them share a limited supply.

### Implementation

ReedBank reverses signed pressure through zero and samples FreeReed growth with one and two ranks. WindSupply adds demand at full pressure with independent and common feeds.

[`wind_paths.py`](../../src/submediant/wind_paths.py) · [`air_supply.py`](../../src/submediant/air_supply.py)

### Validation

Require identical onset bins with at least 10 Pa directional separation, solo tuning and beat errors below 1e-5 Hz, directional beat contrast above 0.5 Hz and a shift above 0.001 Hz with over 100 Pa sag. Growth estimates instability rather than audible onset.

**Control** — Compare first positive growth and frequency differences against independently derived polynomial roots and an adaptive supply solution. Forcing the pressure to stay positive hides the reversal.

## Keep the ringing note through a bagpipe ornament

Taloneth · [`taloneth_chanter_cut`](../../tests/fixtures/acceptance/airpaths/chanter_cut.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to separate repeated pitches on a bagpipe while the bag keeps supplying air. Restarting each note makes even a very quick finger lift sound like a fresh attack. He shortens the change of fingering all the way to zero and checks how soon the chanter regains its strength and how much of the original oscillation survives.

### Implementation

Use SustainedMode with constant bag pressure and two incoming phases. Compare a temporary pitch change with interrupted excitation against a full amplitude and phase reset at reopening.

[`wind_paths.py`](../../src/submediant/wind_paths.py)

### Validation

At 24 and 48 kHz require motion error below 1e-9, phase error below 1e-8 rad, monotonic residual angle and recovery to 95% within one frame of the analytic time. Continuity must save over 5 ms. This is a single mode with prescribed drive.

**Control** — Integrate the piecewise frequency and solve the amplitude relaxation in closed form. A forced reset on every call erases both incoming phases.

## Decide where breath expression should enter a returning wave

Taloneth · [`taloneth_pressure_expression`](../../tests/fixtures/acceptance/airpaths/pressure_expression.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a player to soften a sustained sound briefly without disturbing the vibration that carries into the next phrase. A change to the breath driving the instrument can keep returning through the air column after the player restores the original level. He compares the lingering pressure with a change applied only to the sound reaching the listener.

### Implementation

Use PressureReturn to route one pulse before or after the loop on five linear paths representing jet, reed, valve, drone and oral and nasal returns. Record internal pressure and audible output separately.

[`wind_paths.py`](../../src/submediant/wind_paths.py)

### Validation

Require trace and output-only tail errors below 1e-10 normalized pressure units, drive tail change above 0.001 and disconnected difference below 1e-10. The linear paths test routing only.

**Control** — Convolve each drive with an independent impulse response. Disconnect all paths to remove memory. Moving output gain inside the loop must fail.

## Account for the return from a flute cork

Taloneth · [`taloneth_cork_depth`](../../tests/fixtures/acceptance/aperture/cork_depth.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth is deciding how to represent the small closed pocket between the blowing hole of a flute and its cork. Treating all the trapped air as a single spring ignores the time it takes sound to reach the cork and return. He changes the depth of the pocket, sends several pitches into it and measures how much air moves for a given pressure. This tells him when resolving the return path improves the model.

### Implementation

BoreSolver.impedance places a closed SidePort at the inlet of a matched 430 mm cylinder. Both radii are 8 mm. Subtract the main tube’s unit normalized admittance to isolate the pocket.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At all twelve depth and frequency pairs reduce the relative complex admittance error to at most 1e-10, improving strictly over the spring at each pair. This is a lossless cylindrical control.

**Control** — Compute the exact rigid reflection over twice the depth at 344 m/s. Compare with a single spring whose normalized admittance is imaginary and proportional to frequency times depth.

## Detect a flute end correction applied twice

Taloneth · [`taloneth_foot_extension`](../../tests/fixtures/acceptance/aperture/foot_extension.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth is checking why a modeled flute might play flat. Air just outside the open end moves with the air inside the tube, which can make the tube behave as if it were longer. A model that includes this extra length in two places would push the pitch down too far. He measures how the reflected wave changes with frequency for an ideal opening, a bare pipe end and an intentionally duplicated correction to see whether he can catch the extra delay.

### Implementation

PipeBoundary and WindRadiation.observe supply inlet impedance on the 96-point WIND08 grid from 22.5 to 497.5 Hz. FluteResponse.correction_radii fits the unwrapped reflection phase slope and removes the 430 mm cylinder length.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_radiation.py`](../../src/submediant/wind_radiation.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`flute_boundary.py`](../../src/submediant/flute_boundary.py)

### Validation

Require all 288 frequency readings and errors within 1e-9 radii of 0, 0.6133 and 1.2266. Only the doubled correction may exceed 0.92 radii. This checks prescribed low-frequency loading.

**Control** — Add a second round-trip phase delay equivalent to an extra 0.6133 radii to the bare end. Compare all three recovered lengths in units of the 8 mm pipe radius.

## Separate flute tuning from jet aim

Taloneth · [`taloneth_mouth_opening`](../../tests/fixtures/acceptance/aperture/mouth_opening.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth is deciding which controls a virtual flutist needs when rolling the flute toward the lips. The lips can cover more of the opening and the air stream can move across the edge. If the model changes only the aim of the air, it might brighten the tone but miss the pitch change. He narrows the opening, centers the air and then aims it to either side. He checks whether the pitch follows the opening while the even overtones change direction with the jet.

### Implementation

FluteResponse finds the first passive mode of a 540 mm open tube of radius 9 mm with a 6 mm mouth length. JetAperture drives the bore with a displaced, zero-rest tanh response to a cosine of amplitude 0.8. Extract signed second and fourth harmonics relative to the first from 256 samples per period.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`flute_boundary.py`](../../src/submediant/flute_boundary.py)

### Validation

Across twelve combinations match tuning within 1e-7 Hz and each signed ratio within 1e-10. Narrowing must lower tuning by over five cents, improve each tuning error and reduce the worst ratio error at each biased aim. At a fixed opening require tuning stable within 1e-7 Hz, both centered ratios below 1e-10, biased second harmonic magnitude above 1e-4 and sign reversal within 1e-10. This imposed motion excludes feedback and player anatomy.

**Control** — Hold the opening at 90 square millimetres while changing aim. Compare both paths with an independent phase closure and a 2048-point logistic integral at both drive frequencies.

## Recover a turbulent flute jet before the note starts

Taloneth · [`taloneth_prefix_phase`](../../tests/fixtures/acceptance/aperture/prefix_phase.json) · [XA24 XA02 XA03 — Separate flute tuning from articulation](../inspiration/luthier2-flute-boundary.md) · `luthier2_flute_boundary`

### Description

Taloneth is choosing a meter for the instant a virtual flutist begins to blow. Millisecond averages can hide the direction of a rapid oscillation, making different puffs look alike. He measures the first six milliseconds of air motion before any sign of a note, compares each reading with a separate measurement of the same simulated puff and deliberately pairs it with a different puff. He needs the meter to distinguish those starts before he can study their effect on the note.

### Implementation

JetQuadrature.resolve rotates six local sine and cosine sums onto one 1310 Hz clock at 48 kHz. JetSignature supplies the signed mean control. Replay the Pajupilli 066976b development captures pinned in dec7828, matching XA24 dry moments to XA23 and the XA20 onset brackets. Cross two jet aims and two noise seeds with five pressure ramps to 500 Pa at a 6 mm edge.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py)

### Validation

Require all twenty pairs, a minimum margin of 95 frames to the first onset bracket and a worst mean-based error above 0.003 m/s. Each pair must improve and both component and calibration errors must stay within 1e-10 m/s. Every swap must miss by more than 1e-6 m/s. This validates an internal velocity meter only.

**Control** — Fit the 288 samples reconstructed from signed means. Compare each result to independent direct integration with hiss enabled, then interchange the two seeds at fixed aim and ramp. Calibrate local projections with four known starting phases.

## Measure how a shorter virtual cone changes the reed pressure

Taloneth · [`taloneth_apex_pressure`](../../tests/fixtures/acceptance/apices/apex_pressure.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two digital oboes before choosing how to represent the missing tip of the cone beyond the reed. A pitch correction or a change in the sound radiated by the bell could disguise the effect of shortening that tip. He turns off automatic tuning, gives both oboes the same breath and tongue motion and checks the pressure at the reed from the start of the note through the sustained sound.

### Implementation

Drive ParallelReed at 96 kHz with a prescribed opening and breath curve. Compare four 40 ms windows of internal pressure at 80 and 60 mm apex lengths.

[`apex_motion.py`](../../src/submediant/apex_motion.py)

### Validation

Relative vector error for RMS and three complex harmonics must stay below 1e-5 per window at both lengths. Retaining the original length must exceed 0.2. Only first-register pressure with drift disabled is compared.

**Control** — Use saved pressure observations from the pinned external oboe. Reusing the original length on the reserved shorter cone must miss every window.

## Check the octave vent against upper resonances

Taloneth · [`taloneth_apex_vent`](../../tests/fixtures/acceptance/apices/apex_vent.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is shaping an oboe model whose cone stops short of its imaginary tip at the reed. A simple air load and a short returning wave can seem interchangeable at very low frequencies. He needs to know whether this shortcut will mistune the upper register. He moves the vent on either side of a point where the second resonance has no pressure swing and checks how the upper resonances respond.

### Implementation

Resolve four poles with ApexModes for each vent position and both matched terminations. Measure the low-frequency reactance separately without retuning.

[`apex_motion.py`](../../src/submediant/apex_motion.py)

### Validation

Require relative mismatch below 1e-6 at 1 Hz and pole errors below 1e-6 Hz. Fourth poles must differ by over 50 Hz. The finite second pole must match the node prediction within 1e-6 Hz and move over 1 Hz on either side. This is a lossless two-path calculation.

**Control** — Match pressure and flow with a separate three-variable determinant. A substitute that always uses the lumped termination must miss the finite-branch peaks.

## Predict pressure in a missing microphone sector

Taloneth · [`taloneth_angular_field`](../../tests/fixtures/acceptance/arrayports/angular_field.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding whether a ring of missing microphones could hide the direction in which an instrument projects most strongly. A microphone measures both strength and the timing of each pressure wave. Filling the gap with an average can erase directional changes, even when every microphone heard the same note. He starts with a known simulated field, hides a whole region and uses only the remaining microphones to predict the complex pressure there. Comparing with the hidden answers tells him whether the method preserves phase well enough to try on a documented array.

### Implementation

AngularField fits a quadratic angular expansion at a single frequency from 22 directions on a unit sphere and predicts the remaining ten.

[`array_ports.py`](../../src/submediant/array_ports.py)

### Validation

At both held sectors require relative complex L2 below 1e-10 for a synthetic second-order field. This establishes no actual instrument directivity.

**Control** — A constant pressure fitted to the visible sector must miss by over 10%. Discarding phase in the fitted estimates must also fail.

## Keep piano motion and both ears on one strike clock

Taloneth · [`taloneth_strike_power`](../../tests/fixtures/acceptance/arrayports/strike_power.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to know whether the fading sound at a pianist’s ears follows the vibration of the piano board. The board sensor measures acceleration and the microphones measure air pressure, which arrives later and can decay differently at each ear. Starting each channel at its own loudest sample would move the comparison windows. He uses a simulated key force peak as the common start and checks the change in power from the attack to a later window against known values. That tells him whether he can distinguish fading motion from a change in sound radiation.

### Implementation

StrikePower integrates interval-average acceleration from rest and measures velocity and two pressure ratios at a common force landmark with 500-frame windows separated by 1000 frames.

[`array_ports.py`](../../src/submediant/array_ports.py)

### Validation

Require exact peak indices and all three late-to-attack ratios within 1e-9 dB on two synchronized synthetic strikes at 50 kHz. No recorded sessions are used.

**Control** — Predicting either ear from velocity alone misses by over 1 dB. Substituting that prediction for an observed channel must fail.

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

Require 288 measured frames, amplitude and RMS errors below 1e−10 m/s and normalized signed component errors below 1e−10. This tests the RE18 and RE19 feature inputs. Separate stories compare both forecasts against held and pooled attacks.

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

## Keep high bar resonances from sounding at the wrong octave

Taloneth · [`taloneth_bar_octaves`](../../tests/fixtures/acceptance/bandwidth/bar_octaves.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to play the highest notes on a virtual xylophone. Some vibrations are too fast to reproduce at the output sample rate. Moving them down an octave would retain their strength but could add a false ringing pitch. He compares skipping them with repeatedly halving their frequencies and checks both against a faster simulation that removes unplayable energy before slowing the sample clock.

### Implementation

Measure the hard rubber response kernels from StruckBarRenderer before contact filtering on four bars. Use the existing level-only response with its free-bar shape weights. Add each missing mode analytically at a halved frequency below 12 kHz, keeping participation and decay fixed.

[`struck_bar_response.py`](../../src/submediant/struck_bar_response.py) · [`mallet_response_graph.py`](../../src/submediant/mallet_response_graph.py) · [`xylophone_runtime.py`](../../src/submediant/xylophone_runtime.py)

### Validation

Require the two projections to differ by at most 1% of reference norm. Check exact parity at the lowest pitch and strictly smaller relative waveform error for omission on each other bar. This tests synthetic modal kernels, without claiming that measured xylophones follow these exact frequencies.

**Control** — Project all four modes from 96 kHz onto frequencies below 12 kHz over one second. Repeat at 192 kHz. Freeze the native retained count, removed energy share and relative omission error in parts per million. Keep all modes on the lowest bar for a parity control.

## Keep late hammer force after the contact solver stops

Taloneth · [`taloneth_hammer_budget`](../../tests/fixtures/acceptance/bandwidth/hammer_budget.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is checking whether a simulated piano key receives the intended strike. The hammer calculation stops after a fixed time, but the filter that removes spurious high frequencies can still be releasing force. Cutting off those samples would make a slow strike weaker. He compares the complete and shortened impulses, then checks whether a sharper filter adds any extra delay or changes the simulated string motion.

### Implementation

Use HammerSessions to select the standard and equiripple HammerContact filters. At 55 Hz, normalized velocity 0.2, stiffness 1e8, exponent 2.8 and impedance 0.5 kg/s, retain the full convolution. Compute group delay with the bin average removed, stop response with it included and the relative signed difference in a 440 Hz mode over 100 ms.

[`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`luthier_decimation.py`](../../src/submediant/luthier_decimation.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Require both filters to emit sixteen extra frames, conserve impulse within relative error below 1e−12 and preserve eight frames of delay within 1e−8 frames. Require at least 6 dB rejection gain from 14 kHz up and at most 0.30 dB ripple through 8 kHz. The signed motion difference must exceed −120 dB relative to the standard response. This measures numerical change only. Human audibility remains untested.

**Control** — Freeze the standard stop level in thousandths of a dB and the impulse fraction lost when cropped in parts per million. Test both filters against the unfiltered impulse. Cropping at frame 343 must remove over 0.01% even with the smaller loss.

## Locate a missing decay even when the loud attack dominates

Taloneth · [`taloneth_quiet_tail`](../../tests/fixtures/acceptance/bandwidth/quiet_tail.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing the start and end of a simulated percussion note. A loud strike can dominate a score for the whole note and hide the loss of a quiet decay. He needs to know which part of the instrument to revisit. He weakens just the tail of a synthetic test sound, blurs just the start of a separate copy and checks whether the measurements identify the affected interval each time.

### Implementation

Keep the whole-event FilterTransfer shape score in parts per million. Then use SpectralDistance separately on each half of a 2048-frame signal at 24 kHz with 64, 256 and 512 frame windows. Scale the reference tail by 1/1024. Use no realignment or gain fitting.

[`spectral_distance.py`](../../src/submediant/spectral_distance.py) · [`filter_transfer.py`](../../src/submediant/filter_transfer.py)

### Validation

Require whole-event shape error below 1% for the weakened tail but natural-log tail error above 0.6 at every resolution. Require mean linear magnitude error above 0.01 for the blurred attack at every resolution. Check both seeds against frozen whole-event scores. The signals are controlled probes, not acoustic recordings.

**Control** — Compare the attack with a two-sample average, halve the tail on a different copy and reverse polarity separately. Unaffected regions and the inverted copy must have zero magnitude difference. Keep the signed comparison to expose the polarity change.

## Reproduce independent spectral distances on short and quiet sounds

Taloneth · [`taloneth_spectral_windows`](../../tests/fixtures/acceptance/bandwidth/spectral_windows.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is choosing a measurement for comparing virtual instruments. A different window or a small change to the way silence is treated can change the apparent error in a quiet note. Before he relies on the measurement, he sends the same synthetic signals to a published analysis tool and to the local analyzer. He checks whether both agree on the beginning and the fading end of each sound.

### Implementation

Use SpectralDistance for periodic Hann transforms of 64, 256 and 512 frames with quarter hops and right padding. Compare linear and natural-log magnitude differences to the pinned Magenta DDSP SpectralLoss results in tests/fixtures/bandwidth/ddsp.json. Hold the second seed out of calibration.

[`spectral_distance.py`](../../src/submediant/spectral_distance.py) · [`filter_transfer.py`](../../src/submediant/filter_transfer.py)

### Validation

For each seed require 36 observations and maximum absolute discrepancy at most 2e−5 from the float32 CPU reference. Check zero magnitude difference on unchanged regions and inverted polarity despite signed relative difference two. No perceptual agreement is inferred.

**Control** — Check the source fixture hash and signed probe bytes. Compare the independently captured linear and log scores for a blurred attack, half-strength tail and polarity reversal on two separate 1024-sample intervals per seed.

## Move the bassoon’s output resonance without disturbing the reed

Taloneth · [`taloneth_bassoon_bell`](../../tests/fixtures/acceptance/bassoons/bassoon_bell.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a stronger nasal color on a low bassoon note while keeping the same attack. Tightening the reed could also change how the note starts. He holds the breath, reed and tube steady and moves a resonance on the sound leaving the instrument. He checks that the tone changes for the listener while the vibration returning to the reed stays the same.

### Implementation

Resolve TaperVoice with injected BeatingValve and TaperRadiation. Compare pressure at the reed and the emitted wave against direct Breathz tube observations at nominal, shifted and reserved body resonances.

[`bassoon_bell.py`](../../src/submediant/bassoon_bell.py)

### Validation

For 240, 420 and reserved 315 Hz require every window’s relative error below 0.002, exact pressure trace identity between settings and unit-normalized spectral movement above 0.02 for each shift. This covers an isolated simulated taper with a fixed breath step.

**Control** — Keep independent engine observations. Substituting a fixed resonance must lose timbre movement and routing the resonance into the bore must break pressure identity.

## Reuse the material estimate when a plate is clamped

Taloneth · [`taloneth_plate_edges`](../../tests/fixtures/acceptance/bending/plate_edges.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two ways to hold the same metal plate. The clamps change how freely its edges can turn, so a pitch change could lead him to assign the plate a different material. He wants to check whether the original stiffness remains useful once he supplies the correct boundary condition.

### Implementation

Infer the modulus from three modes with free edge rotation. Use the nominal spectrum for a restrained edge and predict all six frequencies without refitting the material.

[`bar_bending.py`](../../src/submediant/bar_bending.py)

### Validation

Require all six modes within 0.1% and at least one error over 5% under the wrong support.

**Control** — Compare against a second MAGPIE solve and deliberately reuse the original support spectrum as a negative control.

## Recognize a plate vibration after changing the measurement grid

Taloneth · [`taloneth_plate_grid`](../../tests/fixtures/acceptance/bending/plate_grid.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth compares the bending patterns of a plate on two grids. A solver can reorder close notes or draw a pattern with every displacement reversed. Mistaking either change for new motion could put his pickup on a quiet line of the wrong mode. He checks the pattern identities before choosing an observation point.

### Implementation

Interpolate three rectangular sine modes onto a finer grid, assign by normalized overlap and orient each mode toward the original.

[`bar_bending.py`](../../src/submediant/bar_bending.py) · [`luthier_panel.py`](../../src/submediant/luthier_panel.py)

### Validation

Require exact labels, normalized shape error below 1e-10, positive aligned overlap above 0.99 and at least one unsorted absolute overlap below 0.1.

**Control** — Exchange two shapes and reverse two signs. Compare the result against VKPlate eigenMAC up to sign and against the known permutation. Keep the unsorted overlap as a control.

## Check a stiffness estimate on unseen plate modes

Taloneth · [`taloneth_plate_modulus`](../../tests/fixtures/acceptance/bending/plate_modulus.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth has three clear ringing frequencies from a simulated metal plate. He wants to infer the stiffness of its material before using that value in an instrument. A fit can look persuasive if he checks only the same three peaks, so he asks whether it predicts the next three that he kept aside.

### Implementation

Fit Young’s modulus from squared frequencies at a fixed density and fixed supports. Predict modes four through six with that scale.

[`bar_bending.py`](../../src/submediant/bar_bending.py)

### Validation

Require relative modulus error below 0.1% against both the host and the prescribed material. Require the same bound for all three unseen frequencies.

**Control** — Use MAGPIE spectra at two moduli and its independent youngcalc result. Exclude all three upper modes from the fit.

## Keep the strike note fixed while changing bar thickness

Taloneth · [`taloneth_thick_bar`](../../tests/fixtures/acceptance/bending/thick_bar.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a mallet instrument. Two bars can share the same lowest note yet ring with different upper pitches when one is thicker or has wood removed from its middle. He wants to know whether including sideways shear and the rotation of each cross section predicts those differences well enough to guide the next cut.

### Implementation

Retune plain and undercut bars at two thicknesses to 440 Hz. Compare modes two through four for a thin beam, a mixed beam and each correction alone.

[`bar_bending.py`](../../src/submediant/bar_bending.py) · [`bar_geometry.py`](../../src/submediant/bar_geometry.py)

### Validation

Require all four cases, thin replay within 1e-5 relative, reference agreement within 0.2%, tuning within 0.01 Hz and grid and frequency errors below 1%. Reduce RMS error by at least 75% per bar. Record the larger errors when either correction is omitted.

**Control** — Use an independent global polynomial solution at two orders. Double the element count, check the archived thin beam and keep the first mode fixed across all comparisons.

## Separate the resting slit from the air moved by a flexing reed

Taloneth · [`taloneth_blade_area`](../../tests/fixtures/acceptance/bladeflow/blade_area.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth needs to know how much air a vibrating clarinet reed pushes aside. The air entering the tube also depends on the gap under the tip. Treating the entire blade as a rigid piston could wrongly attribute that moving air to a wider opening. He checks known simulated blade shapes against synchronized motion and flow, then compares the recovered gap and moving area with their independent dimensions. This tells him whether the measurement method is ready to try on a real reed.

### Implementation

Inject BladeFlow and estimate two coefficients from simultaneous displacement, velocity, pressure drop and net flow using an ideal open slit.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

All eight synthetic cases require relative errors below 1e-8 for area and gap, flow RMS residual below 1e-12 m³/s and rigid residual above 1e-6 m³/s. No physical blade is calibrated.

**Control** — Compare with a separate pressure solve and spatial quadrature. A rigid piston must miss the measured flow.

## Locate quiet strike positions on a free bar

Taloneth · [`taloneth_bar_nodes`](../../tests/fixtures/acceptance/body/bar_nodes.json) · [MOVE22 XK12 P38a — Play several mallets without impossible hand motion](../inspiration/luthier2-grip.md) · `luthier2_grip`

### Description

Taloneth is evaluating where a player can strike a simulated xylophone bar to bring out a particular overtone. Each way the bar bends has quiet spots where the bar barely moves. If the overtone is missing everywhere, moving the mallet will never restore it. He checks that striking a quiet spot hardly excites that vibration and that moving just one percent of the bar length to either side brings it back.

### Implementation

The first four bending roots from the xylophone compiler feed the runtime shape_weight function at each node, both flanks and their reflections.

[`xylophone_compiler.py`](../../src/submediant/xylophone_compiler.py) · [`xylophone_runtime.py`](../../src/submediant/xylophone_runtime.py)

### Validation

Require squared participation below 1e-8 at all nodes and above 0.0005 on both flanks, with reflection mismatch under 1e-8. Each mode must beat the rounded rule on worst absolute squared-weight error and stay within 1e-8 of the centered solution.

**Control** — Freeze the fourteen zeros of the independent centered sine or cosine plus hyperbolic beam solution from P38a. Offset strikes by one percent of bar length to expose a uniformly silent response. Compare the native weights with the rounded-ratio cosine rule inspired by synxylo at all 42 locations.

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

Taloneth is evaluating how a reinforcing strip changes the way a soundboard vibrates. Two vibration patterns can trade places in pitch as the strip gets wider. If he follows pitch order alone, he could credit the strip with a change that belongs to a different pattern. He widens the strip a millimetre at a time and checks how often the shape of the vibration disagrees with its place in pitch order. He then follows each shape across the crossing to check whether comparing the same pattern restores its identity without changing how the panel responds to a force.

### Implementation

FiniteWidthBridge assembles an unloaded panel at each width. BridgeSolver.basis exposes seven modes in frequency order. The two even longitudinal coordinates distinguish reflection sectors. Each identity combines sector and rank within that sector. ModalAlignment matches shapes by mass-weighted overlap, aligns their signs and measures the angle between two spans.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_panel.py`](../../src/submediant/luthier_panel.py)

### Validation

Reduce 76 and 79 mislabeled slots out of 420 to zero within 1e−6 Hz, with under 1e−10 of squared shape in the opposite sector and positive overlap. Require relative mobility change below 1e−10 from 20 through 1800 Hz in 5 Hz steps and rotated span angle below 1e−7 rad. This checks symmetric crossings only.

**Control** — Solve the two reflection sectors separately every 0.25 mm and require distinct frequencies more than 1e−6 Hz apart. At whole millimetres compare the original pitch order and the aligned labels with sector identities from the first sample. Rotate a synthetic pair to check its span.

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

Require bracket refinement below 1e−8 Hz, both coupled roots and the rigid-wall resonance within 0.01 Hz and the solid within 1e−7 Hz. At each doubled length require both poles to improve over a fixed neck and the rigid frequency ratio to be within 1% of 1/√2. This undamped lumped model excludes radiation and end correction.

**Control** — Bracket the two roots of the pressure determinant in a 13 L cavity on 1 Hz and 0.125 Hz grids. Compare both with a fixed 50 mm neck and the rounded BODY02 values. Removing cavity pressure leaves the solid at 260 Hz.

## Predict how two air motions share a bell opening

Taloneth · [`taloneth_aperture_pressure`](../../tests/fixtures/acceptance/bores/aperture_pressure.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth models the pressure that pushes back on air leaving a brass bell. Air near the rim can move differently from air in the middle. Treating these motions separately could hide how one motion changes the pressure felt by the other, or even let the opening add energy to a sustained note. He checks a mixed motion against an independent pressure calculation before trusting the load on an instrument.

### Implementation

ApertureLoad checks reciprocity and joint passivity of two coupled velocity patterns on a 60 mm radius disk. Apply peak velocities of 1 and 0.25 + 0.5i m/s at 1800 and 2600 Hz. Recover modal pressure and area integrated mean power.

[`bore_geometry.py`](../../src/submediant/bore_geometry.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

All four combinations require pressure within 1e−8 Pa, power within 1e−10 W and positive mean power. Require mesh change at most 10%, relative residual below 0.08 and reciprocity error below 0.15. These decisions apply to the two modes on the disk.

**Control** — Use separate direct mixed solves from Gabriel’s Horn on 16 and 24 radial panels. Omitting cross coupling must miss by over 0.01 Pa in each case.

## Separate the pressure a brass player feels from the pitch of the tube

Taloneth · [`taloneth_flare_response`](../../tests/fixtures/acceptance/bores/flare_response.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth designs virtual brass instruments for performers. Two tubes can resonate at the same pitches yet need very different breath pressure for the same flow. If he checks only tuning, a wide instrument can feel just as hard to play as a narrow one. He doubles the radius throughout a tube, then changes the rate at which it widens to distinguish the effects on pressure and pitch.

### Implementation

ExponentialBore solves a lossless one metre tube with an open end, entrance radii of 6 and 12 mm, and logarithmic area slopes of 0, 2 and 1.25 per metre. Compare the first three closed inlet resonances and the pressure per volume flow at 0.5 and 1 rad/m.

[`bore_geometry.py`](../../src/submediant/bore_geometry.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require all twelve reactances and their refinement within 1e−9 relative, resonances and refinement within 1e−7 rad/m and quarter scaling within 1e−9 relative. Each flare raises the fundamental by over 0.1 rad/m. This test excludes lip motion and radiation.

**Control** — Use SlideGuide pressure integration with 512 and 1024 steps, reserving slope 1.25. A cylinder must miss every flared response and reusing the narrow entrance impedance must miss every wide response.

## Keep sudden changes in bore width when reading a pressure reference

Taloneth · [`taloneth_resolve_steps`](../../tests/fixtures/acceptance/bores/resolve_steps.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth builds brass models from measurements of how much pressure is needed to drive air through a tube. A joint between two parts can abruptly change the bore width and reflect a wave. Misreading two columns of a measurement can also change the apparent reflection. He checks both the joint and the file convention on a known tube so that he can recognize a data error before reshaping a virtual instrument.

### Implementation

NormalizedImpedance restores inlet pressure per volume flow using the declared scale. BoreSolver keeps separate radii of 6, 8 and 5 mm across adjacent lengths of 200, 250 and 150 mm. Match wavenumber and normalize by inlet impedance for lossless transfer to a pressure release.

[`bore_geometry.py`](../../src/submediant/bore_geometry.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require relative complex L2 error at most 1e−6 overall and on the held pair, over 10% for a straight tube and over 1% for either column mistake. This check qualifies a declared convention and leaves historical tables without provenance out of calibration.

**Control** — Use a fresh OpenWInD calculation at 25 °C with Cartesian columns. Check 40, 60, 110 and 200 Hz and reserve 360 and 640 Hz. Remove both steps, read magnitude and radians, and reverse the imaginary sign as separate controls.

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

## Measure the effect of string twist at equal bow temperature

Taloneth · [`taloneth_twist_heat`](../../tests/fixtures/acceptance/bow/twist_heat.json) · [CORE04 — Separate frictional heating from torsion](../inspiration/luthier2-cold.md) · `luthier2_cold`

### Description

Taloneth is checking why a bow reversal feels different after a short pause. A string can twist under the bow, and the sticky coating on the hair can cool while the bow is lifted. Either effect can change when the hair starts slipping. He gives both strings the same starting heat, then compares a short and a long pause with heating switched on and off. He also checks the work done by each stroke so a change in force cannot masquerade as better timing.

### Implementation

BowSessions resolves RosinContact and ExponentialRosin at 24 kHz. Interpolate the force crossing for each of 16 S01 cases with the archived heat of the untwisted counterpart. Separately warm each candidate for 400 ms before lifting for 10 or 480 ms and reversing at 0.09 or 0.14 m/s.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`luthier_rosin.py`](../../src/submediant/luthier_rosin.py)

### Validation

Require positive delay with twist and at least halve summed torsion error in each heating group. Keep each error within 0.01 frame, untwisted movement within 1e−8 frame, work change within 2% and cooling error within 1e−10. A longer rest must delay slip by at least one frame with heating and change timing by at most 1e−8 frame without it. These are prescribed synthetic reversals.

**Control** — Check the pinned S01 input from dec7828. Solve the continuous sticking force and cooling friction limit independently. Compare both heating groups against implicit stepping with an error sum above 1e−6 frame. Keep the original whole-frame result inconclusive.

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

## Recognize when the bow clock hides a timing change

Taloneth · [`taloneth_whole_frame_slip`](../../tests/fixtures/acceptance/bow/whole_frame_slip.json) · [S01/S02 — Repeat a stroke after lifting the bow](../inspiration/luthier2-experiments.md) · `luthier2_rosin`

### Description

Taloneth is checking whether twisting a string affects how soon a bow begins to slip when the player reverses direction. Counting only complete samples might report the same time for two different grips. He repeats two reversal speeds with and without heating and gives the bow two different rests. He needs to know if the original timing measurement leaves any room to demonstrate an improvement before changing the friction model.

### Implementation

RosinContact warms under 1 N at 0.6 m/s for 400 ms, lifts for 10 or 480 ms, then reverses at 0.09 or 0.14 m/s for 20 ms. Record the first capped frame at 24 kHz for heating gains 0 and 6 and admittances 0 and 0.08.

[`luthier_equipment.py`](../../src/submediant/luthier_equipment.py)

### Validation

Match all 16 archived S01 onsets. All eight torsional cases already have zero whole-frame error, leaving the proposed reduction inconclusive. Preserve the one-frame discrepancy at the cold boundary, zero force and displacement after lifting and cooling error within 1e−10.

**Control** — Compare with the first frame ending at or after the intersection of the continuous sticking force and cooling cap. Snap roots within 1e−8 frame of an integer to that boundary. The cold 0.14 m/s zero-admittance crossing lies exactly on frame 15.

## Separate string stiffness from damping after a bow stroke

Taloneth · [`taloneth_bow_material`](../../tests/fixtures/acceptance/bowmaterial/bow_material.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching a bowed string whose high overtones sound sharp and fade quickly. Moving the bow changes which overtones are excited and can hide a mismatch in the string itself. He holds the bow position, speed and pressure steady, changes the wire stiffness and resistance to motion separately, then lifts the bow. Listening to the string alone and measuring how each vibration rings lets him decide whether to change the wire or the playing technique.

### Implementation

BowMaterial extends the pinned TensionString spectrum with bending stiffness and linear drag. The injected ModalBow carries displacement and velocity through release. Fit oscillation frequencies and amplitude decay from eight free displacement traces at two clock rates.

[`bow_update.py`](../../src/submediant/bow_update.py)

### Validation

Require pitch errors below 0.6 and 0.15 Hz at 192 and 384 kHz with at least threefold refinement, and decay errors below 0.01 per second. Stiffness must raise mode eight by over 15 Hz and move mode one by under 0.1 Hz with decay change below 0.01 per second. Added drag must increase decay by four per second within 0.01 and change pitch by under 0.06 Hz. Scope is a synthetic pinned wire with fixed background drag.

**Control** — Compute independent continuous pinned wire poles for four material settings. Suppressing either the bending or damping term must fail while the unchanged wire remains a tension control.

## Check whether faster bowing also presses harder

Taloneth · [`taloneth_bow_load`](../../tests/fixtures/acceptance/bowspeed/bow_load.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to compare how two cello simulators respond to a faster bow stroke. If the virtual player also presses harder, he could mistake the sound of extra force for a change caused by speed alone. He holds the pressure knob and output volume steady, doubles the commanded travel speed and reads the speed and force actually applied at the string. He repeats the test at another pressure. If force shifts with speed, he knows that matching knob settings would give him an unfair comparison.

### Implementation

BowIsolation compares paired speed and load means from the same 100 ms windows in fresh PMS cello voices at two pressure settings.

[`bow_return.py`](../../src/submediant/bow_return.py)

### Validation

For both seeds, require speed error, doubling error and speed variation across pressures below 5%. Confirm that even the smallest relative load increase exceeds 5%, disqualifying this control for isolated speed comparisons. The observations are in engine units.

**Control** — Substituting the fixed pressure setting for the observed force would report no load change and must fail.

## Match the response to moving the bow along a cello string

Taloneth · [`taloneth_bow_site`](../../tests/fixtures/acceptance/bowupdates/bow_site.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two cello simulations before borrowing one for a virtual player. A change in where the bow touches the string should change which vibrations grow, even when pressure and speed stay fixed. He needs the response at a second contact point to agree without retuning the instrument, or the player could get the wrong tone when moving the bow toward the fingerboard.

### Implementation

Build the tension string with the reference geometry and inject ModalBow to advance ninety modes. Observe displacement at 37 percent of the length as the bow moves from 13 to a reserved 21.5 percent in separate launches.

[`bow_update.py`](../../src/submediant/bow_update.py)

### Validation

Use eight consecutive 256-frame windows at 48 kHz and require relative error below 0.005 in every vector of RMS and complex projections at 220, 440 and 880 Hz. Only the tension-only processor attack is covered.

**Control** — Compare frozen FastBowedString processor observations. Leaving the bow at the first location must miss at least one reserved window by over five percent.

## Keep grip transitions when simplifying the bow calculation

Taloneth · [`taloneth_friction_slope`](../../tests/fixtures/acceptance/bowupdates/friction_slope.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to hear a bowed string respond to changing grip without spending most of each rehearsal render solving for the motion of every vibration mode together. Friction can weaken as the bow slides faster, so a shortcut that assumes increasing resistance could shift the moment the string lets go. He compares the faster calculation with a simultaneous solution and checks when friction changes direction and how much energy the bow transfers.

### Implementation

Inject ModalBow and BowTangent. Solve for the velocity increment of sixteen modes with one contact correction. Compare positive, zero and negative slopes at rest and a moving stroke with repeated slope reversals.

[`bow_update.py`](../../src/submediant/bow_update.py)

### Validation

At 48 kHz require modal position and velocity errors below 1e-9, peak energy normalized work error below 1e-10 and the same nonempty set of transition frames. Slope reversal is a slip proxy. Unit tests also check singular rejection.

**Control** — Solve all displacement and velocity equations together. Independently compare energy changes with midpoint work after damping. Clamping the slope to zero must fail.

## Distinguish the rate of a bell beat from its depth

Taloneth · [`taloneth_bell_pair`](../../tests/fixtures/acceptance/boxes/bell_pair.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a bell whose ringing periodically fades as two nearly identical vibrations fall out of step. A different observation angle may favor one vibration and make the fades shallower. He wants to change that depth without retuning the bell or making unrelated frequencies pulse.

### Implementation

Split the 880 Hz partial into two components separated by two or four hertz. Rotate their relative weights at fixed sum of squares. Measure minimum spacing and depth after removing the common decay.

[`box_response.py`](../../src/submediant/box_response.py)

### Validation

Require spacing within one sample, depth error and balanced ratio under 1e-8, rotated ratio above 0.25, squared-weight error below 1e-12 and unrelated partial error below 1e-10.

**Control** — Check both equal and unequal weights against the analytical depth and an independently calculated unsplit 1320 Hz partial.

## Separate celesta box tuning from the plate supports

Taloneth · [`taloneth_celesta_box`](../../tests/fixtures/acceptance/boxes/celesta_box.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is investigating a celesta note that fades unusually fast. The steel plate rests on felt and drives a wooden air chamber. Both can remove energy from the plate, so changing the felt to correct an air resonance could leave the instrument harder to balance. He wants to know what changes when he alters only the box, using estimated dimensions until actual chambers are measured.

### Implementation

Compute C4 chamber frequency from mouth, effective neck and volume. Measure plate velocity per newton and late air amplitude loss at three volumes under each of two support losses.

[`box_response.py`](../../src/submediant/box_response.py)

### Validation

Require relative mobility and decay errors below 1e-7 and, on both sides of tuning, over 25% greater mobility and over 0.25 per second reduction in air amplitude loss.

**Control** — Keep the mouth, neck, plate and coupling fixed. Compare each result against an independent impedance calculation and an analytical two-pole decay. Use the 0.64 litre design as the tuned control.

## Hear whether a vibraphone fan changes the vibrating bar

Taloneth · [`taloneth_fan_aperture`](../../tests/fixtures/acceptance/boxes/fan_aperture.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to model the rotating discs above a vibraphone’s resonator tubes. Each disc opens the tube twice per turn. A volume control can imitate that pulse, but opening the tube may also change how much energy leaves the bar. He matches the strongest modulation tones and checks the motion inside the instrument before deciding whether the extra mechanics matter.

### Implementation

Drive two resonant amplitudes through a periodically varying exchange at two and five shaft turns per second. Compare the fourth second of the bar and air envelopes against independent adaptive integration.

[`box_response.py`](../../src/submediant/box_response.py)

### Validation

Require relative trace error below 1e-5, matched line errors under 1e-8 of carrier, bar motion difference above 0.5% and second sideband above 1e-5 of carrier at both speeds.

**Control** — Keep the coupling fixed and fit a sinusoidal output gain at twice shaft speed. Match the carrier and the two adjacent spectral lines before examining bar motion and the next sideband.

## Check a pitch estimator before labeling tubular bells

Taloneth · [`taloneth_tube_spacing`](../../tests/fixtures/acceptance/boxes/tube_spacing.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to label recorded tubular bells by the note the listener hears. A long tube can vibrate at a low frequency far below that note. Several higher frequencies can suggest the missing pitch through their spacing. He first checks whether the estimator can recover known pitches in artificial spectra so he can separate arithmetic mistakes from questions that require listener judgments.

### Implementation

Fit a line through four consecutive upper frequencies with small deviations from harmonic spacing. Estimate the note from its slope for three imposed pitches.

[`box_response.py`](../../src/submediant/box_response.py)

### Validation

Require all three estimates within 15 cents and the closest lowest-frequency prediction more than 2000 cents away.

**Control** — Compare the lowest frequency with each imposed pitch in cents. These synthetic inputs have known labels and cannot establish perceived pitch on real tubes.

## Carry lip motion into the next pitch

Taloneth · [`taloneth_approach_note`](../../tests/fixtures/acceptance/branches/approach_note.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing a brass player who changes lip tension during one breath. Starting a fresh simulation each time the tension changes would erase the pressure already travelling through the instrument. That could make a smooth pitch change sound like a second attack. He approaches the same pitch from above and below on one fingering, then compares both arrivals with a fresh attack to check that the instrument retains its history.

### Implementation

Use the injected GuideBreath at 48 kHz with the half-open cylinder. Hold each starting frequency for 50 ms, glide to 95 Hz in 25 ms and compare the next 50 ms at constant pressure.

[`register_tracks.py`](../../src/submediant/register_tracks.py)

### Validation

Require absolute prefix error below 1e-8 and exact repeat equality. Each arrival must differ from rest and from the other approach by more than .01 in waveform norm. This checks short-term history only.

**Control** — Compare the unchanged start with a separate steady breath, the arrival with a new attack and the two approaches with each other. Repeat after intervening calls to check state isolation.

## Distinguish a stable higher note from a strong overtone

Taloneth · [`taloneth_branch_map`](../../tests/fixtures/acceptance/branches/branch_map.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding which simulated wind instruments can play two distinct notes by changing breath pressure alone. A loud upper vibration can hide the lower note, and a brief squeak can die away before a player could hold it. Either mistake would make an unreliable control look playable. He holds the fingering and tuning steady, starts each breath from rest and checks how loudly and how regularly the sound repeats near the end. He uses the surviving pairs to decide where a later test of register changes would make sense.

### Implementation

Drive GuideBreath and TonguedReed at fixed supplies. Compare RegisterMeter duration labels and late peaks with frozen readings, then check the repeating period in both final quarters.

[`register_tracks.py`](../../src/submediant/register_tracks.py) · [`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

Preserve all 36 prior readings. Require 8 lip and 18 reed periodic cases. At least 700 cents separates two sustained pitches in two reed configurations and no lip configurations. This refutes the prediction for both families together.

**Control** — Reject a decaying tone and a lower note with a stronger third harmonic while retaining isolated low and high tones.

## Separate bell brightness from electronic drive

Taloneth · [`taloneth_brass_color`](../../tests/fixtures/acceptance/brasscolor/brass_color.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding where to adjust the brightness of a simulated brass instrument. Its flared opening changes which frequencies reach a listener. An electronic filter can also reshape the spectrum when pushed harder. If he judges only the combined output, he might increase distortion while trying to correct a dull bell. He sends the same pair of tones through each part separately, changes the electronic drive and compares the frequencies and their strengths with the corresponding parts of another synthesizer. That tells him whether he can inspect the two effects independently before changing the instrument.

### Implementation

Inject BellShelf and DiodeLowpass. Use two cycles of a fixed probe at 48 kHz and compare the second cycle with isolated Brazz output at one flare and three drive settings.

[`brass_color.py`](../../src/submediant/brass_color.py)

### Validation

Require relative complex spectrum error and absolute power fraction error above 2 kHz each below 1e-5. Require every bypass or fixed-drive control to miss by more than .05 relative spectral error. The comparison concerns isolated digital stages only.

**Control** — Bypassing each stage must miss its spectrum. Holding drive at .2 must miss the other two settings. A substitute ignoring drive must fail.

## Follow changing brass brightness without resetting the filter

Taloneth · [`taloneth_move_cutoff`](../../tests/fixtures/acceptance/brasscolor/move_cutoff.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a dull attack in a simulated brass voice. The electronic filter changes brightness while the note grows, so a fixed setting might make a healthy oscillator sound weak. Restarting the filter at each change could introduce an extra transient. Before adjusting the instrument he tests whether the filter follows a sequence of changes while preserving the energy already in its internal state.

### Implementation

Drive the injected DiodeLowpass with a two-tone probe through four 48-frame blocks at 48 kHz. Combine low-pass and band-pass outputs and compare with an independent simultaneous solution of both integrator equations.

[`brass_color.py`](../../src/submediant/brass_color.py)

### Validation

Require relative waveform error below 1e-10 with memory and above .01 for both adverse controls. The synthetic probe isolates the electronic stage.

**Control** — Hold cutoff fixed at 3800 Hz and separately reset at each block. Both must lose agreement at both drive settings.

## Predict brass brightness from a player's gesture

Taloneth · [`taloneth_predict_cutoff`](../../tests/fixtures/acceptance/brasscolor/predict_cutoff.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a synthetic brass voice. A filter controls how much high frequency energy reaches the listener as a note grows. A late rise in its cutoff can make an expressive entrance sound dull even when the lips respond on time. To play new notes without a recording of the original synthesizer, he needs the voice to predict that rise from the key and strike strength. He checks several gestures before deciding whether to adjust the lip model.

### Implementation

Predict the cutoff at every block entrance using the injected BrassCutoff. Compare the first half second of each held note against 500 independent Brazz observations at 48 kHz with 48 frames per block.

[`brass_color.py`](../../src/submediant/brass_color.py)

### Validation

Every predicted block must agree within 1 Hz. Both adverse controls must miss by over 1 Hz for each gesture. This checks the filter controls alone.

**Control** — Compare a fixed 3800 Hz cutoff and a one-block delay of the observed trajectory, retaining its first value at note onset.

## Check whether a falling drum peak means the pitch changed

Taloneth · [`taloneth_carrier_glide`](../../tests/fixtures/acceptance/carriers/carrier_glide.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a synthesized drum settle after the attack and wants to know whether to adjust how the skin stretches. Changing the tone color can move the strongest frequency even when the underlying vibration stays in tune. He compares a deliberate pitch slide with a steady oscillator whose phase modulation fades, using the recorded oscillator motion to decide whether the strongest frequency alone justifies changing the skin model.

### Implementation

Use the injected PhaseReadout and RingingModes to record complex motion and phase offsets through both transitions. Resolve the carrier from adjacent corrected samples and compare the strongest bins at each end.

[`head_waves.py`](../../src/submediant/head_waves.py)

### Validation

At 24 and 48 kHz require both drops above 90 Hz, agreement and dry drift within one 10 Hz bin, absolute sine error below 1e-8 and carrier error below 1e-6 Hz. Recovery requires phase telemetry and makes no claim about blind inference from a recording.

**Control** — Integrate each ideal pitch ramp analytically, compare every interval to its programmed mean frequency and hold an unmodulated tone steady. Ignoring the phase offset must fail.

## Check whether a moving resonance produces a cello wolf

Taloneth · [`taloneth_cello_bursts`](../../tests/fixtures/acceptance/cellos/cello_bursts.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is trying to explain a troublesome cello note that repeatedly swells and collapses under a steady bow. He shifts a bridge resonance while keeping the bow drive fixed. A small change in amplitude near the new resonance could look encouraging, so he counts repeated bursts before accepting this simplified explanation of the wolf note.

### Implementation

Sweep thirteen pitches at bridge centers of 175.1 and 195.1 Hz. Measure the normalized amplitude span and count peaks of prominence 0.2 between one and two seconds of sustained drive.

[`cello_motion.py`](../../src/submediant/cello_motion.py)

### Validation

Require span agreement within 0.001, exact peak counts, no uncoupled bursts and maximum response within 5 Hz of each center. Retain both counterexamples with nonzero spans below 0.3 and no qualifying bursts.

**Control** — Compare with an independent adaptive integration and repeat with zero coupling. Preserve the missed prediction of at least two bursts and span over 0.3 at each center.

## Distinguish ringing strings from bow input after lift

Taloneth · [`taloneth_cello_lift`](../../tests/fixtures/acceptance/cellos/cello_lift.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a cello continue after the player lifts the bow. A ringing string can keep moving on its stored energy, but an unintended bow force would keep feeding it. He compares the same stored vibration under a lifted bow and a lightly touching moving bow to decide whether the release needs correction.

### Implementation

Observe ten velocity returns at two pitches with gain 0.98 and measure tangential force and bow work. Keep bow speed fixed while removing the normal load.

[`cello_motion.py`](../../src/submediant/cello_motion.py)

### Validation

Require zero lifted force, free velocity within 1e-10 m/s and final RMS over 0.05 m/s. Continued contact must deliver over 0.01 mJ and change the waveform by over 5%.

**Control** — Predict the free tail by geometric decay of the initial sine. Reapply 0.1 N load to check that the work measurement detects continued contact.

## Measure what escapes past a rolling fingertip

Taloneth · [`taloneth_cello_stop`](../../tests/fixtures/acceptance/cellos/cello_stop.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding whether a cello string can end at a perfectly rigid fingertip. During vibrato a soft finger can absorb motion and let energy pass into the short stretch of string behind the finger. He repeats the same roll with both stops to learn whether that hidden stretch matters to the decay of high harmonics.

### Implementation

Start with modes five and eight separately. Vary the speaking and remaining lengths in opposite directions for one vibrato cycle. Measure speaking-wave RMS loss and outgoing energy behind the stop relative to incident energy.

[`cello_motion.py`](../../src/submediant/cello_motion.py)

### Validation

Require loss agreement within 1e-6 dB and energy ratio within 1e-8. The compliant stop must add over 1 dB loss and transmit over 0.1% for each mode. Require zero rigid transmission.

**Control** — Compare a rigid partition and a spring with damping against full-history wave interpolation with independently solved finger displacement.

## Check that vibrato reaches the moving string delay

Taloneth · [`taloneth_cello_tap`](../../tests/fixtures/acceptance/cellos/cello_tap.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing a cello whose pitch stays fixed even though the player rolls a finger to create vibrato. A display can show a changing string length while the audio loop keeps reading the same sample. He sends a known tone through the delay and recovers the actual read position from its phase before trusting the pitch control.

### Implementation

Send 150 and 200 Hz complex tones through a fractional delay modulated by 30 cents at 5 Hz. Recover delay and instantaneous frequency over one second at 48 kHz.

[`cello_motion.py`](../../src/submediant/cello_motion.py)

### Validation

Require peak errors under 0.001 sample and 0.01 Hz. The fixed tap must miss by over three samples and 0.3 Hz on both tones.

**Control** — Compare with ideal continuous sampling and a fixed tap that receives the same nominal period without modulation.

## Check the rise of a modulated tone

Taloneth · [`taloneth_carrier_attack`](../../tests/fixtures/acceptance/choirs/carrier_attack.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a synthetic note to swell at the same speed as a reference. An attack that restarts between audio chunks can sound like repeated strikes, and a change in modulation can disguise the problem. He keeps both oscillator speeds and feedback fixed while lengthening the attack and listens for a single continuous swell through the measured tone envelope.

### Implementation

Inject CarrierEnvelope around OperatorPair and extend the carrier attack from 128 to 256 samples. Compare eight windows of level and complex projections with the Android kernel.

[`choir_source.py`](../../src/submediant/choir_source.py) · [`feedback.py`](../../src/submediant/feedback.py)

### Validation

Require worst relative window errors below 0.0001 in both settings, exact partition equality and over 1% mismatch on at least one window with the wrong setting. Only the isolated operator pair is covered.

**Control** — Apply the original settings to the reserved input and compare irregular chunks against one continuous pass. The two upstream engines share ancestry.

## Separate oscillator feedback from a volume change

Taloneth · [`taloneth_feedback_shift`](../../tests/fixtures/acceptance/choirs/feedback_shift.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is recreating the bite of a synthetic tone. Feeding a little of the previous vibration back into the oscillator changes the shape of the tone even if the volume setting stays the same. He keeps the attack fixed and checks whether changing only the feedback reproduces the reference, including when the sound is processed in uneven chunks.

### Implementation

Inject CarrierEnvelope around OperatorPair and change feedback from one sixteenth to one quarter. Compare eight windows of level and complex projections with the Dexed kernel.

[`choir_source.py`](../../src/submediant/choir_source.py) · [`feedback.py`](../../src/submediant/feedback.py)

### Validation

Require worst relative window errors below 0.0001 in both settings, exact partition equality and over 1% mismatch on at least one window with the wrong setting. Only the isolated operator pair is covered.

**Control** — Apply the original settings to the reserved input and compare irregular chunks against one continuous pass. The two upstream engines share ancestry.

## Find the cause of an uneven sung tone

Taloneth · [`taloneth_glottal_cycles`](../../tests/fixtures/acceptance/choirs/glottal_cycles.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is shaping an exposed vocal line. The voice sounds uneven, and he needs to know whether to steady the timing of the vocal folds, smooth the strength of each pulse or reduce escaping breath. He holds the jaw still and varies those three features in isolation and together, checking whether each can be read from the air pulses alone.

### Implementation

Use FlowCycles to detect complete openings, project gain onto a raised cosine and measure relative residual energy as a root mean square ratio.

[`choir_source.py`](../../src/submediant/choir_source.py)

### Validation

Require exact spacing in samples and gain and breath fraction errors below 1e-9. These ideal pulses have silent closed phases and symmetric opening shapes.

**Control** — Use six known spacings and gains with two opposed breath sign sequences. Include dry and single-change conditions that expose cross-talk.

## Decide when to adjust a choir vowel

Taloneth · [`taloneth_section_tuning`](../../tests/fixtures/acceptance/choirs/section_tuning.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants the high and low sections of a choir to sustain a vowel without losing its color. Opening the mouth can bring the first resonance closer to a strong harmonic, but indiscriminate movement can spoil an already suitable vowel. He compares a fixed mouth opening with small adjustments across the bass, tenor, alto and soprano ranges.

### Implementation

Use JawAdjustment and SplitTract to change front area near the second harmonic for lower parts and toward the fundamental for upper parts. Repeat for two vowel shapes and two pitches per part.

[`choir_source.py`](../../src/submediant/choir_source.py)

### Validation

Require first resonance errors below 1e-6 Hz, a best improvement above 1 Hz per part, zero regression and at least one unchanged case. No singer dispersion or measured anatomy.

**Control** — Find pressure zeros of two ideal tube sections independently and include vowels that should stay fixed.

## Preserve charge between two electronic hi-hat hits

Taloneth · [`taloneth_paired_voltages`](../../tests/fixtures/acceptance/circuits/paired_voltages.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is evaluating a drum machine that changes its attack when a player repeats a hi-hat hit quickly. Its capacitors store charge, so the second electrical pulse can meet a different circuit even without physical cymbals touching. He compares pairs of unequal pulses with each pulse in a fresh circuit and observes the charge history and output voltage. He needs to know whether clearing the electronics at each hit would erase a real part of that response.

### Implementation

CapacitorBank advances three stored waves using four independent one-step unit responses of the WaveDigitalFilters hat resonator. Compare with its direct output and capacitor incident waves at 48 kHz. Follow 1 V with −0.375 or 0.625 V after 3, 11 or 23 frames. Reserve the positive second pulse and the longest gap as holdouts.

[`circuit_response.py`](../../src/submediant/circuit_response.py)

### Validation

Require state, output and superposition errors within 5e-5 V for six pulse pairs and their isolated controls across 510 frames. The measured linear transition applies only to this fixed circuit. This cannot establish acoustic cymbal behavior.

**Control** — Check the sum of two isolated external traces against each paired run. Require each retained pair to differ from the fresh second pulse by over 0.0001 V in both peak state difference and peak output difference from the second strike onward.

## Check which organ signals each stereo channel selects

Taloneth · [`taloneth_scanner_grid`](../../tests/fixtures/acceptance/circuits/scanner_grid.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to understand how a virtual organ makes a sustained note seem to move across the stereo field. Its scanner blends nine signals taken from different points along an electrical circuit. A shared sweep on both channels could erase that movement even if the signal level stays correct. He measures the fraction of each signal sent left and right as the scanner turns. This lets him check the electrical motion before introducing a rotating speaker.

### Implementation

TapScanner folds opposite phase sweeps over nine positions. Compare the two sets of linear blend weights with BYOD scanner functions evaluated at 14 of the 1024 table nodes, including the endpoints and changes in direction.

[`circuit_response.py`](../../src/submediant/circuit_response.py)

### Validation

Require every dimensionless tap weight and both channel sums against unity within 3e-6 across all 14 positions. This covers discrete node selection only. Filtering, interpolation between nodes and rotating radiation remain separate questions.

**Control** — Copy the left phase to the right. Require a weight error above 0.5 both on the even-indexed development nodes and the odd-indexed holdouts.

## Change several circuit values on the same sample

Taloneth · [`taloneth_series_changes`](../../tests/fixtures/acceptance/circuits/series_changes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing an electronic instrument whose controls move together. The circuit remembers charge from the previous sound. If it calculates the next voltage using an old combined resistance, a player could hear a jump that depends on the order of software updates. He changes two resistors and a capacitor while charge remains, repeats every update order and compares the voltages and stored energy. This tells him whether a single gesture can safely change all three values at once.

### Implementation

SeriesCircuit applies one batch to a SeriesLoad and passes the incident wave into the next frame. Replay both eight-frame drives at 48 kHz against independent chowdsp_wdf measurements of immediate and explicitly refreshed propagation.

[`circuit_response.py`](../../src/submediant/circuit_response.py)

### Validation

Across 12 cases require both parent impedances within 1e-9 Ω, incident and reflected waves within 1e-12 V and capacitor energy within 1e-19 J. This checks the stated series topology with retained wave history. Work done moving the controls remains unmeasured.

**Control** — Check the initial charge by voltage division. Compare the two valid reference paths and all six orders. When the external parent update is omitted, every order must show over 1 Ω peak total impedance error and over 0.0001 V peak incident error.

## Distinguish a broad strike from a point impulse

Taloneth · [`taloneth_drum_patch`](../../tests/fixtures/acceptance/contact/drum_patch.json) · [HIT03 — Vary the footprint of a strike](../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike) · `luthier2_head`

### Description

Taloneth is evaluating whether a virtual drum can distinguish a broad mallet from a pointed stick. Both can deliver the same total push, yet a wide tip spreads it across parts of the head that may move in opposite directions. He varies the size and location of the strike and checks which vibration patterns weaken or reverse direction. This tells him whether the model preserves the differences a drummer expects when choosing a mallet.

### Implementation

MembraneProjection returns mass-normalized sine and cosine weights for a fixed unit disk. Use two radial roots per angular order from zero through three, at 0, 0.7 and 1.4 radians.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require absolute signed errors at most 1e−8, pair energy fraction errors at most 0.01 and rotation drift at most 1e−12. At center require angular energy below 1e−6 of axisymmetric energy. This checks HIT03 projection only, outside the kit renderer.

**Control** — Integrate the normalized modes over the patch with 10 radial and 40 angular samples, then 20 radial and 80 angular samples. Require signed changes at most 1e−10. The point limit catches a spurious attenuation. Off-axis signed weights expose reversed orientation even when energy agrees.

## Stop a lifted stylus from triggering surface marks

Taloneth · [`taloneth_pressure_marks`](../../tests/fixtures/acceptance/contact/pressure_marks.json) · [BODY03 — Tie surface defects to distance](../inspiration/luthier2-defect.md) · `luthier2_defect`

### Description

Taloneth is testing a virtual record player. A scratch should return when the same part of the record passes under the stylus. A timer can produce clicks even while the record is stopped, and a position tracker alone can trigger them while the stylus is lifted. He lowers the stylus, doubles the speed, pauses and reverses the record, then lifts the stylus to check which scratches should still register.

### Implementation

SurfaceTravel.engaged updates the pressure latch before each signed move at 24 kHz. Pressure rises and falls over 1000 frames with thresholds of 0.6 and 0.4. SmoothSwitch blends a unit contrast over 480 frames.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_fault.py`](../../src/submediant/luthier_fault.py)

### Validation

At both seeded offsets require nine crossings within one frame, exact positions and directions, no stopped events and pressure changes at 600 and 11600. Require identical results across blocks of 1, 127, 512 and 12000 frames. Check a monotone switch with exact endpoints and maximum step at most 0.004 full scale. No wear or sound synthesis is inferred.

**Control** — Intersect each constant-speed segment with marks spaced 1200 µm apart, admitting only frames 600 through 11599. A constant travel clock fires twice during the stop on each surface. An abrupt unit switch jumps by one.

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

Require exact read-only PCM values scaled by 1/32768 at 24 kHz. Require the specific digest and format rejections for the altered and wrong-rate files. This tests synthetic member identity only.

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

## Compare three ways to raise a plucked note

Taloneth · [`taloneth_afterlength`](../../tests/fixtures/acceptance/courses/afterlength.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing a zither with an oud. A player can press the short part of a zither string beyond the bridge or move the bridge itself. On a fretless oud the player can instead shorten the vibrating length with a fingertip. The resulting pitch alone cannot tell him whether those gestures also change how much energy reaches the other side of the bridge. He holds the pick stroke steady to isolate that difference.

### Implementation

Raise the uncoupled speaking pitch by one and two semitones using each gesture. Simulate two modes joined by a spring and measure both segment energies for 20 ms after the same rectangular force pulse begins.

[`course_motion.py`](../../src/submediant/course_motion.py)

### Validation

Require six cases with pitch error below 0.001 cent, tension error below 1e-8 N and energy trace errors below 1e-5 relative. Require over 2% separation between afterlength traces and zero energy in the isolated receiver.

**Control** — Use an independent state transition for each geometry and an isolated receiver with zero coupling. Compare the three afterlength energy histories pairwise at each matched pitch.

## Retune two ringing gayageum strings independently

Taloneth · [`taloneth_bridge_bank`](../../tests/fixtures/acceptance/courses/bridge_bank.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing a virtual gayageum, a Korean zither where each string has its own movable bridge. Two strings can start at the same pitch with different bridge positions. He wants each one to keep its own setting as the player moves the bridges at different times. He compares a gradual movement with an abrupt retune to catch a model that applies every adjustment to the whole instrument.

### Implementation

Pluck both strings at 220 Hz and change the first bridge at tick 1024 and the second at 2048. Compare the two delay trajectories with stepped and smoothed response while retaining each ringing history.

[`course_motion.py`](../../src/submediant/course_motion.py) · [`pluck_transfer.py`](../../src/submediant/pluck_transfer.py)

### Validation

Require four traces with prefix and suffix errors below 0.001 and 0.01 relative respectively. The two host paths must differ by more than 10% per string. Reordering must preserve each output within 1e-12.

**Control** — Use paired traces from the isolated GayageumSynth C++ strings. Measure the suffix after each individual command separately from the prefix and reverse the order of the native strings.

## Tell a late second pluck from a mistuned string

Taloneth · [`taloneth_course_beat`](../../tests/fixtures/acceptance/courses/course_beat.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is setting up an instrument with paired strings that sound together. The first instant can sound weak if the player releases one string later, while a small tuning difference makes the note swell and fade repeatedly. He checks both unison and octave pairs so that he can choose between changing the release gesture and retuning the instrument.

### Implementation

Observe the shared 400 Hz partial of a 200 Hz string and the nearest partial of its partner. Cross four partner frequencies with simultaneous release and a 30-sample delay. Measure the onset magnitude and one second of power modulation.

[`course_motion.py`](../../src/submediant/course_motion.py)

### Validation

Across eight cases keep onset and tuned power variation errors under 1e-8. Require a 2 Hz modulation peak within 0.01 Hz, power span above 3.99 and span change below 1e-8 for detuned pairs.

**Control** — Use phase addition at the second release. Compare exactly tuned pairs with a two-hertz difference between the observed partials. Measure steady modulation depth separately from the onset.

## Separate a harp pedal pitch change from a brushing disc

Taloneth · [`taloneth_fork_disc`](../../tests/fixtures/acceptance/courses/fork_disc.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a rattle when a harp player raises a ringing note. The pedal changes the length that can vibrate, but a nearby tuning disc may also brush a string after a hard pluck. He wants to know whether the pitch change and the extra contact can be adjusted independently so that softly played notes stay clear.

### Implementation

Raise a string by a semitone at maximum displacement. For four pluck heights measure the work needed to retune, the force against a spring beyond a half-millimetre gap and the total stored energy over 20 ms.

[`course_motion.py`](../../src/submediant/course_motion.py) · [`harp_motion.py`](../../src/submediant/harp_motion.py)

### Validation

Require eight cases with peak force error under 0.001 N, relative energy drift under 0.001 and work error under 1e-10 J. Require zero reaction when clear or disengaged and at least one return in every contacting case.

**Control** — Use exact circular motion on either side of the clearance crossing. Disengage contact at each height without changing the requested pitch step. Count returns to contact after release.

## Preserve the changing balance of ring and wash during a choke

Taloneth · [`taloneth_crash_pressure`](../../tests/fixtures/acceptance/cymbals/crash_pressure.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching a cymbal whose clear ringing tones and diffuse wash fade at different rates when a drummer grabs the edge. If he uses one pressure curve for both, the overall level can drop while too much wash remains. He checks a grip pressure held out of the initial comparison before accepting the two decay curves.

### Implementation

Apply separate per-sample gains to the ringing and wash channels of an unchoked Los Platos crash. Compare signed samples during and after a 32-tick pressure pulse.

[`cymbal_motion.py`](../../src/submediant/cymbal_motion.py)

### Validation

Require four pressure cases and worst relative channel errors below 0.2%. Using the modal gain alone must miss the held wash by over 5%.

**Control** — Use the original standalone engine at pressures 0.2, 0.5 and 0.9, then test 0.76. Apply the modal gain to the wash as a negative control on the held pressure. Compare before final mixing.

## Choose a clock for brief stylus, rim and felt impacts

Taloneth · [`taloneth_impact_clock`](../../tests/fixtures/acceptance/cymbals/impact_clock.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing the impacts that excite a cymbal rim, a record stylus and a felt hammer. A stylus can finish its collision in little more than an audio sample. Missing the force peak could make an integration error sound like a softer material. He checks how many internal steps each contact needs before trusting the resulting force.

### Implementation

Launch each reduced mass at its specified speed against a stationary surface and integrate the unilateral contact at 2, 8, 32 and 128 steps per 48 kHz frame.

[`cymbal_motion.py`](../../src/submediant/cymbal_motion.py) · [`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

For all three impacts at the finest rate require relative impulse error below 1%, peak error below 2%, duration error at most two internal steps and no tension at any rate. Require at least one coarse peak miss above 2%.

**Control** — Compare force peak, impulse and first separation with an adaptive integration. Keep the unresolved coarse peak as a control. The stylus experiment excludes the arm and tracking preload.

## Separate a traveling cymbal grip from a common release

Taloneth · [`taloneth_moving_grip`](../../tests/fixtures/acceptance/cymbals/moving_grip.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing a drummer sliding a hand over a ringing cymbal with a simple fade. A fade can match the remaining energy while leaving the wrong pitches audible. He checks which vibrations survive the moving grip after different strike widths and positions so he can decide when to keep the hand motion in the model.

### Implementation

Average four radial shapes over tip, shoulder, brush and mallet footprints at the bell, bow and edge. Integrate local squared motion under a grip moving outward for 80 ms.

[`cymbal_motion.py`](../../src/submediant/cymbal_motion.py)

### Validation

Require 12 cases with absolute amplitude error under 1e-6 and additional decay rates spanning over one per second. Keep the energy mismatch below 1e-10 relative while the common fade misses the final modal vector by over 1%.

**Control** — Use continuous quadrature for signed amplitudes and fit a common release to the final modal energy of each strike. Exclude residual noise.

## Track how the hi-hat opens after a tilted landing

Taloneth · [`taloneth_seat_arc`](../../tests/fixtures/acceptance/cymbals/seat_arc.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a drummer closing and reopening the hi-hat with the foot alone. A tilted seat brings one rim into contact before the other side. Air escaping between the plates can change the force at the foot without changing which parts touch on the same prescribed path. He needs to distinguish those effects before adjusting the pedal response.

### Implementation

Move the upper rim at 0.13 m/s in both directions. At 1024 points around the edge measure the touching fraction and integrate the signed force during opening.

[`cymbal_motion.py`](../../src/submediant/cymbal_motion.py)

### Validation

Keep arc error below 0.003 of circumference and relative impulse error below 0.1%. Removing wobble must change the arc by over 0.05 at some point. Removing air must preserve the arc and change impulse by over 1%.

**Control** — Compare the contact arc with circular geometry and the opening impulse with 16384 sectors. Remove wobble and squeeze pressure separately while retaining the center trajectory.

## Refine piano energy calculations without moving a pedal or a finger

Taloneth · [`taloneth_damper_refinement`](../../tests/fixtures/acceptance/damper/damper_refinement.json) · [RE08 — Check energy at a finer clock](../inspiration/luthier2-keyboard.md#replay) · `luthier2_keyboard_study_refine`

### Description

Taloneth is checking a virtual piano where a pedal catches selected notes just as a pianist releases a chord. Although the felt pads land on schedule, the calculated energy left in the strings disagrees with a solution he can work out independently. Before changing how the pianist plays or how the instrument loses energy, he repeats each gesture with shorter calculation steps. He needs to know whether that alone restores the energy balance without shifting a single finger or pedal event.

### Implementation

Recheck hand substitution and repeat readiness with KeyMotion. Feed the same PedalTravel crossings to the C5 piano action for both calculations. Hold each contact window fixed at 24 kHz while DamperEnergy composes one or four implicit midpoint steps per frame. Start three strings at 1 mJ each and the soundboard at 0.1 mJ for 50 ms with transfer, additional pad loss and board loss of 4, 80 and 12 per second respectively.

[`damper_motion.py`](../../src/submediant/damper_motion.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`piano_action.py`](../../src/submediant/piano_action.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py)

### Validation

Require unchanged hand labels and deadlines with hammer speed within 1e-9 m/s, exact pedal control and damper windows, and zero pad work on the high key. Every refined row must meet 1e-10 J separately for summed absolute key errors, absolute board error and summed absolute pad work errors. Each maximum must fall at least eightfold and match the four-step result rounded to 0.01 pJ. This checks numerical convergence on inspected synthetic inputs only.

**Control** — Check the original 36 hand schedules against analytical travel times and native gate validation. Compare the 36 pedal schedules against half-depth crossings, exact exponential loss and analytical transfer to the board. Reproduce all one-step failures and the archived peak errors rounded to 0.01 pJ before evaluating the finer step.

## Change fingers on a held piano key before striking again

Taloneth · [`taloneth_key_substitution`](../../tests/fixtures/acceptance/damper/key_substitution.json) · [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`

### Description

Taloneth is checking a piano fingering that asks the player to keep the top of a chord sounding while changing fingers on the lower key. A score can leave room for the next note even if the hand cannot span the chord, the lower key briefly comes free during the swap or the mechanism has too little time to reset. He shifts the handover and the repeat around their deadlines and compares a quick strike with a slower press to see which versions he can keep in the part.

### Implementation

Validate C4 paired with D5 or E5 and a repeated C4. KeyMotion integrates a 0.4 m/s strike or acceleration from rest at 10 m/s² up to that speed. Check hammer speed at 8 mm with a 5 to 1 lever, bottom at 10 mm, 190 mm reach at 23.5 mm per white key and 3 mm return at 200 mm/s after release at frame 1200.

[`damper_motion.py`](../../src/submediant/damper_motion.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py)

### Validation

Require all 28 false acceptances to be resolved, exact bottom and reset frames and all three feasibility labels for every schedule. Hammer speed must match 2 m/s within 1e-9 m/s. This checks prescribed geometry and motion without escapement dynamics.

**Control** — Native keyboard gates admit all 36 schedules. At 24 kHz the strike bottoms at 600 and the press at 1080. Only the narrower chord fits. The thumb leaves at 1120 and a replacement must already be present on that frame. The key resets at 1560.

## Check energy transferred to the piano soundboard during pedal changes

Taloneth · [`taloneth_key_transfer`](../../tests/fixtures/acceptance/damper/key_transfer.json) · [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`

### Description

Taloneth wants a virtual piano to sustain a chord naturally after the player lifts their fingers. A vibrating string transfers some energy to the soundboard and loses more when a felt pad lands. Getting the timing right may still leave the wrong amount of energy in the instrument. He compares instant pedal switches with pedals that take time to move and checks the energy left in each string, the soundboard and the pads before trusting this calculation.

### Implementation

Apply PedalTravel to three staggered releases and use C5 damper windows for 36 combinations of pedal depth, speed and timing. From frames 1200 to 2400 at 24 kHz, DamperEnergy advances one implicit midpoint step per frame. Each key starts at 1 mJ and the board at 0.1 mJ. Key transfer is 4/s, additional closed-pad loss 80/s and board loss 12/s.

[`damper_motion.py`](../../src/submediant/damper_motion.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`piano_action.py`](../../src/submediant/piano_action.py)

### Validation

Require exact labels and separate reductions in total key and board errors. Reproduce the XK06 refutation with all 36 rows missing the 1e-10 J limit on at least one of summed absolute key errors, absolute board error and summed absolute pad work errors. Match the original peak errors to 0.01 pJ. This is one-way energy transfer in a synthetic instrument.

**Control** — Use exponential string decay and analytical convolution into the board for the prescribed contact windows and for the native binary pedal comparator. Preserve the undamped treble indicated by the C5 profile. Resonant Grand inspired local pad loss and Pajupilli the undamped high register.

## Check which piano strings keep ringing when a pedal catches late

Taloneth · [`taloneth_pedal_travel`](../../tests/fixtures/acceptance/damper/pedal_travel.json) · [MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release](../inspiration/luthier2-keyboard.md) · `luthier2_keyboard`

### Description

Taloneth is planning a piano passage where one foot must leave the soft pedal to press a second pedal that holds only the notes still depressed. The other foot briefly lifts the dampers from all strings. Treating each pedal as an instant switch can hold the wrong note or hide a need to move the same foot twice at once. He varies travel speed, depth and timing to find out which strings stay free and how much energy the felt pads remove when they return.

### Implementation

PedalTravel maps each stroke to a half-depth crossing interval and compares left-foot occupancy through full return. The C5 piano action applies those intervals to MIDI keys 60, 61 and 96 struck at frame 600 and released at 1200, 1201 and 1202. DamperEnergy measures pad work with one midpoint step per frame at 24 kHz.

[`damper_motion.py`](../../src/submediant/damper_motion.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`piano_action.py`](../../src/submediant/piano_action.py)

### Validation

Across 36 synthetic gestures require 78 initial label mismatches, zero remaining mismatches and exact open windows. Retain the MOVE21 refutation because the sum of absolute pad work errors exceeds 1e-10 J on every row, peaking at 603.78 pJ rounded to 0.01 pJ. The undamped high key must lose zero energy to the pad.

**Control** — Compare against the native binary commands and independent half-travel deadlines. Move the capture around frame 1200 and soft shift around 600 by the same offset. The late catch holds only key 61. Sustain starts moving at 1440 and returns from 1920. Quarter depth must never lift a damper. Compare pad work with exact exponential loss over each contact interval.

## Tell a simple delay from a pulse that spreads as it travels

Taloneth · [`taloneth_impulse_dispersion`](../../tests/fixtures/acceptance/dispersion/impulse.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is checking why a virtual instrument can sound softer at the start even though its measured frequency levels agree with a reference. A pulse might simply arrive late, or its low and high components might travel at different speeds and arrive separately. He sends identical short pulses through both kinds of path and adds an echo that cancels certain frequencies. He checks timing only where enough signal survives, so that a missing frequency cannot fool him into changing the instrument’s tuning or attack.

### Implementation

DispersionMeter measures phase and group delay on the first 64 bins of 512-sample impulses at 24 kHz. Compare seven samples of delay with two first-order allpasses. Include both exact and near cancellations. Exclude magnitudes at or below 1e−7 of peak before unwrapping each band and exclude band endpoints from centered differences.

[`dispersion_meter.py`](../../src/submediant/dispersion_meter.py)

### Validation

Across nine cases require identical masks, absolute phase and delay errors within 1e−10 rad and 1e−12 s and maximum magnitude mismatch below 1e−10. Delay spread must stay below 1e−8 s for the delayed impulse and above 80 µs for both allpasses. This is a synthetic timing check, independent of perception.

**Control** — Check pinned diff-apf phase and derived delays against analytical transfer functions within 1e−9 rad and 1e−6 s. Require missing phase at echo bins 16 and 48. Directly differencing unmasked phase must miss by over 100 µs for every echo.

## Measure damping while a piano partial changes pitch

Taloneth · [`taloneth_partial_drift`](../../tests/fixtures/acceptance/drift/partial_drift.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how much damping a piano string needs after the hammer leaves. Each component of its sound can drift slightly in pitch as the string settles. A measurement fixed at one frequency may report a change in loudness simply because the vibration moved away from that frequency. Before changing the string model, he checks whether following the moving pitch recovers a steady level when the vibration amplitude stays constant and the correct decay when damping is present.

### Implementation

Use the injected PartialTracker to estimate phase motion and the original decay. Compare a fixed carrier projection with PartialEnvelope following the estimated local frequency and slope. Measure both window widths on rising, falling and stationary tones with and without damping.

[`partial_motion.py`](../../src/submediant/partial_motion.py) · [`partial_drift.py`](../../src/submediant/partial_drift.py)

### Validation

Require six cases per width, relative amplitude error below 0.1% and damping error below 0.005 per second. Each chirp must expose over 2% fixed bias and at least a twentyfold reduction. Require stationary bias below 0.1% and original slope agreement within 1e-9 per second. Scope is isolated linear sweeps with exponential envelopes.

**Control** — Use independently prescribed envelopes and frequency sweeps. Verify the fixed trace against the original tracker, include stationary tones and substitute a tracker that reports no drift.

## Predict a kick drum tail at a new excitation duration

Taloneth · [`taloneth_kick_filter`](../../tests/fixtures/acceptance/drives/kick_filter.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching an electronic kick drum whose oscillator rings after a short electrical pulse. A model that gets the initial click right can still have the wrong decay. He changes how long the pulse lasts without adjusting the resonance so he can check whether the filter predicts the ringing on a setting he has kept aside.

### Implementation

Drive a stationary 160 Hz linear kick filter with equal-area rectangular and triangular pulses lasting one and three milliseconds, then two milliseconds. Measure the signed output and the tail after ten milliseconds.

[`drum_drive.py`](../../src/submediant/drum_drive.py)

### Validation

Require each full trace and tail within 1% relative error and both substituted pulses to miss by over 10%.

**Control** — Compare six captures from the isolated ChowKick linear kernel. Substitute the one millisecond input for the withheld two millisecond case separately for each pulse shape.

## Separate apparent attack pitch from a changing kick resonance

Taloneth · [`taloneth_kick_glide`](../../tests/fixtures/acceptance/drives/kick_glide.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a pitch drop at the front of a kick sound. The first loud peak includes the excitation itself, so moving that peak can look like the drumhead changed tension. He checks a filter with fixed tuning to learn whether the attack alone can account for that impression before using it to set a physical tension curve.

### Implementation

At a fixed 160 Hz setting, time the interval from the pulse maximum in the output to the next positive crest. Compare that early estimate to late crest spacing between 20 and 95 milliseconds.

[`drum_drive.py`](../../src/submediant/drum_drive.py)

### Validation

Require early lags within one sample and late frequencies within 0.5 Hz of the host. Require over 3 Hz early separation but less than 0.5 Hz late separation at two milliseconds.

**Control** — Repeat the six rectangular and triangular cases against the isolated ChowKick linear kernel. Compare both shapes at the same two millisecond duration.

## Tell a buried beater from a damped kick drum

Taloneth · [`taloneth_kick_hold`](../../tests/fixtures/acceptance/drives/kick_hold.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is trying to explain why a kick drum sounds shorter when the player keeps the pedal down. The beater can repeatedly touch the head, while an air vent or a pillow also changes how quickly the drum dies away. He keeps the entry speed fixed so he can identify which changes come from the foot and which come from the drum setup.

### Implementation

Cross two pedal rest positions with open and closed vent and two batter loss settings at one metre per second. Count positive contact runs and measure contact fraction and early-to-late speed changes on both heads.

[`drum_drive.py`](../../src/submediant/drum_drive.py) · [`percussion_transfer.py`](../../src/submediant/percussion_transfer.py)

### Validation

Require exact impact counts, duty error below 0.002 and level errors below 0.05 dB. Require more contacts and higher duty under restraint, and a change over 0.1 dB for each setup control.

**Control** — Compare all eight cases to an independent adaptive integration. Vary vent area and pillow loss one at a time and compare buried and released contact at each setting.

## Check whether a longer rim stroke leaves energy in the drum

Taloneth · [`taloneth_rim_budget`](../../tests/fixtures/acceptance/drives/rim_budget.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing a short cross-stick hit with a longer brush stroke. Applying the same impulse to a vibrating rim can push it forward and then resist its return. He wants to know how much work actually remains before using a recorded response to set the loudness. The longer rim pulse leaves much less than he predicted, so he keeps that counterexample visible.

### Implementation

Apply equal-impulse one and eight millisecond half-sines separately at rim and shell ports of a coupled pair. Integrate the signed work of each applied force.

[`bridge_loading.py`](../../src/submediant/bridge_loading.py) · [`drum_drive.py`](../../src/submediant/drum_drive.py)

### Validation

Require agreement within one microjoule and zero undriven work. Require the long rim pulse below one microjoule in both calculations, all other driven cases above it, and a duration contrast over 10%.

**Control** — Compare against independent adaptive integration and keep the undriven port silent in external work. Preserve the missed one microjoule minimum on the eight millisecond rim pulse.

## Separate wire tension from snare strike strength

Taloneth · [`taloneth_snare_tension`](../../tests/fixtures/acceptance/drives/snare_tension.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a snare that responds differently to a soft ghost note and a firm accent. Turning up the wire noise would not tell him whether the wire spends more time touching the head or whether it takes energy away from the head. He repeats each stroke at two wire tensions and checks the motion before adding sound effects.

### Implementation

Use head speeds of 0.15 and 0.9 metres per second with wire modes at 230 and 350 Hz. Measure contact duty and the head speed change between the first and last ten milliseconds.

[`percussion_transfer.py`](../../src/submediant/percussion_transfer.py)

### Validation

Require duty error below 0.002 and level error below 0.05 dB. Require positive connected and zero disconnected duty, a tension contrast over 0.005 duty and 0.05 dB, and a wire removal contrast over 0.01 dB.

**Control** — Compare the centered difference solver against independent adaptive motion and remove the wire spring on both strikes.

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

## Identify a missing mouthpiece volume by its upper resonances

Taloneth · [`taloneth_apex_volume`](../../tests/fixtures/acceptance/duct/apex_volume.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning a virtual saxophone whose narrow end stops short of the tip of a complete cone. He could add length to bring the lowest note into tune. He needs to know whether that shortcut also preserves the higher notes a player reaches by changing breath.

### Implementation

Model the missing air as a compliance at a 4 mm inlet in a cone ending at 16 mm. Find four resonances with an ideal open end.

[`duct_response.py`](../../src/submediant/duct_response.py)

### Validation

Require volume error below 1e-12 relative and fundamental mismatch below 0.1 Hz, with an upper resonance differing by more than 1%.

**Control** — Independently tune an inlet cylinder to the same first resonance. Check the missing volume by direct cone geometry.

## Preserve the pressure pattern as the bore widens

Taloneth · [`taloneth_cone_field`](../../tests/fixtures/acceptance/duct/cone_field.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is approximating a tapered bassoon with straight pipe segments. A model can play the right first note while placing a pressure minimum on the wrong side of a finger hole. He compares pressure along the tube and the gaps between resonances before deciding how many segments to use.

### Implementation

March from the open end at 91, 233 and 401 Hz. Compare pressure and flow at 17 positions per case. Approximate both cones with equal midpoint cylinders and measure the first five peaks every 0.1 Hz.

[`duct_response.py`](../../src/submediant/duct_response.py)

### Validation

Require 12 fields within 1e-9 relative, monotonically falling worst pressure error to below 1%, and final spacing errors at most 0.2 Hz. Retain coarse errors.

**Control** — Compare the 2.5 m and withheld 1.75 m cone and cylinder fields with the Yvhann solver. Compare stepped pressure and spacing against exact propagation.

## Separate bamboo flute buzz from a change in breath response

Taloneth · [`taloneth_dimo_reaction`](../../tests/fixtures/acceptance/duct/dimo_reaction.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is giving a bamboo flute its characteristic membrane buzz. A filter can make a sustained note brighter without changing how hard a musician must blow to start it. He compares a membrane heard only in the output with one that pushes back on the bore, and measures the first vibration separately from the sustained tone.

### Implementation

Compare the isolated Dizi render loop at three breath settings with membrane off and on. In a separate normalized pair of oscillators compare bypass, one-way and reciprocal coupling over 200 periods. Measure growth threshold, first 0.01 bore crossing and second harmonic over the last 64 periods.

[`duct_response.py`](../../src/submediant/duct_response.py)

### Validation

Require identical external bore, nonzero low membrane and changed high-drive harmonic ratio. Require bypass parity within 1e-6, reaction over 1%, onset shift above 0.001 within 1e-6 of theory, later starts and second harmonic above 1e-6.

**Control** — Use the external dry bore and a linear characteristic equation. Retain the missed external membrane crossing at low breath and the high-drive startup lag. The normalized model is independent of the host pressure scale.

## Retune a filtered wind loop across the register

Taloneth · [`taloneth_loop_delay`](../../tests/fixtures/acceptance/duct/loop_delay.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth darkens a virtual saxophone by filtering the wave that returns to the reed. A filter also delays that wave and can detune the note. He wants to preserve the tuning as the player changes pitch and the filter changes strength.

### Implementation

Measure the phase of a 512-sample impulse response for each one-pole filter at 48 kHz. Compensate using its frequency-dependent delay.

[`duct_response.py`](../../src/submediant/duct_response.py)

### Validation

Require all six fixed errors above 0.01 radian and all adjusted residuals below 1e-6 radian.

**Control** — Repeat with a fixed 35 microsecond correction inspired by the saxophone patch.

## Check the effect of a flute hole through a thick wall

Taloneth · [`taloneth_trill_chimney`](../../tests/fixtures/acceptance/duct/trill_chimney.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is importing flute measurements into a virtual instrument. A tone hole through the wall contains moving air. If he treats that hole as an opening with no depth, the upper notes may be sharp even when he has measured the tube correctly. He isolates the head section to quantify the effect.

### Implementation

Convert the dimensions through the first trill hole to metres, compute chimney inertance and locate four resonances from the pressure transfer.

[`duct_response.py`](../../src/submediant/duct_response.py)

### Validation

Require a 200.7 mm head within 1e-9 mm, relative mass error below 1e-10, frequency errors below 0.1% and both upper shifts above 5 Hz.

**Control** — Use independent finite element estimates for the isolated downstream section both with and without the chimney. Keep the key and end corrections out of both solvers.

## Test a pressure forecast on unfamiliar flute breaths

Taloneth · [`taloneth_breath_curve`](../../tests/fixtures/acceptance/envelope/taloneth_breath_curve.json) · [RE05 — Predict onset on an unseen breath ramp](../inspiration/luthier2-curvature.md) · `luthier2_curvature`

### Description

Taloneth is evaluating whether a flute player needs extra pressure measurements to plan a reliable entrance. A simpler method could predict the start of a note from the sound of previous breaths alone. Using a simulated flute, he trains both methods on the same five breath speeds and compares them on new, unevenly disturbed breaths. He checks which distance from the blowing edge makes the note sound first, since getting that order wrong could make a player adjust in the wrong direction.

### Implementation

First replay PressureLine with matched breath noise and signed JetAperture calibration. WindEnvelope.curved interpolates the early pressure crossing and growth separately, adding the median delay to audible onset. Use five RE04 training ramps at seed 17. Score 18 new paired Pajupilli RE05 attacks per hiss and aim setting at 6 and 10 mm. JetAperture checks nominal aim.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require all 12 paired attacks to advance by at least 1 ms at higher gain and all 24 static settings to recover aim within 1e−10. Reproduce the refutation. Match published median absolute errors to the nearest microsecond from 1 ms bins. The candidate misses the 2 ms near, 1 ms far and 2 ms lead limits in every group. It reverses six of 18 orders while output timing reverses none. Require no ties or half-octave misses at 1310 Hz. This checks historical scalar observations, excluding new simulator captures and human trials. Require finite forecasts and match every signed prediction minus onset in seed then ramp order at both edges, rounded to microseconds against the archived dec7828 predictor.

**Control** — Compare against WindEnvelope.curve on sound onset alone with the same five ramps, and WindEnvelope.linear using the two endpoint pressure rises. Check signed lead against paired recorded times. Only the commanded ramp enters prediction after calibration.

## Check whether a flute timing improvement holds at both blowing distances

Taloneth · [`taloneth_pressure_growth`](../../tests/fixtures/acceptance/envelope/taloneth_pressure_growth.json) · [RE04 — Use early pressure to forecast onset](../inspiration/luthier2-envelope.md) · `luthier2_envelope`

### Description

Taloneth is helping a flutist judge how early to start blowing so a note lands on the beat. A shorter gap between the lips and the flute’s edge can change when the air starts to vibrate. He uses the pressure rise from two practice breaths to predict when a note will sound for other breaths in a flute simulation. He checks each gap separately because a better average could hide a worse prediction for the way the player holds the flute.

### Implementation

First replay PressureLine with matched breath noise and signed JetAperture calibration. WindEnvelope.linear interpolates pressure crossings from seed 17 at 8 and 60 ms. Compare 6 and 10 mm edges against pinned Pajupilli RE04 observations at 48 kHz and 500 Pa. JetAperture checks nominal aim. Each pair shares a ramp and seed.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require all 12 paired attacks to advance by at least 1 ms at higher gain and all 24 static settings to recover aim within 1e−10. Match published median absolute errors rounded to microseconds from 1 ms bins. Each hiss and aim group must gain over 1 ms overall, with six correct orders and no ties or half-octave misses at the fixed 1310 Hz reference. Retain the 83 µs regression at 6 mm and 6732 µs improvement at 10 mm. This replays timing from archived observations without rerunning the simulator. Require finite forecasts and match every signed prediction minus onset in seed then ramp order at both edges, rounded to microseconds against the archived dec7828 predictor.

**Control** — WindEnvelope.integrated and JetTransit replay the RE01 proxy at convection fraction 0.175. Its AIR02 calibration is a 20 ms ramp, 8 mm gap, speed 16.72064526 m/s and onset at 24 ms. Neither predictor receives held pressure or sound onset.

## Distinguish a growing vibration from a timely entrance

Taloneth · [`taloneth_growing_attacks`](../../tests/fixtures/acceptance/excitation/growing_attacks.json) · [WIND02 — Recognize a failed attack](../inspiration/luthier2-onset.md) · `luthier2_onset`

### Description

Taloneth is planning an entrance for a reed or brass player. The air pressure inside the instrument can begin growing yet still be too weak to establish a note before the next beat. He varies blowing pressure and the initial disturbance, listening through the same short interval in each case. He wants to know how often a promising growth estimate would leave a gap in the part.

### Implementation

WindMode advances the pressure and its quadrature at 200 Hz with an inward reed or an outward lip resonating at 160 Hz. At 24 and 48 kHz sweep 300 through 2700 Pa in 150 Pa steps from 10 and 100 µPa. Fit peak growth after 100 ms. WindRegister labels four 40 ms windows for each attack.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across 136 trajectories require growth error at most 0.02 per second, pressure crossing error at most 2 Pa and change on doubling sample rate at most 0.2 Pa. At the smaller seed every attack must fail within 160 ms, including 22 growing trials per rate. At the larger seed require 12 reed and 11 lip failures per rate. This assumes a linearized player and one bore mode.

**Control** — Check signs and growth rates against the reed slope and the largest real part of the lip characteristic roots. Compare all quiet and intended window labels to the archived dec7828 runs. Count growing trials with no intended window.

## Preserve the first flute echo across reload

Taloneth · [`taloneth_jet_return`](../../tests/fixtures/acceptance/excitation/jet_return.json) · [P69a/b — Measure jet aim independently](../inspiration/luthier2-offset.md) · `luthier2_offset`

### Description

Taloneth is saving a virtual flute for another session. The initial puff can sound the same even when a lost setting changes the timing of pressure returning from the pipe. He reloads each setup and checks the first echo on two different paths so the player can rely on the saved instrument responding the same way.

### Implementation

Round-trip each JetPath through JSON and PressureLine.restore. Send a 0.5 impulse through tanh and cubic apertures, two scales and three aim settings. Reflect 45% after 37 bore frames plus 13 or 21 jet frames at 48 kHz. Apply bypass or a first-order allpass with coefficient 0.4 to returning pressure only.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Preserve all four settings exactly. Match six samples per echo within 1e−10 over 48 probes and reduce worst error relative to fixed centered bypass. This tests only the first return.

**Control** — Compare with direct convolution using analytical allpass coefficients and independent nonlinear transfer values. The original unit-scale centered tanh bypass must retain its exact echo.

## Compare two flute attacks with the same breath

Taloneth · [`taloneth_matched_noise`](../../tests/fixtures/acceptance/excitation/matched_noise.json) · [P68a/b — Identify what selects the sounding pitch](../inspiration/luthier2-excitation.md) · `luthier2_excitation`

### Description

Taloneth wants a virtual flute to respond sooner without asking the player to start blowing earlier. Increasing the amount of pressure fed back into the pipe might help, but a random puff of air might also start a note sooner. He repeats each comparison with exactly the same air fluctuations so he can attribute any timing change to the feedback setting.

### Implementation

PressureLine.noise streams uniform samples within ±0.003. PressureLine.response applies JetAperture saturation to a ramped difference between breath and delayed pressure at 48 kHz. Compare gains 1.10 and 1.22 over 250 ms. Onset starts three consecutive millisecond bins with RMS at least 0.15.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check exact excitation and pressure bytes across full and 127-frame blocks for 12 conditions. Require at least 1 ms advance at high gain in every pair. Match all onset triples in ms from dec7828, including ten changed high-gain onsets with independent draws. These are synthetic pressure loops.

**Control** — Independently calculate both pressure traces using full history. Compare against advancing the random stream between gains. The archived onset triples give low, paired high and independent high in seed, ramp and delay order.

## Distinguish the whistle from the pipe

Taloneth · [`taloneth_pipe_driver`](../../tests/fixtures/acceptance/excitation/pipe_driver.json) · [P68a/b — Identify what selects the sounding pitch](../inspiration/luthier2-excitation.md) · `luthier2_excitation`

### Description

Taloneth hears a virtual pipe playing sharp. Shortening or lengthening the pipe would change its natural pitch, but a whistle driving the pipe might be imposing its own pitch instead. He drives two pipes with deliberately sharp tones and then removes the whistle and taps each pipe once. He wants to find out whether to tune the pipe or the source.

### Implementation

PressureLine returns pressure with a sign change after twice the one-way delay at 48 kHz. Use a 0.97 return for the whistle and an ideal return for the impulse. Discard 400 ms of driven settling and analyze 400 ms in each case.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

Match the 315 and 262.5 Hz forced peaks and the first three passive maxima at 300, 900, 1500 and 250, 750, 1250 Hz on the 2.5 Hz grid. Exact bins satisfy the one-bin driver and 1% passive limits. This does not establish autonomous locking.

**Control** — For a stopped pipe the first three passive peaks are odd multiples of the quarter-wave fundamental. A tone 5% above it should dominate while the whistle is connected.

## Tell a vibrating membrane from a change to the air column

Taloneth · [`taloneth_pressure_routes`](../../tests/fixtures/acceptance/excitation/pressure_routes.json) · [WIND05, P67a/b, RE01 — Estimate the growth time of an attack](../inspiration/luthier2-jet-growth.md) · `luthier2_jet_growth`

### Description

Taloneth is deciding where a vibrating membrane belongs in a virtual flute. It can color the sound reaching the listener while leaving the pressure inside the flute unchanged. It can also push back on the air and affect what the player feels. He sends two strengths of air pulse down different paths and measures the returning wave separately from the sound leaving the flute.

### Implementation

PressureLine compares direct returns and returns passing through a saturated JetAperture at 48 kHz. A unit-mass membrane with stiffness 0.04 and damping 0.12 radiates 0.1 times its velocity. Couple the previous velocity back at −0.1.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At levels 0.2 and 0.8 require exact arrival frames, bypass gain change at most 1e−10 and nonlinear change above 0.01. Both radiation and pressure loading must change peak differences by more than 1e−4 without shifting the launch in any of eight cases. This isolates routing only.

**Control** — With no coupling the pressure must be identical to bypass. Check first arrival and echo by adding the 13 or 21 jet frames and 37 or 53 bore frames. The nonlinear route adds another jet delay.

## Test whether pressure buildup explains an early flute entrance

Taloneth · [`taloneth_ramp_growth`](../../tests/fixtures/acceptance/excitation/ramp_growth.json) · [WIND05, P67a/b, RE01 — Estimate the growth time of an attack](../inspiration/luthier2-jet-growth.md) · `luthier2_jet_growth`

### Description

Taloneth is trying to tell a flutist when to start blowing so a note lands on cue. In earlier simulator measurements the note often began sooner when the air had farther to travel. He checks whether accounting for pressure buildup explains that reversal and whether the new forecast is accurate enough to use on unfamiliar breaths.

### Implementation

Run the pressure routing checks before comparing JetClock with WindEnvelope.integrated. Use the archived Pajupilli 20 ms, 8 mm calibration. Keep the development ramps separate from the 12, 35 and 65 ms validation ramps. Score both hiss settings at 6 and 10 mm.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py)

### Validation

First require exact jet and echo arrivals, bypass gain variation at most 1e−10, nonlinear variation above 0.01 and both membrane differences above 1e−4. Require the same signed errors to the nearest microsecond. Preserve all five correct non-tied directions on validation and zero half-octave misses. Neither hiss group beats the original median error by more than 1 ms, reproducing the refutation on the archived observations.

**Control** — Compare signed errors against the archived transit forecast and the integrated pressure formula. Use only the calibration onset, ramp, edge distance and measured jet speed as inputs. Keep the 12 ms tie.

## Separate flute aim from the shape of the air response

Taloneth · [`taloneth_signed_aim`](../../tests/fixtures/acceptance/excitation/signed_aim.json) · [P69a/b — Measure jet aim independently](../inspiration/luthier2-offset.md) · `luthier2_offset`

### Description

Taloneth is adjusting a virtual flute whose air jet may be aimed to one side of the edge. The pressure response can also change when the model uses a different curve for strong deflections. He moves the jet equally far in both directions and checks whether he can recover the original aim when he knows which curve and scale were used. Otherwise a change of curve could be mistaken for a change in the player’s technique.

### Implementation

PressureLine launches ±0.5 through JetAperture at scales 0.5 and 1, offsets −0.2, 0 and 0.2, with tanh or cubic response and bypass or coefficient 0.4. Recover the offset from each pair using the known scale and law.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Check 24 settings to 1e−10 for signed pressure, recovered offset and reversal of the even component. Require a zero even component at center, opposite sign to the offset elsewhere and centered law separation above 0.001 at unit scale. Static calibration only.

**Control** — Compare with logistic differences and the expanded cubic polynomial. The fixed centered tanh response at unit scale must lose on worst signed error.

## Hear when a wind player starts in the wrong register

Taloneth · [`taloneth_wind_register`](../../tests/fixtures/acceptance/excitation/wind_register.json) · [WIND02 — Recognize a failed attack](../inspiration/luthier2-onset.md) · `luthier2_onset`

### Description

Taloneth is checking a practice tool that tells a wind player whether a note began at the intended pitch. An octave above the note repeats at the expected interval too, so a simple repetition check can congratulate the player for a wrong start. He compares steady notes, silence, unstable pitches and attacks that settle back onto the requested note. He needs the tool to recognize a recovery without mistaking a strong overtone for a mistake.

### Implementation

WindRegister measures pressure RMS and correlations at a full period of 200 Hz, a third period and half a period. Use a 0.001 Pa floor and 0.96 correlation threshold in 40 ms windows.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At 24 and 48 kHz require all 24 labels per rate, including both 40 ms recoveries, with no false alarms. These are prescribed windows, excluding spontaneous register changes.

**Control** — The full period alone misses eight wrong windows per sample rate. Add a strong second harmonic to a valid note to challenge the shorter lags. The swept pitch should be unstable.

## Keep each guitar course intact when exporting a model

Taloneth · [`taloneth_course_export`](../../tests/fixtures/acceptance/export/course_export.json) · [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`

### Description

Taloneth is sending a virtual guitar to another workstation. Its six strings differ in thickness and mass, so a saved model that keeps only the note name could make two fingerings sound identical. He saves and reloads the instrument, then plays each open string and three stopped notes on it. He needs the receiver to hear exactly what he heard when choosing the fingering.

### Implementation

Run PhysicalModeler on the unloaded six-course modeler-stiff-guitar request. Serialize and parse the InstrumentCandidate. Create a new playback component through a fresh modeler for every note and inspect all modes and 4096 samples.

[`physical_modeler.py`](../../src/submediant/physical_modeler.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

On all six strings at frets 0, 5, 12 and 24 require identical request identity, model values, runtime inventory, mode tuples and bit-identical audio at 24 kHz. This covers the portable physical guitar without bridge loading.

**Control** — Play the original request profile directly through GuitarCandidateFactory before comparing the reloaded component. Every waveform must have nonzero finite samples within full scale.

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

Require finite nonzero streams, peak change above 1e-8 and changed PCM16 for edits, partition error at most 1e-12 and identical rounded PCM16. This covers the portable XS01 path under the revised replay tolerance. Separate stories check the original strict study and legacy equipment matrix.

**Control** — The unchanged pair and a fresh replay of the first export must match exactly. A factory that always uses the original position would erase the edited difference.

## Detect a pluck edit after exporting a ukulele

Taloneth · [`taloneth_ukulele_export`](../../tests/fixtures/acceptance/export/taloneth_ukulele_export.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth is preparing a virtual ukulele for another evaluator to replay. Where the player plucks a string changes its tone, so a saved instrument that silently reverts to the original picking point would invalidate their comparison. He saves two versions with the pluck at 20 percent of the vibrating length and one at 32 percent. He reloads each, plays the first string and checks that only the edited version changes the recording, even when played in short blocks.

### Implementation

InstrumentCandidate JSON round trips feed fresh CandidateFactory components. Render MIDI 67 at velocity 0.3 for 480 frames and observe 5000 frames in one call and in 509- and 1021-frame blocks.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`ukulele_profile.py`](../../src/submediant/ukulele_profile.py) · [`performance_spool.py`](../../src/submediant/performance_spool.py)

### Validation

Require finite nonzero streams, peak change above 1e-8 and changed PCM16 for edits, partition error at most 1e-12 and identical rounded PCM16. This covers the portable XS01 path under the revised replay tolerance. Separate stories check the original strict study and legacy equipment matrix.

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

## Reject a different ukulele saved in the same slot

Taloneth · [`taloneth_ukulele_selection`](../../tests/fixtures/acceptance/export/ukulele_selection.json) · [CORE07 — Know which model reached playback](../inspiration/luthier2-lineage.md) · `luthier2_lineage`

### Description

Taloneth is preparing to replay a recording session. Three saved ukuleles share one equipment slot. One changes where the player plucks, and another sounds identical to the original but belongs to a different request. Choosing by slot or sound alone could attach the wrong history to the recording. He keeps the intended request and instrument identities and checks every pairing before using the instrument.

### Implementation

PhysicalModeler exports the original ukulele, a derived profile with pluck fraction 0.32 instead of 0.20, and a description-only edit. Reload each InstrumentCandidate, convert it to native equipment and call UkuleleSelectionGuard against the trusted request, candidate, assembly and slot. Compare portable and native response hashes over 5000 frames at MIDI 67.

[`physical_modeler.py`](../../src/submediant/physical_modeler.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`ukulele_selection.py`](../../src/submediant/ukulele_selection.py) · [`ukulele_dsp.py`](../../src/submediant/ukulele_dsp.py) · [`ukulele_equipment.py`](../../src/submediant/ukulele_equipment.py) · [`ukulele_profile.py`](../../src/submediant/ukulele_profile.py)

### Validation

Require diagonal acceptance for all nine candidate and request comparisons. In row order original, pluck edit and description edit, equipment profile matches must be 101, 010 and 101. Reject every other swap and preserve three valid response hashes. This offline check assumes a trusted selection record.

**Control** — Slot names alone admit all nine pairs. Only the original and description edit share a response. Swap requests and candidates separately, swap resolved profiles, then change body, level, slot and runtime inventory.

## Tell a small tuning shift from a frequency grid error

Taloneth · [`taloneth_grid_resolution`](../../tests/fixtures/acceptance/extrema/grid_resolution.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth compares two wind instrument designs to decide whether changing a tone hole has moved a resonance. A narrow peak or dip can lie between the measured frequencies, so choosing the nearest sample can hide a change or exaggerate it. He checks both kinds of turning point on resonators whose exact frequencies are known, then repeats the measurement on a different kind of tube before trusting small differences.

### Implementation

Use the injected ResonancePeaks to compare the existing magnitude fit with a local power fit for dips and inverse power fit for peaks. Sweep three spacings and repeat after a complex gain change.

[`wind_valve.py`](../../src/submediant/wind_valve.py)

### Validation

For each family, direction and spacing, require worst absolute error below 0.002 Hz and at most one fifth of the previous worst error. Gain changes must move the answer by less than 1e-8 Hz. These bounds apply to the isolated noiseless cases only.

**Control** — Use the exact cancellation of series reactances and independent quarter-wave and half-wave conditions. Replacing the new fit with the magnitude estimate must lose the required improvement.

## Measure returning pressure over the same time as flow

Taloneth · [`taloneth_carrier_window`](../../tests/fixtures/acceptance/face_clock/carrier_window.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth uses a flute simulation to study how a growing reflection meets the air jet. Pressure and flow are recorded half a tick apart. An extra loud sample at the end of one trace could make a reflection look early or late, so he checks the meter against waves whose timing he knows.

### Implementation

Use 288 flow samples at 48 kHz and 289 pressure pairs on a staggered grid. Align the means and correct for attenuation at 1310 Hz. Compare the finite-window phase to the generated incoming wave.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`wind_feedback.py`](../../src/submediant/wind_feedback.py)

### Validation

Require 15 trials, stationary error below 1e-10 radian and maximum below 0.05. Beat the frozen held error of 0.0173036 radian.

**Control** — Retain separate pressure and flow projections with different endpoint support. Reserve two growth rates and vary the returning phase three ways.

## Verify the direction of a flute reflection during attack

Taloneth · [`taloneth_intact_window`](../../tests/fixtures/acceptance/face_clock/intact_window.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is predicting when a player’s breath becomes a clear flute tone. A returning wave can reinforce or oppose the jet, so a timing error could reverse his interpretation of the player’s attack. He wants the same answer from two independent pressure measurements on the intact instrument before he uses that signal to predict onset.

### Implementation

Retain the five pulse widths and causal curvature separator. Compare its first 288 ticks to pressure and flow observed on a common interval for 20 previous and 12 new Pajupilli attacks at two aim positions.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`wind_feedback.py`](../../src/submediant/wind_feedback.py)

### Validation

Require all pulse gates, 32 positive work readings and positive lead. Limit work error to 1e-9 relative, pressure residuals to 1e-10 Pa and both phase errors to 0.05 radian.

**Control** — Recheck old onset scans, positive time margins, reversed-flow controls, local reconstruction, work and incoming phase in absolute terms and relative to the outgoing wave.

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

## Separate hammer width from the memory of compressed felt

Taloneth · [`taloneth_felt_patch`](../../tests/fixtures/acceptance/felt/felt_patch.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting a piano’s brightness. A wider hammer face might smooth out the shortest string waves, but it also changes the movement pushing back on the hammer. Softer felt can retain the effect of earlier compression and change the rebound. He transfers the same energy to the wire in each case so that a louder strike cannot explain the difference.

### Implementation

Drive 32 modes of a one metre wire from an 8 g hammer. Compare a point with a 40 mm patch, then add relaxing felt at the same width. Compare energy in modes 17 through 32, force loop and final hammer speed at two rates.

[`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

Require six work matches and energy balance within 1 µJ. Check upper shares within 0.2 dB, loop within 0.02 mJ and speed within 0.01 m/s of the reference. Preserve the measured increase in upper share, loop increase above 0.05 mJ and rebound change over 1%.

**Control** — Use independent adaptive integration and spatial quadrature to freeze launch speeds transferring 5 mJ. Keep the predicted 3 dB upper-band decrease as a refuted hypothesis.

## Measure the energy lost as felt unloads

Taloneth · [`taloneth_felt_rate`](../../tests/fixtures/acceptance/felt/felt_rate.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to distinguish two reasons why a piano hammer could rebound weakly. The felt might lose energy as it springs back, or the simulation might discard another collision too early. He keeps the hammer active through the same reflected pulse and compares how much work goes into the felt and how quickly the hammer retreats after its first contact.

### Implementation

Use a five millisecond escape interval and sweep the rate coefficient of powered compression. Measure the signed first force loop, rebound from momentum, impulse and peak at two clocks.

[`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

Require six cases with matching counts, peak and impulse errors below 2% and refinement below 1%. Require increasing loss, rebound reductions above 1%, first loop error below 0.05 mJ, rebound error below 0.02 m/s and aligned elastic area below 0.001 mJ.

**Control** — Match qiano force and compression timestamps for direct comparison. Align both signals on a common clock for dissipation and use zero rate to bound apparent elastic loss.

## Allow a reflected wave to catch a departing piano hammer

Taloneth · [`taloneth_hammer_escape`](../../tests/fixtures/acceptance/felt/hammer_escape.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a second attack in a simulated piano note. A pulse returning from the fixed end of a wire can reach the felt after the hammer has begun to retreat. If the simulation discards the hammer on the first separation it could lose this second blow. He varies how long the hammer stays available without changing the incoming wave or the original strike.

### Implementation

Strike with an 8 g hammer at 1.5 m/s. Apply a prescribed inverted pulse from 3 to 5 ms. Measure resolved force runs at two rates with 0.25 and 5 ms of allowed silence plus the held 2.75 ms.

[`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

Require matching counts over eight cases. Expect one return at long and held delays, none at short delay or in silence. Require first and last peak and impulse errors below 2% and refinement changes below 1%.

**Control** — Compare with the isolated qiano hammer at each rate. Remove the return at the long setting and keep the rate term zero.

## Count physical collisions after the hammer separates

Taloneth · [`taloneth_impact_limit`](../../tests/fixtures/acceptance/felt/impact_limit.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth needs to tell a genuine second blow on a vibrating surface from a brief ripple in the computed force. Disabling the hammer after a chosen number of impacts can change the sound if the count depends on the simulation clock. He checks the force pulses against geometric departures while shortening each time step.

### Implementation

Drive a linear 80000 N/m contact with a prescribed returning motion. Compare one and four permitted impacts at three rates. Count completed departures as well as resolved positive force runs.

[`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

Require one versus two completed contacts and no count discrepancies across six cases. First and last impulse errors and changes under refinement must be below 1%.

**Control** — Compare with the isolated Tao hammer update with gravity disabled and no velocity loss. At the single-impact limit a later arrival cannot cause another blow.

## Separate the first string reflections at a hammer

Taloneth · [`taloneth_string_reflections`](../../tests/fixtures/acceptance/felt/string_reflections.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how a piano hammer should rebound. The hammer launches waves in both directions along a string. A wave can reach a fixed end, turn back and change the string velocity while the felt is still touching it. If the simulation gets that timing or direction wrong, a change in hammer width could be blamed for an error in string motion. He moves a short push from near one end to the center and checks when the reflected waves reach the hammer and whether they add together.

### Implementation

Use the injected MovingPort to measure signed incoming velocity at 20 kHz on a one-metre string with 200 m/s wave speed and .008 kg/m linear density. Apply 2 N in the first frame.

[`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

Check the entire velocity trace including the quiet interval before either return. Allow 1e-12 m/s absolute error and require identical repeated traces. Scope is an ideal string with fixed ends.

**Control** — Compute both distances independently and check the two coincident returns after a full round trip. A substitute that reverses the polarity of negative returns must fail.

## Restore an electric bass edit from its equipment definition

Taloneth · [`taloneth_bass_definition`](../../tests/fixtures/acceptance/fidelity/bass_definition.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is moving a virtual electric bass between studios. A preset might reopen with its default sound even when its saved controls look correct. He changes the neck tone from 4 to 7 and compares each take with a newly decoded copy so he can trust the saved setting when the arrangement moves.

### Implementation

Build the instrument directly and through decode_device after a JSON round trip. Play the same gesture at velocity 0.45 for both settings. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py)

### Validation

Require equal typed definitions, render IDs, floating signals and WAV hashes within each pair. Changing the setting must change render identity and at least one PCM16 sample. This covers native equipment only.

**Control** — Check both original and edited definitions independently. An ignored edit must fail even if direct and decoded sessions agree.

## Time a guitar preview without losing the rib edit

Taloneth · [`taloneth_cedar_latency`](../../tests/fixtures/acceptance/fidelity/cedar_latency.json) · [CORE08 CORE09 — Preview a construction edit quickly](../inspiration/luthier2-playback-budget.md) · `luthier2_playback_budget`

### Description

Taloneth is changing a reinforcing rib in a virtual guitar. He wants to hear the change quickly enough to keep adjusting the design. The dry string can mask the tiny contribution from the body, so even two similar recordings can disagree about the edit itself. He checks both the waiting time and the difference between the two takes.

### Implementation

Raise the Cedar rib from 7 to 12 mm for a first-string MIDI 45 pluck at velocity 0.45. Observe 19 and 16 bridge coordinates during compilation. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting three times.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`instrument_timbre.py`](../../src/submediant/instrument_timbre.py)

### Validation

Keep the CORE08 refutation. All six archived reduced runs finish under one second and whole-signal relative L2 stays below 5%, but the nonzero edit exceeds 25% error. All reduced sessions in the Batch 12 recording finished within two seconds. These measurements do not establish a general speedup.

**Control** — Hold the resolved note fixed. Compare each complete PCM16 waveform and the difference between settings against the detailed model. Compare archived Linux build plus render times with the separate Batch 12 Linux observations. Test every reduced session against two seconds. Live wall times are diagnostics only.

## Restore a cello edit from its equipment definition

Taloneth · [`taloneth_cello_definition`](../../tests/fixtures/acceptance/fidelity/cello_definition.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is moving a virtual cello between studios. A preset might reopen with its default sound even when its saved controls look correct. He changes the body gain from 0.5 to 0.7 and compares each take with a newly decoded copy so he can trust the saved setting when the arrangement moves.

### Implementation

Build the instrument directly and through decode_device after a JSON round trip. Play the same gesture at velocity 0.45 for both settings. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`bowed_equipment.py`](../../src/submediant/bowed_equipment.py)

### Validation

Require equal typed definitions, render IDs, floating signals and WAV hashes within each pair. Changing the setting must change render identity and at least one PCM16 sample. This covers native equipment only.

**Control** — Check both original and edited definitions independently. An ignored edit must fail even if direct and decoded sessions agree.

## Time a cello preview while moving a resonance

Taloneth · [`taloneth_cello_latency`](../../tests/fixtures/acceptance/fidelity/cello_latency.json) · [CORE08 CORE09 — Preview a construction edit quickly](../inspiration/luthier2-playback-budget.md) · `luthier2_playback_budget`

### Description

Taloneth wants to tune the hollow body of a virtual cello between rehearsals of a bowed note. A shorter calculation is useful only if it keeps the effect of the tuning change through the end of the note. He shifts one resonance and compares the full sound and the difference made by the shift before relying on a smaller model.

### Implementation

Move the third cello mode from 220 to 232 Hz for MIDI 57 on string four at pressure 0.6 and velocity 0.45. Count seven and five prepared body filters. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting three times.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`bowed_equipment.py`](../../src/submediant/bowed_equipment.py) · [`bowed_dsp.py`](../../src/submediant/bowed_dsp.py) · [`instrument_timbre.py`](../../src/submediant/instrument_timbre.py)

### Validation

Require all six archived previews under one second, both signals within 5% relative L2 and the nonzero edit within 25%. This reproduces CORE09 for one gesture. All reduced sessions in the Batch 12 recording finished within two seconds. These measurements do not establish a general speedup.

**Control** — Check the same resolved bow stroke in every session. Retain all repeated timings and test the edit separately from each PCM16 waveform. Compare archived Linux build plus render times with the separate Batch 12 Linux observations. Test every reduced session against two seconds. Live wall times are diagnostics only.

## Preserve a mallet change with smaller stored bar responses

Taloneth · [`taloneth_kernel_precision`](../../tests/fixtures/acceptance/fidelity/kernel_precision.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is reducing memory use for a virtual xylophone. He needs a player changing from hard rubber to rosewood to keep the same change in tone. He tries two bars because rounding the stored vibration of one bar might affect a higher bar differently.

### Implementation

After recipe validation compare 64 and 32 bit kernels at MIDI 69 and 76. Change only the mallet at velocity 0.45. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`xylophone_dsp.py`](../../src/submediant/xylophone_dsp.py)

### Validation

Both settings and their nonzero edit must match exactly in PCM16. Floating device edit error must be positive and below 0.000011%. All eight historical reduced sessions finish under one second. All reduced sessions in the Batch 12 recording finished within two seconds. These measurements do not establish a general speedup.

**Control** — Measure the actual prepared sample size and compare the complete recordings. Require a floating difference so two identical default renders cannot qualify. Compare archived Linux build plus render times with the separate Batch 12 Linux observations. Test every reduced session against two seconds. Live wall times are diagnostics only.

## Restore a bass drum edit from its equipment definition

Taloneth · [`taloneth_kick_definition`](../../tests/fixtures/acceptance/fidelity/kick_definition.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is moving a virtual bass drum between studios. A preset might reopen with its default sound even when its saved controls look correct. He changes the kick tuning from zero to two semitones and compares each take with a newly decoded copy so he can trust the saved setting when the arrangement moves.

### Implementation

Build the instrument directly and through decode_device after a JSON round trip. Play the same gesture at velocity 0.45 for both settings. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py)

### Validation

Require equal typed definitions, render IDs, floating signals and WAV hashes within each pair. Changing the setting must change render identity and at least one PCM16 sample. This covers native equipment only.

**Control** — Check both original and edited definitions independently. An ignored edit must fail even if direct and decoded sessions agree.

## Check whether fewer piano partials save enough time

Taloneth · [`taloneth_piano_latency`](../../tests/fixtures/acceptance/fidelity/piano_latency.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth wants to compare two ways a virtual piano string loses its upper tones. If a preview is slow, he cannot try several changes in quick succession. He drops the highest available partials and repeats the edit on a second key to check whether a faster preview would still reproduce the damping change.

### Implementation

Change partial damping from 0.009 to 0.014 at velocity 0.45 on MIDI 60 and 67. Observe 18 and 16 available partial slots on the created piano audio component. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`reference_energy_bands.py`](../../src/submediant/reference_energy_bands.py)

### Validation

Require whole-signal relative L2 below 5% and nonzero edits with relative error below 25% and a measurable floating difference between the reductions on both keys. All eight original reduced sessions exceeded two seconds, preserving the CORE10 timing failure. All reduced sessions in the Batch 12 recording finished within two seconds. These measurements do not establish a general speedup.

**Control** — Use complete PCM16 signals, including tails. Check the difference between damping settings apart from the individual waveforms. Compare archived Linux build plus render times with the separate Batch 12 Linux observations. Test every reduced session against two seconds. Live wall times are diagnostics only.

## Verify a smaller cymbal calculation before timing the kit

Taloneth · [`taloneth_plate_latency`](../../tests/fixtures/acceptance/fidelity/plate_latency.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth wants to reduce the temporary memory needed to preview a cymbal over a bass drum. A previous comparison quietly used the larger block on both paths. He watches the blocks actually reaching the plate calculation and changes the cymbal damping to make sure the comparison includes its ringing tail.

### Implementation

Play a kick at frame zero and a ride at 1200. Change ride damping from zero to 4 per second at velocities 0.45 and 0.7. Observe dense plate chunks during rendering. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

Require nonzero PCM16 edits and exact PCM16 agreement for both settings and edits at both velocities. The historical kit timings remain invalid. No claim of reduced total work. All reduced sessions in the Batch 12 recording finished within two seconds. These measurements do not establish a general speedup.

**Control** — Reject the original kit timings because both archived paths have the same render identity. Require different live render identities and actual chunks of 2048 and 1024 frames. Compare archived Linux build plus render times with the separate Batch 12 Linux observations. Test every reduced session against two seconds. Live wall times are diagnostics only.

## Find where a guitar body edit disappears

Taloneth · [`taloneth_rib_precision`](../../tests/fixtures/acceptance/fidelity/rib_precision.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth hears very little difference when he changes the rib of a virtual guitar. Before rejecting a faster body model, he wants to know whether it missed the vibration or the recording rounded it away. He follows the change from the bridge to the guitar output and repeats the pluck softly and loudly to see when a recorded difference can be trusted.

### Implementation

Observe six bridge channels, device and master at three pluck velocities. Compare 19 and 16 coordinates for a 7 to 12 mm rib change. Round the master to 16, 20 and 24 signed bits without dither. Build fresh mono EquipmentStudio sessions with a 4800-frame score at 24 kHz and include the release tail. Repeat each setting twice.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`reference_energy_bands.py`](../../src/submediant/reference_energy_bands.py)

### Validation

Require both floating taps within 5% signal and 25% edit relative L2. At 0.45 the PCM16 edit error exceeds device error, at 0.2 the detailed PCM16 change vanishes and at 0.7 both PCM16 edits agree. Match 20 and 24 bit edit errors to the archived thousandth of a percent. All reduced sessions in the Batch 12 recording finished within two seconds. These measurements do not establish a general speedup.

**Control** — Check PCM16 against the studio output. A zero detailed edit makes relative edit error unobservable. Keep the 0.45 case separate from 0.2 and 0.7. Compare archived Linux build plus render times with the separate Batch 12 Linux observations. Test every reduced session against two seconds. Live wall times are diagnostics only.

## Follow a cello correction up one string

Taloneth · [`taloneth_bow_transfer`](../../tests/fixtures/acceptance/filters/bow_transfer.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth is checking a virtual cello whose tone matches an external model after correction on one note. A player can shorten the same string with a finger to raise its pitch. If the filter only matched the original overtones it could spoil the tone as the player moves. He compares the calibration note and four rising stops with the PMS cello model, checking how much the distribution of energy across frequencies changes with and without the filter.

### Implementation

FilterTransfer.errors reconstructs normalized shape and full magnitude errors from total powers and the inner product of the magnitude spectra of each one-second pair at 24 kHz. A three-impulse signal checks the 2049-tap filter with 1024 samples of delay compensation. ReferenceVoices renders every dry event. With SUBMEDIANT_REFERENCE_ROOT set, the harness verifies both upstream takes, prepared targets, filtered audio and spectral measurements.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require at least 15% lower shape error than dry on each event. The first event must pass as calibration. 0 of 4 held-out events pass and 4 regress against dry. The family hypothesis remains refuted. Both percentage scores must match within 1e-9 points. Require probe errors within 1e-12 and a change above 0.09 after smoothing. Require distinct native PCM across controls and dry power within 1e-5 relative error. Public checks replay the paired measurements. Private replay additionally requires exact PCM hashes.

**Control** — Check the pinned Luthier scores and every event label independently, including failures. Compare the filter output with direct convolution and the smoothed taps with a cosine transform of an explicitly windowed reference.

## Change turntable speed without adjusting the filter

Taloneth · [`taloneth_groove_transfer`](../../tests/fixtures/acceptance/filters/groove_transfer.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth is checking a simulation of dust clicks under a record needle. A listener can switch a record player from 33⅓ to 45 revolutions per minute, changing how quickly the needle meets the particles. He holds dust density fixed, compares the unfiltered and corrected noise with DustyTable at both speeds, and checks whether the faster record keeps the intended tonal balance even when the overall level differs.

### Implementation

FilterTransfer.errors reconstructs normalized shape and full magnitude errors from total powers and the inner product of the magnitude spectra of each one-second pair at 24 kHz. A three-impulse signal checks the 2049-tap filter with 1024 samples of delay compensation. ReferenceVoices renders every dry event. With SUBMEDIANT_REFERENCE_ROOT set, the harness verifies both upstream takes, prepared targets, filtered audio and spectral measurements.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require absolute shape error at most 25% on each speed, regardless of magnitude error. The first event must pass as calibration. 1 of 1 held-out events pass and 0 regress against dry. One additional speed supports only this specific comparison. Both percentage scores must match within 1e-9 points. Require probe errors within 1e-12 and a change above 0.09 after smoothing. Require distinct native PCM across controls and dry power within 1e-5 relative error. Public checks replay the paired measurements. Private replay additionally requires exact PCM hashes.

**Control** — Check the pinned Luthier scores and every event label independently, including failures. Compare the filter output with direct convolution and the smoothed taps with a cosine transform of an explicitly windowed reference.

## Test a broader piano correction on unfamiliar notes

Taloneth · [`taloneth_piano_smoothing`](../../tests/fixtures/acceptance/filters/piano_smoothing.json) · [RE21 RE22 — Remove note-specific peaks from a correction](../inspiration/luthier2-smooth-transfer.md) · `luthier2_smooth_transfer`

### Description

Taloneth suspects a piano correction learned the narrow peaks of a single note. Smoothing those peaks might leave a tone adjustment that works more widely. He compares four new keys at one strike strength and two further strengths on middle C with Resonant Grand. For each strike he checks whether smoothing gets closer to the reference than the unfiltered piano without losing the gains from the original correction.

### Implementation

FilterTransfer.errors reconstructs normalized shape and full magnitude errors from total powers and the inner product of the magnitude spectra of each one-second pair at 24 kHz. A three-impulse signal checks the 2049-tap filter with 1024 samples of delay compensation. FilterTransfer.smooth estimates the log magnitude at 5 Hz intervals with a 41-bin median and an 8-bin Gaussian width, then centers the reconstructed response. ReferenceVoices renders every dry event. With SUBMEDIANT_REFERENCE_ROOT set, the harness verifies both upstream takes, prepared targets, filtered audio and spectral measurements.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require at least 15% lower shape error than dry and no increase over the frozen filter on each event. Both gates pass on piano-48-76 only. 4 regress against the frozen filter. The family hypothesis remains refuted. Both percentage scores must match within 1e-9 points. Require probe errors within 1e-12 and a change above 0.09 after smoothing. Require distinct native PCM across controls and dry power within 1e-5 relative error. Public checks replay the paired measurements. Private replay additionally requires exact PCM hashes.

**Control** — Check the pinned Luthier scores and every event label independently, including failures. Compare the filter output with direct convolution and the smoothed taps with a cosine transform of an explicitly windowed reference.

## Check whether one piano correction travels across the keyboard

Taloneth · [`taloneth_piano_transfer`](../../tests/fixtures/acceptance/filters/piano_transfer.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth wants to use one tone correction across a virtual piano. A filter adjusted on middle C could simply emphasize the overtones of that key. He compares the original and corrected sounds with Resonant Grand on a lower key, a higher key and two new strike strengths on middle C. By checking the distribution of energy across frequencies for each note, he can see whether a convincing match on the first key survives a different performance.

### Implementation

FilterTransfer.errors reconstructs normalized shape and full magnitude errors from total powers and the inner product of the magnitude spectra of each one-second pair at 24 kHz. A three-impulse signal checks the 2049-tap filter with 1024 samples of delay compensation. ReferenceVoices renders every dry event. With SUBMEDIANT_REFERENCE_ROOT set, the harness verifies both upstream takes, prepared targets, filtered audio and spectral measurements.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require at least 15% lower shape error than dry on each event. The first event must pass as calibration. 3 of 4 held-out events pass and 1 regress against dry. The family hypothesis remains refuted. Both percentage scores must match within 1e-9 points. Require probe errors within 1e-12 and a change above 0.09 after smoothing. Require distinct native PCM across controls and dry power within 1e-5 relative error. Public checks replay the paired measurements. Private replay additionally requires exact PCM hashes.

**Control** — Check the pinned Luthier scores and every event label independently, including failures. Compare the filter output with direct convolution and the smoothed taps with a cosine transform of an explicitly windowed reference.

## Compare a broad guitar correction across strings and frets

Taloneth · [`taloneth_pluck_smoothing`](../../tests/fixtures/acceptance/filters/pluck_smoothing.json) · [RE21 RE22 — Remove note-specific peaks from a correction](../inspiration/luthier2-smooth-transfer.md) · `luthier2_smooth_transfer`

### Description

Taloneth wants to know whether removing narrow peaks from a virtual guitar correction helps when a player changes string or pitch. He plays the same note on three strings, then changes fret on one string. He compares each sound with Pajupilli before correction, with the original correction and after smoothing. A close match on one string cannot justify applying the change to every string if another becomes less accurate.

### Implementation

FilterTransfer.errors reconstructs normalized shape and full magnitude errors from total powers and the inner product of the magnitude spectra of each one-second pair at 24 kHz. A three-impulse signal checks the 2049-tap filter with 1024 samples of delay compensation. FilterTransfer.smooth estimates the log magnitude at 5 Hz intervals with a 41-bin median and an 8-bin Gaussian width, then centers the reconstructed response. ReferenceVoices renders every dry event. With SUBMEDIANT_REFERENCE_ROOT set, the harness verifies both upstream takes, prepared targets, filtered audio and spectral measurements.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require at least 15% lower shape error than dry and no increase over the frozen filter on each event. Both gates pass on pluck-2-7, pluck-3-2 only. 3 regress against the frozen filter. The family hypothesis remains refuted. Both percentage scores must match within 1e-9 points. Require probe errors within 1e-12 and a change above 0.09 after smoothing. Require distinct native PCM across controls and dry power within 1e-5 relative error. Public checks replay the paired measurements. Private replay additionally requires exact PCM hashes.

**Control** — Check the pinned Luthier scores and every event label independently, including failures. Compare the filter output with direct convolution and the smoothed taps with a cosine transform of an explicitly windowed reference.

## Try one guitar correction on every open string

Taloneth · [`taloneth_pluck_transfer`](../../tests/fixtures/acceptance/filters/pluck_transfer.json) · [REF14 REF16 — Test a correction away from its calibration note](../inspiration/luthier2-holdouts.md) · `luthier2_reference_holdout`

### Description

Taloneth wants a virtual guitar to keep a consistent tone when a player moves between strings. A filter adjusted to match the open A string may make another string sound less like its reference. He checks the A string first, then compares all five other open strings with Pajupilli before and after applying that same correction. He keeps each result separate because a good average could hide a badly mismatched string.

### Implementation

FilterTransfer.errors reconstructs normalized shape and full magnitude errors from total powers and the inner product of the magnitude spectra of each one-second pair at 24 kHz. A three-impulse signal checks the 2049-tap filter with 1024 samples of delay compensation. ReferenceVoices renders every dry event. With SUBMEDIANT_REFERENCE_ROOT set, the harness verifies both upstream takes, prepared targets, filtered audio and spectral measurements.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require at least 15% lower shape error than dry on each event. The first event must pass as calibration. 1 of 5 held-out events pass and 2 regress against dry. The family hypothesis remains refuted. Both percentage scores must match within 1e-9 points. Require probe errors within 1e-12 and a change above 0.09 after smoothing. Require distinct native PCM across controls and dry power within 1e-5 relative error. Public checks replay the paired measurements. Private replay additionally requires exact PCM hashes.

**Control** — Check the pinned Luthier scores and every event label independently, including failures. Compare the filter output with direct convolution and the smoothed taps with a cosine transform of an explicitly windowed reference.

## Distinguish the pressure passing around the jet during a flute attack

Taloneth · [`taloneth_flute_bypass`](../../tests/fixtures/acceptance/fluteloops/flute_bypass.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching the beginning of a flute note to another synthesizer. Some of the returning pressure changes the jet itself while some bypasses the jet and joins the sound later. He changes only the bypass level to find out whether the attack is right for the intended reason before adjusting breath strength.

### Implementation

Drive SplitJet through the pressure ramp with the inlet return held at 0.4. Compare three bypass gains with the isolated DigitalWaveguide processor, including its moving whole-sample delays.

[`flute_loop.py`](../../src/submediant/flute_loop.py)

### Validation

Require relative vector error below 1e-5 in each of sixteen 256-frame windows at 44100 Hz using RMS and three complex Fourier bins. The unchanged control must miss the reserved table by over 1% in relative norm. This comparison covers only the first 4096 frames.

**Control** — Compare the reserved 0.31 bypass to frozen processor measurements. Reusing 0.4 must miss the reserve.

## Keep the return path when changing air jet travel time

Taloneth · [`taloneth_flute_distance`](../../tests/fixtures/acceptance/fluteloops/flute_distance.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to adjust how far the air travels from the lips to the flute edge without changing the length of the instrument. A shift in recorded pitch alone cannot tell him whether he moved the jet or altered the returning wave. He keeps the same breath noise and tube and compares the start of the vibration with a reference at two travel times.

### Implementation

Drive ReflectedJet with the same noise realization and 80-frame bore. Compare the two direct taps and filtered return against the raw summed output of the Brochec notebook with voiced gain set to one half.

[`flute_loop.py`](../../src/submediant/flute_loop.py)

### Validation

Require relative vector error below 1e-5 in each of sixteen 256-frame windows at 44100 Hz using RMS and three complex Fourier bins. The unchanged control must miss the reserved table by over 1% in relative norm. This comparison covers only the first 4096 frames.

**Control** — Reserve the 31-frame delay and compare with frozen notebook observations. Reusing the 20-frame jet must miss the reserve.

## Separate a flute timing correction from the effect of a filter

Taloneth · [`taloneth_flute_period`](../../tests/fixtures/acceptance/fluteloops/flute_period.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning a simulated flute whose returning pressure wave arrives a sample late. Shortening the bore could hide a delay in the feedback connection and then mistune other notes when the filter changes. He measures the passive round trip first, then adds the filter that removes a constant offset and the travel time of the air jet separately to decide which delay to correct.

### Implementation

Use LoopClock to find the first phase closure of two interpolated delays with an extra feedback sample. Enable the correction, blocker and jet leg independently.

[`flute_loop.py`](../../src/submediant/flute_loop.py)

### Validation

At three nominal periods require corrected and raw timing errors below 1e-7 frame, blocker shortening over 0.1 frame, error in the 12-frame jet increment below 1e-7 and all phase periods within 1e-6 frame of the impulse solution. This ideal serial path isolates timing only.

**Control** — Sample an isolated impulse response and find the crossing of its imaginary spectrum. Ignoring the tap correction must fail even without either extra element.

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

## Check whether the direction of an early air vibration predicts a flute entrance

Taloneth · [`taloneth_modal_direction`](../../tests/fixtures/acceptance/forecast/modal_direction.json) · [RE18 RE19 — Use jet phase to forecast an attack](../inspiration/luthier2-jet-phase.md) · `luthier2_jet_phase`

### Description

Taloneth is trying to align the first audible sound of a virtual flute with the rest of an ensemble. Two breaths of the same strength can start with air moving in opposite directions. He tests whether the direction and timing of a particular vibration in the first six milliseconds reveal which breath will sound first. He repeats the comparison on unfamiliar breath ramps and older examples to see whether the same rule is reliable across playing conditions.

### Implementation

For each aim fit JetCorrection once on 55 historical attacks. Normalize both signed components by prefix RMS speed and use a ridge penalty of one after centering within ramps. Correct the affine DryTiming estimate. Compare with the older six-window signed predictor. Score 384 held attacks per aim and a pool of 1390 per aim including those attacks and excluding RE18. JetQuadrature reconstructs the 1310 Hz component from six local windows of 48 samples in pinned Pajupilli simulations at 48 kHz. Test 64 new seeds at each ramp and both jet offsets.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require the dry 10% crossing median absolute error within 2 ms, over two frames better than output and lower than the previous clock and incumbent. Allow at most two frames of combined 5% and 20% median loss against output. Beat the unchanged and shuffled predictions strictly. Preserve the RE19 refutation in all four groups. Output interpolation, the previous clock and unchanged timing win every primary comparison against the trial. Shuffling also wins at 100 µm in the pool. Match the exact failed checks, both median vectors in tenths of a microsecond and the archived signed errors rounded to microseconds. Hash little-endian 64-bit integers in grid, ramp, seed, prediction and threshold order. These simulated trials do not establish player timing.

**Control** — Check the original velocity signatures and the direct hiss-on fit before forecasting. Require positive margins to all pressure, dry and hiss-on crossing brackets, agreement within 1e−10 m/s and a mismatch above 1e−6 m/s when rotating seeds within each ramp and aim. Score output interpolation, matched output, the previous pressure and lag clock, unchanged timing, shuffled inputs, trial and incumbent in that order.

## Test whether one early vibration predicts when a flute note will sound

Taloneth · [`taloneth_modal_strength`](../../tests/fixtures/acceptance/forecast/modal_strength.json) · [RE18 RE19 — Use jet phase to forecast an attack](../inspiration/luthier2-jet-phase.md) · `luthier2_jet_phase`

### Description

Taloneth is scheduling a virtual flute entrance. A breath starts before the note becomes audible, and repeating the same breath ramp can still produce a late entrance. He measures how strongly the air vibrates at one frequency during the first six milliseconds, then checks whether that reading predicts the delay better than overall breath strength. He swaps readings between otherwise similar breaths to see whether the prediction really depends on the individual performance.

### Implementation

For each aim fit JetCorrection once on 99 historical attacks. Use log amplitude, a training-only log ramp trend and within-ramp least squares. Correct DryTiming after balancing training seeds. Compare with the older log RMS predictor on 320 held attacks per aim. JetQuadrature reconstructs the 1310 Hz component from six local windows of 48 samples in pinned Pajupilli simulations at 48 kHz. Test 64 new seeds at each ramp and both jet offsets.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_envelope.py`](../../src/submediant/wind_envelope.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require the dry 10% crossing median absolute error within 2 ms, over two frames better than output and lower than the previous clock and incumbent. Allow at most two frames of combined 5% and 20% median loss against output. Gain over two frames against balanced output, unchanged and shuffled timing. Limit secondary loss against balanced output and unchanged timing to two frames. Preserve the RE18 refutation. Shuffling beats the trial at both aims and balanced output beats it at 100 µm. Match the exact failed checks, both median vectors in tenths of a microsecond and the archived signed errors rounded to microseconds. Hash little-endian 64-bit integers in grid, ramp, seed, prediction and threshold order. These simulated trials do not establish player timing.

**Control** — Check the original velocity signatures and the direct hiss-on fit before forecasting. Require positive margins to all pressure, dry and hiss-on crossing brackets, agreement within 1e−10 m/s and a mismatch above 1e−6 m/s when rotating seeds within each ramp and aim. Score output interpolation, matched output, the previous pressure and lag clock, unchanged timing, shuffled inputs, trial and incumbent in that order.

## Check whether early pressure growth predicts when a flute will speak

Taloneth · [`taloneth_bore_forecast_growth`](../../tests/fixtures/acceptance/forecast/pressure_growth.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is scheduling a simulated flute entrance. Air starts moving before the note speaks, and the delay varies even when the player repeats the same breath. A single measurement of jet strength proved unreliable. He measures how quickly pressure builds inside the tube during the first six milliseconds. He swaps readings between similar breaths to check whether he could use that growth to adjust the timing of an individual note.

### Implementation

Use FeedbackMeter on six synchronized 48-frame windows at 48 kHz from Pajupilli 066976b. At 1310 Hz fit FeedbackCorrection separately for each aim to historical dry onset residuals within ramp durations. Use log pressure amplitude ratio between the second and first halves, a training log-ramp trend and zero penalty. Retain seed-balanced timing offsets.

[`wind_feedback.py`](../../src/submediant/wind_feedback.py) · [`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require 10% onset median absolute error at most 96 frames, over two frames better than output and lower than lag and both jet forecasts. Limit combined 5% and 20% median loss to two frames against output. Beat matched output, unchanged and rotated by over two frames at both aims. Apply the secondary guard to matched output and unchanged too. Preserve the refutation because rotated and unchanged beat the trial at both aims. Check all failures, medians in tenths of a microsecond and signed errors rounded to microseconds. Simulated dry onsets alone cannot establish player timing.

**Control** — Verify pressure balance and direct projections, positive pre-onset margins and disjoint training seeds and ramps. Rotate readings within grid, aim and ramp. Baseline order is output, matched output, previous lag, unchanged ramp forecast, broadband jet and modal jet. Insert rotated and paired trials immediately after unchanged for the final scores.

## Check whether the timing between the flute jet and tube predicts a late note

Taloneth · [`taloneth_bore_forecast_phase`](../../tests/fixtures/acceptance/forecast/pressure_phase.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is cueing a simulated flute against a steady pulse. Even with the same breath ramp the note can arrive late. Air already vibrating in the tube pushes back on the incoming jet. He wants to know whether the two vibrations reinforcing or opposing one another in the first six milliseconds explains which attacks will lag. He compares predictions on new breaths and older performances so that a lucky run cannot justify shifting the cue.

### Implementation

Use FeedbackMeter on six synchronized 48-frame windows at 48 kHz from Pajupilli 066976b. At 1310 Hz fit FeedbackCorrection separately for each aim to historical dry onset residuals within ramp durations. Use cosine and sine of pressure lead relative to the jet, training means and ridge penalty one. Score fresh attacks alone and pooled with six earlier grids.

[`wind_feedback.py`](../../src/submediant/wind_feedback.py) · [`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require 10% onset median absolute error at most 96 frames, over two frames better than output and lower than lag and both jet forecasts. Limit combined 5% and 20% median loss to two frames against output. Beat unchanged and rotated at both aims on both grids. Preserve the refutation because rotated wins in both pools. Check all failures, medians in tenths of a microsecond and signed errors rounded to microseconds. Simulated dry onsets alone cannot establish player timing.

**Control** — Verify pressure balance and direct projections, positive pre-onset margins and disjoint training seeds and ramps. Rotate readings within grid, aim and ramp. Baseline order is output, matched output, previous lag, unchanged ramp forecast, broadband jet and modal jet. Insert rotated and paired trials immediately after unchanged for the final scores.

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

## Check the energy lost when a bass string hits the fingerboard

Taloneth · [`taloneth_board_impact`](../../tests/fixtures/acceptance/gesture/board_impact.json) · [STR05 — Control fretboard contact](../inspiration/luthier2-collision.md) · `luthier2_collision`

### Description

Taloneth is adjusting a virtual bass for quiet notes and hard plucks. A string that just clears the fingerboard should keep ringing, while a harder pluck can strike the board and lose energy. He compares a fixed clearance with a board moving away from the string to see when a small movement prevents the impact and how much energy remains after a stronger hit.

### Implementation

BoardContact integrates a 12 g partial at a damped frequency of 55 Hz with loss 1.5 per second for 80 ms. Fingerboard applies a repulsive compression force with additional loss on approach. Release each of seven amplitudes against a 1 mm gap, fixed or retreating at 5 mm/s.

[`board_contact.py`](../../src/submediant/board_contact.py)

### Validation

Require four fixed and three retreating impacts within one 24 kHz frame, positive impulse and reduced energy. No tensile force. Free trajectories must stay within 1e−8 of initial energy and displacement scales. Require energy refinement below 1e−5 of initial energy. At 2 mm the additional losses round to 37.17% and 29.51% respectively. This is a single mode.

**Control** — Find the first crossing of the free damped orbit and the moving gap by bracketing on the first lobe. Compare with free position and energy, then double the integration rate from 48 to 96 kHz.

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

Require no minima below half gain and gain within 1e−9 of one in unison. Require all four predicted nulls on the exact frames below 1e−7 of launch. Allow 1e−9 relative energy drift throughout. STR07 pedal selection is separate.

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

## Separate plate stretching from the time a mallet touches a gong

Taloneth · [`taloneth_gong_duration`](../../tests/fixtures/acceptance/gongs/gong_duration.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing gong strikes rendered at different sample rates. A short contact can excite brighter vibrations, and keeping a contact fixed in samples would shorten it when the rate doubles. To decide whether stretching within the plate carries energy into an upper mode, he repeats each physical contact duration at both rates and disconnects the stretching field in a separate control.

### Implementation

Drive only the lower vibration with the same total impulse for one and three milliseconds at 24 and 48 kHz. Measure the upper energy fraction, stretching potential and energy drift after release.

[`gong_motion.py`](../../src/submediant/gong_motion.py)

### Validation

Require trace and fraction errors below 1e-6 and impulse error below 1e-12. Disconnected leakage must be below 1e-12. Require nonzero strain and upper fraction above 1e-5 when connected. Bound drift below 1% and peak fraction change across rates below 5%.

**Control** — Compare signed motion against original VKGong solver traces with and without the stress field at every setting. Keep the upper mode free of direct excitation.

## Check where the bright ring of a harder gong strike comes from

Taloneth · [`taloneth_gong_launch`](../../tests/fixtures/acceptance/gongs/gong_launch.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is investigating why a harder gong strike can bring out a bright upper tone after the mallet leaves. A harder strike could excite that tone directly, or stretching in the plate could transfer energy from a lower vibration. He drives only the lower vibration and checks whether a larger share reaches the upper one as he increases the initial energy.

### Implementation

Excite a flat two-mode plate with three one-millisecond impulses at 48 kHz. Measure both modal displacements and velocities, counting energy stored in stretching when computing the upper fraction.

[`gong_motion.py`](../../src/submediant/gong_motion.py)

### Validation

Require relative channel errors and absolute peak fraction error below 1e-6. Initial energy and peak upper share must increase at each step with over fourfold growth in the latter.

**Control** — Compare with the original VKGong strike and time integrator at identical times. Use the same synthetic mode shapes and coupling for each impulse. Withhold the highest impulse from any tuning.

## Account for a growing steelpan overtone after a strike

Taloneth · [`taloneth_pan_budget`](../../tests/fixtures/acceptance/gongs/pan_budget.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a steelpan note whose second harmonic keeps growing after the player lifts the stick. Adding energy to that harmonic without taking any from the fundamental could make an unpowered instrument get louder on its own. He needs to see the energy leave one vibration and enter the other before trusting that brightness change.

### Implementation

Start the fundamental at two amplitudes, couple it to an initially silent second harmonic and track both energy-normalized envelopes for 80 milliseconds in a phase-locked model.

[`gong_motion.py`](../../src/submediant/gong_motion.py)

### Validation

Require amplitude errors below 1e-7 and relative energy drift below 1e-8 for passive cases. Require over 10% transfer with feedback, over 10% artificial growth without feedback and no disconnected transfer.

**Control** — Check the numerical motion against exact envelopes. Compare two-way transfer with one-way excitation and a disconnected harmonic at each amplitude.

## Separate scraper speed from the ringing pitch

Taloneth · [`taloneth_scraper_contacts`](../../tests/fixtures/acceptance/grains/scraper_contacts.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is making a faster scrape across the same ridged instrument. The teeth should click more often, but raising the pitch of the shell would make it sound like a smaller instrument. Extra taps from a flexing tip and a rattling pin can also obscure the tooth rhythm. He checks each contact separately and measures the pitch left after the tool stops so he can change speed without retuning the shell.

### Implementation

Draw at 0.2 and 0.4 m/s over 2 mm ridges. Record crossings, spring releases and pin landings. Drive a single mode with the crossings alone and then with all three event streams. Fit the free response.

[`grain_motion.py`](../../src/submediant/grain_motion.py) · [`palm_motion.py`](../../src/submediant/palm_motion.py)

### Validation

Match every contact time within 1 ns and the 100 and 200 Hz crossing rates within 0.001 Hz. At least half of each secondary stream must miss the ridge clock by over 0.1 ms. Keep each fitted frequency within 0.01 Hz of 713 Hz.

**Control** — Use independent distance multiples and three analytic landing delays. Count secondary contacts away from the ridge clock to detect a duplicate pulse train.

## Check whether a shaker needs individual grain travel

Taloneth · [`taloneth_shaker_bursts`](../../tests/fixtures/acceptance/grains/shaker_bursts.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a short shake to leave a series of distinct rattles as the grains bounce between the ends of a tube. Scattering the same number of taps randomly through the stroke would be simpler, but it could erase those groups and change the rhythm. He compares the gaps and group sizes after a single launch to decide whether the model needs to remember how each grain moves.

### Implementation

Launch 24 independent grains along a 50 mm tube for 510 ms on eight seeds. Record wall hits, split groups at gaps above 2 ms and compare consecutive gap distributions.

[`grain_motion.py`](../../src/submediant/grain_motion.py)

### Validation

Require all impact times within 1 ns, count errors below 1e-8, maximum cumulative distribution difference above 0.2 and over twice as many impacts per burst on average for every seed.

**Control** — Use geometric travel times and an equal number of independent uniform events in the same window. Check frozen burst and cumulative gap count differences for every seed.

## Find the banjo head tension that shortens a note

Taloneth · [`taloneth_banjo_decay`](../../tests/fixtures/acceptance/grazing/banjo_decay.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting a banjo model in which the string ends at a rigid bridge. On a banjo the bridge rests on a stretched membrane. The membrane can take energy from the string most readily when their resonances coincide. He wants to tell whether a short note comes from the head tension before changing the damping of every string.

### Implementation

Launch one 220 Hz string through a bridge spring. Compare a rigid anchor with a membrane tuned to 170, 220 and 280 Hz by tension alone. Measure string displacement and remaining energy after 150 ms.

[`string_feedback.py`](../../src/submediant/string_feedback.py)

### Validation

Require displacement within 0.1% relative L2 and final energy within 1% relative in every case. Coincidence must leave less than half the string energy of each other setting.

**Control** — Use a matrix exponential independently for each support. Exclude energy in the coupling spring and head from the donor energy.

## Check which signal returns to a nonlinear resonator

Taloneth · [`taloneth_cubic_bank`](../../tests/fixtures/acceptance/grazing/cubic_bank.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is studying how GutterSynth feeds a resonant filter back into an oscillator. The player hears the filtered signal while the next cycle depends on a different internal state. Matching just the first few output samples could conceal an incorrect connection. He tests an unfamiliar feedback gain before reusing the idea for string experiments.

### Implementation

Drive one band at a quarter of the sample rate with alternating pulses. Track the clipped oscillator and the scaled filter sample before DC removal for 256 ticks.

[`string_feedback.py`](../../src/submediant/string_feedback.py)

### Validation

Require relative L2 error below 1e-5 on both channels at all gains. The incorrect gain must miss the reserved filter output by more than 5%.

**Control** — Use the isolated original C++ loop at gains 0.5 and 1.5 and reserve 1.1. Substitute the lower endpoint for the reserved gain. Abort on nonfinite state without a reset.

## Distinguish a grazing bridge from a buzz added after a pluck

Taloneth · [`taloneth_sitar_graze`](../../tests/fixtures/acceptance/grazing/sitar_graze.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a sitar whose curved bridge touches a vibrating string only during part of each cycle. A buzz added to the final signal could sound convincing yet leave the string moving as if it never touched the bridge. He matches loudness before comparing those two signals, then restores sympathetic strings individually to check how much energy travels back to the plucked string.

### Implementation

Apply one-sided contact above 0.18 mm to a launched mode and compare with an output correction alone. Match RMS over 50 ms. Add resting 220 and 440 Hz receivers one at a time and integrate positive cross-power at the donor.

[`string_feedback.py`](../../src/submediant/string_feedback.py)

### Validation

Require displacement within 0.2% relative L2 and nonzero work within 1% relative. Each receiver must return over 1e-10 J. Match RMS within 1e-10 relative while keeping signal difference over 10% relative L2.

**Control** — Use adaptive integration for every motion and return. Require zero returned energy with both receivers muted and compare only the unaccompanied traces for the matched-level check.

## Check whether feedback moves the switching points of a resonator

Taloneth · [`taloneth_well_switch`](../../tests/fixtures/acceptance/grazing/well_switch.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing a virtual resonator that can settle into two different positions under the same force. A player increasing force might need to push harder to switch positions than one decreasing it. A coarse simulation can imitate this memory. He needs to know whether sending filtered motion back to the resonator changes the switching forces even when he shortens the integration step.

### Implementation

Step the force up and down across a double well. Observe settled motion and the filtered signal after each dwell. Compare output filtering alone with half of the same signal returned to the drive.

[`string_feedback.py`](../../src/submediant/string_feedback.py)

### Validation

Require zero-drive separation over 1.8, both switches within 0.05 of the folds and outward shifts of at least 0.2. Switch indices must agree across resolutions and match the adaptive run. Bound settled state error below 0.001.

**Control** — Use independent adaptive integration and analytic static folds. Halve the fixed time step from 0.1 to 0.05. Keep peak displacement below three with no clipping or resets.

## Separate hand muffling from air tuning

Taloneth · [`taloneth_aperture_loss`](../../tests/fixtures/acceptance/gripcavity/aperture_loss.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a kalimba preview for a player who covers the sound hole while the metal keys ring. Closing the opening can lower the pitch of the air in the box and also hide high tones. He checks the air resonance and the level of a high tone separately as he closes the hole, then repeats the gesture on a solid board. He needs both effects to follow the hand only when there is a hole to cover.

### Implementation

Read the opening response at three static positions. Measure the radiation filter at 5 kHz and compare repeated solid-board renders.

[`grip_cavity.py`](../../src/submediant/grip_cavity.py)

### Validation

Require air center errors below 1e-7 Hz and filter errors below 1e-6 dB. Across the box sweep require drops above 100 Hz and 30 dB. No hand transition is measured.

**Control** — Use square-root area tuning and the analog magnitude at the prewarped probe frequency. Require the solid board to omit the air branch and preserve nonzero samples exactly.

## Change a wooden block cavity under a fixed roof

Taloneth · [`taloneth_block_volume`](../../tests/fixtures/acceptance/gripcavity/block_volume.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a hollow percussion block and needs to know whether changing the hollow space alone can tune the sound. The wooden striking surface pushes air through the opening, so the surface and air can ring together. He enlarges the cavity without changing the wood and compares both ringing frequencies to the surface with pressure released. If both move, he needs to account for the air before changing the roof stiffness.

### Implementation

Compute eigenfrequencies of the roof and moving air in the neck for three cavity volumes and repeat with pressure coupling removed.

[`grip_cavity.py`](../../src/submediant/grip_cavity.py)

### Validation

Require errors below 1e-7 Hz, separation above 1 Hz on each side of 520 Hz and a fall above 1 Hz per volume increase for each branch. This is a lossless two-mass study.

**Control** — Use independent trace and determinant roots and require a single bare roof resonance in the pressure-release control.

## Compare the covered kalimba box with FM1 Fimba

Taloneth · [`taloneth_covered_tine`](../../tests/fixtures/acceptance/gripcavity/covered_tine.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants an internal reference for the way the FM1 Fimba kalimba changes color when a hand covers its wooden box. Different plucks can mask a poor match. He sends the same simulated metal key vibration into both bodies and checks loudness and the strength and timing of three tones as they fade. Agreement at a cover position kept aside would let him use the native body for that comparison without rebuilding the firmware each time.

### Implementation

Process a fixed decaying three-tone drive through the native box. Compare four consecutive windows of RMS and complex projections to the pinned left body output before effects.

[`grip_cavity.py`](../../src/submediant/grip_cavity.py)

### Validation

Require relative vector error below 0.001 in every 512-frame window at 0, 50, 100 and reserved 73 percent cover. Open substitution must miss by over 0.1 in every reserved window. Scope excludes voice generation and effects.

**Control** — Use measurements from two identical fresh runs of the original body at each setting. Substitute the open response at the reserved 73 percent cover to detect a comparison insensitive to cover.

## Move a grip during a cowbell strike

Taloneth · [`taloneth_cowbell_grip`](../../tests/fixtures/acceptance/gripcavity/cowbell_grip.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to represent a player sliding a finger along a ringing cowbell. A simple fade can reproduce how quiet the bell gets while leaving the balance of its ringing tones unchanged. He compares the energy left in each vibration pattern halfway through the slide and at the end. A different balance at equal total energy would tell him that finger placement needs its own control.

### Implementation

Advance three modal energies across two linear segments of signed grip participation, including a crossing through zero. Repeat without pressure.

[`grip_cavity.py`](../../src/submediant/grip_cavity.py)

### Validation

Require errors below 1e-10 mJ and a largest share difference above five percentage points at both 40 and 80 ms. Zero pressure must preserve energy exactly. This covers prescribed motion only.

**Control** — Compare to independent quadrature of squared participation and a uniform fade with the same remaining total energy.

## Test how string wear shortens a note

Taloneth · [`taloneth_aged_decay`](../../tests/fixtures/acceptance/guitar/aged_decay.json) · [F01 — Trace a construction change through the instrument](../inspiration/luthier2-experiments.md) · `luthier2_family`

### Description

Taloneth wants to give a virtual guitarist the option of using worn strings for a part with short, restrained notes. He first checks how long each new string rings, then repeats the same notes after adding a controlled amount of energy loss. He needs every string to decay sooner while keeping the original sustain available when the wear setting is off.

### Implementation

SaddlePickup computes signed velocity coefficients and decay for the original pitch-only guitar model at frets 0, 5 and 12 on all six strings. Use seed 17 with loss wear set to zero and 0.5.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py)

### Validation

Require the fundamental time to fade by 60 dB to equal the original in mint condition and decrease at half loss in each of the 18 cases. This tests the authored loss law only.

**Control** — Use GuitarPhysicsCompiler as the nominal control and 24-point spatial quadrature over the fixed aperture for the independent pickup estimate. Decay time is inversely proportional to the positive fundamental loss rate.

## Check the energy lost through each saddle

Taloneth · [`taloneth_damper_work`](../../tests/fixtures/acceptance/guitar/damper_work.json) · [G02 — Hear saddle losses near a resonance](../inspiration/luthier2-modeler.md) · `luthier2_loading`

### Description

Taloneth is trying to explain why some notes on a simulated guitar die away faster than their neighbors. When a vibration lies near a body resonance, the body can draw energy from the string. He compares every string with and without that connection. He wants the faster fading to correspond to real work in the model, without shifting the pitch or creating energy on another vibration.

### Implementation

GuitarPhysicsCompiler computes eight modes per course at frets 0, 5 and 12 with the three weak body loads of modeler-stiff-guitar. Compare added decay to the mean power absorbed by each damper divided by twice the stored string energy.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

Require harmonics 1–8 in order and match all unloaded, silent and loaded frequencies to an independent pinned-string calculation within 1e−8 Hz. Require phase refinement below 1e−10 per second. In all 18 cases cut RMS loss error by at least 95% with absolute error at most 1e−8 per second, nonnegative added decay, unchanged pitch and exact mode parity at zero coupling. Strong coupling and reactive detuning remain outside the model.

**Control** — Solve the forced response of each damper in real sine and cosine coordinates. Double the phase samples from 128 to 256. Remove the load for the original decay and separately zero all coupling shapes.

## Keep the pickup fixed beneath a fretted string

Taloneth · [`taloneth_hardware_aperture`](../../tests/fixtures/acceptance/guitar/hardware_aperture.json) · [F01 — Trace a construction change through the instrument](../inspiration/luthier2-experiments.md) · `luthier2_family`

### Description

Taloneth is evaluating a virtual guitar as a player climbs the neck. Shortening a string changes which parts of its vibrations pass over the magnetic pickup. If the pickup moved along with the fretting hand, it could hide a change in tone. He compares the vibrations heard by a body-mounted pickup with those predicted by the original moving one and checks the open strings for unintended changes.

### Implementation

SaddlePickup computes signed velocity coefficients and decay for the original pitch-only guitar model at frets 0, 5 and 12 on all six strings. Use seed 17 with loss wear set to zero and 0.5.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py)

### Validation

Require exact open mode parity and fretted RMS coefficient error below 1e−10 and below the original error on every string. This checks pickup geometry before electronics.

**Control** — Use GuitarPhysicsCompiler as the nominal control and 24-point spatial quadrature over the fixed aperture for the independent pickup estimate. Decay time is inversely proportional to the positive fundamental loss rate.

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

## Keep the picking point fixed as the fretting hand moves

Taloneth · [`taloneth_pick_distance`](../../tests/fixtures/acceptance/guitar/pick_distance.json) · [STR01 — Keep the picking hand near the saddle](../inspiration/luthier2-hand.md) · `luthier2_hand`

### Description

Taloneth is checking a virtual guitarist who holds the pick near the bridge while shortening the strings with the other hand. Keeping the pick at a fixed fraction of the sounding length would move it toward the bridge on high notes. That unintended movement can strengthen a vibration the player meant to suppress. He compares both choices on every string to confirm that the stationary hand changes which vibrations start without changing their pitch or lifetime.

### Implementation

GuitarPhysicsCompiler compares a fractional pluck at 0.1 with a saddle distance of 64.8 mm on the six unloaded 648 mm courses. Undo the damped velocity and pickup aperture gains above 1e−5 to recover the first eight signed displacement coefficients.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

Require quadrature changes below 1e−12 and signed errors below 1e−8, including the fifth harmonic against zero at fret 12. Cut summed absolute error by at least 90% in each fretted case and preserve all frequencies and decay rates. This verifies prescribed hand geometry only.

**Control** — Integrate a triangular initial shape with 32 and 64 Gauss–Legendre nodes on each side of the stationary pick. Compare all 24 positions at frets 0, 5, 12 and 24. Preserve exact open displacement and pickup coefficients.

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

## Trace vibration through the saddle to a silent guitar string

Taloneth · [`taloneth_signed_transfer`](../../tests/fixtures/acceptance/guitar/signed_transfer.json) · [STR03 — Trace vibration into a silent string](../inspiration/luthier2-transfer.md) · `luthier2_transfer`

### Description

Taloneth wants to know why damping a guitar string that was never plucked can change a note on another string. The two strings push on the same support, so vibration can travel in either direction. A model that only adds sound from the second string could miss the effect on the player’s first note. He compares two nearly coincident vibrations, reverses one attachment and then damps the receiving string. This tells him whether the model preserves both the direction of the transferred motion and the reaction at the plucked string.

### Implementation

GuitarPhysicsCompiler supplies the third partial of open course two and first partial of open course six. BridgeAssembler.partials couples their signed end forces to one 330 Hz mode of 90 g and Q 14. Sweep 320 through 340 Hz every 0.25 Hz. BridgeSolver evolves the response for 1200 unforced frames after a one-frame unit force at 24 kHz.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py)

### Validation

Require every path within 1% of its reference peak, using the global peak for silent paths. Beat isolated oscillators in all three connected cases. Limit reciprocity and reversal errors to 1e−6. Adding 75/s of receiver damping must change the driving response by at least 1e−4. With receiver detached and driver coupling at 1%, match added loss within 1%. Limit each energy rise to 1e−12 of initial energy and final energy to its initial value. Check both overlay peaks against 1.3241e−10 in units of 1e−14. This tests one polarization without radiation.

**Control** — Eliminate the shared support analytically using string tension and flexural rigidity. Compare with independent oscillators at the loaded decay rates. Record the separate GuitarBridge pickup response at native scale for both attachment signs without adding it to the force response.

## Check the pitch and pickup of every fretted string

Taloneth · [`taloneth_stiff_courses`](../../tests/fixtures/acceptance/guitar/stiff_courses.json) · [G01 — Distinguish strings playing the same pitch](../inspiration/luthier2-modeler.md) · `luthier2_scale`

### Description

Taloneth is evaluating whether a virtual guitarist can choose which string to play a note on. A thick string stopped high on the neck may share a low note with a thinner one but its higher vibrations can drift further from exact multiples of that note. A fixed pickup also hears a different part of each vibrating length. He checks the tuning, fading and signed pickup response across the neck before trusting the model to distinguish these fingerings.

### Implementation

GuitarCandidateFactory creates a GuitarPhysicsBank for the pitch-only control and a second bank using the six 648 mm courses of modeler-stiff-guitar without bridge loading. Read six modes per note at frets 0, 5, 12 and 24.

[`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

On all 24 cases require mesh change below 0.0001 cent, RMS pitch error reduction of at least 95%, each pitch error at most 0.0001 cent and open anchor error at most 1e−8 cent. Bound absolute decay and velocity coefficient errors by 1e−5 per second and 1e−8 respectively. These are synthetic courses.

**Control** — Use independent second-difference meshes of 65,536 and 131,072 cells for the tension and bending terms. Hold tension fixed after open tuning. Integrate pickup response at 32 points across the aperture.

## Account for energy lost at the piano bridge

Taloneth · [`taloneth_bridge_dissipation`](../../tests/fixtures/acceptance/hammer/bridge_dissipation.json) · [HIT04 — Trace energy between paired wires](../inspiration/luthier2-unison.md) · `luthier2_unison`

### Description

Taloneth is checking why a pair of piano wires can start loudly and leave a soft ringing tail. He wants to distinguish energy lost at their shared support from motion that simply passes to the other wire. He launches the pair together, in opposition and one wire at a time, compares matched and slightly different tunings, then disconnects the bridge to check that it cannot transfer energy.

### Implementation

BridgeSolver advances two 3 g wires at 220 Hz with detuning of 0 or 0.7 Hz for 150 ms. Integrate shared resistance times the square of summed velocities by trapezoids at 24 kHz. Compare zero and 0.024 N s/m resistance.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Match common and opposing decay within 5% and transferred energy fraction within 0.01. Require a smaller connected fraction error than independent wires. For all 12 launches match bridge work within 0.001 of 1.5 mJ and allow at most 1e−10 of that energy as step gain. This isolates passive resistance.

**Control** — Use the digest-checked continuous eigensolution at dec7828 with power integrated analytically over all pairs of complex exponents. A disconnected receiver must remain silent throughout a single-wire launch.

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

Require fresh impulse within 5e−11 N·s of the published HIT01 resting-wire baseline, more than 2% relative error against every negative-velocity target and more than 1% against each positive-velocity target. This documents the limitation of the reset control. The separate moving-wire story checks the intervention.

**Control** — Use the frozen HIT01 continuous moving-wire targets at −0.4 and +0.4 m/s. Compare the same fresh strike with both targets at each pitch.

## Strike a ringing piano wire at its resting position

Taloneth · [`taloneth_moving_wire`](../../tests/fixtures/acceptance/hammer/moving_wire.json) · [HIT01 — Strike a moving wire again](../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse) · `luthier2_restrike`

### Description

Taloneth is testing a fast repeated piano note. The wire can pass through its resting position while moving toward the hammer or away from it. A fresh attack on a stationary wire would erase this difference and could give a pianist the wrong accent. He repeats the same blow in both directions at three pitches, then checks that the change leaves ordinary strikes on still wires untouched.

### Implementation

HammerContact.force subtracts the free fundamental velocity during compression at 96 kHz. Sum mean force bins at 24 kHz up to separation or the contact budget. Use normalized hammer velocity 0.6 at 110, 220 and 440 Hz with incoming wire speeds ±0.4 m/s.

[`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Require exact resting bins on all eight probes. Tightening relative tolerance from 1e−9 to 1e−11 must change impulse by at most 1e−8 N s. Halve every fresh error above that floor and remain within 2% of all six targets. The prior blow is represented only by its crossing velocity.

**Control** — Integrate absolute hammer position and free and driven displacements independently with DOP853. Recover impulse from momentum change. At rest compare all force bins to the original midpoint calculation on four pitches at velocities 0.3 and 0.8.

## Decide when a single release rate misses a piano overtone

Taloneth · [`taloneth_pad_location`](../../tests/fixtures/acceptance/hammer/pad_location.json) · [HIT05 — Control which partials survive damping](../inspiration/luthier2-damper.md) · `luthier2_damper`

### Description

Taloneth wants to know whether a single release envelope can represent a piano damper. A pianist holding the pedal halfway down may still hear one overtone after the others fade because the felt rests where that vibration barely moves. He compares uniform damping with a small pad in three positions and checks that lifting the pad restores every vibration to its natural decay.

### Implementation

BridgeSolver advances four separate launches over 50 ms at 24 kHz with the same velocity weights used to return the contact force. At half, quarter and eighth length compare open, half and fully engaged pads.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require reference refinement below 0.001 per second and all 36 launched-mode rates within 5% of the refined values. Preserve open rates within 1e−6 per second. At each of six engaged settings require lower mean absolute error than uniform loss. Only stationary contacts are covered.

**Control** — Use the digest-checked dec7828 DOP853 reference at 250 and 125 µs step ceilings. Compare with a scalar envelope adding 0, 5 or 10 per second to every free decay.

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

## Separate a coarse grid’s tuning error from real air loading

Taloneth · [`taloneth_air_mesh`](../../tests/fixtures/acceptance/headwaves/air_mesh.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is evaluating why a simulated striking surface sounds low. Coarse spatial sampling slows short waves, while moving air adds inertia even to a well-resolved plate. He needs to measure each effect independently so he can choose a grid without tuning away a physical change.

### Implementation

Refine a rectangular membrane at a fixed wave speed and compare three modes with the continuum. Separately add a fluid half-space on each face of a plate of the same dimensions.

[`head_waves.py`](../../src/submediant/head_waves.py) · [`loop_phase.py`](../../src/submediant/loop_phase.py)

### Validation

Require stencil disagreement below 1e-6 Hz, more than 90% reduction of the worst continuum error, plate agreement within 1e-6 relative and a fundamental drop above 1%.

**Control** — Compare the mesh relation with a direct nodal update and the added mass with a numerical integral of fluid kinetic energy. Keep edge supports fixed.

## Follow a ringing timpani note through a pedal reversal

Taloneth · [`taloneth_kettle_pedal`](../../tests/fixtures/acceptance/headwaves/kettle_pedal.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a timpanist who moves the pedal up and back while the drum is still sounding. Restarting a vibration when the note changes can create a false attack. He checks whether the motion carries through the turn before judging how the kettle changes the relative pitches of the upper modes.

### Implementation

Advance four complex modes across a two-part linear pitch sweep. Compare circular membrane and prescribed kettle ratios with a separate low thump.

[`head_waves.py`](../../src/submediant/head_waves.py)

### Validation

Keep sample errors and partition differences below 1e-9. Require a reset error and both upper-mode contrasts above 0.1 with an unchanged fundamental.

**Control** — Integrate pitch analytically and split the run seventeen samples before the pedal changes direction. Also restart every phase at the turn to expose the unwanted discontinuity.

## Keep every audible mode when a head becomes thicker

Taloneth · [`taloneth_sheet_cutoff`](../../tests/fixtures/acceptance/headwaves/sheet_cutoff.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is choosing how many vibrating patterns a percussion model needs to calculate. A thicker tensioned skin gains mass and can bring more modes below the cutoff, while a thicker bending plate gets stiffer and can move modes above it. A fixed list can silently drop part of a strike. He checks the mode selection before adding an amplitude envelope.

### Implementation

Calculate each admissible pair of spatial indices below 45% of sample rate at two thicknesses and rates for tension, bending and combined restoring forces.

[`head_waves.py`](../../src/submediant/head_waves.py)

### Validation

Test twelve configurations with identical eligible index sets, relative frequency and limiting scale errors below 1e-10, and more retained modes at the higher rate.

**Control** — Enumerate independently on 256, 512 and 1024 squares. Preserve the 2406 modes missed by the small reference extent and require agreement on its interior and both full reference sets.

## Distinguish the causes of a tom’s moving pitch

Taloneth · [`taloneth_tom_split`](../../tests/fixtures/acceptance/headwaves/tom_split.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning a two-headed drum. Uneven lug tension can separate two directions of vibration, the enclosed air can couple the heads, and a strong blow can stretch the skin until its pitch falls during decay. He needs to distinguish those effects before deciding whether to adjust the lugs, change the air load or change the strike.

### Implementation

Resolve directional and piston frequencies at two added masses with and without tension contrast and cavity stiffness. Compare early and late upward crossings at two launch energies and two sample rates.

[`head_waves.py`](../../src/submediant/head_waves.py)

### Validation

Require pole errors below 1e-8 Hz, directional and cavity gaps above 5 and 10 Hz respectively when enabled, and pitch errors below 0.1 cent. Strong fall must exceed 5 cents and five times the weak fall, with linear fall below 0.02 cent.

**Control** — Use exact linear poles and adaptive integration for the nonlinear in-phase motion. Suppress stretching without changing the launch energy or the damping rate.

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

## Recover both sides of a mechanical contact

Taloneth · [`taloneth_attachment_record`](../../tests/fixtures/acceptance/history/attachment_record.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is repeating a soundboard test after moving the bridge. A recording of the final note cannot tell him which part supplied a push or whether the material changed. He saves the directed connection and its force history so he can replay the same load and recognize a different setup.

### Implementation

Serialize a spruce bridge-to-board attachment with three samples at 24 kHz, then reconstruct both nodal loads.

[`contact_history.py`](../../src/submediant/contact_history.py)

### Validation

Require exact recovery of 0, 2 and −1 N at the receiver and opposite loads at the donor. All four records need different identities.

**Control** — Reverse the endpoints, substitute steel and reverse the signed force sequence separately.

## Tell a returning flute wave from the outgoing breath

Taloneth · [`taloneth_bore_direction`](../../tests/fixtures/acceptance/history/bore_direction.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is investigating why a flute note sometimes starts late. Pressure near the player combines sound traveling down the tube and sound coming back. If the measurement mistakes a departing pulse for an echo, a timing correction might respond to the wrong event. He tests known pulses before drawing conclusions from a played note.

### Implementation

Average adjacent pressures at both ends of each tick on a staggered grid and combine them with signed volume flow. Use 288 ticks at 48 kHz, 19 mm bore, Courant 0.975 and pulse centers at 70 and 110.

[`wind_feedback.py`](../../src/submediant/wind_feedback.py)

### Validation

Require correct peak ticks and at most 0.005 Pa error. Preserve failure on every five-sample width with error above 0.005 Pa and success at width 20. Reversing flow must miss by over 0.5 Pa.

**Control** — Compare each direction with analytic Gaussian waves including no reflection, inversion and incoming only. Reverse the flow sign as a negative control.

## Choose an offline transition that protects a ringing string

Taloneth · [`taloneth_bounded_wear`](../../tests/fixtures/acceptance/history/bounded_wear.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is editing a virtual guitar after recording the performance. A gradual fade can create a sharper click than an immediate change when the two versions happen to agree at the edit point. He can inspect both versions in advance. He wants to move more of the transition to moments when the waveforms are close without concentrating the whole change in a single frame.

### Implementation

Compare one pluck and a maintained drive on open course 1 at velocity 0.45 and 24 kHz for five kinds of wear. Place a bounded 480-frame transition at ticks 720, 721 and 911, with increments no greater than 1/120.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py)

### Validation

Beat the abrupt splice in every case and exceed no cosine peak by more than 1e−14. Require a monotone blend ending at one with the increment bound within 1e−14. This measures the switch contribution with advance knowledge of both histories.

**Control** — Replay each abrupt step and cosine peak within 1e−12. Independently sum the increments allowed by the measured peak. Check capacity within 1e−9 of one and show that 99% of the peak cannot complete the transition.

## Repeat the kit preview with both run orders

Taloneth · [`taloneth_kit_balanced`](../../tests/fixtures/acceptance/history/kit_balanced.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a responsive drum kit preview when adjusting cymbal damping. A previous test accidentally used the same scratch buffer for both settings. He watches the block size during synthesis and reverses the order to check whether a smaller buffer preserves the ringing tail within two seconds.

### Implementation

Use fresh 24 kHz sessions with a 4800-frame score and full release. Repeat full, reduced, reduced and full. Compare 2048 and 1024 frames on a kick and ride at two velocities.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

Require nonzero edits, whole error below 5% and edit error below 25%. Require exact PCM16 parity. All eight reduced sessions met the two-second gate on the recorded host. Live wall time is diagnostic only.

**Control** — Check actual budgets, changed render IDs, unchanged gestures and live WAVs against frozen full renders and balanced trials. Compare the change between settings as well as entire PCM16 signals.

## Let a silent resonator keep moving until reassignment

Taloneth · [`taloneth_muted_loop`](../../tests/fixtures/acceptance/history/muted_loop.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing a bank of virtual strings. Turning down a string should let its vibration decay in time with the others. Reusing that voice for a new note at the same pitch should clear the old vibration without making the next pitch bend jump. He listens through a simulated mute and tracks the first bend after reassignment.

### Implementation

Drive a three-frame delay with one unit impulse and feedback 0.8, mute frames 2 through 5 and reassign at three frames before bending to five.

[`contact_history.py`](../../src/submediant/contact_history.py)

### Validation

Require waveform and silence errors below 1e−12. Detect the paused loop and require delays of 3.5, 4, 4.5 and 5 ticks.

**Control** — Check echoes at ticks 3, 6 and 9 against powers of 0.8 and compare with deliberately paused mechanics.

## Keep wear with the physical part

Taloneth · [`taloneth_part_wear`](../../tests/fixtures/acceptance/history/part_wear.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing a worn guitar and a set of struck bars with new instruments. He needs a damaged part to sound the same when another player changes the order of events. Otherwise comparing two performances could mistake a change in the score for new damage. He reverses the requests and checks each type of wear separately.

### Implementation

Resolve bar responses for MIDI 69 and 72 and render simultaneous open guitar courses 1 and 2. Sweep tuning, loss, exciter and structure plus guitar noise at zero, half and full severity using seed 17.

[`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_design.py`](../../src/submediant/luthier_design.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require exact repeat and zero-wear parity, and distinct results at all three levels within each domain.

**Control** — Reverse requests and compare zero wear with seed 19. Exclude bar noise because there is no noise observation path.

## Repeat the piano preview with both run orders

Taloneth · [`taloneth_piano_balanced`](../../tests/fixtures/acceptance/history/piano_balanced.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to compare piano damping changes while he edits. Reducing the number of partials can alter the sound yet leave the expensive soundboard work unchanged. He tries both orders on two keys to see whether the reduced model reliably responds within two seconds.

### Implementation

Use fresh 24 kHz sessions with a 4800-frame score and full release. Repeat full, reduced, reduced and full. Compare 18 and 16 partial slots on two keys.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py)

### Validation

Require nonzero edits, whole error below 5% and edit error below 25%. All eight reduced sessions exceeded two seconds on the recorded host. Live wall time is diagnostic only.

**Control** — Check actual budgets, changed render IDs, unchanged gestures and live WAVs against frozen full renders and balanced trials. Compare the change between settings as well as entire PCM16 signals.

## Find where piano preview time goes

Taloneth · [`taloneth_piano_stages`](../../tests/fixtures/acceptance/history/piano_stages.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth needs to hear the effect of piano edits quickly. Removing high partials changes the sound and might save little time if another part of the calculation dominates. He measures the work of the hammer, wires, sympathetic strings and radiating board before choosing where to optimize.

### Implementation

Time complete 18-slot gestures at velocity 0.45 with 0.009 damping. Subtract nested hammer time from wire time. Include route selection and receiver work in sympathy and the board kernel in radiation.

[`piano_action.py`](../../src/submediant/piano_action.py) · [`piano_equipment.py`](../../src/submediant/piano_equipment.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

Require nonzero stage coverage and exact WAV agreement. Preserve both archived radiation wins per key and zero wire wins.

**Control** — Compare uninstrumented, measured, measured and uninstrumented renders at each pitch. Check archived WAVs against live measured renders and keep live time diagnostic.

## Change wear while a string is still moving

Taloneth · [`taloneth_wear_transition`](../../tests/fixtures/acceptance/history/wear_transition.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to audition a change in a virtual guitar while it rings. A click at the change could be mistaken for the effect of a worn part. He compares a gradual change with a direct splice both after one pluck and while a prescribed load is still acting.

### Implementation

Render open course 1 for 4800 held frames at 24 kHz and velocity 0.45. Apply full severity at frame 720 with a 480-frame cosine blend. Drive the two endpoint responses at 1/48 per tick for 1200 frames.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`contact_history.py`](../../src/submediant/contact_history.py)

### Validation

Require numerical agreement within 1e−12. Preserve the refutation. All maintained loads improved, but a single pluck improved only for structure and noise. The two histories do not model a changing nonlinear contact.

**Control** — Compare against the abrupt endpoint difference and an independent sine-squared envelope, running sums and 127-frame blocks. Measure the peak contribution of changing the blend, excluding ordinary vibration.

## Separate losses along the wall from changes in room air

Taloneth · [`taloneth_boundary_layer`](../../tests/fixtures/acceptance/holes/boundary_layer.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is checking why the same wind instrument responds less sharply in one rehearsal room than another. Heat and humidity change sound transmission through air, while the thin layer of air touching the wall also dissipates energy. He holds the tube geometry fixed and switches the wall contribution alone so he can judge how much of the resonance width belongs to that layer.

### Implementation

WallPropagation uses externally supplied gas absorption and thermodynamic properties at two temperatures and two humidities. On the same 430 mm tube measure the half-power width and phase at 210 Hz.

[`hole_network.py`](../../src/submediant/hole_network.py)

### Validation

For all four conditions require width error below 0.01 Hz and phase error below 1e-6 rad. Require broadening above 1 Hz and absolute phase change above 0.001 rad.

**Control** — Compare with ACMT 1224538 wide-tube and gas-only responses at standard pressure. Keep the gas absorption active in both.

## Keep tuning smooth as a hole crosses a grid edge

Taloneth · [`taloneth_junction_position`](../../tests/fixtures/acceptance/holes/junction_position.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting a virtual woodwind by sliding a side hole along the tube. The solver represents the tube on a grid. If moving a hole a fraction of a millimetre suddenly changes pitch because the solver rounds its location, he could mistake a numerical jump for a useful design change. He tries three pad lifts and checks that the resonances move smoothly as he refines the grid.

### Implementation

GridJunction retains the subcell position and applies the second difference dispersion relation at 10, 5 and 2.5 mm spacing. Track two log-interpolated magnitude peaks over 17 positions from 215 to 225 mm.

[`hole_network.py`](../../src/submediant/hole_network.py)

### Validation

Require error reduction above three per refinement at each lift, final error below 0.1 Hz, largest step below twice the continuous step and snapped step above three times that step.

**Control** — Compare each curve with the continuous split-port solver and with its 10 mm nearest-site version resolving ties toward the foot.

## Measure pressure returning through neighboring holes

Taloneth · [`taloneth_neighboring_holes`](../../tests/fixtures/acceptance/holes/neighboring_holes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is fitting an instrument with two tone holes open. Air leaving one hole can push on the air at the other through the room. Treating each opening in isolation could give a different tuning for each fingering. He compares close and distant pairs with an independent simulation before deciding whether this pathway belongs in the model.

### Implementation

ExteriorNetwork solves for the open-port flows of a 430 mm cylinder using ACMT shunt and series factors. Match the directed end coupling at 30 and 120 mm and test 70 mm separately.

[`hole_network.py`](../../src/submediant/hole_network.py)

### Validation

For all three pairs require relative error below 1e-8 and disconnected error above 1e-3. Require bare error and departure from the fourfold mutual ratio below 1e-10. Retain a measurable difference above 1e-3 with reciprocal end coupling.

**Control** — Remove all interactions, remove the holes, and restore the reciprocal end term. Compare complex normalized inlet impedance with ACMT 1224538 at 1 Hz spacing.

## Check whether tuning one resonance hides missing interactions

Taloneth · [`taloneth_retuned_holes`](../../tests/fixtures/acceptance/holes/retuned_holes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to know if he can shorten a virtual woodwind to compensate for ignoring pressure exchanged outside its holes. Matching one low note would be a poor shortcut if the instrument then resists higher notes differently. He tunes each simplified tube to its first resonance and compares the remaining peaks, dips and phase with a simulation that includes external coupling.

### Implementation

Use ExteriorNetwork with and without coupling. Fit an entrance correction within 20 mm either way for each independent pair. Score phase and the first two peaks and minima from 500 through 2450 Hz.

[`hole_network.py`](../../src/submediant/hole_network.py)

### Validation

Require first peaks within two bins and the coupled result within 1e-7 rad, 1 Hz and 1e-6 dB. Preserve the failed three-win prediction. Two cases win and the 120 mm control ties on peak bins.

**Control** — Use the ACMT reference with the 70 mm pair held out. A win needs a strict reduction in all three upper-band errors against the retuned control.

## Resolve small pitch shifts when two open holes share the surrounding air

Taloneth · [`taloneth_exterior_grid`](../../tests/fixtures/acceptance/holesweeps/exterior_grid.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing how a wind instrument design tool should measure the frequencies at which its tube resonates. Sound leaving one open hole affects the air at the next hole. A small change in their separation can shift the frequency of strongest response between two sampled frequencies. If he reports only the louder sample, he could tell a builder that two designs tune alike even when their peaks differ. He estimates the peak from nearby samples and checks it against much finer calculations, including a hole separation he kept aside. The largest discrepancy tells him how small a tuning change this measurement can hope to distinguish.

### Implementation

Use the injected ResonancePeaks to compare a five-point inverse-power quartic, a three-point inverse-power quadratic and the peak bin. Check the first low and first two upper peaks with 0.25 and 0.125 Hz grids for each gap in millimeters.

[`wind_valve.py`](../../src/submediant/wind_valve.py)

### Validation

Per gap and grid add one reference step to each fitted absolute error. Require the worst adjusted error below 0.001 Hz, below one tenth of the worst raw bin error and at most 0.00005 Hz above the worst adjusted quadratic error. Applies only to the smooth isolated peaks on these simulated tubes.

**Control** — Independent ACMT complex solves bracket each maximum with neighbors 1/65536 Hz away. Substituting the sample bin must lose the accuracy advantage. The 95 mm geometry was reserved until the estimator was frozen.

## Compare soft and hard mallets on a flexible bar

Taloneth · [`taloneth_moving_mallet`](../../tests/fixtures/acceptance/impact/moving_mallet.json) · [HIT02 — Change the hardness of a mallet](../inspiration/luthier2-mallet.md) · `luthier2_mallet`

### Description

Taloneth is choosing how to simulate a player switching between soft and hard mallets. A preset force pulse can fit one strike, yet the time a mallet stays against the bar depends on how fast it arrives and how the bar moves beneath it. He fits a pulse for each tip, then changes the speed and striking position. He checks whether following the moving tip improves the balance between upper vibrations and the lowest one without getting the release time wrong.

### Implementation

MalletContact uses velocity Verlet at 1.536 MHz to advance a 24 g mallet and four 50 g modes of a 440 Hz bar to first separation. Use stiffness 500,000 and 6,000,000 N/m^1.5. Fit contact_pulse once per tip at 1.4 m/s and position 0.37 over 201 logarithmic time constants from 10 µs to 1 ms. Resolve ties toward shorter pulses. Reject first-mode participation squared below 0.01.

[`mallet_contact.py`](../../src/submediant/mallet_contact.py) · [`struck_bar_response.py`](../../src/submediant/struck_bar_response.py) · [`xylophone_compiler.py`](../../src/submediant/xylophone_compiler.py) · [`xylophone_runtime.py`](../../src/submediant/xylophone_runtime.py)

### Validation

Match both 1 ms fits, their 288-frame support at 24 kHz and each archived pulse error to 0.001 dB. On all twelve held strikes reduce the absolute ratio error by at least 25% and match duration within 5%. The pulse duration describes kernel support only. This checks a synthetic elastic law without hysteresis.

**Control** — Compare with an independent DOP853 integration in absolute modal coordinates. Halving the step ceiling from 20 to 10 µs must change the upper-to-first energy ratio by at most 1e−5 dB and duration by at most 1e−6 relative. Require relative energy drift at most 1e−6.

## Retune only the ringing harp strings linked to a pedal

Taloneth · [`taloneth_pedal_retuning`](../../tests/fixtures/acceptance/impact/pedal_retuning.json) · [STR07 — Retune one ringing string](../inspiration/luthier2-harp.md) · `luthier2_harp`

### Description

Taloneth is arranging a harp chord that changes while the strings are still ringing. A pedal turns discs on strings sharing a letter across octaves. Some strings lack those discs. Restarting a note to change its pitch would lose its place in the vibration, and moving the wrong strings could alter the harmony. He raises one pedal setting by a semitone and follows each of six strings through the move and into the next sustained sound.

### Implementation

HarpMotion carries displacement and velocity across midpoint stiffness changes at 24 kHz. Start 3 g modes at 0.1 mm with zero velocity. At frame 913 raise letter zero over 240 frames. Observe another 2400 frames and estimate pitch from rising displacement crossings. Sum work added at each stiffness switch.

[`harp_motion.py`](../../src/submediant/harp_motion.py)

### Validation

Require settled and free pitch within one cent, bit-identical traces on all four excluded courses, displacement and velocity error below 2e−5 in normalized Euclidean distance through travel, and work agreeing with energy change within 1e−9 of initial energy. Lossless independent courses only.

**Control** — Compare with free trajectories and explicit target frequencies. Only courses 7 and 14 change. Indices 0 and 21 lack discs and 1 and 8 have other letters. Integrate a continuous stiffness ramp independently with DOP853 from the analytical free phase.

## Find a twisting bar mode hidden by pickup position

Taloneth · [`taloneth_bar_axes`](../../tests/fixtures/acceptance/impacts/bar_axes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is checking a struck bar whose twisting vibration disappears in the recorded signal. A strike near the edge can excite twist while a pickup on the centerline misses it. He moves the pickup and mirrors the strike before changing the bar, then checks axial motion, pedal damping and a tuned air column separately so none of them can hide a routing error.

### Implementation

Measure bending, twist and lengthwise modal velocity. Compare opposite and centered observations, lift the pedal, and test an equal-frequency bar and tube with and without coupling.

[`bar_impact.py`](../../src/submediant/bar_impact.py)

### Validation

Require each trace, symmetry, center null, axial isolation, pedal ratio and tube error below 1e-8. Require each enabled contribution to exceed 0.1 peak in normalized units.

**Control** — Use analytic damped sinusoids, signed mirror symmetry, the expected amplitude ratio after 50 ms and the sum and difference of two normal modes.

## Separate mallet shape from the motion left by an earlier hit

Taloneth · [`taloneth_bar_restrike`](../../tests/fixtures/acceptance/impacts/bar_restrike.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is investigating why striking a ringing bar twice can change its attack even if the player repeats the same stroke. On the second hit the bar may already be moving toward the mallet or away from it. A harder hit alone can brighten a note, so he matches the total impulse before comparing which frequencies each contact excites.

### Implementation

Compare a decaying exponential, a prescribed squared sine and a compliant tip striking a moving bar. Measure the first half-power crossing after matching impulse to 0.01 N s. Keep the raw impulses for the restrike comparison.

[`bar_impact.py`](../../src/submediant/bar_impact.py) · [`mallet_response_graph.py`](../../src/submediant/mallet_response_graph.py)

### Validation

Require relative force error below 0.1%, separation within one frame, impulse error below 1e-10 N s, width gaps above 50 Hz and raw impulse span above 10%. Retain the three reference widths on the 1 Hz grid.

**Control** — Compare all three initial bar velocities against independent adaptive integration without hysteresis. Replay the prescribed shape unchanged at every velocity.

## Distinguish a bending bar from a stopped tube under the same hit

Taloneth · [`taloneth_bar_tube`](../../tests/fixtures/acceptance/impacts/bar_tube.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is reproducing two sounds from a virtual percussion instrument. A bar bends at irregularly spaced frequencies, while air in a tube closed at one end rings near odd multiples of its lowest frequency. Both can have the same pitch. He needs to know whether his resonator bank captures the distinction before he changes how the player strikes it.

### Implementation

Compare a native six-mode bank with a directly hosted Balatube voice at both material endpoints. Match each external drive and collect 3072 signed samples before effects.

[`bar_impact.py`](../../src/submediant/bar_impact.py)

### Validation

Require eight renders, drive norm within 1e-6 of unity, less than 0.5% relative error in each waveform and more than 20% error on every swap.

**Control** — Use a unit impulse and three tapered noise bursts of matched energy. Swap bar and tube responses while retaining each drive.

## Keep the strike spectrum out of fitted material gains

Taloneth · [`taloneth_impact_gains`](../../tests/fixtures/acceptance/impacts/impact_gains.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a virtual percussion instrument to keep its identity when a player switches mallets. A short strike and a long one can excite the same resonator very differently. If he treats both as instantaneous hits, he may mistake the spectrum of the hit for a property of the material. He checks the fitted gains on a new duration and a new noise realization.

### Implementation

Fit six modal weights jointly from one and fifteen millisecond drives at known modal frequencies and decay rates. Predict an unseen seven millisecond impact on each material.

[`bar_impact.py`](../../src/submediant/bar_impact.py)

### Validation

Require absolute gain error below 0.005, held relative waveform error below 0.5% and over 10% error from the incorrect excitation assumption on each material.

**Control** — Use the original Balatube output and normalized gains. Fit a second set that assumes a unit impulse for both training strikes. Evaluate both fits with the actual held drive.

## Predict flute onset using growth of the returning wave

Taloneth · [`taloneth_incoming_growth`](../../tests/fixtures/acceptance/incoming/incoming_growth.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth needs a simulated flute to enter on cue even when the player repeats the same breath. Pressure measured at the blowing edge mixes outgoing and returning waves and has failed to predict onset reliably. He isolates the reflected wave during the first six milliseconds to see whether its rate of growth helps. Swapping readings between similar breaths checks whether that growth carries useful information about an individual note.

### Implementation

Use FeedbackMeter on six synchronized 48-frame windows at 48 kHz from Pajupilli 066976b. At 1310 Hz fit FeedbackCorrection separately for each aim to historical dry onset residuals within ramp durations. Use log incoming amplitude ratio between the second and first halves, a training log-ramp trend and zero penalty. Retain seed-balanced timing offsets.

[`wind_feedback.py`](../../src/submediant/wind_feedback.py) · [`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require 10% onset median absolute error at most 96 frames, over two frames better than output and lower than lag, net pressure and both jet forecasts. Limit combined 5% and 20% median loss to two frames against output. Beat matched output, unchanged and rotated by over two frames at both aims. Apply the secondary guard to matched output and unchanged too. Preserve the refutation because rotated readings and broadband jet win at both aims. Check all failures, medians in tenths of a microsecond and signed errors rounded to microseconds. Simulated dry onsets alone cannot establish player timing.

**Control** — Verify direct projections within 1e−10 in Pa and m/s and phase and scaled growth within 1e−8, positive margins and disjoint training seeds and ramps. Keep net pressure forecasts separate. Baseline order is output, matched output, previous lag, unchanged ramp forecast, broadband jet and modal jet. Insert rotated and paired return trials immediately after unchanged for final scores.

## Test whether reflected pressure timing predicts flute attacks

Taloneth · [`taloneth_incoming_phase`](../../tests/fixtures/acceptance/incoming/incoming_phase.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is aligning a simulated flute entrance with a steady beat. A breath directed at the edge produces turbulence just as pressure reflected inside the tube reaches the player. If their timing predicts how long the flute takes to speak, he can compensate for late attacks. He separates the returning wave from the outgoing one and compares predictions on new breaths and a larger pool before moving any cue.

### Implementation

Use FeedbackMeter on six synchronized 48-frame windows at 48 kHz from Pajupilli 066976b. At 1310 Hz fit FeedbackCorrection separately for each aim to historical dry onset residuals within ramp durations. Use cosine and sine of incoming phase minus jet phase, training means and ridge penalty one. Score fresh attacks alone and pooled with six earlier grids.

[`wind_feedback.py`](../../src/submediant/wind_feedback.py) · [`wind_forecast.py`](../../src/submediant/wind_forecast.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py) · [`wind_dry.py`](../../src/submediant/wind_dry.py) · [`wind_lag.py`](../../src/submediant/wind_lag.py)

### Validation

Require 10% onset median absolute error at most 96 frames, over two frames better than output and lower than lag, net pressure and both jet forecasts. Limit combined 5% and 20% median loss to two frames against output. Beat unchanged and rotated at both aims on both grids. Preserve the refutation because lag and net pressure win everywhere. Check all failures, medians in tenths of a microsecond and signed errors rounded to microseconds. Simulated dry onsets alone cannot establish player timing.

**Control** — Verify direct projections within 1e−10 in Pa and m/s and phase and scaled growth within 1e−8, positive margins and disjoint training seeds and ramps. Keep net pressure forecasts separate. Baseline order is output, matched output, previous lag, unchanged ramp forecast, broadband jet and modal jet. Insert rotated and paired return trials immediately after unchanged for final scores.

## Locate runaway feedback in a flute attack

Taloneth · [`taloneth_jet_growth`](../../tests/fixtures/acceptance/jetgrowth/jet_growth.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding which settings to use when comparing simulated flutes. Some of the sound in a flute returns through the tube and changes how the player’s air jet vibrates. If the simulation feeds back too much of that sound, a promising attack can grow until the computer can no longer represent it. A failed render alone gives him no way to tell when that happens. He varies the strength and travel time of the feedback, repeats each attack with different breath noise and compares how quickly it grows and when the output breaks down. That lets him separate a loud but finite attack from a setting that would spoil the comparison.

### Implementation

Inject ReflectedJet and measure the finite output prefix for each voice gain, jet delay and noise seed. Compare the two attack windows and both event clocks with raw observations from Brochec’s notebook. Normal rendering still rejects a truncated prefix.

[`flute_loop.py`](../../src/submediant/flute_loop.py)

### Validation

For each gain require nine comparisons, growth error below 1e-6 dB, exact first absolute output above one and exact first nonfinite frame within 4410 frames at 44100 Hz. Require eight failed unity runs and none at the lower gains. A complete trace makes no longer-term stability claim.

**Control** — Hold the voice gain at half for each failed reference run and count missed failures. An injected provider that ignores the requested gain must fail this stage.

## Decide when to withhold a flute travel estimate

Taloneth · [`taloneth_jet_quality`](../../tests/fixtures/acceptance/jetquality/jet_quality.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is trying to time the first puff of air in a flute model. He can compare a disturbance in the jet with the pressure returning through the tube, but repeated waves can match at several delays and noise can hide the pitch. Using the strongest match blindly could make him move the attack in the wrong direction. He checks whether he can keep reliable delays on noisy pitch sweeps while setting ambiguous ones aside. He then counts how often the same checks leave him a usable reading for each jet aim and pressure rise time on practice attacks.

### Implementation

JetQuality uses the injected JetTiming search and measures separation from rival lag and frequency fits. Apply fixed margins and bound checks to reserved synthetic signals and eight development prefixes from Pajupilli. Preserve each original estimate for inspection.

[`jet_quality.py`](../../src/submediant/jet_quality.py) · [`jet_timing.py`](../../src/submediant/jet_timing.py)

### Validation

Keep all 18 clear cases with zero frames of lag error and less than 20 Hz midpoint error. Reject all 90 adverse cases. Preserve all 116 baseline lags, correlations to nine decimals and frequency choices. Each of the four development groups must have zero accepted readings out of two. No physical delay or forecast accuracy is assumed.

**Control** — Analytic sweeps prescribe delays and midpoint pitches. Weak, periodic, two-tone, delay-bound and out-of-band pairs must each trigger the corresponding warning. An injected observer reporting everything must fail.

## Check whether a different search can recover flute timing

Taloneth · [`taloneth_timing_search`](../../tests/fixtures/acceptance/jetsearch/timing_search.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to use the delay between an air disturbance and returning pressure to time the start of a simulated flute note. Every practice attack has yielded an ambiguous match. Relaxing the rejection rules might give him a number even when the disturbance and pressure are unrelated. He checks three ways to use the same short history against noisy signals with known delays, then counts usable readings for each breath speed and jet aim. He can proceed only if he gets reliable timings across those playing conditions.

### Implementation

Use JetQuality and JetTiming with a wider frequency grid, longer overlapping pitch windows or broadband emphasis on the delay signals, one change per run.

[`jet_quality.py`](../../src/submediant/jet_quality.py) · [`jet_timing.py`](../../src/submediant/jet_timing.py)

### Validation

For each search accept all 12 clear pairs with pitch error below 20 Hz and reject all 60 adverse pairs. Observe zero usable attacks in each of four groups of two, refuting the coverage prediction.

**Control** — Retain the original search on the same 80 pairs. Require a changed reading, exact clear delays and rejection of each weak, repeated, mixed or edge case.

## Check whether a flute pressure lead really measures travel

Taloneth · [`taloneth_jet_clock`](../../tests/fixtures/acceptance/jettiming/jet_clock.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is studying how the first puff of air excites a flute. The jet disturbance and the returning pressure can peak at different times, and a changing pitch can make that gap look different when measured at one fixed frequency. Before using a phase reading to time an attack, he checks his method on pitch sweeps with known travel times. He then examines short practice attacks for weak matches and estimates stuck at the limits of the frequency search, since either would make a physical interpretation uncertain.

### Implementation

Use the injected JetTiming and FeedbackMeter to search signed correlation over equal spans, compare simultaneous and aligned phase, estimate local tones and preserve the full six-window fixed clock. Use eight development prefixes from the pinned Pajupilli flute.

[`jet_timing.py`](../../src/submediant/jet_timing.py) · [`wind_feedback.py`](../../src/submediant/wind_feedback.py)

### Validation

Require exact integer delays on twelve sweeps, midpoint errors below 20 Hz, drift error below 30 Hz and aligned phase error below 1e-8 rad. Require exact development choices, phase error below 1e-8 rad and correlation discrepancy below 1e-10. Preserve the two negative maxima and ten boundary fits as warnings. No attack forecasts or physical delay claim.

**Control** — Compare synthetic estimates with analytic delays and frequencies. Independently solve the development projections by direct least squares. Replacing the tracker with a constant carrier must fail.

## Separate the flute’s returning pressure from the player’s air jet

Taloneth · [`taloneth_bore_contribution`](../../tests/fixtures/acceptance/junction/bore_contribution.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is investigating why a virtual flute sometimes takes longer to speak even when the player blows the same way. The air jet starts moving before a clear note sounds, and air already inside the tube can push back. Measuring the jet alone missed some differences between attacks. He measures both signals on the same clock and compares the normal instrument with silence, a disconnected pressure input and a jet that cannot respond to the tube. He needs to see which signal changes and which leads before using either to predict the start of a note.

### Implementation

FeedbackMeter uses JetQuadrature on six synchronized 48-frame windows at 48 kHz. At 1310 Hz it measures pressure and jet components, RMS, pressure phase relative to the jet and second-half to first-half amplitude ratios. Replay the Pajupilli 066976b net bore-flow contribution to the midpoint equation for each XA24 attack. The measurement combines both sides of the junction.

[`wind_feedback.py`](../../src/submediant/wind_feedback.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_turbulence.py`](../../src/submediant/wind_turbulence.py)

### Validation

Require 20 intact phases at least 95 frames before the onset bracket. Across 80 cases require pressure balance and component and RMS errors within 1e-10 Pa or m/s, circular phase error within 1e-8 radians and growth error within 1e-8 scaled by the larger of one and the target. Below or at 1e-12 amplitude leave phase and ratios with unresolved denominators undefined. Opening the return must remove pressure despite upstream flow. Disabling feedback must change pressure. Eight early control crossings exclude those cases from forecast use. This tests measurement only.

**Control** — Calibrate a one-frame pressure delay on steady sinusoids, a twofold amplitude change separately and silence. Compare with direct least squares on the jet and a pressure balance reconstructed from the updated cell and window flow. Check the original pressure and sound crossings and retain all diagnostic cuts.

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

Check initial energy within 1e−14 J and all 1201 matched samples within 1e−10 J of the exponential at one and four steps per frame. Round final energy to 0.01 microjoules. This checks constant-contact key losses only. The separate damper refinement story checks changing sustain depth, board energy and pad work.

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

## Leave enough time for the next bass drum stroke

Taloneth · [`taloneth_repeat_kick`](../../tests/fixtures/acceptance/kick/repeat_kick.json) · [MOVE09 — Control a second bass drum hit](../inspiration/luthier2-kick.md) · `luthier2_kick`

### Description

Taloneth is planning a quick pair of bass drum hits. The drummer can let the beater rebound or keep it pressed into the drumhead after the first hit. Holding it there leaves less time to lift the pedal and may change how much the head is moving when the foot starts the next stroke. Taloneth compares both choices at the same initial speed, with a fast heel-up recovery and a slower heel-down recovery, to decide whether one fixed delay can predict when the second hit lands.

### Implementation

Pajupilli’s kick inspired separate held and rebounding strokes. PedalStroke uses a 3 to 1 tip travel ratio. At 2 m/s the tip bottoms at 2 mm in 2 ms, holds for 0 or 16 ms, then returns to −24 mm over 26 or 40 ms. A second drive takes 24 ms to reach the resting plane. KickMotion advances a 60 g, 65 Hz head with decay of 6 per second and a compression-only 2000 N/m pad.

[`kick_motion.py`](../../src/submediant/kick_motion.py)

### Validation

At 24 and 48 kHz require separation, return and second impact within two frames, first speed within 1e−10 m/s, head velocity within 0.0001 m/s and energy within 1 µJ. Reduce summed absolute second-hit error. In each matched pair require earlier return and impact for faster recovery, and longer contact, later impact and higher residual energy with a hold.

**Control** — Compare the fixed heel-down release against four independent continuous DOP853 predictions of contact with the moving head. Resolve separation and recontact by zero crossings, then sample head motion and energy at 24 ms. One held case is still loaded then. The prescribed pedal paths are synthetic.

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

## Touch a ringing guitar string without silencing every harmonic

Taloneth · [`taloneth_finger_landing`](../../tests/fixtures/acceptance/landing/finger_landing.json) · [STR02 — Land a finger on a ringing string](../inspiration/luthier2-landing.md) · `luthier2_landing`

### Description

Taloneth is deciding how a virtual guitarist can bring out a harmonic by lightly touching a ringing string. A harmonic barely moves at its nodes, so a touch there should let it ring. Damping the whole string equally would erase the sound he wants to keep. He tries a fingertip halfway along the string and at the quarter point where the second harmonic moves most, varying when the finger lands to check that the result holds through the vibration cycle.

### Implementation

Read the second partial of the first open stiff guitar string. Reconstruct its speed after release from 0.1 mm, reapply the native pluck and pickup geometry, then run PartialContact at 96 kHz with a point resistance of 0.8 N s/m for 3 ms. PMS distinguishes touch from pull and release.

[`string_contact.py`](../../src/submediant/string_contact.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require native velocity observation error below 1e−14, final relative energy error at most 1% and better agreement than free decay at every quarter-length landing. Limit node change to 1e−8 and each substep rise to 1e−12 of incoming energy. This isolates one mode.

**Control** — At 0, 18, 36 and 54 frames at 24 kHz use matrix exponentials to solve the free and fully loaded oscillator independently. A half-length touch should preserve free decay. A quarter-length touch should remove over half the incoming energy beyond free decay.

## Choose a fingering that can hold both notes

Taloneth · [`taloneth_fretting_hand`](../../tests/fixtures/acceptance/landing/fretting_hand.json) · [MOVE15 — Spot unplayable fingerings](../inspiration/luthier2-fretting.md) · `luthier2_fretting`

### Description

Taloneth is arranging two repeated guitar chords. The same pitches can be played on different strings, yet a legal string assignment can demand an impossible stretch or make a note drop out while the player changes fingers. He needs to know which choices sustain both notes without moving the rhythm. He tries separate fingers, one finger across two strings, substitutions during a note and a position change in the short rest.

### Implementation

Validate two 2400-frame pairs of MIDI pitches 50 and 55 at frames 0 and 3600 on a 24 kHz clock. FrettingHand checks each declared contact on a 648 mm scale with 9 mm spacing. Use 95 mm reach, a 12 mm same-fret barre limit and 25 kPa minimum pressure over 40 mm² per string. Split each finger’s force equally.

[`string_contact.py`](../../src/submediant/string_contact.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require unchanged stops, identical results across 127, 512 and 6000 frame partitions and exact conflict sets, peak fingers, overlap frames and minimum pressure in Pa. Match independently calculated span and single-finger travel rounded to nanometres, within the original 100 nm allowance.

**Control** — All eleven schedules pass native guitar validation. Compare with hand counts including a 120-frame overlap or gap, half pressure under a weak barre and a 122.106 mm shift in 50 ms that exceeds 1.5 m/s but fits 3 m/s. These limits describe a synthetic hand.

## Let the moving string delay pick release

Taloneth · [`taloneth_pick_release`](../../tests/fixtures/acceptance/landing/pick_release.json) · [STR02 — Land a finger on a ringing string](../inspiration/luthier2-landing.md) · `luthier2_landing`

### Description

Taloneth is choosing how to model the start of a picked guitar note. A flexible pick bends while the string moves with it. Releasing on a timer could cut the pull short and leave too little energy for the attack. He compares two picking speeds from rest to see how allowing the string to follow the pick changes both the instant they separate and the work delivered to the string.

### Implementation

Following Pajupilli’s compliant pick idea, drive a 300 N/m spring at the second harmonic peak of the first open stiff guitar string. PartialContact integrates force times string velocity at 96 kHz and bisects the first step that reaches 0.25 mm extension.

[`string_contact.py`](../../src/submediant/string_contact.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require relative refinement within 1e−7, separation time and work within 1% of the refined values, and prescribed travel within 1e−13 m. Following the moving string must delay separation and increase work at both speeds. This isolates one mode and excludes body and pickup effects.

**Control** — First prescribe extension as speed times time. Then subtract string displacement. Solve both drives independently with adaptive DOP853 using maximum steps of 1/192000 and 1/384000 second at each speed.

## Hear a bar twist through an offset pickup

Taloneth · [`taloneth_bar_twist`](../../tests/fixtures/acceptance/limb/taloneth_bar_twist.json) · [MOVE22 XK12 P38a — Play several mallets without impossible hand motion](../inspiration/luthier2-grip.md) · `luthier2_grip`

### Description

Taloneth is checking a virtual mallet instrument where hitting opposite edges of a bar sounds identical. A centered pickup can hide twisting because both sides move in opposite directions. He mirrors the strikes and listens from both sides to determine whether the model captures that motion while preserving the ordinary bending tone.

### Implementation

SectionMotion resolves a 1 mN·s impulse into bending at 440 Hz and torsion at 1310 Hz for a 40 g section of 12 mm radius. Sample 96 velocities at 24 kHz.

[`limb_motion.py`](../../src/submediant/limb_motion.py)

### Validation

Across twelve traces the bending error must exceed 0.018 m/s. Bound total, even, centered and mirrored errors by 1e-9 m/s and require nonzero twist at every offset. This represents a single cross section.

**Control** — Compare bending alone against two coupled 20 g rails advanced by a matrix exponential. Interpolate each pickup between the rails.

## Compare linked and separate kick pedals

Taloneth · [`taloneth_foot_release`](../../tests/fixtures/acceptance/limb/taloneth_foot_release.json) · [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`

### Description

Taloneth is arranging a rapid double kick for a virtual drummer. The right foot plays first while the left holds the hi-hat closed. A linked pedal lets the left foot play as soon as the hold ends, but a separate pedal requires a sideways step. He tests both setups so that changing the kit cannot silently make the second kick impossible.

### Implementation

ContactClock reserves 720 frames of closure at 24 kHz and uses StraightReach for zero or 90 mm of travel at 3000 mm/s. LimbPlanner checks the second kick with the first fixed at frame 120.

[`limb_motion.py`](../../src/submediant/limb_motion.py) · [`player_reach.py`](../../src/submediant/player_reach.py) · [`percussion_events.py`](../../src/submediant/percussion_events.py)

### Validation

The trigger must miss four of eight decisions. Require release at 720 and 1440 respectively and zero overlap or plan errors.

**Control** — Compare a single-frame closure against the last blocked and first free frames of both layouts. Check all assignments and first conflicting event IDs at block widths 1, 127, 512 and 8192 frames against pairwise overlap.

## Mute individual drum overtones with a fingertip

Taloneth · [`taloneth_head_pressure`](../../tests/fixtures/acceptance/limb/taloneth_head_pressure.json) · [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`

### Description

Taloneth is designing a hand drum whose tone a player can shorten by pressing on the skin while striking it. A single volume fade could hide the difference between touching a still point of a vibration and pressing where it moves most. He compares a touch at the center with one three quarters of the way to the rim, including a weightless touch so he can hear what the head would lose on its own.

### Implementation

MembraneProjection supplies eight cosine amplitudes for a strike at 45% radius and each touch, all with 5% patches. ContactDamping advances them at 24 kHz from frame 120 to release at 480 or 1920, with intrinsic loss 2/s and additional loss 20/s times load and squared touch projection.

[`limb_motion.py`](../../src/submediant/limb_motion.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Intrinsic loss alone must miss eight of twelve rows. All 96 normalized modal energies must match within 1e-9. These are prescribed loss rates on a circular head.

**Control** — Integrate each disk with 20 radial and 80 angular samples and apply continuous exponential decay. Compare with intrinsic loss alone for zero, half and full pressure.

## Open a mallet grip without crossing shafts

Taloneth · [`taloneth_mallet_span`](../../tests/fixtures/acceptance/limb/taloneth_mallet_span.json) · [MOVE22 XK12 P38a — Play several mallets without impossible hand motion](../inspiration/luthier2-grip.md) · `luthier2_grip`

### Description

Taloneth is deciding whether a virtual bar player can reach a second note with the same hand or needs to alternate. With two mallets in each hand the player must also open the grip without hitting the opposite shafts. Even a playable move can silence the first note if a spare tip rests on its bar. He checks the timing, clearance and remaining ring before accepting the phrase.

### Implementation

GripMotion combines StraightReach clocks for hand and span at 2400 and 800 mm/s. Start at ±160 mm with zero or 80 mm opening. Allow 480 recovery frames at 24 kHz on the striking hand. Require 16 mm separation. An aligned outer tip damps for 20 ms at 80/s.

[`limb_motion.py`](../../src/submediant/limb_motion.py) · [`player_reach.py`](../../src/submediant/player_reach.py) · [`mallet_performance.py`](../../src/submediant/mallet_performance.py)

### Validation

Correct all 112 mistakes in 210 moves. Match ready frames and decisions exactly, including 104 late, 24 collisions, 16 both and 98 feasible. Seven damped landings and all other energies must match within 1e-9. This excludes wrist rotation.

**Control** — MalletScore accepts all pairs. Expand reach frame by frame and sample a 17 by 17 grid of shaft depth and time for linear motion, with seven targets and three gaps per grip and hand.

## Keep the pedals fixed when changing sticking

Taloneth · [`taloneth_sticking_lag`](../../tests/fixtures/acceptance/limb/taloneth_sticking_lag.json) · [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`

### Description

Taloneth is evaluating whether a drummer can repeat a right-hand hit or should alternate hands. Slight delays shared by all limbs can put a repeated strike inside the first hand’s recovery even when the written spacing looks safe. He keeps both pedal contacts the same across the two stickings to isolate the effect of choosing a different hand.

### Implementation

ContactClock adds a shared offset and calibrated limb delays to copies of the hat, kick and final hit at frames 1080, 1140 and 1200. LimbPlanner retains the initial 1200-frame right-hand reservation at 24 kHz.

[`limb_motion.py`](../../src/submediant/limb_motion.py) · [`player_reach.py`](../../src/submediant/player_reach.py) · [`percussion_events.py`](../../src/submediant/percussion_events.py)

### Validation

Require three missed decisions on the written score and exact predicted contacts and plans across twelve schedules. Pedals stay 64 frames apart and the hand follows by 64 frames on the left or 48 on the right. Delays are synthetic.

**Control** — Compare the written score and six prescribed joint timing vectors for each hand. Check all assignments and first conflicting event IDs at block widths 1, 127, 512 and 8192 frames against pairwise overlap.

## Leave time to lift the damping hand

Taloneth · [`taloneth_touch_release`](../../tests/fixtures/acceptance/limb/taloneth_touch_release.json) · [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`

### Description

Taloneth is checking a drummer’s sticking before approving a virtual performance. The left hand stays on the head to shorten a right-hand strike, so a score that only marks the first touch can promise a second left stroke while the player is still lifting the hand. He checks that the touch actually damps the sound and finds the first playable frame for the next left stroke.

### Implementation

ContactDamping acts on the projected head modes. ContactClock reserves a 480 or 1920 frame touch and 240 frames of recovery at 24 kHz before LimbPlanner checks the next stroke.

[`limb_motion.py`](../../src/submediant/limb_motion.py) · [`player_reach.py`](../../src/submediant/player_reach.py) · [`percussion_events.py`](../../src/submediant/percussion_events.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require all 96 partial energies within 1e-9 and eight missed rows without pressure. The trigger must miss two of six schedules. Release at 720 or 2160 with exact overlap and no plan errors.

**Control** — Compare the independent disk integral and a one-frame touch reservation. Keep the right strike at 120 and try one frame before, on and after each deadline. Check all assignments and first conflicting event IDs at block widths 1, 127, 512 and 8192 frames against pairwise overlap.

## Restore a muted resonator at the expected instant

Taloneth · [`taloneth_bank_clock`](../../tests/fixtures/acceptance/loading/bank_clock.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching a bank of ringing resonators. A player briefly mutes one resonator while the other keeps sounding, then repeats the gesture by muting the whole bank. If the muted loop pauses in both cases, a restored echo can arrive at the wrong instant. He compares the surviving tail to decide when to advance each loop.

### Implementation

Apply a unit impulse to two parallel Resonarium lanes and observe the first after a 512-sample silent window at two block sizes. Use the measured loop controls to predict the solo signal.

[`bridge_loading.py`](../../src/submediant/bridge_loading.py)

### Validation

Require two block sizes, exact silence, correct host suffixes within 1e-6 relative error and the wrong clock over 10% error. Require native suffix error below 0.1%.

**Control** — Compare with the pinned C++ kernel and its uninterrupted and paused suffixes. Leave a second lane active in only one of the two mute trials.

## Check whether either remote drum can load the string

Taloneth · [`taloneth_branch_swap`](../../tests/fixtures/acceptance/loading/branch_swap.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is exploring an instrument where two springs carry motion from a string to distant drumheads. Adding a drum sound after the string has been calculated could sound convincing while missing the pull back through the springs. He damps one head and swaps the branches to check that the effect travels back to the string and follows the physical connection.

### Implementation

Measure the five velocities at three frequencies with equal membrane losses, then with damping raised on each side separately.

[`bridge_loading.py`](../../src/submediant/bridge_loading.py)

### Validation

Require velocity error below 1e-9 m/s, relative power error below 1e-9 and exchange error below 1e-10 m/s. Require over 1% change in the driven string from remote damping.

**Control** — Compare a reciprocal spring assembly with recursive impedance elimination and exchange the two branches before comparing the traces.

## Distinguish damping an idle string from disconnecting it

Taloneth · [`taloneth_idle_load`](../../tests/fixtures/acceptance/loading/idle_load.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to represent a guitarist resting a finger on an unplayed string. A damped string still pulls on the shared support, so simply removing it can change the note that the guitarist is playing. He measures motion at the driven string to find out whether the distinction matters even when the idle string has no audible channel.

### Implementation

Drive a mode at three frequencies and measure complex velocities and absorbed power with a lightly damped, heavily damped or disconnected neighbor.

[`bridge_loading.py`](../../src/submediant/bridge_loading.py)

### Validation

Keep velocity error below 1e-9 m/s, relative power error below 1e-9 and isolation error below 1e-12 m/s. Require damping and detachment each to change the donor response by over 5%.

**Control** — Eliminate the passive receiver analytically and check the disconnected port against a single free mode.

## Know when a vibrating bridge splits a string note

Taloneth · [`taloneth_load_split`](../../tests/fixtures/acceptance/loading/load_split.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning a guitar model whose bridge moves strongly at one pitch. Treating the bridge as a source of damping can shorten a note, but a player might hear two pitches when the bridge and string vibrate together. He needs to locate that split and check whether an older decay correction is charging the string twice for the same energy transfer.

### Implementation

Sweep a body resonance across a 220 Hz string in nine steps and measure both complex poles with intrinsic loss alone. Add scalar bridge loss again at coincidence as a control.

[`bridge_loading.py`](../../src/submediant/bridge_loading.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require errors below 1e-6 Hz and 1e-6 per second, over 10 Hz splitting and over 3 Hz departure at coincidence. Check that all nine settings miss by over 1 Hz, the extra scalar rate exceeds 200 per second and double counting raises mean loss by over one per second.

**Control** — Compare with an independently expanded determinant and the original fixed-frequency bridge conductance model.

## Recognize a pitch imposed by the player

Taloneth · [`taloneth_imposed_pitch`](../../tests/fixtures/acceptance/locking/imposed_pitch.json) · [P63a, P64a — Find the source of pitch locking](../inspiration/luthier2-locking.md) · `luthier2_locking`

### Description

Taloneth is evaluating a virtual brass instrument that seems to hold a steady note. A player programmed to vibrate at exactly the right pitch could make even a poorly tuned tube look convincing. He sends the same pure tone down two tube lengths and changes how strongly the far end reflects it. He checks whether the returning wave changes while the player keeps sending the same tone. If so, hearing the intended pitch alone cannot tell him that the instrument helped the player hold it.

### Implementation

TravelingBore sends a prescribed 200 Hz sine through five equal cylinders at 24 kHz. Compare incoming and outgoing pressure at the mouth over 40 ms with two bell reflections, two lengths and two pressure levels.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py) · [`wind_locking.py`](../../src/submediant/wind_locking.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require the dominant outgoing spectral bin at 200 Hz, the first incoming change at frame 61 or 81 and errors no greater than 1e−10 Pa for the drive, first returning wave and outgoing difference. WindRegister must label all four drives intended at a 0.001 Pa floor and 0.96 normalized correlation gate, checking the third and half period before accepting the command. A correct label alone cannot establish a pressure response.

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

## Hear whether a distant membrane can load the string

Taloneth · [`taloneth_remote_spring`](../../tests/fixtures/acceptance/loops/remote_spring.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a plucked string that sends vibration through a long spring to a membrane. Playing a separate membrane sound might imitate the distant ring but would leave the string untouched. He changes only the distant damping to check whether vibration can travel back through the spring and change the original note.

### Implementation

Track both end velocities for 1200 frames after a donor impulse. Compare two damping rates on the receiver, then remove the bending force to isolate frequency-dependent propagation.

[`loop_phase.py`](../../src/submediant/loop_phase.py)

### Validation

Require relative trace errors below 1e-4, relative energy growth below 1e-6 and over one percent change from damping on the donor and bending on the receiver. The independent donor must remain unchanged within 1e-12.

**Control** — Compare each trace against independent matrix evolution. Repeat with a separately driven branch that cannot exert force on the donor. Track total energy in each coupled run.

## Distinguish propagation errors from a missing pickup harmonic

Taloneth · [`taloneth_separate_returns`](../../tests/fixtures/acceptance/loops/separate_returns.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a missing harmonic while checking a string connected to a vibrating surface. A pickup can cancel a partial that is still present in the string. Delays from the two string ends and the numerical grid used for the surface can also shift what he hears. He needs to isolate these effects before adjusting the tuning or changing the pickup position.

### Implementation

Send a pulse toward two fixed ends from three positions, subtract samples twelve ticks apart on a 48-tick sine period, and predict the center of three rectangular mesh modes over 64 ticks. Check the dispersive loop phase separately.

[`loop_phase.py`](../../src/submediant/loop_phase.py)

### Validation

Require exact echoes, fourth harmonic below 1e-10 and fundamental above one. Keep center errors below 1e-9 and phase-derived pitch errors below 0.01 cent. The continuum must miss by over one percent on at least one mode.

**Control** — Compare the inverted returns with exact arrival times and the fourth harmonic with the fundamental. Use direct grid evolution for the mesh, a continuum model as the adverse comparison and filtered impulses for loop phase.

## Keep plucked notes ringing equally long across octaves

Taloneth · [`taloneth_string_tails`](../../tests/fixtures/acceptance/loops/string_tails.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants the strings of a virtual gayageum to fade by sixty decibels in the same time. The high strings complete more trips per second, and each pass through the tone filter and fractional delay absorbs some vibration. He needs to account for those losses so the upper notes do not disappear too early.

### Implementation

Set the same target decay time for 250, 500 and 1000 Hz. Measure one fundamental amplitude per period and fit its slope in decibels between 20 and 200 ms.

[`loop_phase.py`](../../src/submediant/loop_phase.py) · [`pluck_transfer.py`](../../src/submediant/pluck_transfer.py)

### Validation

Require all three corrected decay times within five percent of 0.24 seconds. At least one uncorrected time must miss that bound.

**Control** — Compare gain based on period alone with gain corrected for the cubic interpolator, two-tap average and return factor. Keep the same single-cycle excitation and fixed delay at each pitch.

## Keep the tuning of a stiff string when adding tone controls

Taloneth · [`taloneth_tuned_loop`](../../tests/fixtures/acceptance/loops/tuned_loop.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning a digital string whose vibration circulates through a delay. A filter that softens the sound also delays it, while stiffness makes high partials travel at a different speed. If he fixes the pitch by removing both effects, he loses the characteristic stretch between partials. He wants to shorten the travel time just enough to restore the fundamental without losing that stretch.

### Implementation

Cross a first-order allpass with an adjacent-tap average, each enabled and bypassed. Find four resonant frequencies before and after compensating the travel time for a 1000 Hz target.

[`loop_phase.py`](../../src/submediant/loop_phase.py)

### Validation

Across eight settings require errors below 0.01 cent for the reference comparison, corrected fundamental, bypass and undispersed fourth. Enabled uncorrected paths must miss by over ten cents. The corrected dispersive fourth must retain over twenty cents of stretch.

**Control** — Measure full turns of an independently filtered impulse response. Include the unfiltered delay, where compensation should have no effect.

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

## Check the whole stroke at the bridge before adding the body

Taloneth · [`taloneth_bridge_wave`](../../tests/fixtures/acceptance/outlet/bridge_wave.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth is deciding whether the string in a virtual bowed instrument responds correctly to bow pressure. The first wave can arrive at the bridge on time even if later reflections push the string in the wrong direction. The instrument body could disguise those errors by coloring the sound. He compares the vibration reaching the bridge throughout three steady strokes, saving the strongest pressure for a final check before adding the body.

### Implementation

SplitBow.render supplies 2,400 incident bridge samples per 240 Hz stroke at 24 kHz with the bow one eighth of the way from the bridge. Speed is 0.13 and pressure is a controller value.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require three distinct traces with relative L2 error bounded by 1e−8 on each full trace including held-out pressure 96. No shifts, fits or body response. This checks integer delays only.

**Control** — Use Cook and Scavone’s STK Bowed at fixed unit envelope and amplitude 0.5. The independent delay queues must reproduce every 12-decimal sample digest from paired captures. Add one full rounding interval per sample to the error bound.

## Measure the pressure wave reflected at the end of a pipe

Taloneth · [`taloneth_exit_plane`](../../tests/fixtures/acceptance/outlet/exit_plane.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth is choosing how to model the open end of a virtual wind instrument. Some of the pressure wave escapes and the rest travels back toward the player. A model could return the right amount of energy at the wrong point in the cycle and shift the pitch. He checks the strength and timing of the returning wave just at the opening, first with a perfect pressure release and then with a bare pipe and an opening in a flat wall.

### Implementation

PipeBoundary.reflection evaluates the complex pressure ratio at the exit of a 20 mm diameter tube using exp(+iωt) and a sound speed of 344 m/s.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require all nine complex distances at most 1e−10 and reflection magnitude at most one. Agreement checks this boundary convention only. PIPE is a heuristic.

**Control** — Convert Yoshinobu Ishizaki’s calcimp-R radiation loads at 1.2 kg/m³ to exit reflections. NONE returns −1, PIPE scales the piston resistance and reactance, and BUFFLE represents a baffled piston. Reserve 2,500 Hz for the last check of each load.

## Separate two nearby resonances in a vibration measurement

Taloneth · [`taloneth_separate_modes`](../../tests/fixtures/acceptance/outlet/separate_modes.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth is deciding how to represent two vibrations that ring at nearly the same pitch in a virtual instrument. A single broad peak in a measurement can hide how much each contributes and how their motions combine or cancel. He mixes two vibrations and changes their spacing. He supplies the frequency and decay of each one, then checks the fitted strength, phase and location of each peak before relying on the method for a measured instrument.

### Implementation

ModalSeparation.fit estimates the residues of two supplied conjugate pole pairs in a complex velocity per force response. Sample every hertz from 350 through 475 Hz with the lower mode at 400 Hz and damping ratios 0.01 and 0.012.

[`reference_outlet.py`](../../src/submediant/reference_outlet.py)

### Validation

Require all four peak errors at most 1 Hz and each absolute complex residue error at most 1e−8 in normalized units. Both mode frequencies and damping are given. This cannot verify identification of unknown poles.

**Control** — Compare the peak frequency of each isolated contribution and its complex residue, the coefficient of the positive-frequency pole, with Frédéric Ablitzer’s PeakPickingTools results. Hold out the 24 Hz spacing.

## Balance work under a finger at the drum rim

Taloneth · [`taloneth_contact_power`](../../tests/fixtures/acceptance/palms/contact_power.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is placing a finger near the edge of a simulated drum. The contact lies between grid points and some corners of the surrounding square fall outside the skin. If the model estimates finger velocity from neighboring points but sends back only part of the force, it can invent or lose energy. He wants the finger and the head to agree about the power transferred during each touch.

### Implementation

Compute bilinear weights, assign missing shares to their nearest active corners and use the same weights to read velocity and return force. Test both force directions, four support patterns and every unit velocity.

[`palm_motion.py`](../../src/submediant/palm_motion.py)

### Validation

Require 32 probes, reads within 1e-7 m/s, force and power imbalance below 1e-12 N and W and no inactive force. The incomplete control must lose over 0.1 N and the connected control must spread over 1.1 N for one newton applied.

**Control** — Use measured Tao corner reads and compare isolated corner writes with force spread on a connected lattice. Keep missing corners unloaded.

## Separate a bright hand strike from receiver coloration

Taloneth · [`taloneth_gesture_filter`](../../tests/fixtures/acceptance/palms/gesture_filter.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing a sharp slap with a longer hand stroke. A drum instrument can change both the force on the skin and the filtering of its output when a player selects a gesture. He needs to know which change accounts for the brighter sound before altering the simulated contact.

### Implementation

Cross two pulse durations at equal impulse with two independent receiver responses. Compare dry velocity and filtered observations from two ringing modes for 1024 samples.

[`palm_motion.py`](../../src/submediant/palm_motion.py)

### Validation

Require four paths with dry and filtered errors below 1e-8 relative. Changing the force must alter dry motion by over 10% and the filter must alter short-strike output by over 1%. Dry motion must be identical under a filter change.

**Control** — Use analytical impulse convolution and compare signed responses. Change the filter while keeping the drive fixed, then change the drive with the filter fixed.

## Follow a drum strike between grid points

Taloneth · [`taloneth_grid_strike`](../../tests/fixtures/acceptance/palms/grid_strike.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a virtual drum to respond smoothly as a player moves the strike across the head. Rounding each strike to one grid point can make the response jump, while spreading the force too narrowly can change the motion everywhere. He compares every node of a vibrating lattice to identify which force pattern reproduces the reference.

### Implementation

Run a seven by six free lattice at one exact node and two intermediate positions. Apply an interpolated unit force with the reference neighbor footprint. Track 128 ticks of signed displacement.

[`palm_motion.py`](../../src/submediant/palm_motion.py)

### Validation

For all three strikes require relative motion error below 0.001. Omitting the footprint must cost over 10% and rounding the last strike over 1%.

**Control** — Use the original Tao force and motion updates. Keep the last location aside, then round it deliberately. Remove neighbor spreading separately on every strike.

## Distinguish palm orientation from damping after lift

Taloneth · [`taloneth_palm_angle`](../../tests/fixtures/acceptance/palms/palm_angle.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two hand drum strokes that sound different even though the player covers the same area for the same time. A turned palm can suppress motion along one direction more strongly than another. He checks whether that changes the energy left in each vibration when the hand lifts, without accidentally leaving extra damping on the drum.

### Implementation

Rotate an elliptical contact through zero, 45 and 90 degrees over two equal-frequency angular modes. Hold for 50 ms and measure energy at lift and the envelope over the next 50 ms.

[`palm_motion.py`](../../src/submediant/palm_motion.py)

### Validation

Require the first mode’s energy share to change by over 30 percentage points, diagonal imbalance below 0.001 and round imbalance below 1e-8. Keep relative energy error below 1e-6 and released loss within 1e-6 per second of 3 per second.

**Control** — Compare with independent principal-axis oscillators and a round palm of equal area. Use the same initial velocities and intrinsic decay throughout.

## Detect wrong decay even after fitting residual noise

Taloneth · [`taloneth_decay_mask`](../../tests/fixtures/acceptance/partials/decay_mask.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is judging a virtual piano from notes that fade into background noise. A good fit to that noise could conceal a string that loses energy too quickly or drifts to the wrong pitch. He measures pitch and decay independently and checks whether a deliberately wrong string still stands out after the noise has been fitted. He keeps the treble measurement failure visible so it cannot become a tuning rule.

### Implementation

Track six partials per key from 100 to 900 ms through a 70–6500 Hz passband. Fit two real gains to known noise components split at 2 kHz, first with clean reference tones and then with native oscillators.

[`partial_motion.py`](../../src/submediant/partial_motion.py)

### Validation

Require pitch within 0.15 cent, drift within 0.25 cent/s and gain errors below 1e-6. The decay miss must recur on 79 alone. Both wrong fits must retain 95% of their error and exceed three times the correct fit. Bound calibrated maximum and both adverse minimum RMS errors separately.

**Control** — Reserve bass and treble keys and separate noise seeds. Compare the correct oscillator against no drift and 0.75/s excess damping. Preserve the original 0.05/s decay limit and identify the key that misses it.

## Follow each component of a fading piano note

Taloneth · [`taloneth_moving_decay`](../../tests/fixtures/acceptance/partials/moving_decay.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning the decay of a virtual piano. As a struck string settles, its higher components can move out of a fixed measurement band. That makes a sustained component appear to fade too fast. Reducing damping to compensate would leave the player with an unnaturally long ring. Taloneth needs to follow each component through the noisy tail and still detect an oscillator whose pitch or damping is wrong after fitting the background noise.

### Implementation

Track six carriers together from nominal pitch in 128 ms windows between 100 and 900 ms. Fit decay to the log of coherent amplitudes along the measured phase paths. Retain the common 70–6500 Hz band and two real noise gains split at 2 kHz.

[`partial_drift.py`](../../src/submediant/partial_drift.py) · [`partial_motion.py`](../../src/submediant/partial_motion.py)

### Validation

Across 30 partials require decay error below 0.05 per second, drift below 0.25 cent per second, first frequency within 0.15 cent and noise gains within 1e-6. Each wrong fit must retain at least 95% of its initial error and at least three times the correct error.

**Control** — Use three pinned DDSP host captures and two independent geometric phase sums with separate seeds. Include clean controls, zero drift and excess damping of 0.75 per second. The fixed projection in taloneth_decay_mask must still expose the original treble error.

## Keep a piano key in tune when importing stiffness

Taloneth · [`taloneth_partial_anchor`](../../tests/fixtures/acceptance/partials/partial_anchor.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is fitting a virtual piano from a spectrum. Stiffness raises the pitch of a real string above the value predicted for an ideal flexible wire. The first measured peak already contains that shift. If he applies it again, the whole note sounds sharp. He uses the lowest three peaks to predict the remaining ones before accepting the tuning.

### Implementation

Estimate the stretch coefficient from frequency ratios in isolated DDSP-Piano observations. Anchor all six partials to the measured first peak on the calibration key and both held keys.

[`partial_motion.py`](../../src/submediant/partial_motion.py)

### Validation

For three keys require coefficient error below 1e-6, first frequency within 1e-8 Hz and withheld errors below 0.01 cent.

**Control** — Compare with the frozen source coefficient and withheld peaks four to six. Treating the first peak as the unstretched pitch must miss by at least 0.1 cent on each key.

## Reproduce a dry piano oscillator across registers

Taloneth · [`taloneth_piano_bank`](../../tests/fixtures/acceptance/partials/piano_bank.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth needs to distinguish changes in the sound of a piano string from mistakes in the way two synthesizers interpret pitch. He supplies the same strike envelopes at three keyboard positions and listens through the dry signal path. Agreement on softer bass and louder treble notes lets him compare the oscillator stage without assuming how a trained system would translate the player’s touch.

### Implementation

Render one second per key at 16 kHz using six damped cosines, first-partial normalization and a continuous pitch drift. Compare signed samples and RMS at identical alignment.

[`partial_motion.py`](../../src/submediant/partial_motion.py)

### Validation

On all three keys require waveform error under 5% relative L2 and RMS error below 0.5%. Require the uncorrected import to have more than twice the relative waveform error.

**Control** — Use frozen TensorFlow oscillator traces for key 60 at intensity 0.55, then keys 48 and 79 at 0.32 and 0.88. Retain the unnormalized import as the adverse case. No learned weights are involved.

## Separate electric grand pickup response from string motion

Taloneth · [`taloneth_piezo_force`](../../tests/fixtures/acceptance/partials/piezo_force.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is changing the tone of an electric grand. A piezo pickup under its bridge senses several directions of string force. If changing its sensitivity also changes the simulated string motion, he could mistake an electrical adjustment for a new hammer or bridge. He checks that the same forces produce the expected pickup output at a setting he has kept aside.

### Implementation

Project vertical, axial and sideways forces from two short-string forte grand notes before stereo panning. Supply the sideways gain separately and compare every sixteenth sample of the first 8192 ticks.

[`partial_motion.py`](../../src/submediant/partial_motion.py)

### Validation

On both keys require the same force paths, maximum mixed force error below 1e-9 N and at least 0.1% relative error without sideways force.

**Control** — Use endpoint sensitivities zero and one and hold out 0.37. Require identical input forces across all three original renders and compare with the sideways component omitted. The engine has no gap setting.

## Keep a shaking pedal from triggering extra changes

Taloneth · [`taloneth_foot_sensor`](../../tests/fixtures/acceptance/pedal/taloneth_foot_sensor.json) · [MOVE10 — Control hi-hat closure and release](../inspiration/luthier2-pedal.md) · `luthier2_pedal`

### Description

Taloneth is checking a foot controller for a drummer who wants to close the hi-hat cymbals once and reopen them once. Small fluctuations near the middle of the pedal travel can turn that single gesture into a series of false closures. He feeds a noisy squeeze and release into the sensor model to see whether it keeps both intended transitions at consistent times.

### Implementation

PedalMotion smooths a 400 ms triangular pressure ramp with 200 Hz jitter over 5 ms and switches at 0.55 and 0.45. Repeat at 24 and 48 kHz.

[`pedal_motion.py`](../../src/submediant/pedal_motion.py)

### Validation

Require one close and one reopen near 115.792 and 314.042 ms, within 0.1 ms of each reference and across rates. This checks synthetic sensing independently of plate contact.

**Control** — A direct threshold at half pressure should chatter twenty times at each clock.

## Allow each hand to recover between drum fills

Taloneth · [`taloneth_hand_recovery`](../../tests/fixtures/acceptance/pedal/taloneth_hand_recovery.json) · [MOVE12 MOVE26 — Recover between repeated strokes](../inspiration/luthier2-recovery.md) · `luthier2_recovery`

### Description

Taloneth is testing a drum fill in which one hand must travel farther between drums than the other. A reach that fits the first beat may arrive late after several repetitions and leave less stick rebound for the next stroke. He varies the pause between two runs of six strokes per hand and swaps their paths to check whether extra rest restores each hand independently.

### Implementation

HandRecovery accumulates half the distance in metres per move with 400 ms relaxation. Alternate 180 and 240 mm paths, add 0, 240 or 960 ms rest and drive TipFlight with the reduced speed. Repeat with 127 and 512 frame blocks at 24 kHz.

[`pedal_motion.py`](../../src/submediant/pedal_motion.py) · [`player_reach.py`](../../src/submediant/player_reach.py) · [`stick_motion.py`](../../src/submediant/stick_motion.py)

### Validation

Require exact lateness in frames, range, apex and impulse within 1e-8 in mm, m and N s, identical block results and increasing first impulse after longer rests for both hands in every schedule. The load law is synthetic and cannot estimate human fatigue.

**Control** — Compare recursive effort with a direct sum of all prior movements by the same hand and analytical ballistic rebound. Resetting StraightReach and tip speed on every movement misses 264 of 288 targets.

## Wait for the cymbals to touch before choking a ringing note

Taloneth · [`taloneth_plate_contact`](../../tests/fixtures/acceptance/pedal/taloneth_plate_contact.json) · [MOVE12 MOVE26 — Recover between repeated strokes](../inspiration/luthier2-recovery.md) · `luthier2_recovery`

### Description

Taloneth is preparing a drum passage where a stick hits just as a foot closes or reopens a pair of hi-hat cymbals. Cutting off the ringing note when the foot starts moving could silence a valid open strike. He compares strikes around each physical boundary and checks which voice would play on a second independent pair that must remain open.

### Implementation

Use the silent PedalMotion contact frame after a command at frame 600 to schedule native hat controls. Strike both pairs one frame before, on and after closure and lift at 24 kHz with 5 and 60 ms holds. Supply strikes ahead of controls.

[`pedal_motion.py`](../../src/submediant/pedal_motion.py) · [`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py)

### Validation

Require exact hat profiles, spans, choke frames and event order in all 24 cases. Both schedules must leave the second pair open. These are scheduling checks only.

**Control** — Divide the 4 mm gap by speed for independent deadlines. Command-time closure must truncate all 24 early rings and give twelve incorrect test voices and twelve incorrect event orders.

## Separate a short hi-hat click from a splash

Taloneth · [`taloneth_plate_pressure`](../../tests/fixtures/acceptance/pedal/taloneth_plate_pressure.json) · [MOVE10 — Control hi-hat closure and release](../inspiration/luthier2-pedal.md) · `luthier2_pedal`

### Description

Taloneth is arranging a drum part where a player closes two cymbals with a foot pedal. A quick release should let the plates ring longer than a firm hold, even if both gestures start at the same speed. He compares the energy left in the broad wash and the higher ping after each closure so he can decide whether the score needs separate pressure and release instructions.

### Implementation

PedalMotion closes a 4 mm gap with a 40 g mass at 0.25 or 0.75 m/s. Cross four grips with 5 and 60 ms holds at both clocks. Track both energy stores, time to 90% loss and a silent movement. Check the native Rock hi-hat voice span separately.

[`pedal_motion.py`](../../src/submediant/pedal_motion.py) · [`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py)

### Validation

Across 34 trajectories require timing within 0.05 ms and absolute errors at most 1e-9 in m, N s and J. Require zero silent impact, unchanged response at 0.1 grip, more energy after rapid release under full pressure and a 2519-frame native span. Residual energy is a mechanical proxy for ringing.

**Control** — Compare with exact exponential losses and a continuous root solve. A fixed equal split without pressure loss retains 6.219 mJ after 60 ms at the faster speed regardless of grip.

## Choke only the hat that reaches contact

Taloneth · [`taloneth_hat_contact`](../../tests/fixtures/acceptance/percussion/taloneth_hat_contact.json) · [MOVE12 MOVE26 — Recover between repeated strokes](../inspiration/luthier2-recovery.md) · `luthier2_recovery`

### Description

Taloneth is checking the timing of a simulated hi-hat, a pair of cymbals that close under foot pressure. If the sound stops when the foot starts moving, a player loses the ringing time before the cymbals touch. He compares closing at the pedal command with two later contact times. He checks that the ringing fades smoothly at the chosen time and that a second open hi-hat keeps ringing unchanged.

### Implementation

The injected PercussionKitFactory renders RockDrumKitDefinition outputs from MusicalPart events at 24 kHz. AcousticExcitation receives contact frames from a 4 mm gap traversed at 0.75 or 0.25 m/s after frame 600. Each hat has a 120-frame release.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`percussion_acoustics.py`](../../src/submediant/percussion_acoustics.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

At frame 720 the early choke is silent while the delayed hat still rings. At 848 or 1104 the delayed choke is silent. Check all 120 release samples against a half-cosine fade of the open take within 1e-12, with an interior peak above 1e-6. Require exact pre-closure equality and unchanged spare output, with active peaks above 1e-6. This checks MOVE12 playback for supplied contact times. Separate stories derive contact from plate travel and compare recovery between strokes.

**Control** — The command-time choke must truncate the ring earlier than either contact schedule. A fully open control continues through both deadlines.

## Book a second kick after a buried or released stroke

Taloneth · [`taloneth_kick_return`](../../tests/fixtures/acceptance/percussion/taloneth_kick_return.json) · [MOVE09 — Control a second bass drum hit](../inspiration/luthier2-kick.md) · `luthier2_kick`

### Description

Taloneth needs to decide whether a drummer can play two quick bass drum hits with the same foot. Holding the beater against the drum delays its return, and the recovery time depends on how the foot rests on the pedal. He compares heel-up and heel-down timings with an immediate release and a short hold, looking for the earliest allowed second hit in each case.

### Implementation

The injected LimbPlanner checks authored LimbDemand reservations at 24 kHz across block widths 1, 127, 512 and 8192. Reservations use 2 ms forward motion, the selected hold, 26 or 40 ms recovery and 24 ms return to the rest plane.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Expect right-foot reuse at 52, 68, 66 and 82 ms respectively, preserving both events. These are prescribed cycle times. The double-kick comparison separately tests contact with a moving head and residual energy.

**Control** — A second kick one frame earlier must fail in each schedule.

## Distinguish a silent lift from a reopened hat strike

Taloneth · [`taloneth_pedal_lift`](../../tests/fixtures/acceptance/percussion/taloneth_pedal_lift.json) · [MOVE10 — Control hi-hat closure and release](../inspiration/luthier2-pedal.md) · `luthier2_pedal`

### Description

Taloneth is evaluating a drum kit that chooses a different hi-hat sound depending on whether its cymbals are pressed together. A stick strike at the instant the drummer lifts the pedal could sound closed if the kit handles the strike first. He compares a lift at the strike with a lift one instant later and a held pedal. He also checks that pedal motion alone stays silent in this model.

### Implementation

The injected PercussionKitFactory renders RockDrumKitDefinition outputs from MusicalPart events at 24 kHz. MusicalPart orders HatPosition and CymbalStrike events, and selected_profile chooses the voice at impact. The held comparison runs for 60 ms after closure.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`percussion_acoustics.py`](../../src/submediant/percussion_acoustics.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

Pedal motion alone must be silent. A simultaneous lift changes the struck voice by more than 1e-6 peak versus held. Both struck voices exceed 1e-6. The live model exposes discrete positions. A separate mechanical comparison measures pressure and the energy left after release.

**Control** — Lifting one frame late must match the held strike sample for sample, even though the pedal subsequently opens.

## Reserve a foot during a four-limb passage

Taloneth · [`taloneth_pedal_transfer`](../../tests/fixtures/acceptance/percussion/taloneth_pedal_transfer.json) · [MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another](../inspiration/luthier2-coordination.md) · `luthier2_coordination`

### Description

Taloneth is checking whether a drummer can fit in a second bass drum hit while both hands play the snare and the right foot is busy. The left foot must first finish holding the hi-hat cymbals shut. He compares a linked pedal that needs no sideways movement with a separate pedal and checks how much later the second hit becomes possible when the foot must travel.

### Implementation

The injected LimbPlanner checks authored LimbDemand reservations at 24 kHz across block widths 1, 127, 512 and 8192. StraightReach adds travel for the 90 mm transfer at 3000 mm/s after 720 frames of pressure. The linked pedal has zero separation.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The linked pedal frees at frame 720 and the separate one at 1440. Every valid path must keep both hands and the right foot assigned. This covers MOVE11 scheduling.

**Control** — One frame before each deadline the transfer must fail, even after the pressure hold ends on the separate pedal.

## Free the left hand for the final accent

Taloneth · [`taloneth_prepare_accent`](../../tests/fixtures/acceptance/percussion/taloneth_prepare_accent.json) · [MOVE03 — Prepare for an accent](../inspiration/luthier2-sticking.md) · `luthier2_sticking`

### Description

Taloneth is evaluating the hand assignments for a fast snare roll that ends with a strong left-hand accent. The drummer needs extra time to raise the stick for that last blow. He checks whether alternating hands leaves enough time, then gives the sixth stroke to the right hand to free the left earlier. He slows the roll to see when ordinary alternation works again.

### Implementation

The injected LimbPlanner checks authored LimbDemand reservations at 24 kHz across block widths 1, 127, 512 and 8192. StraightReach represents the extra 100 mm of lift and descent as 200 mm of travel at 2 mm/ms after 40 ms recovery and 30 ms ordinary preparation.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The final hand needs 170 ms. At 75 ms only moving stroke six to the right leaves that much time. At 90 ms strict alternation works. This checks feasibility with supplied distances. Hand preferences and variable lift are checked separately in taloneth_plan_accent.

**Control** — Strict alternation at 75 ms must fail on tap7 with just 150 ms available.

## Check the disconnected tom-to-wire path

Taloneth · [`taloneth_wire_isolation`](../../tests/fixtures/acceptance/percussion/taloneth_wire_isolation.json) · [HIT07 — Hear a snare respond to a nearby tom](../inspiration/luthier2-snare.md) · `luthier2_snare`

### Description

Taloneth is checking whether a simulated drum kit can reproduce the buzz that a nearby tom sometimes sets off in the wires under a snare drum. He needs to distinguish a missing connection between the drums from a broken wire sound. He strikes the tom and listens to the isolated snare with its wires active and muted, then strikes the snare directly to check that the wires respond.

### Implementation

The injected PercussionKitFactory renders RockDrumKitDefinition outputs from MusicalPart events at 24 kHz. RockSnareDefinition routes prepared wire excitation and head resonance through SnareContactSum. Wire gain changes from unity to zero with the same event identities and seed.

[`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_models.py`](../../src/submediant/percussion_models.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`percussion_acoustics.py`](../../src/submediant/percussion_acoustics.py) · [`percussion_preparation.py`](../../src/submediant/percussion_preparation.py)

### Validation

A tom alone leaves exact silence on the isolated snare. Directly striking the snare produces two active heads and a wire difference above 1e-6 peak. The active tom stays bit-identical. This preserves the disconnected HIT07 baseline.

**Control** — A direct snare strike must expose the gain change so a dead wire path cannot pass the isolation test.

## Replay a measured piano board response at the correct level

Taloneth · [`taloneth_bridge_pressure`](../../tests/fixtures/acceptance/pianoports/bridge_pressure.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to hear how the same piano string would sound through a different soundboard. He has a recording of the pressure after a short push at the bridge. The model supplies force at each instant, while the strength of the recorded push depends on how long it lasted. Treating each force reading as a whole push makes the piano louder when the sample rate increases. He checks that the predicted pressure accounts for the duration of each frame and preserves both the delayed sound and the weaker reflection after the string stops.

### Implementation

Use the injected PortTransfer to replay a signed pressure response measured from a known impulse. Test four held force samples at 24 and 48 kHz.

[`piano_ports.py`](../../src/submediant/piano_ports.py)

### Validation

Require the complete 152 output frames across both cases and worst absolute pressure error below 1e-12 Pa. The test covers linear responses measured on the same clock as the drive.

**Control** — Add two paths of opposite polarity independently at delays of one and two milliseconds. Use a negative calibration impulse. Omitting the frame duration must fail.

## Isolate the width of a hammer strike

Taloneth · [`taloneth_force_patch`](../../tests/fixtures/acceptance/pianoports/force_patch.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a piano model and wants to know whether a wider felt hammer excites less high-frequency vibration. Changing the hammer can change both the force it delivers and the area it touches. Confusing those effects could lead him to adjust the felt when the model simply omits high notes of the vibrating string. He records one simulated force pulse and applies it over three widths, adding more vibration patterns until their combined energy settles. That lets him judge the width effect before the moving string can push back on the hammer.

### Implementation

PatchWork integrates a measured force held over each frame against the frequencies and spatial weights of WirePatch. Compare all modes with an independent time-stepped calculation and spatial quadrature.

[`piano_ports.py`](../../src/submediant/piano_ports.py) · [`felt_contact.py`](../../src/submediant/felt_contact.py)

### Validation

At 82 and 131 Hz require nine cases each, relative energy-vector error below 1e-9, total and upper work changes below 0.1% from 96 to 192 modes, and over 1 dB less work from 2 kHz up at 40 mm than at a point. This tests prescribed loading only.

**Control** — A point load substituted at all widths must lose the contrast. Keep the original pulse fixed for both strings.

## Distinguish a moving piano bridge from microphone coloration

Taloneth · [`taloneth_paired_receiver`](../../tests/fixtures/acceptance/pianoports/paired_receiver.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing piano simulations. A brighter sound on one key might come from the bridge moving differently where the string meets the soundboard, or from the microphone emphasizing high frequencies. If he corrects the microphone for a difference coming from the instrument, other keys can sound worse. He applies the same short push at three bridge locations and measures the motion, the pressure reaching each microphone and its output at the same instants. He changes the microphone setting alone to see whether he can recover that change without attributing differences between keys to the microphone.

### Implementation

PortTransfer splits phase-preserving Resonant Grand observations into bridge motion per force, pressure per local velocity and microphone output per pressure. Compare the final ratio against an independent one-pole shelf.

[`piano_ports.py`](../../src/submediant/piano_ports.py)

### Validation

Require 60 resolved observations, shelf error below 1e-4 in complex magnitude, reconstruction within 1e-10 relative, unchanged upstream taps and over 1 dB variation across keys in motion and neutral left output. This covers the isolated board with room disabled.

**Control** — Substituting the combined response for the microphone response must fail. The motion and pressure taps must stay unchanged as microphone treble varies.

## Check a string fitting method before weighing guitar strings

Taloneth · [`taloneth_course_fit`](../../tests/fixtures/acceptance/pickups/course_fit.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is preparing to measure plain and wound guitar strings. The winding adds weight while the thinner core supplies most of the bending stiffness. If he infers diameter from weight alone, a model tuned on open notes could go sharp higher up the neck. He first needs to prove that his proposed measurements can separate stiffness from energy loss on simulated strings.

### Implementation

Use numerical mass, six open frequencies and one open bending decay to fit each effective core and loss tangent. Predict eight modes at frets five and twelve.

[`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`pluck_motion.py`](../../src/submediant/pluck_motion.py)

### Validation

Keep worst pitch below 0.1 cent and relative decay error under 1%. Require solid steel to miss by over one cent and zero loss by over 50%. Physical calibration remains open.

**Control** — Withhold all stopped measurements from an independent discrete string. Compare against a solid steel interpretation of the wound mass and zero bending loss.

## Separate a short wire’s support from pickup clearance

Taloneth · [`taloneth_grand_clearance`](../../tests/fixtures/acceptance/pickups/grand_clearance.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is exploring a noncontact pickup for a short electric grand string. Its second harmonic could come from the changing gap or from the support moving as the wire stretches. He needs to know which adjustment changes the sound without changing energy exchange before specifying a sensor.

### Implementation

Cross 2 and 4 mm gaps with two axial springs, compare voltage at twice the launch frequency and monitor displacement, reaction and both energies.

[`pickup_observation.py`](../../src/submediant/pickup_observation.py) · [`wire_mechanics.py`](../../src/submediant/wire_mechanics.py)

### Validation

Require over double the harmonic, over 20% peak energy difference across springs, identical traces across gaps, drift below 1e-6, refinement below 1% and linear leakage below 10%.

**Control** — Compare a linear sensor on the same displacement and double the integration resolution. Check mechanical traces across gaps at the finer resolution.

## Hear why the same reed sounds brighter through a narrower slot

Taloneth · [`taloneth_reed_bar`](../../tests/fixtures/acceptance/pickups/reed_bar.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting an electric piano whose metal reeds move inside charged pickup slots. A brighter chord could mean the player hit the keys harder or that the slots are narrower. He holds both reed motions steady and checks what reaches the common electrical connection so he can decide whether to adjust the pickup or the action.

### Implementation

Drive 200 and 350 Hz reeds at 0.12 mm through two slot widths. Sum current before the shared resistor and capacitor and measure the second harmonic relative to each fundamental.

[`pickup_observation.py`](../../src/submediant/pickup_observation.py)

### Validation

Require growth over 20% for both reeds, current and voltage errors under 1e-5 relative, missing-key error over 20% and split-node disagreement under 1e-10.

**Control** — Use finite differences of stored charge and an independent impulse convolution. Drop one key, then compare separately filtered keys with the shared result.

## Locate stereo motion in an electric keyboard

Taloneth · [`taloneth_scanner_orbit`](../../tests/fixtures/acceptance/pickups/scanner_orbit.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tracing the stereo movement of an electric keyboard. A scanner selects delayed versions of the signal before a rotating speaker changes the distance to each microphone. He wants to hear whether the electrical channels already differ so he can avoid compensating for a wiring error by changing speaker speed.

### Implementation

Apply nine phased inputs at fourteen scanner positions and measure complex pressure at opposite microphones for four frozen speaker angles.

[`pickup_observation.py`](../../src/submediant/pickup_observation.py) · [`circuit_response.py`](../../src/submediant/circuit_response.py)

### Validation

Require peak pressure error below 1e-5, both routing and motion controls above 0.1 and identical inputs within 1e-10 at each angle.

**Control** — Use captured BYOD weights and independent path distances. Duplicate the left channel, park the speaker and try identical tap inputs separately.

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

Taloneth is checking the tuning of a brass instrument whose valve sends air through a longer tube. A resonance can fall midway between two measured frequencies, making two equally strong readings look like two notes or shifting the apparent pitch. He estimates the first three peaks on both routes using neighboring readings and compares them with the pitches predicted from tube length. This helps him decide whether a small tuning discrepancy comes from the instrument or the measurement. He also checks that two independent ways of computing the pressure wave agree throughout the valve movement.

### Implementation

BoreSolver.impedance sweeps the two isolated routes with foot resistance one ninth of the tube impedance. ResonancePeaks retains each maximum once and interpolates the neighboring magnitudes with a parabola. ValveScattering supplies all 101 stationary openings on the 0.5 Hz grid. Compare each against a four-node flow balance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_valve.py`](../../src/submediant/wind_valve.py)

### Validation

Require worst error below 0.005 Hz before bias and above 0.015 Hz with bias. Require raw error above 0.24 Hz, normalized peaks above 8.9 and three or one adjacent ties within 1e−10. Beat both archived endpoint errors. Across 303 interpolated peaks require solver differences below 0.001 Hz, complex error within 1e−8 and normalized power residual within 1e−9. Require matching strict peaks at all 99 interior openings and retain both archived endpoint failures. AIR04 remains refuted.

**Control** — At 344 m/s a single route resonates at odd multiples of 86 divided by its length in metres. Shift the estimates by 0.02 Hz to check that the same limit catches a biased readout. Verify the pinned AIR04 paired and RE03 baseline reports. All 101 response hashes must agree between them. Save both live spectra before estimating peaks and reject any change to their bytes.

## Follow the missing frequency as a side cavity opens

Taloneth · [`taloneth_velum_flow`](../../tests/fixtures/acceptance/pipe/velum_flow.json) · [AIR07 — Separate duct coupling from a pitch change](../inspiration/luthier2-tract.md) · `luthier2_tract`

### Description

Taloneth wants to model how a player can change the color of a sustained drone by opening the passage between the mouth and the nasal cavity. A narrow connecting passage diverts air away from the outlet at certain frequencies. He varies the opening while keeping the incoming flow the same, then repeats the comparison with a longer outlet. This lets him check whether the change comes from the side cavity even when the drone tube stays fixed.

### Implementation

BoreSolver.outlet_flow propagates pressure and flow through two cylinders. SideCavity adds a 55 cm³ compliance, 12 mm neck and resistance of one two-hundredth of the characteristic impedance. Terminate the outlet at one third of that impedance.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across twelve cases on a quarter-hertz grid from 150.125 to 819.875 Hz require relative complex L2 errors at most 1e−9. For each geometry verify the three increasing interior minima against the archived AIR07 bins in millihertz, within 0.25 Hz of the nodal solution and closer than the disconnected prediction. This is a passive duct comparison without player anatomy.

**Control** — Solve four nodal pressures independently. Disconnect the side branch to recover the analytical plain tube and retain its minimum even at the edge of the measured band.

## Preserve a cymbal strike with shorter calculation blocks

Taloneth · [`taloneth_ride_blocks`](../../tests/fixtures/acceptance/playback/010_taloneth_ride_blocks.json) · [RE20 CORE10 CORE11 — See edits hidden by sample rounding](../inspiration/luthier2-playback-fidelity.md) · `luthier2_playback_fidelity`

### Description

Taloneth is evaluating a virtual drum kit that prepares cymbal sounds in smaller chunks to limit how much it processes at once. He needs to know whether that change damages the long, fading ring of a ride cymbal. He plays a kick drum followed by the cymbal at two strengths, with and without extra damping. He checks that the shorter chunks were used and that the entire recording, including the fading tail, matches the original exactly.

### Implementation

EquipmentStudio renders a kick and ride in fresh sessions. PlaybackSessions observes the block length inside AcousticPreparation.render when the dense plate is struck. ShortPlateConfig selects the smaller blocks.

[`luthier_compact_playback.py`](../../src/submediant/luthier_compact_playback.py) · [`equipment_studio.py`](../../src/submediant/equipment_studio.py)

### Validation

For velocities 0.45 and 0.70 crossed with damping 0 and 4 per second, require 2048 then 1024 frames per block, distinct render IDs and exactly equal nonzero PCM. This checks the CORE10 kit signal only. The separate plate timing story observes both block sizes.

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

**Control** — Before the moving hand arrives, only the prepared alternate may strike. Compare every gap with a constant 2880-frame occupancy. Check the earliest return by counting frames until squared travel covers the offset.

## Release a hand or foot exactly on time

Taloneth · [`taloneth_drum_release`](../../tests/fixtures/acceptance/player/taloneth_drum_release.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth wants to catch impossible transitions in a drum part before handing it to a player. A hand gripping a crash cymbal to stop its ring cannot strike the snare, and a foot holding the hi-hat shut cannot play the bass drum. He checks when the snare hit becomes possible and whether a latch that holds the hi-hat closed frees the foot in time.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Reject the snare at frame 2399 and accept it at 2400. At frame 960 the left foot can play the kick only after the clutch transfer. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — The stroke one frame before release must fail even when a stroke at release succeeds. Also check the first eligible free limb in declared order at each hit.

## Leave enough lift for the last accent

Taloneth · [`taloneth_plan_accent`](../../tests/fixtures/acceptance/player/taloneth_plan_accent.json) · [MOVE03 — Prepare for an accent](../inspiration/luthier2-sticking.md) · `luthier2_sticking`

### Description

Taloneth is checking an eight-hit drum fill that ends with a strong accent. If a drummer uses the same hand too recently, that hand has little time to lift the stick for the louder final note. Choosing a hand that works for the next hit alone can leave the accent underprepared. He keeps the first hand fixed, varies the tempo and allows later hits to change hands. He wants to preserve the preferred pattern whenever it leaves enough room for the accent and to flag passages where neither hand can meet every demand.

### Implementation

StickPreparation.plan keeps one best prefix for each pair of last hand contacts. LiftLimits allows 40 ms of recovery and a symmetric ascent and descent at 2 mm/ms up to 150 mm. Require 30 mm for ordinary hits and 130 mm for the last one.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Match all 18 optimal paths across three patterns and six gaps. Reduce total misses from six to three without increasing any individual count. Gain 500 mm of final preparation summed over all phrases. These synthetic strokes exclude horizontal travel, pedal work and rebound.

**Control** — Enumerate 128 choices of left and right hands per phrase. Minimize misses, maximize final height, minimize deviations from the preferred pattern and break ties alphabetically. Compare with choosing the preferred hand whenever it meets the next demand.

## Reserve the right hand for the ride

Taloneth · [`taloneth_prepared_hand`](../../tests/fixtures/acceptance/player/taloneth_prepared_hand.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth is evaluating how a drum planner chooses which hand plays a note. A snare hit looks easy with either hand, but only the right hand can reach the ride cymbal that follows. He tries both assignments and checks that saving the right hand makes the passage possible. He also checks that the planner distinguishes a tom beyond reach from a kit whose distances are unknown.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

The left hand must play the snare. Forcing the right hand blocks the ride. An unreachable hand must fail while missing reach information must yield an unknown result. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — A forced assignment blocks the ride. Compare it with the free assignment and the unknown layout. Also check the first eligible free limb in declared order at each hit. Right-first allocation loses the unpinned snare and ride sequence.

## Identify a part that needs a second drummer

Taloneth · [`taloneth_simultaneous_hits`](../../tests/fixtures/acceptance/player/taloneth_simultaneous_hits.json) · [MOVE01 — Assign four limbs to simultaneous hits](../inspiration/luthier2-limb.md) · `luthier2_limb`

### Description

Taloneth is checking whether a drum arrangement needs a second player. One drummer can strike the snare and ride cymbal while using both feet for the bass drum and hi-hat. He adds a floor tom hit at that same instant and checks that the planner flags the extra demand on the hands. He then assigns the tom to a second drummer to see whether the conflict clears.

### Implementation

MusicalPart orders the events and RockDrumKitDefinition validates the phrase. The injected LimbPlanner in submediant.player_reach assigns the prepared limbs.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Expect both hand orders for four contacts, a conflict at the fifth and both orders again with the additional player. Compare all paths and first conflicts with the frozen MOVE01 exhaustive results. Preserve every input across block widths 1, 127, 512 and 4096.

**Control** — Exhaust available limbs, then add a player and require both hand orders again. Also check the first eligible free limb in declared order at each hit.

## Find the earliest return of a drumstick

Taloneth · [`taloneth_stick_travel`](../../tests/fixtures/acceptance/player/taloneth_stick_travel.json) · [MOVE02 — Allow time to reach the next drum](../inspiration/luthier2-reach.md) · `luthier2_reach`

### Description

Taloneth is evaluating whether a fast drum pattern stays playable when the floor tom moves farther from the snare. A stick needs time to recover even for a repeated hit, and reaching another drum takes longer. He checks both hands on mirrored kits, comparing a snare repeat with four tom positions. For each distance he tests the earliest allowed second hit and one instant before it.

### Implementation

LimbPlanner uses the injected StraightReach policy from submediant.player_reach with 480 recovery frames and 3000 mm/s straight travel at 24 kHz.

[`player_reach.py`](../../src/submediant/player_reach.py)

### Validation

Require minimum gaps of 480, 1680, 2880, 4080 and 1866 frames for the repeat, near, control, far and diagonal layouts. A premature second strike must fail. Use the frozen MOVE02 hand pairs for both mirrored layouts across widths 1, 127 and 4096. Preserve authored inputs. This tests scheduling arithmetic only.

**Control** — Check mirrored routes against the frozen travel times, including the frame immediately before arrival. Compare every gap with a constant 2880-frame occupancy. Check the earliest return by counting frames until squared travel covers the offset.

## Distinguish a hammer-on or pull-off from a slide

Taloneth · [`taloneth_finger_work`](../../tests/fixtures/acceptance/pluck/finger_work.json) · [MOVE16 XS05 — Join notes without repicking](../inspiration/luthier2-legato.md) · `luthier2_legato`

### Description

Taloneth is joining two guitar notes without picking again. A player can slide a finger, bend the string, strike a higher fret with another finger or lift a finger to sound a lower note. These actions can reach the same pitch but add different amounts of energy. He compares each action and moves a light mute to see whether the model preserves those differences as the second note rings.

### Implementation

Use Cedar pitch knots and FretMotion for slides and bends. FingerMotion starts four modes at the final fret with 100 µJ. A hammer adds 60 µN s at 40% of speaking length and a pull adds 0.15 mm triangular displacement there. Apply 0.08 N s/m point drag at one eighth or one quarter, or leave the string free. Advance 480 frames at 24 kHz by fourth-order Runge–Kutta.

[`pluck_motion.py`](../../src/submediant/pluck_motion.py) · [`cedar_native.py`](../../src/submediant/cedar_native.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`performance_model.py`](../../src/submediant/performance_model.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

For 18 post-transition snapshots reduce 18 event errors to zero and reduce summed energy error. Require launch and final energy within 1 nJ and travel within 1e-10 m. Only slides cross five frets. Both mutes must reduce energy and differ by over 0.1 µJ in every group. The model omits natural decay and any new pick.

**Control** — Use a linked slide as the old substitute for each finger action and a constant 100 µJ energy control. Compare against independent fret counts, triangle quadrature and matrix exponential propagation.

## Keep a linked slide from triggering duplicate fret contacts

Taloneth · [`taloneth_fret_travel`](../../tests/fixtures/acceptance/pluck/fret_travel.json) · [P30a/b — Hear each crossed fret once](../inspiration/luthier2-slide.md) · `luthier2_slide`

### Description

Taloneth is editing a virtual guitar slide into five shorter connected notes. The hand still moves over the same frets, so splitting the score should neither add extra contacts nor skip any. He checks the contact times and the damping history against the original single slide, then tries reaching the same pitch by bending the string sideways without moving along the frets.

### Implementation

ExpressiveCedarBank supplies pitch knots after a 480-frame lead at 24 kHz on string one. FretMotion follows MIDI 45 to 50 and back over 750 frames. Each half-semitone crossing during a slide starts a 34-frame pulse smoothed over 2 ms. Compare a single link and five links with a pitch bend over the same range. GuitarPhys inspired distinguishing physical movement from pitch change.

[`pluck_motion.py`](../../src/submediant/pluck_motion.py) · [`cedar_native.py`](../../src/submediant/cedar_native.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`performance_model.py`](../../src/submediant/performance_model.py)

### Validation

Require contacts at 75, 225, 375, 525 and 675 frames. Match command and accumulated damping exactly across both slide descriptions and block sizes 127, 150 and 750. These controls cover monotonic motion only.

**Control** — Require the independently counted contact frames in both directions. A matched bend must produce neither crossings nor attenuation even though it passes every pitch threshold.

## Check how a bent pick affects the next string of a chord

Taloneth · [`taloneth_pick_memory`](../../tests/fixtures/acceptance/pluck/pick_memory.json) · [MOVE13 MOVE14 — Separate pick position from pick recovery](../inspiration/luthier2-strum.md) · `luthier2_strum`

### Description

Taloneth is checking why the second string in a fast strum can receive a weaker push even when its note and timing stay the same. A flexible pick may still be bent from the first string. He increases tension on that first string alone and compares the next push with a fully recovered pick. He repeats the gesture in both directions and with omitted strings to decide whether the model needs to carry the bend through the chord.

### Implementation

StrummedChord expands six or four strings over 360 frames at 24 kHz in both directions. Repeat with course two an octave higher. At unchanged score times raise the first encountered tension by half. PickMotion solves for first touch and integrates the force analytically over a 1 ms window at 1 m/s, one fifth along the string. Pajupilli motivated the compliant pick, here 300 N/m with 0.9 N s/m drag.

[`pluck_motion.py`](../../src/submediant/pluck_motion.py) · [`performance_model.py`](../../src/submediant/performance_model.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Across all eight pairs match every retained impulse and the first reset impulse within 1e-10 N s. Require a reduction above 1e-8 N s in the second impulse of every pair. The prescribed release excludes tip inertia and feedback from ringing strings.

**Control** — Compare with adaptive DOP853 integration of the unilateral contact, retaining or resetting bend. Check physical string order and score times independently of pitch. The second impulse must be insensitive to the perturbation when reset.

## Move a guitar pick between notes while keeping the work constant

Taloneth · [`taloneth_pick_path`](../../tests/fixtures/acceptance/pluck/pick_path.json) · [MOVE13 MOVE14 — Separate pick position from pick recovery](../inspiration/luthier2-strum.md) · `luthier2_strum`

### Description

Taloneth is planning a guitar line where the player picks closer to the bridge as the fretting hand moves up the neck. He wants particular overtones to disappear at each note. A stronger pluck could obscure the effect of moving the hand. He holds the energy of each pluck constant and checks whether following the chosen points along the string suppresses the intended overtones more reliably than either fixed picking rule.

### Implementation

PickMotion samples the distance from the saddle on the first 648 mm course at frets 0, 5, 12 and 24. Place the pick at one eighth, sixth, fifth and quarter of the respective speaking lengths. Invert the pickup response of GuitarPhysicsCompiler and normalize the first eight signed displacements to 100 µJ of elastic energy.

[`pluck_motion.py`](../../src/submediant/pluck_motion.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

Require quadrature refinement below 1e-12 at unit height, summed absolute displacement error and nominated null magnitude at most 1e-10 m per attack, energy within 1e-12 J and lower total error than both controls. Equal work applies only to the eight retained modes at rest.

**Control** — Compare with independent 32 and 64 point Gauss integration on each side of a triangular displacement. Repeat with a constant 81 mm distance and a constant fraction of one eighth.

## Measure how a crossing finger damps the upper overtones

Taloneth · [`taloneth_slide_loss`](../../tests/fixtures/acceptance/pluck/slide_loss.json) · [P30a/b — Hear each crossed fret once](../inspiration/luthier2-slide.md) · `luthier2_slide`

### Description

Taloneth is shaping the tone of a sliding guitar note. A finger passing over a fret can briefly damp the string, and the two directions in which it vibrates may lose different amounts of energy. He measures each crossing to find out whether this can soften the upper overtones while keeping the fundamental nearly unchanged.

### Implementation

ExpressiveCedarBank supplies pitch knots after a 480-frame lead at 24 kHz on string one. FretMotion follows MIDI 45 to 50 and back over 750 frames. Each half-semitone crossing during a slide starts a 34-frame pulse smoothed over 2 ms. Following an idea from GuitarPhys, apply decay of 40 and 16 per second at the twelfth partial, scaled by squared harmonic number. Probe the sum of squared velocity envelopes at partials 8, 12 and 16.

[`pluck_motion.py`](../../src/submediant/pluck_motion.py) · [`cedar_native.py`](../../src/submediant/cedar_native.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`performance_model.py`](../../src/submediant/performance_model.py)

### Validation

Across 20 windows require at least 0.05 dB extra upper loss on both axes and at least 0.05 dB more on the first. Keep fundamental change below 0.01 dB. These are pickup-weighted envelopes with no handling noise.

**Control** — Subtract the native Cedar attenuation between one frame before each crossing and 60 frames after it. Both axes start with identical envelopes. Require a positive falling command between pulse end and the second probe.

## Check the initial pitch rise of a harder pluck

Taloneth · [`taloneth_string_stretch`](../../tests/fixtures/acceptance/pluck/string_stretch.json) · [MOVE16 XS05 — Join notes without repicking](../inspiration/luthier2-legato.md) · `luthier2_legato`

### Description

Taloneth is checking why a string might start slightly sharp after a strong pluck. Moving the string farther from its resting line stretches it and can increase tension even when the fret stays fixed. He doubles the initial displacement at two frets and measures whether accounting for that stretch predicts the change in pitch better than holding tension fixed.

### Implementation

FingerMotion uses leading sinusoidal strain and retains the bending stiffness of the first StringCourse. Compare 0.1 mm and 0.2 mm amplitudes at frets 5 and 10. Pajupilli motivated estimating extra tension from geometric stretching.

[`pluck_motion.py`](../../src/submediant/pluck_motion.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require positive shifts within 1e-5 cent of quadrature, lower total error than fixed tension and both ratios within 0.01 of four. This is an instantaneous estimate and does not measure decay or perceived pitch.

**Control** — Numerically integrate sinusoidal arc length and apply core area and Young’s modulus to estimate the frequency change independently. Fixed tension predicts zero cents.

## Remove loudness and delay clues from a hammer comparison

Taloneth · [`taloneth_hammer_pair`](../../tests/fixtures/acceptance/portenergy/hammer_pair.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is preparing a listening test of two ways to filter the force from a piano hammer. He wants to know whether the filtering changes what someone hears when the string rings. If one example starts later or plays louder, a listener could identify it without hearing the change he wants to study. He checks both delays and matches the levels of the complete responses while keeping the waveform differences intact. This tells him whether the examples are ready for blinded listening.

### Implementation

HammerContact and EquirippleContact drive the same mode. ListeningPair scales them to equal root mean square level and common headroom.

[`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`luthier_contact.py`](../../src/submediant/luthier_contact.py) · [`luthier_decimation.py`](../../src/submediant/luthier_decimation.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Require 2400 frames per clip at 24 kHz, peak 0.5, distinct signals, delay error under 1e-8 frame and level mismatch under 0.001 dB. No human response is inferred.

**Control** — A silent, identical or truncated pair cannot support this comparison.

## Count energy flowing in both directions

Taloneth · [`taloneth_returned_work`](../../tests/fixtures/acceptance/portenergy/returned_work.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is preparing to measure how a drummer excites a rim and shell. A surface can push back against the hand after the initial impact. If he adds up only the final energy change, a strike that gives back everything can look like no contact at all. He checks synchronized force and speed traces whose positive and negative areas he knows. Counting each direction separately tells him whether his meter will preserve a real exchange before he uses it on player data.

### Implementation

PortWork splits each linear power interval at zero and integrates the two signs per contact.

[`drum_drive.py`](../../src/submediant/drum_drive.py)

### Validation

Require error below 1e-12 J in each direction and net at 1 and 2 kHz. Synthetic controls only.

**Control** — A net-only observer misses at least half a millijoule of delivered work on each channel.

## Check that export preserves the whole note

Taloneth · [`taloneth_session_partition`](../../tests/fixtures/acceptance/portenergy/session_partition.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a saved instrument to sound the same in the studio and in a long export processed a little at a time. A resonator can lose its ringing tail if processing restarts at each block, or a previous take can leak into the next. He renders a short gesture, repeats it with two different block sizes and opens a fresh session for the original. He checks the complete output and the block sizes actually used so he can trust the export path for each tested instrument.

### Implementation

Create fresh EquipmentStudio sessions. Inject the block options and observe the spooling executor. Compare signed 16-bit audio through the final frame.

[`equipment_studio.py`](../../src/submediant/equipment_studio.py) · [`audio_component.py`](../../src/submediant/audio_component.py)

### Validation

Require nonzero default audio, both observed capacities in order and no changed renders among the two exports and fresh replay for each of eight paths.

**Control** — An executor ignoring the requested block capacity must fail even if the samples match.

## Preserve pitch and timing while high and low strings ring together

Taloneth · [`taloneth_held_bridge`](../../tests/fixtures/acceptance/ports/held_bridge.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is checking a virtual soundboard that carries low and high notes at the same time. Updating the motion just once per audio sample can make the high note go flat even when the bass sounds steady. He applies the same short pushes to three strings and compares how their vibrations line up as they fade. He wants to know if smaller internal time steps keep the high note in tune without adding energy or changing the sound when the computer divides the performance into different chunks.

### Implementation

Advance one 13-mode body at 24 kHz with MidpointBridge, four HeldMidpoint subdivisions and the exact BridgeSolver transition. Hold forces through each frame. Measure pitch from transition poles and driven peaks, phase from signed velocity, and work from force times displacement.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`string_response.py`](../../src/submediant/string_response.py) · [`modal_ports.py`](../../src/submediant/modal_ports.py)

### Validation

Require exact drift below 1e−6 Hz and one-step drift above 1 Hz. Four substeps must reduce maximum pole and phase errors at least fourfold. Bound unexplained gain and baseline work differences by 1e−10 J. Preserve positive injected work and a smaller peak shift on the 0.25 Hz scan. This is a numerical control on held forces.

**Control** — Compare the exact transition with independent continuous generator eigenvalues. Retain the original one-step and exact work totals. Run the same 768-frame history in blocks of one and 37 with exact state equality.

## Check which soundboard vibrations reach a distant listener

Taloneth · [`taloneth_panel_pressure`](../../tests/fixtures/acceptance/ports/panel_pressure.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is simplifying a piano model so players can hear edits sooner. A string sensor tells him how the bridge moves, but a listener hears the pressure radiated by the whole board. Two halves of the board moving in opposite directions can cancel for a listener centered above the piano. Moving to the side changes their arrival times and can reveal that same vibration. Before dropping a vibration from the model, Taloneth checks whether his virtual microphone preserves this directional difference and the delay to the listener.

### Implementation

Use the injected BaffledPanelReceiver on a flat six-mode soundboard. Calculate the complex pressure at three frequencies and three directions for each mode moving with unit velocity. Repeat at two distances.

[`modal_ports.py`](../../src/submediant/modal_ports.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`piano_panel_radiation.py`](../../src/submediant/piano_panel_radiation.py)

### Validation

At each distance require all 54 complex coefficients, relative error below 1e-10 per direction and second-mode response below 1e-12 Pa on axis and above 0.001 Pa off axis at 1 m/s. This is a numerical far-field check for a baffled plate.

**Control** — Integrate each sine shape over the board with independent two-dimensional Gauss quadrature and propagation phase. A substituted receiver that always faces the board on axis must fail.

## Distinguish a wider strike from a change to the instrument

Taloneth · [`taloneth_plate_footprint`](../../tests/fixtures/acceptance/ports/plate_footprint.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a virtual metal plate for a percussionist. A broad mallet can make the plate sound darker because it pushes on neighboring regions that would otherwise vibrate in opposite directions. He wants a player to be able to change that color without retuning the instrument. He moves two widths of contact across the same plate and checks which vibrations the same total force excites and how sensitive they are to a small shift of the strike.

### Implementation

PlateContact distributes one newton across circular cosine patches of diameter 45 and 115 mm on a 400 by 300 mm plate. Project onto three fixed sine patterns and differentiate the normalized force with respect to horizontal position.

[`modal_ports.py`](../../src/submediant/modal_ports.py)

### Validation

Require projection errors within 1e−11 N and total force errors within 1e−12 N. Bound derivative and difference-step errors by 1e−5 N/m. The wide strike must retain at most 80% of the absolute (8,6) response at both centers. This test isolates excitation and leaves geometric nonlinearities disabled.

**Control** — Use jaxdiffmodal contact weights with centered differences at 1 and 0.5 µm at both centers including an unseen position. A position-independent derivative must miss by over 1 N/m on each contact.

## Decide which bridge details to keep when simplifying a keyboard

Taloneth · [`taloneth_register_supports`](../../tests/fixtures/acceptance/ports/register_supports.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a virtual keyboard in which striking two strings can set a third ringing through the wooden bridge. A faster preview might use fewer places where the bridge touches the board, or keep fewer patterns of board vibration. A quiet high string could lose nearly all of its response without much change in the overall chord. He drives the same pairs at three pitch ranges and listens through a simulated sensor on the third string, checking both directions of motion to decide which simplification risks losing that interaction.

### Implementation

BridgeAssembler crosses 64 and nine linear pins with all 13 modes and a ten-mode BridgeSolver preview. Apply simultaneous unit forces a quarter cycle apart at ports 0 and 3 and compare the complex response at 4 and 5. Separately test nine MomentBridge pins in the full basis.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`luthier_sparse_bridge.py`](../../src/submediant/luthier_sparse_bridge.py)

### Validation

Require relative agreement within 1e−6 on each dense norm and absolute agreement within 1e−6 on each frozen relative error. Keep cubic relative L2 error within 2% in every register. Preserve the refutation of greater loss from pruning by requiring both pruning minus thinning differences below zero. Performance is a separate host benchmark. Lower traced allocation did not guarantee faster assembly.

**Control** — Keep the original full dense response norm and the error of nine linear pins. Recompute both for each register. Compare the effect of changing only pin count with the effect of changing only the retained basis, both before and after the other reduction.

## Keep the loss per second steady when a sound path grows longer

Taloneth · [`taloneth_wave_decay`](../../tests/fixtures/acceptance/ports/wave_decay.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning the fading echoes around a simulated instrument. If the model removes the same amount of energy at each reflection, longer paths can keep ringing simply because they meet the wall less often. He needs to separate the effect of travel time from the way the returning waves mix. He sends one pulse down two paths, lengthens both and changes the mixing angle, then compares the remaining energy at equal times before choosing a loss model.

### Implementation

DelayLattice compares a lossless impulse and a 60 dB/s decay at 24 kHz. Use delays of 17 and 23 samples, then 31 and 43. Rotate by zero and 0.61 radians. Track total stored wave energy over 1200 frames.

[`modal_ports.py`](../../src/submediant/modal_ports.py)

### Validation

Require absolute normalized wave and energy errors within 1e−10 and reference decay-rate error within 1e−6 dB/s. These are passive network measurements, independent of room geometry.

**Control** — Close four pairs of pinned flamo impulse matrices in a separate recurrence. Compare the active returns above 1e−5 lossless amplitude with the theoretical decay. Using the same 17-sample loss on longer paths must miss by over 1 dB/s.

## Predict a missing dip in a bore spectrum

Taloneth · [`taloneth_hidden_notch`](../../tests/fixtures/acceptance/pressure/hidden_notch.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is fitting a virtual horn from a frequency sweep. Two resonances close together can look like one peak, yet cancel between them. A missed cancellation would give a player the wrong resistance at that pitch. He hides the middle of the sweep to see whether the fitted model predicts the dip.

### Implementation

Fit two stable pole pairs to noiseless complex samples from 350 through 475 Hz with the central third between the modes removed. Use the known order alone.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`reference_outlet.py`](../../src/submediant/reference_outlet.py)

### Validation

Recover four pairs within 1e-4 rad/s and residues within 1e-5. Each held component must miss by less than 1e-6 of peak and locate both minima exactly. The single pair must miss by more than 1%.

**Control** — Compare with exact poles, derivative residues and the pinned known-pole estimates. Repeat the fit with one pair.

## Distinguish instability from the first audible rise

Taloneth · [`taloneth_lip_growth`](../../tests/fixtures/acceptance/pressure/lip_growth.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is choosing how much breath a player must supply to start a simulated brass note. An initially tiny vibration takes time to grow. If he treats a later recording threshold as the point where vibration first becomes self sustaining, a slow breath and a fast breath could produce incompatible instrument settings. He measures growth and the later pressure crossing separately.

### Implementation

Continue the equilibrium and saturated cycle of a reduced lip model. Check 24 kHz perturbations at offsets of −100, 100 and 200 Pa and integrate each positive cycle for one period. Ramp from −100 to 500 Pa relative to onset and record the first absolute 0.01 Pa crossing.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

Require correct growth signs, growth errors below 0.02/s, cycle closure below 1e-5, frequency above 200 Hz, all four delays above 10 ms and earlier crossings with larger seeds.

**Control** — Compare with characteristic roots and the existing outward lip simulation. Vary ramp duration and initial vibration independently. Saturation is synthetic.

## Separate lip timing from aperture strength

Taloneth · [`taloneth_lip_phase`](../../tests/fixtures/acceptance/pressure/lip_phase.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to understand why a virtual trumpet starts too easily after a mouthpiece change. Lip motion can open the air passage at different moments in the pressure cycle. He keeps the opening amplitude fixed while changing its timing so he can distinguish a timing effect from a stronger drive.

### Implementation

Force a 160 Hz lip at 200 Hz for 200 ms at 48 kHz. Project the final 50 ms and follow the leading eigenvalue across supply pressure at each cup volume.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

Require complex relative and phase errors below 1e-5, onset within 0.1 Pa and 0.01 Hz and a shift above 20 Pa at each cup.

**Control** — Compare a displacement opening with a displacement and velocity mixture without swept flow. Use the exact phasor and imaginary-axis polynomial as controls.

## Check where the microphone array measures impedance

Taloneth · [`taloneth_probe_plane`](../../tests/fixtures/acceptance/pressure/probe_plane.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing horn responses measured through a short adapter. Even a small length of extra tubing changes the resistance a player feels at the mouthpiece. Before adjusting the virtual horn to match the data, he needs to know whether the microphones can distinguish pressure from flow at the intended plane.

### Implementation

Calibrate three synthetic channels with four exact states. Recover a closed cylinder at 21 frequencies with and without an extension and deterministic noise. Propagate the channel error through the inverse and the pressure to flow ratio.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`reference_outlet.py`](../../src/submediant/reference_outlet.py)

### Validation

Require all 42 exact ratios within 1e-11 relative to their scale, noisy errors within the bound, two rejections and a normalized shift above 0.1.

**Control** — Repeat calibration with identical states and proportional microphones. Compare against the analytic tube using characteristic impedance at exact pressure nulls.

## Check the probe before assigning losses to an instrument

Taloneth · [`taloneth_probe_loads`](../../tests/fixtures/acceptance/probeloads/probe_loads.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to learn how much energy a narrow connector takes out of an oboe's vibrating air column. His probe listens with two microphones. Differences between those microphones can make an unchanged bore look more or less resistant to airflow. Before trusting an instrument test he simulates the microphone readings for three known loads, uses them to calibrate the probe, and checks a fourth load he kept aside. He then adds the same resistance to two different tube shapes and deliberately changes one microphone's gain. If the calibration recovers both additions and detects the gain change, he can distinguish a working calculation from a measurement that needs repeating.

### Implementation

ProbeCalibration inverts a three-standard pressure ratio at each frequency. ExponentialBore supplies two independent test impedances. Apply each calibration to a check standard and both series resistance states.

[`bore_geometry.py`](../../src/submediant/bore_geometry.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At each area slope check 15 readings over five frequencies. Require maximum absolute complex impedance and increment errors below 1e-9 characteristic impedances, a positive improvement and zero missed gain changes. No measured oboe data enter these synthetic controls.

**Control** — Compare the worst error with single-load scaling. A 1% gain drift must fail the independent check at a tolerance of 1e-6 characteristic impedances. A substituted calibration that doubles all reference loads must fail.

## Recognize previously tested marimba and xylophone notes

Fangore · [`fangore_bar_exposure`](../../tests/fixtures/acceptance/provenance/fangore_bar_exposure.json) · [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`

### Description

Fangore is choosing notes for a fair evaluation of virtual percussion bars. A pitch that was once kept aside for testing can later have been used to tune a different model. He follows each group of notes through both marimba studies and checks why a xylophone trial changed its test range. He wants to avoid claiming a fresh prediction or reporting a score for a trial that stopped before scoring.

### Implementation

ReferenceLedger checks both marimba protocols against the same two source files and checks disjoint groups within each study. Compare the two xylophone test groups while holding mallets, development pitches and candidates fixed.

[`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require six former test pitches in training and six in prediction. Preserve the inconclusive first xylophone test with twelve pitches and seven different replacement pitches. Partition evidence cannot recover the missing second freeze or establish fresh acoustic scores.

**Control** — Trace every former marimba test pitch by parity in the later study. Keep the rosewood pitch 92 quality failure separate from the replacement xylophone range.

## Correct a violin citation without changing its dimensions

Fangore · [`fangore_catalogue_locator`](../../tests/fixtures/acceptance/provenance/fangore_catalogue_locator.json) · [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`

### Description

Fangore is checking the measurements used to design a virtual violin. An incorrect page number makes it hard to verify the source, and measuring along a curved back gives a different distance from measuring the front or a straight projection. He follows the corrected citation and compares the front and back lengths with the original catalogue so a page correction cannot accidentally change the model’s dimensions.

### Implementation

ReferenceLedger verifies the catalogue and its correction, then applies the matching page change to a copy of the Kreisler record. Count the reported measurement conventions across the full catalogue.

[`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require PDF page 5, printed page 43, back 358 mm and belly 357 mm over the arch. Of seven records, two specify back over arch and five leave the path unspecified. None establishes a projected plate length.

**Control** — The original PDF locator must remain 4 in the source. The correction must refer to the same record and source and change only the page.

## Distinguish a changed piano build from an exact recovery

Fangore · [`fangore_compare_builds`](../../tests/fixtures/acceptance/provenance/fangore_compare_builds.json) · [REF13 and REF15 — Establish the identity of a reference](../inspiration/luthier2-archive.md) · `luthier2_reference_audit`

### Description

Fangore needs to reuse a piano recording that calibrated a virtual instrument. Rebuilding the same program can produce slightly different numbers in the table that defines its strings. He compares the fingerprints of recordings from two builds and checks the tables generated with different numbers of processing threads. He needs to know which recording belongs with the original measurements before evaluating a new sound.

### Implementation

ReferenceLedger checks both recapture reports against the original and compares the published generated-table fingerprints. With SUBMEDIANT_REFERENCE_ROOT set, verify the four table files, first build table, both capture sets and piano output rebuilt with two threads.

[`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require three then four identical captures, only piano changed initially, four distinct tables and the two-thread table matching the retained digest. Portable replay checks the published records. Thread count alone cannot establish identity on another system.

**Control** — Keep the first piano rebuild as a different capture. Compare the other three sources against the same register and require every source to match after restoring the table.

## Keep drum strikes paired across microphones

Fangore · [`fangore_drum_pairs`](../../tests/fixtures/acceptance/provenance/fangore_drum_pairs.json) · [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`

### Description

Fangore wants to know whether a change to a virtual drum kit still sounded closer to its targets on strikes left out of tuning. The overhead microphone heard the same cymbal strikes as the closer microphone, so counting both as new performances would exaggerate the evidence. He checks the strike numbers, recording positions and saved model choices before comparing the errors in each microphone and drum separately.

### Implementation

ReferenceLedger checks distinct Virtuosity paths, destinations and blob IDs. Compare the frozen crash and ride selections with the test report, retaining repeats 1–3 for development and repeat 4 at both microphones. Verify the even center tom layers 2 through 14 against the original split.

[`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require 158 unique entries and six score pairs matching within 1e-12 dB. Each improvement must be positive. Scores come from the archived measurements without redecoding or fitting.

**Control** — Compare the fixed and selected mean absolute errors in the six archived rows. Keep the small overhead ride improvement visible.

## Recheck a cello tone choice on later notes

Fangore · [`fangore_score_windows`](../../tests/fixtures/acceptance/provenance/fangore_score_windows.json) · [REF12 — Qualify an older comparison](../inspiration/luthier2-legacy-evidence.md) · `luthier2_legacy_evidence`

### Description

Fangore is deciding whether a brighter cello setting still explains the tone of a recorded soloist. A setting selected on the first passage might only suit those notes, and a newer sound engine could change the comparison. He measures the strength of the fundamental and eleven overtones on isolated simulated notes at both settings and compares them with saved measurements from early and later passages. He checks that the same choice wins on both before reusing it.

### Implementation

ReferenceLedger verifies the study files and distinct seeds. The original flat-amplitude cello probe renders colors 0 and 7. Average absolute harmonic differences equally over 31 windows of 2,048 frames per passage, using seed 337 at 0–32 s and 991–993 at 70–102 s.

[`reference_provenance.py`](../../src/submediant/reference_provenance.py) · [`bowed_dsp.py`](../../src/submediant/bowed_dsp.py) · [`bowed_performance.py`](../../src/submediant/bowed_performance.py) · [`bowed_equipment.py`](../../src/submediant/bowed_equipment.py)

### Validation

Require 62 windows, 248 comparisons and at most 1e-6 dB absolute error in every mean. Require positive error reduction in both passages. These are stored features from one recording, with no fresh decoding or independent performer.

**Control** — Compare all four means with Fopseh’s archived CC0 recording study. Retain the original time split and every seed, including repeats of the same pitch.

## Trace four calibration sounds to their original files

Fangore · [`fangore_source_inventory`](../../tests/fixtures/acceptance/provenance/fangore_source_inventory.json) · [REF13 and REF15 — Establish the identity of a reference](../inspiration/luthier2-archive.md) · `luthier2_reference_audit`

### Description

Fangore is deciding whether older piano, plucked string, bowed string and turntable comparisons can serve as starting points for new tests. The sounds were converted to a common sample rate before measurement. If a file was replaced or a different channel was used, a change in the result could come from preparation alone. He checks each original and converted file against the published fingerprints and tests how the conversion treats a pair of pulses.

### Implementation

ReferenceLedger checks the published register against the pinned inventory and archive report. CapturePreparation resamples a signed pulse pair from 48 to 24 kHz. With SUBMEDIANT_REFERENCE_ROOT set, read the original ZIP only after verifying its digest, follow all report and render links, and repeat the conversion on the first second of each source using the left channel for stereo.

[`reference_provenance.py`](../../src/submediant/reference_provenance.py)

### Validation

Require 30 members, four registered pairs, 96,000 reported frames and exact pulse PCM. Private replay must verify every payload and match every prepared sample exactly. Portable replay verifies the inventory and conversion control only.

**Control** — The published report digest and register are independent of the reader. Two separated pulses of opposite signs must map to frames 16 and 48 with signed values 24575 and −12288. Any replacement in an explicitly supplied archive must fail.

## Separate the instrument opening from the microphone

Taloneth · [`taloneth_bell_response`](../../tests/fixtures/acceptance/radiation/bell_response.json) · [WIND08 P58a P62a P75a — Separate a bell load from microphone placement](../inspiration/luthier2-bell-load.md) · `luthier2_bell_load`

### Description

Taloneth is trying to explain a change in the sound of a virtual wind instrument. A new bell can send a different wave back to the player. A more distant microphone or a filter can change the recorded sound without changing what the player feels. He compares three pipe endings, then keeps one ending fixed while moving the microphone and applying a resonant filter. He needs to know which adjustments belong on the instrument and which belong in the recording chain.

### Implementation

PipeBoundary supplies an ideal release, an unflanged reflection with a 0.6133-radius end correction and a baffled piston. WindRadiation.observe uses BoreSolver to find the inlet response of a 430 mm cylinder of radius 8 mm. Drive 96 bins from 22.5 to 497.5 Hz with a unit forward wave. Invert the reflected spectrum at 24 kHz over 9600 frames. Move the baffled receiver from 1 to 2 m and separately apply a 252.5 Hz filter with quality factor 4.

[`wind_radiation.py`](../../src/submediant/wind_radiation.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require both scaled load errors within 0.01 and lower than the fixed control except for the ideal reactive null, judged within 1e−9 under RE10. Check direct inversion within 1e−9, ideal inlet within 1e−10 relative and reflection magnitude at most 1 + 1e−12. Require three distinct inlets and every relative pulse change above 0.001. Match pressure and propagation within 1e−10 relative, at least 6 dB of filter contrast and unchanged inlet samples. This is an isolated linear probe.

**Control** — The pinned WIND08 paired report preserves the original strict reduction relative to constant resistance. Check compact limits independently by removing the round trip. Recover terminal flow from the inlet by the inverse pressure and flow transfer. A receiver that changes the inlet fails even when the recorded spectrum is correct.

## Check that two openings cannot create energy

Taloneth · [`taloneth_coupled_openings`](../../tests/fixtures/acceptance/radiation/coupled_openings.json) · [WIND08 P58a P62a P75a — Separate a bell load from microphone placement](../inspiration/luthier2-bell-load.md) · `luthier2_bell_load`

### Description

Taloneth wants to model two wind instrument openings that radiate into the same space. Air moved by one opening can push back on the other. Testing them separately could miss an impossible gain in energy when they move in opposite directions. He checks whether the openings respond equally to each other and whether the pair stays passive, then increases the number of directions and frequencies sampled to check that the calculation settles.

### Implementation

WindRadiation.mutual integrates the real coupling over directions. WindRadiation.reciprocal_passive checks complex symmetry and the minimum eigenvalue of the power matrix at 257 products of wavenumber and separation from 1 to 4. Separate the openings by 50 radii.

[`wind_radiation.py`](../../src/submediant/wind_radiation.py)

### Validation

Require all 257 pairs to pass within 1e−12. Maximum absolute coupling errors must decrease at every refinement and finish below 1e−7 at eight directions and 0.005 at 32 frequency intervals. This assumes two compact baffled openings.

**Control** — Compare with the exact half-space point-source expression. All three unit-diagonal fixtures pass separate tests. Only the symmetric 0.4i coupling may pass the joint test. Reject real coupling 1.2 and unequal 0.4i and 0.1i couplings.

## Account for energy returning through a partly open valve

Taloneth · [`taloneth_slide_power`](../../tests/fixtures/acceptance/radiation/slide_power.json) · [AIR04 — Follow a valve through a transition](../inspiration/luthier2-valve.md) · `luthier2_valve`

### Description

Taloneth is testing a virtual brass instrument while the player presses a valve. The air column can split between the ordinary tube and a longer slide. Waves coming back from the two branches may cancel at the join. Simply blending the two sounds can then make energy vanish. He tracks how much returns along the branches and checks which resonances the player would encounter as the valve opens.

### Implementation

ValveScattering.junction returns the branch waves. ValveScattering.impedance sums repeated returns for a 310 mm lead, 200 and 400 mm branches and a 490 mm tail of radius 6 mm. Sweep 101 area fractions and four incident pairs. Use 1960 frequencies from 20.25 to 999.75 Hz at 0.5 Hz intervals.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`wind_valve.py`](../../src/submediant/wind_valve.py)

### Validation

Match all 99 interior sets of three strict peaks, improving on positive mean error for the blend. Keep normalized power errors within 1e−9, relative complex errors within 1e−8 and endpoint cylinder errors within 1e−9. Verify all 101 archived hashes carry into RE03 and preserve the live responses. The two archived endpoint mismatches keep AIR04 refuted. The model describes static openings only.

**Control** — Compare with a four-pressure nodal solve and an area-weighted blend of straight tubes from BoreSolver. The blend loses all power for opposite equal pressures at half travel. Require the joint solution to send the missing differential power back. Check exact peak decisions at the tied endpoints in the pinned Linux report because roundoff changes strict ties.

## Hear a chimney change color at matched tuning

Taloneth · [`taloneth_chimney_pitch`](../../tests/fixtures/acceptance/ranks/chimney_pitch.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to replace a stopped organ pipe with one that has a narrow opening in its cap. The opening can change the note itself, which would obscure the reason for any change in tone color. He adjusts the body length to restore the original pitch and checks whether the upper resonances still move enough to distinguish the pipes.

### Implementation

Tune the injected ChimneyModes solver to 172 Hz at zero, two, eight and twenty percent chimney area. Compare the first three lossless modes.

[`pipe_ranks.py`](../../src/submediant/pipe_ranks.py)

### Validation

Require frequency and closed-limit errors below 1e-6 Hz. Both upper modes must shift by over 5 Hz for each positive area.

**Control** — Find independent pressure and volume-flow determinant zeros. With the opening closed the modes must follow the odd series.

## Keep the bottom key on the intended wheel

Taloneth · [`taloneth_folded_manual`](../../tests/fixtures/acceptance/ranks/folded_manual.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching the deep stop of a tonewheel organ. At the bottom of the keyboard the wiring reuses a higher wheel, so a simple downward pitch shift would invent a bass note that the manual cannot play. He compares two keys and pulls the drawbar back on each to check that the lower key keeps the shared pitch while the level changes.

### Implementation

Use ManualRouting and TonewheelBank to compare upper manual keys twelve and zero at positions eight and five on the sixteen-foot stop. Measure the second full second.

[`pipe_ranks.py`](../../src/submediant/pipe_ranks.py) · [`tonewheel.py`](../../src/submediant/tonewheel.py)

### Validation

Require exact terminal and drawbar routing, peak error under 1% and absolute level ratio error below .01 for each key. This excludes attack and absolute taper.

**Control** — Use frozen direct setBfree terminal, gain, spectral peak and level measurements. Omitting low foldback must miss pitch by over 40%.

## Time the puff before a pipe settles

Taloneth · [`taloneth_rank_attack`](../../tests/fixtures/acceptance/ranks/rank_attack.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is voicing an organ whose first puff of air should lead naturally into a steady note. A fixed noise burst can sound convincing when the valve opens at one speed and arrive too early or too late when the player changes touch. He tests quick and slow pressure rises on both a flue and a reed pipe to decide whether the puff needs to follow the wind.

### Implementation

Use PipeAttack to lag the pressure feed and recover the first noise sample relative to pitch entering a one percent band. Fix the added burst at the forty millisecond calibration onset.

[`pipe_ranks.py`](../../src/submediant/pipe_ranks.py)

### Validation

At 24 kHz require calibration within one sample and pressure-driven lead error below two samples. The fixed burst must miss by over 2 ms on each held 15 and 85 ms rise for both simulated pipe types.

**Control** — Compare with the analytical pressure convolution. Keep the tone path unchanged when substituting the added burst.

## Separate wind adjustments before combining them

Taloneth · [`taloneth_wind_isolation`](../../tests/fixtures/acceptance/ranks/wind_isolation.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is preparing a set of wind and voice models. A pressure change can come from a hole, a moving lip, the player’s throat, the gap beside a reed or another stop drawing air. A singer can also vary the time between cycles. He changes one setting at a time on separate test instruments so that later he can tell a deliberate interaction from a control accidentally changing another measurement.

### Implementation

Measure normalized branch and tract impedances, displaced lip flow, tongue area, shared chest pressure and cycle duration spread with injected wind and motion services.

[`pipe_ranks.py`](../../src/submediant/pipe_ranks.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py) · [`air_supply.py`](../../src/submediant/air_supply.py)

### Validation

Each intended change must exceed 1% of its reference scale. Bound unrelated changes below 1e-9 and numerical error below 1e-6 on those scales. Independent probes establish control isolation only.

**Control** — Check each result against independent parallel loads, constant motion, rectangular clearance, adaptive circuit integration and alternating cycle lengths.

## Check the direction of slip when a bow reverses

Taloneth · [`taloneth_reversal_root`](../../tests/fixtures/acceptance/recovery/reversal_root.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is investigating a scratch that occurs when a player changes bow direction. The friction calculation starts from the previous motion, so stopping its numerical search too soon could make the string seem to slide the wrong way. He tests smooth changes and abrupt reversals where only one answer is physically consistent with the chosen law. He wants the model to report any failure before drawing conclusions about the player.

### Implementation

Carry the last slip velocity through three sweeps of a Gaussian friction law. Bound each Newton update by the interval between zero and the free velocity and count failures explicitly.

[`bow_recovery.py`](../../src/submediant/bow_recovery.py)

### Validation

Require 249 cases without sign or convergence errors in at most 32 iterations, with residual and velocity errors below 1e-10 m/s. The raw control must exceed that residual despite no timeouts. The forced timeout must be reported.

**Control** — Use independent bisection, an unguarded Newton iteration with a step tolerance of 0.0001 m/s and a forced one-step limit.

## Predict when a lifted bow will grip again

Taloneth · [`taloneth_rosin_rest`](../../tests/fixtures/acceptance/recovery/rosin_rest.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two identical bow strokes separated by a pause. Friction warms the rosin that helps the hair grip the string. If the surface cools faster than the rest of the layer, the next stroke may grip longer than a single cooling rate predicts. He holds the first stroke fixed so he can attribute a change in the next release to the pause instead of the player.

### Implementation

Drive the native contact for 120 ms and apply a 64-mode diffusion solution during lift alone. Measure the magnitude of force and the first slipping frame when the motion reverses.

[`bow_recovery.py`](../../src/submediant/bow_recovery.py)

### Validation

Keep work and heat change within 1e-12, force error within 0.0002 N and timing within one frame. Require both RMS errors to be at most one fifth of the single-rate errors.

**Control** — Compare six unseen rests against a spatial heat calculation at two resolutions. Use the native single rate over the same rests, with identical external work and heat before lift.

## Catch a brief reed impact between sample times

Taloneth · [`taloneth_reed_impulse`](../../tests/fixtures/acceptance/reed/reed_impulse.json) · [P71b, P74b, RE02 — Resolve progressive reed contact](../inspiration/luthier2-reed-resolution.md) · `luthier2_reed_resolution`

### Description

Taloneth is deciding how finely to simulate contact in a virtual woodwind. When a player blows just hard enough for the reed to brush the mouthpiece, the whole touch may occur between two checks. Missing the touch loses the force that would resist the reed. He shifts the same load relative to the sampling clock and checks whether concentrating extra measurements around possible contact captures that force at a lower cost than refining the whole cycle.

### Implementation

ContactImpulse screens each of 32 cells with a slope bound of 0.5, then subdivides possible contacts into 64 parts and integrates positive excess load at their midpoints.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

Require at most 0.2% relative error in each impulse, agreement to 1e−14 normalized impulse with the fine grid, fewer than 2048 evaluations and reduced total absolute error over the coarse grid. These counts apply only to prescribed loads.

**Control** — ClarinetModelling motivated selective refinement. Compare two prescribed loads at three phases with the exact positive cosine integral and fixed grids of 32 and 2048 midpoints.

## Check the upper harmonics through gentle and forceful reed closure

Taloneth · [`taloneth_reed_resolution`](../../tests/fixtures/acceptance/reed/reed_resolution.json) · [P71b, P74b, RE02 — Resolve progressive reed contact](../inspiration/luthier2-reed-resolution.md) · `luthier2_reed_resolution`

### Description

Taloneth needs a virtual woodwind to respond consistently as a player moves between gentle and forceful blowing. A reed can just brush the mouthpiece or press against it for much of a cycle. A coarse simulation might miss the brush, and a little air flowing around a closed reed might be mistaken for motion. He asks whether gradual contact predicts the same upper tones as a much finer model with either a good seal or a small leak.

### Implementation

ReedResonator carries a single resonance through nine pressure plateaus per seal with LSODA at 1e−11 tolerance. Measure harmonic 6–10 power relative to the fundamental by a 32-fold padded Hann transform of the last 12 periods.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

For each seal require grazing within 0.05, closure over 20%, stable labels and reference refinement within 0.005 dB. Each active ratio must agree within 0.02 dB with lower mean error per seal. This tests numerical accuracy without blade inertia.

**Control** — Compare each sweep against 256 and 512 springs with 3000 Pa pressure scale, Q 22 and gain 0.4. One-spring dB values in sweep order come from dec7828 luthier_reed_resolution_study.grid(LinearContact(), 1e-11).

## Test whether gradual reed closure changes the upper harmonics enough

Taloneth · [`taloneth_reed_response`](../../tests/fixtures/acceptance/reed/reed_response.json) · [AIR03 — Separate reed closure from leakage](../inspiration/luthier2-reed.md) · `luthier2_reed`

### Description

Taloneth is designing a virtual woodwind. As a player blows harder, the reed bends against the curved mouthpiece and the vibrating air in the tube pushes back. A model that puts all that contact at one point may misrepresent the bright upper tones or let a note die too soon. Before replacing it, he needs to know how much a gradual contact law improves those tones and whether notes still start and stop at the same breath pressures when the player eases off.

### Implementation

ReedResonator advances a sealed reed and one bore mode from rest, carrying pressure and its integral across 19 plateaus of 40 periods. Use RK4 at 128 steps per period. Measure power in harmonics 6–10 relative to the strongest bin with a Hann window over the last 12 periods and 32-fold padding. Label RMS below 0.01 silent and peaks above 1.5 times bore frequency squeals.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

Preserve all labels and both transitions. Require refinement within 0.25 dB and lower error on all eight held spectra. The AIR03 prediction of more than 0.25 dB mean improvement remains refuted. Require improvement at most that size and remaining mean error below 0.001 dB. These are numerical results for one resonance.

**Control** — Point spring at 85% closure, frozen in sweep order from dec7828 luthier_reed_study.simulate(LinearContact()). Independently solve 128 and 256 distributed springs by LSODA. Use a 3000 Pa pressure scale, Q 22 and flow gain 0.4. Pajupilli motivated the stability checks.

## Distinguish a leaky seal from incomplete reed closure

Taloneth · [`taloneth_reed_stop`](../../tests/fixtures/acceptance/reed/reed_stop.json) · [P71b, P74b, RE02 — Resolve progressive reed contact](../inspiration/luthier2-reed-resolution.md) · `luthier2_reed_resolution`

### Description

Taloneth is investigating why air still flows through a virtual woodwind mouthpiece when a player blows hard enough to shut the reed. If the opening is closing too slowly, the contact law needs attention. If air is slipping around the blade, changing its stiffness would hide the real cause. He raises pressure in steps and compares the gap, force and flow with and without a separate bypass.

### Implementation

ProgressiveLay separates residual gap from stop reaction. ReedResonator.flow adds a bypass of 1.5% of the relaxed opening independently of closure.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

Require gap error at most 1e−6 of the resting opening and lower total error. Require normalized flow increment within 1e−12 of the bypass alone, normalized load within 1e−12 and one loaded closed stop with zero sealed and positive leaking flow. This is a static check.

**Control** — Oscilla motivated the leak control. Compare five imposed drops against 512 springs, a single point of contact and the bypass alone. Pressure is scaled by the 3000 Pa needed to close a free reed.

## Separate a partly covered register vent from changes in bore shape and reed loading

Taloneth · [`taloneth_reed_vent`](../../tests/fixtures/acceptance/reed/reed_vent.json) · [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`

### Description

Taloneth is designing a virtual woodwind that lets a player uncover a small hole gradually to help reach higher notes. A change in the tube’s width or in the flexibility of the reed can also shift the resonances that favor one note over another. He varies these three features independently and measures how the air column responds.

### Implementation

BoreSolver propagates pressure and flow through five cylinders and four chimneys with parallel open and capped paths at a partly covered vent. ReedSolver adds a passive compliance at the inlet.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across 24 cells require lower worst relative complex L2 error, at most 1e−8, and first two peaks and dips within 0.5 Hz and 1e−7 relative complex error. Each factor must move a peak level by over 0.1 dB. These passive tests cannot establish which register will sound.

**Control** — Solve six simultaneous nodal flow balances at unit inward flow with local foot impedance divided by nine. Compare a cylinder with binary fingering against three vent openings, two flares, two compliances and two middle finger states. OpenWInD motivated checking dips alongside peaks.

## Check the return time and strength of a wave reflected by a side opening

Taloneth · [`taloneth_vent_return`](../../tests/fixtures/acceptance/reed/vent_return.json) · [WIND04, P14a, P66a/b — Separate register vents from reed and taper effects](../inspiration/luthier2-vent.md) · `luthier2_vent`

### Description

Taloneth wants the holes of a virtual woodwind to sit at acoustically meaningful positions. A model that places every hole at the same point might change the strength of the reflection when a player lifts a finger but still send it back too soon. He sends a short pressure pulse down a tube, moves one side opening farther from the mouthpiece and varies its size to distinguish the effect of distance on timing from the effect of area on airflow.

### Implementation

BoreSolver.matched_branch sends a 1 Pa impulse at 48 kHz through a matched line at 343 m/s and returns the reflected pressure at the source and normalized flow into the side branch.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across six pulses require exact rounded returns at frames 28 and 56, a single side pulse at frame 14 or 28 and silence on both paths with zero area. Match reflected pressure in Pa and normalized flow within 1e−12. This isolates the first return without a reflecting foot.

**Control** — Brochec motivated disconnecting the side branch as a pass-through control. Compare against round-trip flight time and conservation of flow. For area ratio a the reflection is −a/(2+a) and normalized side flow is 2a/(2+a).

## Distinguish the effect of supply air from a change of reed clearance

Taloneth · [`taloneth_cell_attack`](../../tests/fixtures/acceptance/reedports/cell_attack.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a breath control for a free reed, a tongue that vibrates through an opening. A quick breath may need more pressure to start a note than a gradual one. Changing the gap around the tongue to fix a late start could hide a delay caused by air moving through the duct or compressing inside the chamber. He holds that gap steady and varies those two air properties separately, checking flow timing and estimated starting pressure before deciding whether to adjust the tongue.

### Implementation

Measure signed duct flow lag at 240 Hz and 600 Pa. For each of four duct and chamber settings integrate positive mode growth over 0.4 and 2 second pressure rises from 10 to 1000 Pa, recording the first pressure where amplitude would grow by a factor of e.

[`reed_ports.py`](../../src/submediant/reed_ports.py) · [`air_supply.py`](../../src/submediant/air_supply.py)

### Validation

Match each start on the 10 Pa grid and signed lag within 1e-5 degrees. Each factor must change lag by more than 0.1 degrees and start by at least 10 Pa. Fast starts must exceed slow starts by at least 10 Pa. This estimates small-signal growth only.

**Control** — Compare to independent polynomial roots and impedance calculations. Require both air properties to change both observations somewhere and the fast ramp to delay every start.

## Locate the source of extra pitches in an electric piano chord

Taloneth · [`taloneth_reed_pickups`](../../tests/fixtures/acceptance/reedports/reed_pickups.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling an electric piano whose metal reeds change an electrical charge as they vibrate. Two keys together can produce extra pitches even when each key sounds clean alone. Before changing the reed tuning, he needs to know whether the problem comes from treating two pickups as one. He converts each motion to charge separately and then repeats with a common pickup, measuring the strengths of the sum and difference frequencies.

### Implementation

Compare separate and shared gap conversion of 211 and 293 Hz sine motions at two amplitude settings over one second. Measure peak fractional charge at both inputs, their second harmonics and both combination frequencies.

[`reed_ports.py`](../../src/submediant/reed_ports.py)

### Validation

Require absolute line errors below 1e-10 and zero solo mismatch. Each combination line stays below 1e-10 with separate conversion and exceeds 0.005 with shared conversion. This covers ideal charge conversion only.

**Control** — Use independent power series through degree forty and identical single-key results under both routings. The shared pickup must generate both combination lines.

## Trace reed flow through the pipe and tuning slot

Taloneth · [`taloneth_slot_transfer`](../../tests/fixtures/acceptance/reedports/slot_transfer.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a model of a mouth organ. Air entering a pipe through a vibrating reed can compress inside the pipe before escaping through a tuning slot. If he treats the incoming flow as the output, he might adjust the reed to correct a change caused by the slot. He varies resistance at the opening and compares the flow on each side with the pressure inside, so he can decide which measurements to keep when tuning the model.

### Implementation

Drive the linearized tongue at four frequencies with a one pascal perturbation about 600 Pa. Record inlet and slot volume flows and pipe pressure, including phase, at two slot resistances.

[`reed_ports.py`](../../src/submediant/reed_ports.py) · [`air_supply.py`](../../src/submediant/air_supply.py)

### Validation

Require relative errors below 1e-6 and balance error below 1e-14 cubic metres per second. Require a slot difference over 20 percent of inlet flow and a pressure change over 20 percent somewhere in this compact pipe sweep.

**Control** — Compare all complex responses with independent impedance division. Double slot resistance at fixed tongue geometry and check the flow balance against air storage.

## Check blade rebound while a leak stays open

Taloneth · [`taloneth_blade_impact`](../../tests/fixtures/acceptance/reeds/blade_impact.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling two oboe blades that meet during a hard attack. Some air can still pass around the closed blades. If the model treats that leak as extra rebound, changing the air path could create a spurious mechanical accent. He holds the approach speed fixed, changes only the bypass and checks the collision and flow separately.

### Implementation

Run BladeContact at three incoming relative speeds and three time resolutions with reduced mass 10 mg, stiffness 2000 N/m and damping factor 0.6 s/m. Pair each run with the static ReedResonator bypass at normalized pressure drop 1.30.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

Require 18 cases, positive contact duration, decreasing total error, finest relative errors below 0.001, zero mechanical difference and normalized leak error below 1e-12.

**Control** — Compare the integrated impulse, speed and dissipated energy with a phase integral for an isolated Hunt–Crossley collision. Check sealed and leaking flows independently. Aerodynamic feedback is excluded.

## Check when a small clarinet vibration starts growing

Taloneth · [`taloneth_inward_stability`](../../tests/fixtures/acceptance/reeds/inward_stability.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is testing a virtual clarinet that sometimes stays quiet after a gentle start. A faint disturbance can grow long before it becomes audible. He gives the instrument two tiny nudges under different breath pressures and checks whether they grow or fade so he can distinguish delayed attacks from stable silence.

### Implementation

Drive the existing inward WindMode at 200 Hz for 160 ms. Estimate growth from pressure maxima in the final 60 ms.

[`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

Require eight correct signs and growth errors below 0.02 per second in the single-mode reduction. These pressures are local model values.

**Control** — Derive the incremental flow slope from a Bernoulli slit and compare it to the bore loss of 40 per second. The report’s numerical example uses a different coefficient from its equation 27. Use the independently differentiated slope.

## Compare breath variation with output gain at matched levels

Taloneth · [`taloneth_reed_wander`](../../tests/fixtures/acceptance/reeds/reed_wander.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is giving a sustained clarinet note a slight wavering level. Changing breath pressure could also change the vibrating reed and make the instrument jump to another register. He repeats the same slow variation on the output alone and compares register changes at matched loudness variation before choosing where to apply the control.

### Implementation

Drive TonguedReed with a 5 Hz sine on supply or output gain after a flat 100 ms. Fit gain depth to the root mean square change of 50 ms window levels in dB against the flat run. Apply WindRegister to twelve bore windows per arm and pressure at both resolutions.

[`reed_motion.py`](../../src/submediant/reed_motion.py) · [`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

Match changes within 0.01 dB. Require exact gain-only mechanical parity, pressure-driven opening movement above 0.01 of rest and resolution agreement. Reproduce the refutation with zero flips in either arm and no quiet or unstable windows.

**Control** — Keep flat pressure and blade histories for exact comparison. Check the detector on an intentional jump from the fundamental to three times that frequency. Level is a pressure proxy for this synthetic bore.

## Separate a tongued start from a change in breath

Taloneth · [`taloneth_tongue_release`](../../tests/fixtures/acceptance/reeds/tongue_release.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is simulating a clarinet player who keeps blowing while the tongue holds the reed shut. Restarting the breath at every note would change the attack. He delays only the tongue release and checks whether air displaced by the moving reed changes how quickly pressure builds and how high it rises.

### Implementation

Keep supply at 45 percent of closure pressure for 25 ms. Run TonguedReed with and without swept flow at two resolutions. Record first opening above 0.05 of rest, first absolute bore pressure above 0.03 of closure pressure and peak in the first 5 ms after release.

[`reed_motion.py`](../../src/submediant/reed_motion.py)

### Validation

Require both crossings and their time shift within 1/128 period, reference peaks within 0.001, exact silence and flow error below 1e-12. Reproduce the failed effect prediction by requiring a positive normalized peak change below 0.005 throughout.

**Control** — Use an independent adaptive integration, a permanently clamped reed and the signed velocity term in the flow balance. No bore excitation precedes release.

## Reopen a reed pipe with the previous vibration intact

Taloneth · [`taloneth_reed_reentry`](../../tests/fixtures/acceptance/reentry/reed_reentry.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is shaping two quick notes at the same pitch on a synthetic reed pipe. Starting a new pipe for each note can remove the pressure still returning from the bell and soften the second attack. He releases and reapplies the breath after several gaps and checks both the ringing air column and the sound leaving the pipe. He needs to know when the reference instrument restarts its fade and whether that also means discarding the vibration.

### Implementation

Render a fixed reed and bore with ReedRail and the injected Rearticulation gate rule. Compare pre-gate breath and motion, first gain after reopening and consecutive voice and bell windows to direct Aulos voice measurements.

[`pipe_reentry.py`](../../src/submediant/pipe_reentry.py)

### Validation

At 48 kHz require relative window errors below 3%, fresh voice error above 10% in at least one window per gap and absolute control errors below 0.01. First gain must exceed 0.95 after 48, 379 and reserved 367 frames and fall below 0.01 after 400. This tests an isolated deterministic reed voice without the plugin voice manager.

**Control** — Compare a newly initialized voice at each gap. The reference includes a low-breath case with residual motion and an idle case. Always resetting the fade or always keeping it must fail.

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

Check signed line changes within 1e−12 dB. Require at least 80% RMS reduction on contaminated grids, unchanged input and at most 1e−10 dB RMS residual on both the full and 175 Hz harmonic grids. REF20 measures synthetic magnitudes only.

**Control** — Use the known 0 and +6 dB targets before adding alternating lines starting at −12 dB at 120, 220 or 390 Hz spacing. The raw contaminated error must exceed 2 dB RMS.

## Recover a broad spectral shape between harmonics

Taloneth · [`taloneth_stationary_shape`](../../tests/fixtures/acceptance/reference/taloneth_stationary_shape.json) · [REF20 IR06 NF56 NF62 — Check each reference at its physical observation point](../inspiration/luthier2-reference-controls.md) · `luthier2_reference_control`

### Description

Taloneth wants to match the overall tone of a virtual instrument to a recording without copying the individual overtones of one particular note. He creates a smooth, known pattern of louder and quieter frequency ranges and hides it under sharp peaks and dips. He checks how closely the tool recovers the broad pattern across the spectrum and at the overtones of a different note, where a correction tied to the original note could fail.

### Implementation

StationaryEnvelope.estimate processes a copy of the calibration ratio at 5 Hz spacing from DC through 12 kHz.

[`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Check signed line changes within 1e−12 dB. Require at least 80% RMS reduction on contaminated grids, unchanged input and at most 0.25 dB RMS residual on both the full and 175 Hz harmonic grids. REF20 measures synthetic magnitudes only.

**Control** — Use the known two-term sinusoidal curve before adding alternating lines starting at −12 dB at 120, 220 or 390 Hz spacing. The raw contaminated error must exceed 2 dB RMS.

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

## Check whether attack brightness can identify a nail strike

Taloneth · [`taloneth_bridge_contacts`](../../tests/fixtures/acceptance/releases/bridge_contacts.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting the first few milliseconds of a plucked guitar note. As the string slips free, the soundboard loses its load and the nail can hit the string. He keeps the pull identical and switches each impulse on separately. If one barely changes the balance of high and low frequencies, he needs a force measurement to tell those events apart.

### Implementation

Drive BridgeAttack with a half sine and compare no impulse, unloading, nail and both on a 220 Hz bridge. Repeat with a longer, stronger held-out pull.

[`string_release.py`](../../src/submediant/string_release.py)

### Validation

Match eight signed impulses within 1e-10 N s and velocity power centroids within 0.01 Hz. Preserve the counterexamples where each isolated change falls below 0.1 Hz.

**Control** — Compare against analytic impulse-response convolution at 48 kHz. Dropping the extra impulses must fail.

## Keep a previous pluck from coloring a new harp note

Taloneth · [`taloneth_course_landing`](../../tests/fixtures/acceptance/releases/course_landing.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is fitting a harp from notes played at different places along a string. A missing overtone can come from the original finger position. If he treats it as a permanent property of the wire, it will stay missing after the player moves. He combines two plucks, changes the string and pedal, then checks which overtones fade when a finger lands halfway along the string.

### Implementation

Use CourseTransfer to mask poorly excited modes and fit eight weights. Transfer them to a new pluck at 31 percent of length and compare before and after a 30 ms touch.

[`string_release.py`](../../src/submediant/string_release.py)

### Validation

Across four tunings match normalized amplitudes within 1e-7, frequencies within 1e-8 Hz and energy ratios within 1e-10. Use ideal strings without body coupling.

**Control** — Use numerical sine projection of triangular displacements and analytic odd and even energy ratios. Omitting landing damping must fail.

## Separate a fret crossing from the speed of a finger lift

Taloneth · [`taloneth_crown_commands`](../../tests/fixtures/acceptance/releases/crown_commands.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a guitar slide go dull as the player lifts a finger. A metal fret can briefly absorb high frequencies even when the finger stays down. He repeats the same slide with gentle and brisk lifts so he can shorten the ringing tail without accidentally moving that brief contact.

### Implementation

Drive CrownRelease with 512 pitches across one semitone at 48 kHz. Inspect both polarizations before smoothing.

[`string_release.py`](../../src/submediant/string_release.py)

### Validation

Match the two fret edges exactly, decay within 1 microsecond and loss within 0.00001. Both decay caps must shorten by over 20 ms. This tests commands only.

**Control** — Compare every command with the pinned GuitarPhys steel string at release speeds 0.2 and 0.9. Substituting a fixed lift speed must fail.

## Check force and travel time at a movable string contact

Taloneth · [`taloneth_pick_tipping`](../../tests/fixtures/acceptance/releases/pick_tipping.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth needs the same string to respond to picking and bowing. A pick that pushes the string without feeling the opposite force will release incorrectly. Moving a bow toward the bridge should change the timing of nearby echoes while preserving the pitch set by the whole string. He checks both constraints before comparing the two playing techniques.

### Implementation

Use StringJunction to push from either endpoint through the tipping distance. Then partition a 120 sample path at three positions.

[`string_release.py`](../../src/submediant/string_release.py)

### Validation

Both normalized reactions and net imbalance must agree within 1e-12. Check both returns and the full 240 sample loop exactly. Exclude solver and filter delays.

**Control** — Use hand arithmetic from Faust pluck slopes and independent path counts. Replacing the bow position with the midpoint must fail.

## Tell a change in bar response from an equivalent setting

Taloneth · [`taloneth_bar_alias`](../../tests/fixtures/acceptance/reload/bar_alias.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth wants to share a virtual struck bar without claiming that its sound identifies its mass. A heavier bar can have the same output when the pickup is stronger. He first doubles the assumed mass, then doubles the pickup weight too, to see which changes survive export and replay.

### Implementation

Use a SonicModel at 440 Hz with 60 ms decay and 0.2 ms contact time. Its EffectiveMode coefficient is the signed pickup weight divided by mass. Reload each candidate and strike MIDI 69 for 480 frames at velocity 0.3. At 24 kHz compare each whole render with fresh 1021 and 509 frame streams. Repeat the original after each edit.

[`sonic_model.py`](../../src/submediant/sonic_model.py) · [`struck_bar_response.py`](../../src/submediant/struck_bar_response.py) · [`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`performance_spool.py`](../../src/submediant/performance_spool.py)

### Validation

Require peak change above 1e−8 and half-scale error at most 1e−12 before compensation. The restored samples must match exactly. Require nonzero finite output, exact replay hashes, block error at most 1e−12 and identical nearest PCM16 codes. These are synthetic playback checks.

**Control** — At fixed weight 0.2 a doubled mass halves the original samples. Raising the weight to 0.4 must restore the same exported identity and all signals.

## Carry a piano soundboard edit through the last sample

Taloneth · [`taloneth_board_reload`](../../tests/fixtures/acceptance/reload/board_reload.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth is sharing a virtual piano whose soundboard should contribute more to each note. A stored knob value is useful only if it changes the sound after loading, and a player must be able to start another performance when the last tail ends. He compares two board mixes and checks that three different keyboard actions finish and release their playback state.

### Implementation

Increase the coupled keyboard mix from 0.2 to 0.4 using the same 240 Hz board mode and 40 ms decay. Reload through CandidateFactory. Render MIDI 60 at velocity 0.3 for 480 frames plus each full tail. At 24 kHz compare each whole render with fresh 1021 and 509 frame streams. Repeat the original after each edit.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py) · [`piano_action.py`](../../src/submediant/piano_action.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`performance_spool.py`](../../src/submediant/performance_spool.py)

### Validation

Require a changed snapshot and peak difference above 1e−8 for the board edit. This verifies one-way radiation and cleanup. Require nonzero finite output, exact replay hashes, block error at most 1e−12 and identical nearest PCM16 codes. These are synthetic playback checks.

**Control** — Repeat unchanged basic and pedal keyboards. Require exact samples across both partitions on all three keyboards and empty state after explicit release. Consume the entire iterator so a failure after the last block still fails the check.

## Keep a hi-hat closure on the intended strike after reload

Taloneth · [`taloneth_hat_reload`](../../tests/fixtures/acceptance/reload/hat_reload.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth is moving a drum passage between two versions of a virtual kit. A foot closes the hi-hat cymbals just as a stick hits them at a playback block boundary. Reordering those instructions during storage could change the second hit. He reverses their written order and then delays the closure slightly to check that only a real change of timing changes the sound.

### Implementation

Decode serialized Pocket and Rock definitions and render through their kit factories. Open the hats at frame zero, strike at frames zero and 1021 and close at the second strike. Reverse the tied inputs on both versions. Delay closure to 1022 on Rock v2. At 24 kHz compare each whole render with fresh 1021 and 509 frame streams. Repeat the original after each edit.

[`equipment_model.py`](../../src/submediant/equipment_model.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`percussion_events.py`](../../src/submediant/percussion_events.py) · [`percussion_factory.py`](../../src/submediant/percussion_factory.py) · [`performance_model.py`](../../src/submediant/performance_model.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`performance_spool.py`](../../src/submediant/performance_spool.py)

### Validation

Require exact event order and unchanged settings, with peak change above 1e−8 for the delayed closure alone. This covers one hat gesture. Require nonzero finite output, exact replay hashes, block error at most 1e−12 and identical nearest PCM16 codes. These are synthetic playback checks.

**Control** — The tied control precedes the strike in both versions with unchanged samples. Three Pocket voices repeat exactly. The delayed closure must leave all samples through frame 1020 intact.

## Keep a picking edit local to the chosen strings

Taloneth · [`taloneth_pluck_isolation`](../../tests/fixtures/acceptance/reload/pluck_isolation.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth wants a brighter attack on a virtual guitar and a reentrant ukulele without disturbing earlier arrangements that use related instruments. He moves the picking point along the first string, saves and reopens each sound and checks that the untouched guitar and bass presets still play exactly as before.

### Implementation

Record the five untouched presets before either edit. Change the pluck fraction from 0.20 to 0.32 in each portable model through CandidateFactory. Play a 480-frame first-string note at velocity 0.3. Reload the Cedar recipe separately and resolve serialized equipment via the native Cedar and guitar factories. At 24 kHz compare each whole render with fresh 1021 and 509 frame streams. Repeat the original after each edit.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`ukulele_equipment.py`](../../src/submediant/ukulele_equipment.py) · [`cedar_native.py`](../../src/submediant/cedar_native.py) · [`equipment_model.py`](../../src/submediant/equipment_model.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`audio_component.py`](../../src/submediant/audio_component.py) · [`performance_spool.py`](../../src/submediant/performance_spool.py)

### Validation

Require different snapshots and peak change above 1e−8 for both edits. Check the five controls for exact equality. This preserves the RE17 tolerance after the initial XS01 failure. Require nonzero finite output, exact replay hashes, block error at most 1e−12 and identical nearest PCM16 codes. These are synthetic playback checks.

**Control** — Keep the Cedar recipe and native Cedar, simple electric, Cedar bass and solid wood bass unchanged. Their snapshots, whole signals and corresponding stream hashes must repeat.

## Verify that fixing keyboard cleanup preserved the samples

Taloneth · [`taloneth_stream_history`](../../tests/fixtures/acceptance/reload/stream_history.json) · [XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument](../inspiration/luthier2-playback-coverage.md) · `luthier2_playback_coverage`

### Description

Taloneth maintains an instrument library whose piano once played its final note correctly but failed while releasing its playback state. A repair that changes the sound would invalidate earlier comparisons with other instruments. He inspects render records from both sides of the repair to distinguish the cleanup failure from tiny differences caused by rendering in blocks.

### Implementation

Read the two pinned Linux playback reports. Compare the float64 signal and 1021-frame stream hashes before and after the keyboard state repair. Check the recorded 509-frame retest as well. The following step then exercises the current keyboard through CandidateFactory.

[`instrument_candidate.py`](../../src/submediant/instrument_candidate.py) · [`struck_string_keyboard.py`](../../src/submediant/struck_string_keyboard.py) · [`audio_component.py`](../../src/submediant/audio_component.py)

### Validation

Require all 12 original and 14 paired records to retain both hashes and both keyboard failures to remain visible. The refined records must stay within 1e−12 with identical rounded PCM16. Live basic piano playback must release state and match both partitions exactly.

**Control** — Preserve the original strict failures for the keyboard, ukulele, simple electric, solid wood bass and first Rock kit. The keyboard failed on release even with equal samples. Exact floating agreement across hosts is outside this comparison.

## Distinguish a disappearing note from a loss of string energy

Taloneth · [`taloneth_beat_revival`](../../tests/fixtures/acceptance/response/beat_revival.json) · [XS06 XS07 XS10 — Explain why a partial disappears](../inspiration/luthier2-polarization.md) · `luthier2_polarization`

### Description

Taloneth hears a dip in the signal from a simulated guitar string. A string can vibrate in two directions at slightly different rates, so a pickup sensitive to both may briefly read silence while the string still moves. Before increasing the modeled damping, he checks whether the two motions cancel at the pickup and then reinforce each other again.

### Implementation

TransverseString launches 100 µJ into a pair of 110 and 112 Hz modes on the second G01 guitar course. Cross three launch angles with decay rates of zero and one per second at 24 kHz. Compute stored energy on all 12,001 frames and read both diagonal pickups.

[`string_response.py`](../../src/submediant/string_response.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

Require normalized displacement, velocity, pickup velocity, energy, balance and final energy errors within 1e−9. For the lossless 45° launch both axes must exceed half launch speed at 250 ms, both pickups cancel and both revive by 500 ms within 1e−9 of launch speed. XS07 assumes fixed endpoints.

**Control** — Compare each axis and its contribution to total energy against independent matrix propagation at seven checkpoints. A damped launch must decay to exp(−1) of its original energy after half a second.

## Detect mistuned resonances even when the bridge conserves energy

Taloneth · [`taloneth_bridge_clock`](../../tests/fixtures/acceptance/response/bridge_clock.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth is choosing how to advance two vibrating strings and a shared bridge from one audio sample to the next. The virtual instrument may conserve energy but still shift a narrow resonance enough to alter which string rings. He checks both energy and frequency response at several tunings before accepting a simulation clock.

### Implementation

Two 3 g strings at 220 Hz connect through 120 N/m springs to a body with modes at 225, 360 and 800 Hz. MidpointBridge advances the pair at 24 kHz for 100 ms with force pairs of (1, −0.5) and (0.25, 0.75) N at frames 0 and 32. Repeat at 360 and 800 Hz.

[`string_response.py`](../../src/submediant/string_response.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require identical block summaries, balance residual below 1e−16 J, unforced gain at most 1e−18 J and work matching the archive to 0.001 nJ. Require zero loss in the lossless case. Relative mapped error must be below 1e−9. Match physical and center-corrected L2 errors rounded to parts per million. The latter is a diagnostic only.

**Control** — Compare work with stored energy plus viscous loss at every frame. Include disconnected and lossless cases and repeat with 37 and 64 frame groups. Compare the discrete transfer with continuous mobility at physical and bilinear frequencies and after correcting the center alone.

## Hear how muting a second string changes the first

Taloneth · [`taloneth_bridge_loading`](../../tests/fixtures/acceptance/response/bridge_loading.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth wants a virtual instrument to respond when a player mutes a neighboring string. A model can make that string ring sympathetically yet leave the first string unchanged when the second is damped. He changes the neighbor’s tuning and loss separately and checks the motion returned through the shared bridge before trusting the interaction.

### Implementation

Two 3 g strings at 220 Hz connect through 120 N/m springs to a body with modes at 225, 360 and 800 Hz. MechanicalSystem.mobility measures velocity per force at both ports every 0.25 Hz. Raise receiver loss from 6 to 120 per second or detune it to 250 Hz.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require positive minimum real mobility eigenvalue and reciprocity within 1e−10 m/s/N. Match the archived relative L2 changes and truncation errors to one part per million and band peaks to 0.01 dB. The 190–900 Hz drive changes by about 1.42% and 1.51%. These are synthetic ports.

**Control** — Disconnect both springs. Cross transfer and drive sensitivity to the second string’s loss must vanish exactly. Also compare with one and two retained body modes.

## Keep a bridge resonance that matters in a higher register

Taloneth · [`taloneth_bridge_preview`](../../tests/fixtures/acceptance/response/bridge_preview.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth wants a faster preview of a virtual string instrument. Keeping only the lowest body resonances may work for a low note while missing nearly all the vibration transferred between high strings. He retunes both strings together and compares two ways of choosing which body resonances to keep.

### Implementation

Two 3 g strings at 220 Hz connect through 120 N/m springs to a body with modes at 225, 360 and 800 Hz. Sweep the full transfer across four bands. Then use MechanicalSystem.mobility over ±20 Hz at three unison tunings and keep either the two lowest modes or the nearest two.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Match archived relative L2 errors within rounding to one part per million. The lowest two modes give under 1% error overall at the initial tuning but over 90% in the high band and at the 800 Hz unison. The nearest pair must recover that unison to under 1%. No switching during decay is tested.

**Control** — Compare both reductions against the complete body at fixed tuning before changing register. The 780–820 Hz band is over 133 dB below peak in the original 220 Hz setting.

## Keep the same string wear across repeated takes

Taloneth · [`taloneth_course_wear`](../../tests/fixtures/acceptance/response/course_wear.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth wants six virtual guitar strings to lose energy at slightly different rates. Playing the notes in a different order must not change which strings sound worn. He compares the time each string takes to fade by 60 dB when he reverses the playing order and when he changes the seed used to assign wear.

### Implementation

Feed the original seed 17 per-string variation into SaddlePickup at half loss strength. Recover fundamental decay times from its modal damping rates.

[`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require stable times under reversal, a different result with another seed and all six times below the nominal 2.5 s. Match the archived values rounded to microseconds. The variation is synthetic and does not measure physical aging.

**Control** — Zero wear must reproduce GuitarPhysicsCompiler modes on every course. Reverse the order of all six strings and change the seed to 18 separately.

## Check a missing overtone at the bridge and across the pickup

Taloneth · [`taloneth_endpoint_force`](../../tests/fixtures/acceptance/response/endpoint_force.json) · [XS06 XS07 XS10 — Explain why a partial disappears](../inspiration/luthier2-polarization.md) · `luthier2_polarization`

### Description

Taloneth is comparing a virtual ukulele with a bass. A pickup at a stationary point on the string can miss an overtone that still pulls on the bridge. A wider pickup can also average opposite motions to zero. He changes the sensing position and width while keeping the overtone fixed, so he can tell which observation explains the silence.

### Implementation

TransverseString.harmonic reads the fourth mode of ideal A4 and E1 strings at phases 0, π/4 and π/2. Compare narrow apertures at a node and antinode, then average a full wavelength at the antinode.

[`string_response.py`](../../src/submediant/string_response.py)

### Validation

All 18 observations must match displacement, endpoint force and velocity within 1e−9 normalized by their respective peaks. XS10 uses ideal strings with unit displacement amplitude.

**Control** — Compare signed readings against a one-sided slope at one millionth of the length, a point sine and adaptive numerical integration across the aperture.

## Keep a guitar pickup fixed as the player changes frets

Taloneth · [`taloneth_fixed_pickup`](../../tests/fixtures/acceptance/response/fixed_pickup.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth is testing a virtual guitar whose pickup is attached to the body. When a player shortens a string by pressing a fret, the pickup covers a larger fraction of the remaining string. He checks whether the predicted overtones reflect this change so a preview does not silently move the pickup along with the player’s hand.

### Implementation

Read signed modal velocity coefficients from SaddlePickup on the lowest course, open and at frets 5 and 12. Compare with GuitarPhysicsCompiler using constant fractions of speaking length.

[`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require agreement with the rescaled coefficients within 1e−12 absolute and the archived relative L2 changes of roughly 0%, 41.67% and 91.58% rounded to one part per million. This measures sensitivity only.

**Control** — Independently scale aperture position and width by two raised to the fret number divided by twelve. The open string must match both constructions.

## Check whether a piano hammer separates before the calculation stops

Taloneth · [`taloneth_hammer_resolution`](../../tests/fixtures/acceptance/response/hammer_resolution.json) · [Exploratory mechanics — Find mechanical effects worth testing](../inspiration/luthier2-experiments.md#reproduction-and-observed-results) · `luthier2_probe`

### Description

Taloneth is choosing how finely to simulate a piano hammer hitting a string. A coarse calculation can change the force even if the total impulse barely changes. A short calculation can also end while the hammer is still pushing. He compares soft and hard strikes across three registers to distinguish these two errors.

### Implementation

PianoHammer.sample_contact averages 1, 4, 8, 16 and 32 internal steps into each 24 kHz frame with the native contact budget. Use unshifted strikes without reflected waves at 110, 440 and 1760 Hz.

[`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

At each velocity the two lower registers must reach the budget without separation. Require smaller relative force error at 32 steps than four and match the archived force and impulse errors at every rate plus the final native force fraction rounded to parts per million. No aliasing or listening claim is made.

**Control** — Use 64 steps as the numerical reference. Anchor the absolute four-step impulse at each strike to the original PianoHammer at dec7828, rounded to the nearest nN s. Require the four-step result to reproduce the default contact forces within 1e−10 N and every rate to agree with the reference release flag.

## Move a guitar pickup with its vibrating support

Taloneth · [`taloneth_moving_mount`](../../tests/fixtures/acceptance/response/moving_mount.json) · [XS06 XS07 XS10 — Explain why a partial disappears](../inspiration/luthier2-polarization.md) · `luthier2_polarization`

### Description

Taloneth is checking a virtual electric guitar whose pickup moves with the body. A small shake of the whole instrument should leave the distance between the pickup and string unchanged. He moves both together, then moves a separate listening point farther away. He wants to distinguish sound arriving later at a listener from an unwanted change in the direct electrical signal.

### Implementation

TransverseString launches 100 µJ into a pair of 110 and 112 Hz modes on the second G01 guitar course. Cross three launch angles with decay rates of zero and one per second at 24 kHz. Read two diagonal velocity pickups at one eighth and three eighths of the length, with widths of one sixteenth and one eighth. Add 0.01 m/s peak translation at 17 Hz and propagate a point signal at 343 m/s.

[`string_response.py`](../../src/submediant/string_response.py) · [`physical_modeler.py`](../../src/submediant/physical_modeler.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

All six launches must keep the direct traces identical when moving the listener from 1 to 2 m. Require 70 additional frames, half amplitude, and pickup, translation and propagation errors within 1e−9 of launch speed. This tests XS06 in a point propagation model.

**Control** — Compare seven instants against matrix exponentials and spatial integration. Holding the mount still during the shake must introduce over 0.0099 m/s discrepancy.

## Avoid inventing a reflection in a virtual flute

Taloneth · [`taloneth_pulse_curvature`](../../tests/fixtures/acceptance/returnflow/pulse_curvature.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to understand how a returning wave helps a player start a flute note. His virtual instrument records air flow between pressure samples, so a short outgoing pulse can look like a reflection even when the tube absorbs all the sound. He checks a correction on tubes with known returns before using that measurement to judge a player’s attack.

### Implementation

Separate opposite pressure waves using a causal curvature correction and the previous midpoint meter. Replay Gaussian pulses at five widths including unseen widths of 4, 8 and 12 ticks.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`wind_feedback.py`](../../src/submediant/wind_feedback.py)

### Validation

Require all 20 corrected cases within 0.005 Pa, no peak shifts, reversed errors above 0.5 Pa and a smaller worst error at every width.

**Control** — Include an absorbing end, two signed reflections and an incoming wave alone. Reverse the flow to expose a sign error.

## Detect an unreliable flute return before forecasting onset

Taloneth · [`taloneth_return_phase`](../../tests/fixtures/acceptance/returnflow/return_phase.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is trying to predict when a breath will turn into a clear note on a virtual flute. A returning pressure wave can reinforce or oppose the air jet depending on its timing. A meter that passes isolated pulse tests could still report the wrong timing during a real simulation. He checks intact Pajupilli attacks so that a phase discrepancy cannot be mistaken for a change in playing technique.

### Implementation

Separate outgoing and returning pressure from 288 staggered face samples on each of 20 intact prefixes. Compare pressure and flow work with the difference in wave energy.

[`pressure_analysis.py`](../../src/submediant/pressure_analysis.py) · [`wind_feedback.py`](../../src/submediant/wind_feedback.py)

### Validation

Require positive margins, positive work, pressure errors at most 1e−10 Pa and relative work error at most 1e−9. Preserve the failed timing check with six return errors above 0.05 rad and a relative phase miss even against the outgoing wave.

**Control** — Recheck archived onset brackets and independently project the original pressure and flow onto cosine and sine at 1310 Hz on their own clocks.

## Check the force that a bow feels on changing direction

Taloneth · [`taloneth_bow_ends`](../../tests/fixtures/acceptance/returns/bow_ends.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a bowed string whose waves travel to the bridge and nut and return to the moving hair. A synthetic note can sound steady even if one return is missing. He needs the contact force to change correctly when the player reverses the bow and vanish on lift before he can judge a new friction model.

### Implementation

Use SurfaceBow with only transverse motion. Bow at two distances from the bridge, reverse over 80 ticks and lift. Observe force and slip in SI units.

[`bow_return.py`](../../src/submediant/bow_return.py) · [`bow_motion.py`](../../src/submediant/bow_motion.py)

### Validation

Require force and slip errors below 1e-7 N and m/s, original force agreement within 1e-7 N, zero drive on lift and more than 0.005 N error for each missing reflection.

**Control** — Compare with an independent displacement grid and the original ReturningBow. Silence the bridge and nut reflection separately on each string.

## Time the start of slip when a string can twist

Taloneth · [`taloneth_bow_twist`](../../tests/fixtures/acceptance/returns/bow_twist.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to model a quick change of bow direction. The hair touches the surface of a string that can twist as well as swing sideways. Reflected twists can return while the bow is slowing down. He tests whether keeping that history helps him predict when the hair first slides backward, without changing how the rosin heats up.

### Implementation

Use SurfaceBow with thermal effects disabled. Couple the same force to transverse and surface motion at two positions and reverse over 80 or 40 ticks.

[`bow_return.py`](../../src/submediant/bow_return.py) · [`bow_motion.py`](../../src/submediant/bow_motion.py)

### Validation

Require each prediction and the reference refinement to agree within one tick. Save at least two ticks of total absolute error. Check that surface motion changes and local timing matches its grid.

**Control** — Compare with two independent displacement grids refined twice and fourfold. Give a local surface response the same immediate mobility but no returning twist.

## Identify the signal that reaches a violin bridge

Taloneth · [`taloneth_pressure_bridge`](../../tests/fixtures/acceptance/returns/pressure_bridge.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two virtual violin strings with the same tuning, bow position and pressure controls. A change in contact friction can reach the bridge before the wooden body colors the note. He wants to isolate that signal so he can tell whether an apparent change in tone comes from the bow or the body.

### Implementation

Use PressureBow to predict 1000 samples at 240 Hz with a 24 kHz clock and normalized speed 0.13. Test controller settings 32, 64 and a reserved 96 of 128.

[`bow_return.py`](../../src/submediant/bow_return.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require all three bridge traces within 0.001 relative L2 and at least one original SplitBow discrepancy over 0.01.

**Control** — Use pre-body output from three fresh violino Rust strings. Measure the original STK-based SplitBow at identical settings without level or time adjustment.

## Check how long returning waves keep a violin string on the bow

Taloneth · [`taloneth_pressure_stick`](../../tests/fixtures/acceptance/returns/pressure_stick.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is setting the pressure response for a virtual violin. A harder stroke might get louder without changing how often the string grips the hair. He wants to know whether increasing the pressure control extends sticking once waves reflect from both ends, so that he can distinguish a contact change from an output gain adjustment.

### Implementation

Run PressureBow at constant speed with eight controller settings from 16 to 128. Count samples with unit friction coefficient and the longest uninterrupted run over ticks 100 through 999.

[`bow_return.py`](../../src/submediant/bow_return.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Require each count and longest run within two ticks, over ten percentage points more sticking between endpoints and at least one intermediate duration.

**Control** — Compare against separately instrumented violino Rust contact flags. A constant mismatch without either reflection gives only all or no sticking ticks.

## Preserve the room response when a player rolls a chord

Pete · [`pete_early_cardioids`](../../tests/fixtures/acceptance/room/early_cardioids.json) · [A01 — Choose a room for a spread chord](../inspiration/luthier2-experiments.md) · `luthier2_room`

### Description

Pete is choosing a microphone setup for a player who spreads some chords across several strings. The notes of a rolled chord arrive a few milliseconds apart, and counting them as separate beats can make the recording system choose a different room for the same rhythm. He checks how a short pulse sounds to microphones facing opposite directions when the same chords are played together or rolled. He needs consistent reflections without losing the distinction between slow and fast playing.

### Implementation

GroupedRoom selects absorption from five attacks spaced 100, 280, 550 or 1000 ms apart. RoomCaptureCompiler and RoomFieldArrivalAudio process a unit impulse for 40 ms through opposed cardioids at the same point. Retain the directional source and all first-order image delays in the 8 × 12 × 6 m room.

[`luthier_room.py`](../../src/submediant/luthier_room.py) · [`luthier_equipment.py`](../../src/submediant/luthier_equipment.py) · [`room_capture.py`](../../src/submediant/room_capture.py) · [`room_field_dsp.py`](../../src/submediant/room_field_dsp.py)

### Validation

For all twelve cases require relative early waveform error at most 1e−10 and at most 10% of the original, preserving exact matches. Keep dry samples, microphone identity, angles and direct bands unchanged, delay error at most 1e−10 frame and distinct responses at the two extreme spacings. This checks selection stability only.

**Control** — Compare simultaneous attacks with offsets of 0, 6, 16 ms and 0, 12, 28 ms under the original PerformanceRoom selector. Match archived relative response errors to a basis point and compare against one onset per group.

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

## Check cancellation while an instrument moves

Pete · [`pete_translating_patches`](../../tests/fixtures/acceptance/room/pete_translating_patches.json) · [BODY04 — Identify directional cancellation](../inspiration/luthier2-direction.md) · `luthier2_direction`

### Description

Pete is placing a microphone in front of an instrument that moves sideways as the musician plays. Two parts of the vibrating surface can push air in opposite directions. Even when the instrument is centered at the moment of recording, the waves left those parts earlier, when one was closer to the microphone. Pete checks whether this small difference leaves a faint signal where a single centered source would predict silence.

### Implementation

RoomCaptureCompiler.emission_position iterates the travel time for each patch at 0.5 m/s. Compile direct paths to an omnidirectional microphone one metre ahead and combine the full-precision delays and gains with unchanged signs.

[`room_capture.py`](../../src/submediant/room_capture.py) · [`room_capture_model.py`](../../src/submediant/room_capture_model.py)

### Validation

At five offsets and both sign choices, beat the collapsed error at 137, 681 and 2100 Hz. Require complex error below 1e−9 relative to one patch and delay error below 1e−10 frame. This models phase and spreading alone, without motion-dependent gain.

**Control** — Solve the positive travel distance from the quadratic for each patch and for a collapsed pair at the moving center. Check the center response to 1e−10 before comparing the two representations.

## Keep a guitarist’s picking hand the same distance from the bridge

Taloneth · [`taloneth_saddle_coordinate`](../../tests/fixtures/acceptance/saddle/coordinate.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is comparing two virtual guitars. A player can keep the picking hand still while shortening a string with the other hand, but a control expressed as a fraction of the vibrating string moves the pick when the player changes fret. That mistake could make a difference in hand position sound like a difference between instruments. He checks the position each model actually uses and looks for high notes where the requested position lies outside the model’s reach.

### Implementation

SaddleControl converts a distance in metres to a normalized guitar position. GuitarPhysicsCompiler generates modes for a 648 mm dimensional scale and the original normalized guitar assigned a nominal 650 mm length. Recover actual pluck position from two harmonic gains. Compare with Pajupilli’s measured stopped length and contact point at frets 0, 6 and 12 on all six strings at 130 and 91 mm.

[`saddle_control.py`](../../src/submediant/saddle_control.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`guitar_scale.py`](../../src/submediant/guitar_scale.py)

### Validation

Check 42 positions including six clamped cases. Require open pitch agreement within 0.01 Hz and length, external coordinate and both recovered native coordinates within 1e-10 m on their declared domains. The nominal scale converts coordinates only. It does not establish equal construction or sound.

**Control** — On each string, retaining a 0.2 fraction at fret 12 must miss 130 mm by over 60 mm. At fret 18 Pajupilli must clamp by over 10 mm and the native normalized model must reject the unreachable setting.

## Try the same guitar correction with a stationary picking hand

Taloneth · [`taloneth_saddle_transfer`](../../tests/fixtures/acceptance/saddle/transfer.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is assessing a correction that changes the tone of a virtual guitar to resemble another simulated instrument. A correction learned from one open string failed on other notes. He suspects that the models put the player’s hand in different places as the player changed fret. He keeps the pick 13 cm from the bridge and plays four new pitches, each on two strings. He compares the uncorrected sound with the original correction and a smoother version to see whether the same correction can serve a player who switches strings during a phrase.

### Implementation

SaddleControl converts each hand position for the unchanged ReferenceVoices pluck model. Compare the original 0.2 fraction with fixed distance at velocity 0.6. Reproduce dry power and check recovered geometry. FilterTransfer evaluates signed differences from independent vector-distance scores for the dry, original and smoothed renders. The original profile uses 2049 taps at 24 kHz. Private replay additionally checks matched Pajupilli processes, anchor and waveform hashes and spectral moments.

[`saddle_control.py`](../../src/submediant/saddle_control.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py) · [`luthier_reference_voices.py`](../../src/submediant/luthier_reference_voices.py) · [`spectral_energy.py`](../../src/submediant/spectral_energy.py) · [`reference_provenance.py`](../../src/submediant/reference_provenance.py) · [`filter_transfer.py`](../../src/submediant/filter_transfer.py) · [`equipment_dsp.py`](../../src/submediant/equipment_dsp.py) · [`luthier_acoustic_models.py`](../../src/submediant/luthier_acoustic_models.py)

### Validation

Each smooth fixed-distance shape error must improve by at least 15% relative to matched dry and never exceed either matched original or unchanged smooth. Preserve the refutation. Only MIDI 53 on string 3 and MIDI 56 on string 4 passed. Four missed the dry gate and five lost to the original correction. Require shape and magnitude errors within 1e-9 percentage points of the paired evidence, dry power within 1e-5 relative error, hand position within 1e-10 m, filter probe errors within 1e-12 and a change exceeding 0.09. This tests transfer across modeled notes, excluding physical guitar sound levels.

**Control** — Preserve the unchanged smooth render, matched dry sound and matched original correction as separate controls. Keep the open A calibration out of scoring. Reconstruct the smooth response independently using a cosine transform and compare impulse outputs with direct convolution.

## Identify which edge of a moving bow releases first

Taloneth · [`taloneth_edge_release`](../../tests/fixtures/acceptance/shear/edge_release.json) · [STR06 — Distinguish slip along the bow ribbon](../inspiration/luthier2-shear.md) · `luthier2_shear`

### Description

Taloneth is deciding whether a virtual bow needs separate groups of hairs across its width. During a stroke one edge can travel faster than the other. A single friction point would make the whole bow slip at once and hide a gradual release. He reverses the imposed speed difference while keeping the pressure fixed to see whether the earlier release follows the faster edge.

### Implementation

FlexibleRibbon distributes 0.45 or 1 N over two aligned supports of 1000 and 3000 N/m. Check both forces independently by solving for two deflections and head travel. RibbonShear advances the first contact at 24 kHz for 192 frames at a mean 0.11 m/s with 4, 8 and 16 bands over 10 mm, 2000 N/m total stiffness and 0.5 mm shear length. PMS and Pajupilli motivated the contact comparison.

[`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py) · [`ribbon_shear.py`](../../src/submediant/ribbon_shear.py)

### Validation

Require the faster edge to slip at least one frame early and the slower edge at least one frame late in both directions. Check common slip at frames 13 and 29, normal load error below 1e−9 N, normal imbalance below 1e−11 N and tangential imbalance at most 1e−8 N. Require under 2% RMS change from 8 to 16 bands. Match the original edge offsets in frames and RMS forces rounded to nN at every resolution. This tests imposed travel without returning string waves.

**Control** — Reverse a linear gradient from 60% to 140% of mean speed. Compare each edge with one analytical spring at the mean speed, capped at 0.8 times the first support load.

## Keep a straight bow stroke unchanged when dividing the hair

Taloneth · [`taloneth_uniform_hair`](../../tests/fixtures/acceptance/shear/uniform_hair.json) · [STR06 — Distinguish slip along the bow ribbon](../inspiration/luthier2-shear.md) · `luthier2_shear`

### Description

Taloneth is refining a virtual bow by splitting its hair into narrower bands. When every part moves at the same speed he expects the same resistance as a single broad contact. He checks both a light stroke and a firmer one because artificial differences between the edges could be mistaken for a change in playing technique.

### Implementation

FlexibleRibbon distributes 0.45 or 1 N over two aligned supports of 1000 and 3000 N/m. Check both forces independently by solving for two deflections and head travel. RibbonShear advances the first contact at 24 kHz for 192 frames at a mean 0.11 m/s with 4, 8 and 16 bands over 10 mm, 2000 N/m total stiffness and 0.5 mm shear length. PMS and Pajupilli motivated the contact comparison.

[`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py) · [`ribbon_shear.py`](../../src/submediant/ribbon_shear.py)

### Validation

Require force within 1e−8 N and both edges within one frame of the common release. Check common slip at frames 13 and 29, normal load error below 1e−9 N, normal imbalance below 1e−11 N and tangential imbalance at most 1e−8 N. Require under 2% RMS change from 8 to 16 bands. Match the original edge offsets in frames and RMS forces rounded to nN at every resolution. This tests imposed travel without returning string waves.

**Control** — With uniform speed the neighboring springs should exert no net shear. Compare every sample with an analytical spring at the same speed, capped at 0.8 times the first support load.

## Recover a wave trapped in a closed brass valve loop

Taloneth · [`taloneth_branch_return`](../../tests/fixtures/acceptance/slide/branch_return.json) · [WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient](../inspiration/luthier2-trombone.md) · `luthier2_trombone`

### Description

Taloneth is designing a virtual brass instrument whose valve can briefly disconnect a loop of tubing. A pressure pulse inside the loop can still bounce between its closed ends. Erasing it could hide a second attack when the player opens the valve again. He varies the tube, the time of reopening and the rate of loss to check when the pulse emerges, at which end and with how much energy.

### Implementation

SlidePackets injects a 1 W pulse lasting one frame at 34.4 kHz through ValveScattering, advances its amplitude under loss and reverses direction at each rigid seal. It records stored energy at reopening and measures the outgoing pressure and energy at the first available exit.

[`wind_motion.py`](../../src/submediant/wind_motion.py) · [`wind_valve.py`](../../src/submediant/wind_valve.py)

### Validation

In all eight P13a and P54b cases require exact frames and exits, relative pressure error at most 1e−8, storage, return, loss and balance errors at most 1e−12 J and better return estimates than the silent control. These ideal seals and matched outlets exclude leakage.

**Control** — A fresh valve query in silence returns zero energy. Independently count complete traversals at 344 m/s, use odd counts for the far end and predict decay by the exponential of twice the amplitude loss rate. Convert energy to pressure using air density 1.2 kg/m³.

## Follow pressure packets through a reversing trombone slide

Taloneth · [`taloneth_elbow_work`](../../tests/fixtures/acceptance/slide/elbow_work.json) · [WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient](../inspiration/luthier2-trombone.md) · `luthier2_trombone`

### Description

Taloneth is checking a virtual trombone during a fast change of direction. The player can start pulling the slide back before an outgoing sound reaches the bend. Using the position at launch could predict the wrong timing and even the wrong direction of energy exchange. He sends short pulses before and after the turn and compares them with a held slide.

### Implementation

SlidePackets follows both ends of a 1 W packet to the moving bend on a 34.4 kHz grid, interpolates the crossing and measures the change in duration. The bend velocity and incident and reflected momentum give the work done on the wave.

[`wind_motion.py`](../../src/submediant/wind_motion.py)

### Validation

Across eight WIND03 and P54b paths require both work signs, travel within 1e−10 s, compression within 1e−8, work and energy balance within 1e−12 J and stationary path within 3.44e−8 m. All three sums of absolute errors must fall. Each narrow packet meets a bend at constant velocity.

**Control** — Freeze tube length at launch with unchanged duration and zero work. Independently intersect the wave with the correct straight segment of the motion at 344 m/s. Predict compression from the relative speeds and work from the energy change. Check that a stationary 10 mm extension lengthens the two legs by 20 mm in total.

## Locate a possible register change between two fingerings

Taloneth · [`taloneth_pad_transition`](../../tests/fixtures/acceptance/slide/pad_transition.json) · [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`

### Description

Taloneth is investigating why a virtual woodwind might favor a higher note while a player changes fingering. One finger lifts while another closes a hole, and a brief overlap can change the air column even though all three movements end with the same final fingering. He compares lifting first, closing first and moving together to find when the upper resonance lies closer to the driving frequency.

### Implementation

Ramp schedules two linear changes in open area on a 430 mm tube. BoreSolver propagates pressure and flow through the open and covered parts of four holes. Following OpenWInD’s use of multiple peaks, compare the first two impedance maxima with a 600 Hz drive every 2 ms through 16 ms.

[`wind_motion.py`](../../src/submediant/wind_motion.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across 27 MOVE23 snapshots require reproducible readings, moving area within 1e−9 mm², first peak within 0.5 Hz and every register label correct, including three upper selections. These passive peaks cannot establish played pitch.

**Control** — Instantly setting the final fingering misses 20 snapshots. Independently tabulate quarter-area increments and solve six nodal flow balances at unit inlet flow on a 0.5 Hz grid with the terminal impedance divided by nine.

## Distinguish slide arrival from the start of the intended brass note

Taloneth · [`taloneth_slide_attack`](../../tests/fixtures/acceptance/slide/slide_attack.json) · [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`

### Description

Taloneth is diagnosing a late attack on a virtual brass instrument. The player can reach the right slide position while their lips still favor a higher note. A delayed tongue release or breath can hide that brief higher sound. He changes these three timings independently to distinguish when a wave returns, when any note starts and when the intended note starts.

### Implementation

Ramp moves the hand 35 mm over 40 ms and SlidePackets tracks a wave to the moving bend. WindControls advances two pressure envelopes at 24 kHz toward 1 Pa when selected and zero otherwise. Measure the 0.5 Pa crossings and remaining upper pressure at hand arrival. Chimera Brass motivated separating hand and tube travel.

[`wind_motion.py`](../../src/submediant/wind_motion.py)

### Validation

For eight MOVE24 paths require the same measurements across both block sizes, return within 1e−9 s, exact onset and arrival frames, exact upper labels, upper pressure within 1e−8 Pa and destination within 1e−8 Hz of 172 Hz. Threshold crossings in this reduced model do not establish autonomous lip oscillation.

**Control** — Immediately playing the lower note at the final length misses all eight paths. Independently solve the wave intersection and exponential threshold times for immediate or 40 ms tongue release, breath supply and lip change.

## Balance opposing waves at a change in tube width

Taloneth · [`taloneth_step_power`](../../tests/fixtures/acceptance/slide/step_power.json) · [WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient](../inspiration/luthier2-trombone.md) · `luthier2_trombone`

### Description

Taloneth is assembling a virtual brass instrument from tubes of different widths. A wave from the mouthpiece can meet a returning wave at their joint. A wrong sign or level could make the joint feed energy back into the instrument. He changes the width and reverses the returning pressure to check what each side receives.

### Implementation

SlidePackets converts pressure into waves normalized by the square root of the tube impedance. It scatters them at a lossless joint and converts back to signed pressure. Measure each inward power from incident and outgoing squared pressures.

[`wind_motion.py`](../../src/submediant/wind_motion.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Across 12 XA08 cases require signed pressure errors within 1e−8 Pa, each port power and their sum within 1e−16 W of target and lower summed worst port error than simple exchange. This joint has no storage or motion.

**Control** — Independently solve pressure continuity and zero net inward volume flow for a 1 Pa incident wave paired with four opposite inputs. Compare against exchanging the two waves unchanged, which is correct at equal areas.

## Keep air column pressure between tongued notes

Taloneth · [`taloneth_tongue_gap`](../../tests/fixtures/acceptance/slide/tongue_gap.json) · [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`

### Description

Taloneth is checking repeated notes on a virtual wind instrument. A player can briefly stop the air with their tongue while keeping breath pressure steady. Restarting the pipe from silence could weaken the next attack. He compares short and long closures at fixed fingering to see how much of the earlier note remains when the tongue releases.

### Implementation

Following Aulos’s emphasis on re-entry, WindControls advances mouth and pipe pressure from 1 Pa using fourth-order Runge–Kutta at 24 kHz. Keep the supply steady and close only the gate into the pipe. Measure before release and 4 ms later.

[`wind_motion.py`](../../src/submediant/wind_motion.py)

### Validation

Require all three P43a gaps to defeat a fresh start, match pressure within 1e−8 Pa and agree exactly between 127-frame and whole-run buffers. The pressure envelope cannot predict wave phase.

**Control** — A fresh pipe envelope starts from zero on release. Independently calculate exponential decay during closure and recovery toward 1 Pa with a 20 ms time constant.

## Separate a breath interruption from tonguing and output muting

Taloneth · [`taloneth_wind_gap`](../../tests/fixtures/acceptance/slide/wind_gap.json) · [MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath](../inspiration/luthier2-wind-gesture.md) · `luthier2_wind_gesture`

### Description

Taloneth is designing controls for pauses in a virtual wind performance. A player stopping their breath changes the air supply, a tongue closure blocks that supply at the pipe and an engineer muting the output leaves the air moving. Treating all three alike could give the wrong strength to the next note. He measures mouth, internal and audible pressure through each pause and checks recovery.

### Implementation

WindControls integrates coupled mouth and pipe envelopes from 1 Pa at 24 kHz by fourth-order Runge–Kutta. Change supply, gate or output gain independently and sample immediately before release and 4 ms later.

[`wind_motion.py`](../../src/submediant/wind_motion.py)

### Validation

All nine P43b cases must reject a fresh start, match pressure within 1e−8 Pa and agree across both block sizes. The model omits phase and oscillating reeds.

**Control** — Compare a fresh pipe restart with analytical pressure decay for tongue closure, superposed falling and rising steps through two pressure stages for breath interruption and unchanged internal pressure for muting.

## Carry the vibrating string through a switch to plucking

Taloneth · [`taloneth_bow_flight`](../../tests/fixtures/acceptance/slip/bow_flight.json) · [MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking](../inspiration/luthier2-bow-travel.md) · `luthier2_bow_travel`

### Description

Taloneth is checking a cello phrase where a bouncing bow leaves the string and the player next plucks it with a finger. The string can still be moving when the finger arrives. Erasing that motion would give every pluck the same starting point. He changes the bounce height and the time taken to reach the string to check that the next attack inherits the right motion.

### Implementation

Resolve a sautillé stroke and a pluck on the same string with BowedPerformer. Use BowMotion.flight for the return and BowMotion.advance for a freely decaying 110 Hz mode through flight and transfer, starting in each of four quarter-cycle phases.

[`bow_motion.py`](../../src/submediant/bow_motion.py) · [`bowed_performance.py`](../../src/submediant/bowed_performance.py)

### Validation

Require exact flight and pluck frames, contact fraction and state errors below 1e−9, and less error than reset in all 16 MOVE19 cases across three block sizes. This checks a single free mode before contact.

**Control** — Ballistic flight under 10 m/s² lasts 480 or 960 frames at 24 kHz. Compare the fraction of the bounce spent in contact with 240 divided by dwell plus flight. Compare the two vibration components with an analytic damped rotation and a reset to zero.

## Find the first frame that runs out of bow

Taloneth · [`taloneth_hair_travel`](../../tests/fixtures/acceptance/slip/hair_travel.json) · [MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking](../inspiration/luthier2-bow-travel.md) · `luthier2_bow_travel`

### Description

Taloneth is checking whether a virtual cellist can play two joined notes without running out of bow. Starting near the tip leaves little hair for another outward stroke. A quieter second note can still use the same length of hair, while a reversal brings the hand back. He tries three starting positions so that he can see when a phrase needs a different starting point, even if it ends comfortably within reach.

### Implementation

Resolve the two gates with BowedPerformer and advance BowMotion.move through each direction at 600 mm/s on a 600 mm bow across three block sizes.

[`bow_motion.py`](../../src/submediant/bow_motion.py) · [`bowed_performance.py`](../../src/submediant/bowed_performance.py)

### Validation

Require the same final position, turn count and first overrun frame for every partition of all nine MOVE17 paths. A return to the start must retain any earlier overrun.

**Control** — At 24 kHz each 4800-frame gate consumes 120 mm. Starting at 540 mm leaves exactly 2400 frames before reaching the tip. Record zero if the bow never goes past it.

## Check that both hands can make the next cello note

Taloneth · [`taloneth_hand_schedule`](../../tests/fixtures/acceptance/slip/hand_schedule.json) · [MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking](../inspiration/luthier2-bow-travel.md) · `luthier2_bow_travel`

### Description

Taloneth is preparing a cello part that alternates between crossing to a new string and sounding two strings together. A score can ask the bow to turn too fast or ask the same finger to stop two strings at once. A finger that lands just before the bow arrives may still need time to settle. He checks which hand needs a different movement before changing the notes.

### Implementation

Use BowedPerformer for string assignments and crossing windows. BowMotion.coordinate checks angle, finger use and landing time, while FlexibleRibbon divides normal force between contacts. Advance signed travel for the same schedule.

[`bow_motion.py`](../../src/submediant/bow_motion.py) · [`bowed_performance.py`](../../src/submediant/bowed_performance.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

Require exact conflict names, lead and travel for all six MOVE18 schedules across three block sizes. Angle and load errors must be below 1e−9 rad and 1e−9 N respectively. These are synthetic constraints for checking plans.

**Control** — A 216-frame handoff at 20 radians per second permits a 0.14 radian turn but excludes 0.28. A finger needs 120 frames of lead. Equal supports share the 0.6 N load and simultaneous notes consume one gate of bow travel.

## Check when a bowed string releases once per cycle

Taloneth · [`taloneth_sustained_slip`](../../tests/fixtures/acceptance/slip/sustained_slip.json) · [STR04 — Feel the string return under the bow](../inspiration/luthier2-slip.md) · `luthier2_slip`

### Description

Taloneth is deciding how much pressure to apply to a virtual cello for a steady note. The bow hair briefly grips and releases the moving string. A string that never settles into that rhythm or slips several times each cycle may respond very differently to the same stroke. He varies pressure, speed and distance from the bridge to see whether a faster string model preserves those distinctions and stops driving the string when the bow lifts.

### Implementation

Compare ReturningBow at 80 samples per period with a fixed-end displacement grid at 160 and 320 on a 220 Hz string. Count releases above 1e−9 m/s in cycles 10–30, then lift in cycle 31. Compare the first eight bridge harmonic power shares with the fine grid and the prescribed cello A string from PhysicsHarmonicFactory.

[`bow_motion.py`](../../src/submediant/bow_motion.py) · [`bowed_physics.py`](../../src/submediant/bowed_physics.py)

### Validation

Require at least 18 stable cells out of 24, at least 90% agreement there and zero drive after lift. Check the historical RMS and total variation diagnostics separately. These aligned ideal contacts cannot establish acoustic realism or assign slip labels to the prescribed source.

**Control** — Read labels by increasing load, then speed, then distance. N means fewer than 11 releases, O means 19–23 with exactly one release in at least 18 cycles, M means more than 23, and I covers the rest. The archived STR04 table fixes the reference labels independently of the candidate.

## Locate detuning near the bridge

Taloneth · [`taloneth_clamped_return`](../../tests/fixtures/acceptance/spatial/clamped_return.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is moving a virtual bow close to the bridge to change a note’s color. The short section of string may have less travel time than the simulation can represent. If the delay is rounded up, the entire string can sound flat. He checks which positions change the loop tuning before adjusting the player’s pitch.

### Implementation

Solve the phase condition across both fractional segments, registered returns and a single loss pole at requested pitches of 200 and 600 Hz.

[`bow_spatial.py`](../../src/submediant/bow_spatial.py) · [`tine_response.py`](../../src/submediant/tine_response.py)

### Validation

Require under 0.01 cent error, over 5 cents flattening at the shortest segment and a change below 0.01 cent at the ordinary position. This checks the linear loop alone.

**Control** — Compare three positions with and without the two-sample segment floor against direct complex frequency responses. Keep the ordinary position as a negative control.

## Follow a sliding finger across a coupled string pair

Taloneth · [`taloneth_sliding_network`](../../tests/fixtures/acceptance/spatial/sliding_network.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a guitar in which pressing one string can set another ringing through a shared support. A stationary finger could match one note but miss how the neighboring string responds during a slide. He wants to predict the motion of the fingertip and both strings on a slide in a direction that he kept out of calibration.

### Implementation

Move a spring contact along the first of two stiff strings joined at a single point. Compare the first 384 samples of midpoint and finger displacements at 24 kHz.

[`bow_spatial.py`](../../src/submediant/bow_spatial.py)

### Validation

Require under 1% relative error per channel on each trajectory. Parking must cost over 5% on both moving first strings. The disconnected second string must be silent.

**Control** — Use a fixed finger and two trajectories from the original NESS network, holding out the slide toward the nut. Repeat with a parked finger and a disconnected spring.

## Check two directions of bow motion and a sealed plate

Taloneth · [`taloneth_spatial_modes`](../../tests/fixtures/acceptance/spatial/spatial_modes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to simplify a bowed instrument while keeping the motion that a microphone might miss. The bow pushes the wire down and drags it sideways. A wooden plate stretches and compresses the air beneath it. If the simpler equations omit one of these effects, he could tune the wrong part of the instrument. He checks the wire and the plate independently before trying to connect them.

### Implementation

Use a complete sine basis to predict normal and sideways wire displacement and a plate receiver under two launch speeds. Use uniform sealed pressure and a global stretching term.

[`bow_spatial.py`](../../src/submediant/bow_spatial.py)

### Validation

Require relative errors below 1e-7 and changes above 0.001 when each mechanism is removed. The pressure check excludes spatial air modes.

**Control** — Compare 512 samples per trace against independent spatial finite differences. Remove bow friction, stretching and sealed pressure one at a time.

## Distinguish bow rebound from static load sharing

Taloneth · [`taloneth_stick_crossing`](../../tests/fixtures/acceptance/spatial/stick_crossing.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a performance that moves a bow across adjacent strings and back. A static load split assumes the stick settles immediately. If the stick rebounds, the player could lose contact or hear a second attack after leveling the bow. He needs the timing of contact and the strength of residual force before deciding whether static pressure is enough.

### Implementation

Sweep one tilt cycle at 40 and 60 Hz under 1 N. Compare two unilateral supports with a damped stick against a flexible ribbon in equilibrium at the same angle.

[`bow_spatial.py`](../../src/submediant/bow_spatial.py) · [`luthier_ribbon.py`](../../src/submediant/luthier_ribbon.py)

### Validation

Require at least two transitions per string, a timing change of one frame per sweep or more, nonnegative loads and residual RMS above 0.001 N versus static deviation below 1e-10 N. Require refinement below 0.5%.

**Control** — Check lift and return on both strings. Compare total force over the first five milliseconds after leveling and repeat at double integration resolution.

## Hear the effect of resistance in the tube beneath an oboe reed

Taloneth · [`taloneth_staple_attack`](../../tests/fixtures/acceptance/staples/staple_attack.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is matching the start of a digital oboe note. The narrow metal tube under the reed, called the staple, can restrict the air entering the bore. The reference instrument normally leaves this loss switched off. He wants to know whether his model can reproduce what happens when he enables the restriction without changing how hard the player blows. He compares the sound at the bell during the same attack at three loss settings, including one he kept aside.

### Implementation

Drive StapleMotion with a prescribed breath and opening on the lowest key. The injected BellTransfer supplies the returning pressure and outlet flow responses. Measure the differentiated flow in six consecutive windows.

[`staple_motion.py`](../../src/submediant/staple_motion.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

At 48 kHz require relative error below 1e-4 in each 1024-frame vector of RMS and three complex projections at loss coefficients 0, 0.5 and the reserved 2. The zero-loss substitution must exceed 5% error. Scope is the closed-hole attack with turbulence and tuning offsets disabled.

**Control** — Compare with observations from the pinned Oscilla TypeScript voice. Reusing the default zero-loss response for the reserved setting must miss at least one window.

## Locate brightness added along a brass tube

Taloneth · [`taloneth_crest_travel`](../../tests/fixtures/acceptance/starts/crest_travel.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a virtual brass instrument that becomes brighter when a player blows hard. The lips can already produce that brightness before sound enters the tube. He tracks a pressure crest inside the bore to learn whether travel itself can explain harmonic growth and to avoid adding the same effect twice.

### Implementation

Transmit one 500 Hz cycle at 100, 2000 and 4000 Pa to four stations from zero to two metres. Measure peak timing after subtracting linear flight time and the second harmonic relative to the first.

[`brass_attack.py`](../../src/submediant/brass_attack.py)

### Validation

Across 12 pre-shock cases require rising harmonic ratio with distance, error at most 0.0001 in amplitude ratio and 2 samples in crest position at 512 kHz.

**Control** — Compare against frozen lossless Bessel–Fubini predictions. Match the exit ratio with brightness at the lips alone and at the exit alone. Both must miss all six intermediate ratios.

## Identify the missing brilliance of a hybrid brass attack

Taloneth · [`taloneth_hybrid_start`](../../tests/fixtures/acceptance/starts/hybrid_start.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a virtual brass voice that responds to saturation like the Brazz synthesizer. A note that arrives on time but loses its bright edge can disappear under a loud ensemble. He compares the start and upper spectrum at several drive settings to decide whether the local hybrid voice can substitute for that reference.

### Implementation

Render the local lip and ramp hybrid at drive 0.2, 0.8 and held-out 0.5. Measure a half-second middle C against the dry Brazz voice before master effects.

[`brass_attack.py`](../../src/submediant/brass_attack.py) · [`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

Preserve the refutation on all three rows. The local power fraction above 2 kHz falls short by more than 0.05 absolute despite onset within 10 ms, four of five early labels matching, no adjacent wrong harmonics and five intended final windows on each side.

**Control** — Reduce drive by 10% to check sensitivity and compare the original output with frozen independent Brazz attacks.

## Check the first breath of a trumpet

Taloneth · [`taloneth_lip_start`](../../tests/fixtures/acceptance/starts/lip_start.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a virtual trumpet for a breath controller. A player can land on an upper harmonic and recover so quickly that a check of the sustained note alone would miss the mistake. He compares the first moments at several blowing pressures with the Openhorn trumpet simulation to decide whether a simpler lip model is useful for rehearsing clean entrances.

### Implementation

Drive the reduced lip mode at the measured mouth pressures for breath 64, 96 and held-out 80. Measure the onset, 25 ms register labels and late high-frequency power for a half-second middle C.

[`brass_attack.py`](../../src/submediant/brass_attack.py) · [`wind_excitation.py`](../../src/submediant/wind_excitation.py)

### Validation

All three onsets must agree within 10 ms and the fraction above 2 kHz within 0.05 absolute. Record the darker local tone. Match four of five early labels, reject adjacent wrong harmonics and require the final five intended on each side.

**Control** — Compare with independent Openhorn renders and reduce each pressure by 10% to detect an unresponsive oscillator.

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

## Time a harp release independently of its sound

Taloneth · [`taloneth_harp_markers`](../../tests/fixtures/acceptance/stringports/bridge_clock.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is trying to tell why a plucked harp note starts with a sharp knock. The nail slips off the string and the wooden board starts ringing so close together that either could explain a bright attack. If he guesses the times from the sound he is trying to explain, he could fit the wrong cause. He reads both event markers in a harp simulator, measures how its body responds to separate pushes and checks whether the recorded bridge inputs predict the actual board output. He sets aside a longer pull to test whether the same timing rule still works.

### Implementation

BridgeTransfer reads two event channels and convolves the two simultaneous PMS body drives with their independently measured responses from rest.

[`string_ports.py`](../../src/submediant/string_ports.py)

### Validation

Require exact zero-based wood trigger and nail decay frames for 240 and 324 sample pulls at 48 kHz. Require relative L2 error below 1e-8 and delayed error above 1e-4 in both cases. Only the simulator clock and isolated board are qualified.

**Control** — A one-frame delay must break waveform agreement even if the two event times coincide.

## Locate the signal before correcting a guitar pickup

Taloneth · [`taloneth_guitar_axes`](../../tests/fixtures/acceptance/stringports/guitar_ports.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to know whether a guitar sounds different because of the string or because of how its motion is heard. One simulation follows the wooden body where the strings pull on it. Another senses a moving section of string with a magnetic pickup. Treating those signals as interchangeable could lead him to change a good string to compensate for the wrong sensor. He tests both directions of a bridge push and checks which vibrations the pickup reinforces or cancels. The results tell him whether he can compare the two signals directly.

### Implementation

Use BridgeTransfer with measured Pajupilli forces and axis responses. Compare the native GuitarPhysicsCompiler with independent integration over the pluck and pickup.

[`string_ports.py`](../../src/submediant/string_ports.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

Require immediate body response and relative errors under 1e-4 for reconstruction and 1e-5 for polarity. Keep eight signed gains per key within 1e-10 of quadrature and 128 positive electrical taps. Retain original responses within 1e-12. No common force scale is established.

**Control** — Reverse the impulses and require cancellation. The wrong polarity or a shifted body kernel breaks the signed reconstruction.

## Join two pitches without a second pick

Taloneth · [`taloneth_cedar_linked_attack`](../../tests/fixtures/acceptance/strings/cedar_linked_attack.json) · [MOVE16 XS05 — Join notes without repicking](../inspiration/luthier2-legato.md) · `luthier2_legato`

### Description

Taloneth is evaluating a virtual electric guitar for a phrase a player picks just once. The finger then changes pitch while the string keeps ringing. A fresh attack at each written pitch would make a smooth gesture sound like separately picked notes. He compares a long slide, several joined slides and a bend in both directions, checking for one pick contact and continuous vibration all the way to the target pitch.

### Implementation

ExpressiveCedarBank builds Cedar release pitch knots and handling events. The observer samples pitch_phase and counts the first frame beyond each half-semitone threshold. The observer also reads contact events, terminal age and accumulated phase at every sample.

[`cedar_native.py`](../../src/submediant/cedar_native.py) · [`string_handling.py`](../../src/submediant/string_handling.py) · [`guitar_candidate.py`](../../src/submediant/guitar_candidate.py)

### Validation

For the native MOVE16 slide and bend controls require one pick contact, age 1230 frames, the requested terminal MIDI pitch and phase mismatch below 1e−9 rad. Separate stories compare hammer-ons, pull-offs and mute-position energy.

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

Require the compiled frequency rounded to 164853 mHz. Check incoming and final energies at ages 0, 18, 36 and 54 frames to the nearest pJ. This validates the free comparator only. Separate contact stories add finger resistance and pick separation.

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

Taloneth is assessing whether a guitar recording can blend into a version with a fault while the same note keeps ringing. If the two recordings differ sharply, forcing a quick blend can create a sudden jump. Before choosing a switch time, he examines the upcoming samples of both recordings to see whether a complete blend can fit within a limit on each step. He shortens the window until the available time is insufficient. He then checks whether an automatic blend can reach that bound without introducing a larger jump than the existing fade.

### Implementation

StringSessions resolves fresh family and fault guitar candidate factories. Apply SmoothSwitch weights offline at each absolute start to two independent filtered recordings. This measures the envelope separately from scheduled playback. For each upcoming sample divide one tenth of the abrupt contribution by the absolute history difference and cap at 1/120. A zero difference admits the full cap. BoundedSwitch allocates larger weight increments at smaller differences. Check both endpoint histories, then use independent bisection on total capacity to locate the smallest feasible peak.

[`luthier_fault.py`](../../src/submediant/luthier_fault.py) · [`luthier_strings.py`](../../src/submediant/luthier_strings.py) · [`luthier_family_config.py`](../../src/submediant/luthier_family_config.py)

### Validation

Require capacity above one at all 320 RE06 positions with 480 frames of lookahead and below one on the short control. At each full window require monotone completion, increments at most 1/120 within 1e−14 and peak within 1e−14 full scale of the bound. Never exceed 0.0001 full scale, one tenth of the abrupt jump or the cosine peak plus 1e−14. Require a strict improvement in each condition. This assumes offline access to both histories.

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

**Control** — Use the abrupt difference at each start and the per-group counts frozen by the CORE05 comparison at dec7828. Check each pair of endpoint hashes against fresh static banks on the same platform, confirm mint is seed-independent and match each archived W01 abrupt step at frame 601 to the nearest trillionth of full scale. A constant endpoint or unchanged abrupt switch cannot improve the worst step.

## Keep independent wind supplies isolated under load

Taloneth · [`taloneth_chest_isolation`](../../tests/fixtures/acceptance/supply/chest_isolation.json) · [AIR05 — Share a finite air supply](../inspiration/luthier2-supply.md) · `luthier2_supply`

### Description

Taloneth wants to model a drone, a sustained note that continues while a player adds and releases other notes. A shared air chamber can make the drone respond to a new note. With separate supplies, he needs to rule out a wiring error that could sound like an expressive effect. He opens a second outlet, then watches both pressures to check that the loaded supply dips while the drone’s supply stays steady.

### Implementation

Inspired by PMS drone synthesis, use WindSupply.trace with two independent regulated circuits. Each supplies 200 mL/s. Open another outlet on the second for 120 ms at 100 or 300 mL/s for each chest, bag and bellows setting.

[`air_supply.py`](../../src/submediant/air_supply.py)

### Validation

Across all 921 millisecond samples require zero deviation at the isolated outlet and zero difference between loaded and shared pressures. Match each archived peak sag to 0.01 Pa. These synthetic controls assume completely separate regulators.

**Control** — Repeat each demand with a common supply. The loaded circuit must reproduce this nonzero pressure drop even when the sustained circuit is isolated.

## Measure how long a shared wind supply takes to recover

Taloneth · [`taloneth_chest_recovery`](../../tests/fixtures/acceptance/supply/chest_recovery.json) · [AIR05 — Share a finite air supply](../inspiration/luthier2-supply.md) · `luthier2_supply`

### Description

Taloneth is deciding how to model an instrument where one pipe keeps sounding while a player opens a second pipe. Both draw air from a local chamber fed by a regulated reservoir. A temporary shortage may persist after the second pipe closes. He opens and closes the second outlet, measures the pressure drop at the held pipe and times how long it takes to regain steady pressure.

### Implementation

Following Pajupilli’s separation of reservoir and chamber, WindSupply.trace advances both pressures every 0.5 ms. Sustain 200 mL/s on a chest, bag or bellows, add 100 or 300 mL/s for 120 ms and sample every millisecond through 920 ms.

[`air_supply.py`](../../src/submediant/air_supply.py)

### Validation

Require smaller sag and recovery errors than fixed wind, at most 0.01 Pa trace error and at most 1 ms recovery error. Recovery begins when pressure stays within 5% of peak sag after closure. Match archived sag to 0.01 Pa, flow loss to 1 µL/s and recovery tick for all six synthetic loads. This measures delivered wind only.

**Control** — A fixed regulator predicts zero sag and immediate recovery. Independently integrate both balances with DOP853 at maximum steps of 4 and 2 ms. Halving the step must change pressure by less than 1e−6 Pa and preserve the recovery tick.

## Measure leakage around a free reed as it crosses the plate

Taloneth · [`taloneth_tongue_flow`](../../tests/fixtures/acceptance/supply/tongue_flow.json) · [AIR06 — Account for flow around a reed](../inspiration/luthier2-clearance.md) · `luthier2_clearance`

### Description

Taloneth wants to estimate how much air a player spends on a free reed. Its metal tongue swings through a slot. Even when the tip is level with the plate, air can escape through the small clearance around its edges. Treating that position as a seal would understate the breath needed. He holds the tip above, level with and below the plate, then measures how much air passes in each direction.

### Implementation

Following the Sheng simulator’s static setup, FreeReed.opening integrates the two sides with 32 Gauss points. FreeReed.flow uses ReedSolver.flow at ±600 Pa for offsets −100, −10, 0, 10 and 100 µm and three clearances.

[`air_supply.py`](../../src/submediant/air_supply.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require correct nonzero signed flow and relative error at most 1e−8 against the exact opening for all 30 positions and directions, improving on tip alone. Match archived flow at the plate to 0.0001 mL/s. The tongue is stationary throughout.

**Control** — Use the exact integral for a straight tongue in a thin plate and air density 1.2 kg/m³. A sealed plate passes zero flow at zero offset. A tip opening alone omits both side gaps.

## Locate the pressure where a free reed begins to grow

Taloneth · [`taloneth_tongue_onset`](../../tests/fixtures/acceptance/supply/tongue_onset.json) · [AIR06 — Account for flow around a reed](../inspiration/luthier2-clearance.md) · `luthier2_clearance`

### Description

Taloneth wants a reed instrument to respond when the player gently increases breath. A tiny vibration can fade away at low pressure and grow into a note at higher pressure. Ignoring air that escapes along the sides of the tongue could make gentle notes too difficult to start. He gradually raises blowing and drawing pressure, records where each tongue’s vibration starts to grow and compares those thresholds with a model that counts only the tip.

### Implementation

Following PMS and Pajupilli, FreeReed.mode linearizes displaced flow and duct inertia for one tongue. At each gap, raise pressure magnitude from 1 to 1001 Pa in 10 Pa steps. Blowing selects 280 Hz and drawing 335 Hz. Interpolate the sole transition from decay to growth.

[`air_supply.py`](../../src/submediant/air_supply.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Match archived reference and tip interpolations to 0.01 Pa. Beat the tip error in every case and stay within 1 Pa of the full reference. The quasistatic grid resolves physical onset only to a 10 Pa bracket and excludes fast attacks.

**Control** — Find the corresponding root nearest the active frequency using a characteristic polynomial, first with the exact integrated slot and then with tip area alone.

## Measure pitch changes from loading a second reed

Taloneth · [`taloneth_tongue_span`](../../tests/fixtures/acceptance/supply/tongue_span.json) · [AIR06 — Account for flow around a reed](../inspiration/luthier2-clearance.md) · `luthier2_clearance`

### Description

Taloneth is deciding whether a harmonica model needs both reeds in an air channel even when the player drives only one. A neighbouring tongue can displace air and change the pitch of the growing vibration. He holds breath pressure steady, gradually increases the second tongue’s contribution and measures the resulting pitch range. That tells him how much variation this interaction alone can explain before he attributes bends to the player’s mouth shape.

### Implementation

Following Pajupilli’s paired reeds, FreeReed.mode couples two tongues through duct pressure. Sweep passive participation from zero to one by tenths at ±600 Pa for three gaps. Follow the growing mode nearest the driven 280 or 335 Hz tongue and convert its frequency range to cents.

[`air_supply.py`](../../src/submediant/air_supply.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require growth at all eleven loads, improvement over zero span, and at most 0.001 cent error in span and zero-load pitch. Match archived reference spans to 0.001 cent. This describes small vibrations and does not establish a playable bend limit.

**Control** — An isolated tongue predicts zero span. Calculate an independent span and zero-load pitch from the characteristic polynomial with exact side integration. Compare pitch at zero participation with both this reference and a model with the partner removed.

## Locate a piano rib before rotating its wood grain

Taloneth · [`taloneth_board_grain`](../../tests/fixtures/acceptance/support/board_grain.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to stiffen a virtual piano soundboard. A rib reinforces the board while a bridge delivers the strings’ vibrations. If a model puts rib material on the bridge instead, a change in vibration could come from misplaced mass. He checks where added mass goes, then rotates the grain without changing the mass and measures how fast the board moves when driven at several points.

### Implementation

Use a panel constrained to normal motion with linear triangular elements. Add 100 kg/m³ to the rib only and measure the integrated mass before perimeter constraints. With the original density, drive each interior point with one newton at three frequencies for each grain angle.

[`piano_support.py`](../../src/submediant/piano_support.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require all 24 velocity columns within 1e-9 relative, reciprocity within 1e-12 m/(N s), nonnegative driving conductance and wrong-port errors above 1%. Require a 0.45 kg rib increment within 1e-12 kg, the erroneous increment on the bridge, identical mass on rotation and over 1% mobility change.

**Control** — Check the fan455 tag mismatch with a bridge-only negative control. Compare the direct solution against isolated fan455 PlateModel entries solved by modal expansion on an explicitly routed local mesh, reserving the upper row of ports. Rotate the force location as a negative control.

## Distinguish a key or pedal impact from its housing sound

Taloneth · [`taloneth_control_stops`](../../tests/fixtures/acceptance/support/control_stops.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adding the thump of a piano key and pedal reaching their stops. A player can lift a foot quickly after pressing slowly, and the case may still be ringing when a control returns. He wants the two speeds to set the separate impacts and the listener’s distance to affect only the sound. A slight reversal of the foot halfway through a stroke should not engage and release the pedal repeatedly.

### Implementation

Sweep press and return speeds independently on a key and pedal. Use elapsed travel for switch and impact timing. Send the signed impulses to a damped 220 Hz housing mode and measure its pressure for 20 ms after return, retaining both impacts.

[`piano_support.py`](../../src/submediant/piano_support.py)

### Validation

Require 18 opposite-signed pairs with impulse and timing errors below 1e-12 N s and seconds, pressure error below 1e-8 relative and halving within 1e-12 Pa. Require four transitions instead of the twelve with one threshold.

**Control** — Compare with momentum and distance divided by speed, then with the analytic acceleration of an underdamped oscillator. Double the listening distance. Reverse travel across the midpoint in both switch states and repeat with a single threshold.

## Separate tine decay from tonebar beating

Taloneth · [`taloneth_tine_bar`](../../tests/fixtures/acceptance/tines/tine_bar.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a pulsing fade on a modeled electric piano. Each struck metal tine moves along two axes and drives a nearby tonebar. Their combined motion can make a note sound shorter even if the tine itself loses energy at the same rate. He disconnects the bar before the magnetic pickup so he can decide whether to change the tine damping or the bar response.

### Implementation

Ring two axes and an independently damped bar for two seconds. Compare the summed motion over the first ten 50 ms RMS windows and compare first and last half-second energy.

[`tine_response.py`](../../src/submediant/tine_response.py)

### Validation

Require peak axis difference below 1e-9 normalized displacement. Both notes must change first-half-second beat depth and decay loss by over 0.02 dB apiece and match every host reading within 1e-6 dB.

**Control** — Use isolated Pajupilli mode rotations with and without bar drive as independent targets at 220 and 440 Hz. Check that a one-way drive leaves both tine axes alone.

## Tune a short feedback loop with its damping filter active

Taloneth · [`taloneth_tine_delay`](../../tests/fixtures/acceptance/tines/tine_delay.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling high notes with a short delay that feeds each vibration back through a damping filter. A fractional delay blends two neighboring samples, and the filter adds its own lag. He measures each stage and retunes the delay with the filter active so that changing the decay need not move the intended pitch.

### Implementation

Predict tap and pole delay and gain separately. Solve for a full cycle of phase at the target frequency. Measure equivalent cents as 1200 times the absolute log base two of observed delay divided by target period.

[`tine_response.py`](../../src/submediant/tine_response.py)

### Validation

Across sixteen cases require stage predictions within 1e-7 sample and 1e-7 dB. Require uncorrected filtered phase error above 50 equivalent cents and all corrected errors below 0.001 equivalent cent. This measures a single pass at target frequency.

**Control** — Pass settled complex carriers through actual adjacent samples and a one-pole recurrence, with and without filtering. Check both the original period and the solved delay at two sample rates.

## Locate a pickup using known tine motion

Taloneth · [`taloneth_tine_pickup`](../../tests/fixtures/acceptance/tines/tine_pickup.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants to brighten a modeled electric piano without inventing extra vibrations in its tine. The magnetic pickup can generate upper harmonics all by itself as the tine moves through a changing field. He fits its gap and offset using known motion and checks a third excursion before deciding how much brightness to attribute to the sensor.

### Implementation

Estimate positive inverse-quadratic flux geometry and a common gain from the first five harmonics of 0.8 and 0.3 mm sinusoidal excursions. Predict 0.5 mm with no refit.

[`tine_response.py`](../../src/submediant/tine_response.py)

### Validation

On both synthetic keys require relative gap and offset errors below 2 percent and all held levels within 0.1 dB. The largest held linear error on each key must exceed 10 dB.

**Control** — Use two independent Pajupilli pickup settings. A linear velocity sensor on the same pure motion can produce only the fundamental. Score its missing harmonics at a floor of −120 dB.

## Check strike dynamics after balancing individual keys

Taloneth · [`taloneth_tine_strikes`](../../tests/fixtures/acceptance/tines/tine_strikes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is balancing a virtual electric piano. A volume adjustment on each key can make medium strikes sound right even when the hammer drives the tine too far on quiet notes. He locks those adjustments and compares softer and harder strikes so that the player can rely on the response across the keyboard.

### Implementation

Convert normalized strength to tine excursion with a calibrated exponent and a 1 mm maximum. Compute magnetic fundamental levels at two known geometries. Fit one gain per key and law at 0.6 only.

[`tine_response.py`](../../src/submediant/tine_response.py)

### Validation

Both laws must match both anchors within 1e-6 dB. Across four held readings require linear error above 0.5 dB each and calibrated error below 0.05 dB each. This tests synthetic strike sensitivities.

**Control** — Compare a linear law and a calibrated law on independent Pajupilli sensor readings at prescribed displacements. Reserve strengths 0.25 and 1 for scoring.

## Tell a sustained tone from the last trace of an attack

Taloneth · [`taloneth_breath_persistence`](../../tests/fixtures/acceptance/tracks/breath_persistence.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding whether a virtual wind instrument can hold a note under steady breath. Even a dying vibration can leave a clear frequency peak, so reporting pitch alone might tell the player a register is available when the note has already faded. He compares the late signal with the start and checks whether the last two windows have settled.

### Implementation

Use RegisterMeter on a one-second 96 Hz tone sampled at 48 kHz. Compare the last two quarters with each other and the first. Require levels of at least −40 dB relative to the first quarter, change within 3 dB and frequency drift within 100 cents for sustained play.

[`register_tracks.py`](../../src/submediant/register_tracks.py)

### Validation

Classify the steady signal as sustained with less than 0.37 Hz pitch error, the growing signal as unsettled, and both fading and quiet signals as decay.

**Control** — Apply exponential growth and decay at 4 per second, plus an abrupt drop of 60 dB halfway through. A tone can be stable in the last two windows but still too quiet to qualify.

## Check whether a pressure crossover lasts

Taloneth · [`taloneth_vent_crossover`](../../tests/fixtures/acceptance/tracks/vent_crossover.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a player to switch the register of a hybrid wind instrument by blowing harder. One simulator showed a jump in dominant pitch with loose lips while a simpler bore model missed it. He repeats the breaths with a new propagation model and checks for the same peak late in the note. If only the dying attack changes pitch, the pressure setting cannot guide a player to a stable upper register.

### Implementation

Use GuideBreath on the 2.8 m cylinder at 48 kHz. Compare the strongest 20–300 Hz bin over frames 8192 through 16383 with the last two quarters of a one-second breath. Sweep 85 Hz lips at three openings, then 40 Hz lips at one eighth opening on the original and fresh grids.

[`register_tracks.py`](../../src/submediant/register_tracks.py) · [`vent_response.py`](../../src/submediant/vent_response.py)

### Validation

Match all 19 early peaks and five sustained late peaks within 100 cents, agree on every duration label, and classify all ten loose-lip breaths as decays. Require zero split errors and first upper peaks at 6500 Pa on the original grid and 6250 Pa on the fresh grid. This confirms an early spectral crossover only.

**Control** — Use the captured Trombolese peak, duration label and late frequency. Repeat RegisterResponse on each input and require all original early bins within 0.01 cents, all baseline labels unchanged and four missed splits across 60 Hz.

## Follow the reflected wave as the vent opens

Taloneth · [`taloneth_vent_dispersion`](../../tests/fixtures/acceptance/tracks/vent_dispersion.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is tuning a simulated brass and reed hybrid. A player hears a pitch change when the returning pressure reaches the lips at a different point in their vibration. A fixed travel time might fit one frequency and mislead him at another. He compares the strength and timing of echoes from the same cylinder as he opens its register vent.

### Implementation

Use VentTransfer with four area fractions and wall delay references of 150 and 300 Hz. Compute the complex pressure reflected back to the player at six bins of a 65536-sample transform at 48 kHz.

[`register_tracks.py`](../../src/submediant/register_tracks.py) · [`vent_response.py`](../../src/submediant/vent_response.py)

### Validation

Resolve all 48 bins. Keep absolute modulus error below 1e-5 and wrapped phase error below 0.001 rad. Require a phase change over 0.01 rad at fixed vent and a complex error above 0.01 without wall delay.

**Control** — Compare against repeated one-pascal impulses into the pinned Trombolese guide. Hold the bell termination fixed and remove the extra wall delay for a negative control.

## Reproduce a reference tract release at a new time

Taloneth · [`taloneth_branch_release`](../../tests/fixtures/acceptance/tracts/branch_release.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a repeatable check for a consonant click before adding a vibrating voice source. A delayed onset or changed decay could make a phrase sound mistimed even with correct note placement. He compares the click from a silent tract with a separate simulator, reserves a later reopening and checks that opening the nasal passage removes the click.

### Implementation

Use VocalBranch and MouthMotion to reopen an oral obstruction. Compare first nonzero frame and four consecutive output energies to the frozen Voc host observations.

[`tract_motion.py`](../../src/submediant/tract_motion.py)

### Validation

Require zero frame discrepancy and relative window errors below .001 on development and reserved releases. Check silence within 1e-20 squared sample sum. Scope is the first 512 release samples at 48 kHz under zero external drive.

**Control** — Require exact onset without shifting the recorded output. Repeat the reserved timing with a wide vent and require silence.

## Hear whether vowel shaping hides a nasal cancellation

Taloneth · [`taloneth_length_sweep`](../../tests/fixtures/acceptance/tracts/length_sweep.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a faint buzz while a simulated singer changes the length of the vocal tract. A tube whose travel time jumps between whole samples can create that buzz. A second filter that shapes the vowel may also hide a frequency cancelled by air returning through the nose. He listens to the tube in isolation and measures the blend to decide which part needs adjustment.

### Implementation

Use TractPath to sweep travel time through sample boundaries. Compare rounded and interpolated paths with and without two parallel-path resonances.

[`tract_motion.py`](../../src/submediant/tract_motion.py)

### Validation

Require over 10 dB suppression outside 200 Hz on either side of 1 kHz in both routes and isolated RMS error below .01. Require a notch deeper than 60 dB alone and shallower than 30 dB after blending. This measures a reduced path only.

**Control** — Compare the isolated path to the continuous-time sum of two delayed sinusoids. A six-sample return at 24 kHz cancels a 2 kHz sine.

## Carry a tongue closure into the next syllable

Taloneth · [`taloneth_mouth_history`](../../tests/fixtures/acceptance/tracts/mouth_history.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is connecting two sung syllables. A singer can keep the tongue pressed against the palate across a note change while the passage into the nose opens. Restarting the mouth on the second note could invent a click or erase a real release. He checks that dividing the gesture between notes keeps both openings and the location of the last seal intact.

### Implementation

Pass MouthState between MouthMotion steps. Compare a split sequence with a continuous one and move a closed constriction before reopening.

[`tract_motion.py`](../../src/submediant/tract_motion.py)

### Validation

Require trajectory and split errors below 1e-9 model units, reset difference above .1 and the expected release sequence. One moving constriction only.

**Control** — Check a hand-scheduled sequence and deliberately reset the second event. The vented sequence must suppress the release and the sealed one must retain the last obstruction position.

## Predict how a nasal opening softens a release

Taloneth · [`taloneth_vent_burst`](../../tests/fixtures/acceptance/tracts/vent_burst.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is shaping a consonant before a sustained vowel. When air escapes through the nose during a tongue closure, the pressure available to make a burst can fall. He compares a timed click, a switch based on nasal opening and a pressure estimate to decide whether the model needs to remember trapped air.

### Implementation

Charge ClosurePressure for 40 ms under fixed drive, then release it. Normalize squared pressure to the sealed case and vary the vent area.

[`tract_motion.py`](../../src/submediant/tract_motion.py)

### Validation

Require maximum normalized energy error below .03 and improvement over both controls for all three vent areas. No event may occur without closure. Pressure squared is a proxy without measured acoustic calibration.

**Control** — Use a separate two-pocket flow network solved by matrix exponential. Compare with constant energy and a binary vent threshold, then remove the preceding closure.

## Check whether a struck plate brightens after release

Taloneth · [`taloneth_plate_exchange`](../../tests/fixtures/acceptance/transfer/plate_exchange.json) · [HIT09 — Distinguish delayed modal transfer from numerical drift](../inspiration/luthier2-crash.md) · `luthier2_crash`

### Description

Taloneth is deciding how to model the bright swell that follows a cymbal strike. If every vibration decays independently, a high vibration that starts silent can never join in. He sets only the lowest vibration of a metal plate moving and measures whether bending feeds a higher vibration after the strike. This helps him decide whether to model energy exchange before adding noise that could mask a missing response.

### Implementation

PlateTransfer fits one quartic strain energy to four static force probes from the University of Edinburgh NESS three-mode plate at revision 14c7b47e. Check mixed derivatives and integrate the two active modes at 96 kHz with fourth-order Runge–Kutta, without noise. Release at generalized speeds 0.2 and 0.7 per second. Average third-mode quadratic energy relative to initial energy in thirty 5 ms intervals.

[`percussion_transfer.py`](../../src/submediant/percussion_transfer.py)

### Validation

At each speed reduce RMS error by at least 25% against the linear prediction. Locate the peak within one interval of target bins 5 and 29 counting from zero. Limit each step’s energy gain including nonlinear strain to 1e−10 of initial energy. The stronger case peaks in the last observed interval. Later behavior and the full cymbal spectrum remain open.

**Control** — Independent linear modes predict zero transfer. Verify the pinned NESS scalar table digest and exact silence of the antisymmetric mode. Compare curves at 96, 192 and 384 kHz. The final relative change must shrink below both the previous change and 1%. Require delayed nonzero maxima and use the finest curve as target.

## Tell when a neighboring tom can set snare wires buzzing

Taloneth · [`taloneth_wire_buzz`](../../tests/fixtures/acceptance/transfer/wire_buzz.json) · [HIT07 — Hear a snare respond to a nearby tom](../inspiration/luthier2-snare.md) · `luthier2_snare`

### Description

Taloneth is designing a virtual drum kit. A tom strike can make the wires under a nearby snare drum rattle even when the player never touches the snare. Adding a buzz to every tom note would leave it audible even when the drums are physically isolated. He strikes each drum separately and disconnects the heads to find out whether the vibration reaching the wires explains when the rattle should start and stop.

### Implementation

Pajupilli and PMS motivated separate wire motion and one-sided contact. WireCoupling advances a 40 g tom at 140 Hz, a 30 g snare head at 180 Hz and a 2 g wire at 230 or 350 Hz by centered differences over 40 ms at 96 kHz. All lose velocity at 24 per second. Contact compresses a 4000 N/m spring beyond a 25 µm gap. Start one head at 0.6 m/s.

[`percussion_transfer.py`](../../src/submediant/percussion_transfer.py)

### Validation

At both tunings match first contact within 1 ms and contact fraction within 0.05. Preserve the recorded onset frames 5 for direct and 110 for linked strikes. Require positive wire displacement magnitude and integrated absolute contact power. The isolated tom must leave exactly zero motion, work and contact with onset sentinel −1. This tests mechanical excitation only. Shell and air paths remain unresolved.

**Control** — Strike the isolated snare directly, then strike the tom with and without a 6000 N/m link. Independently solve the continuous equations with DOP853, halving the maximum step from 200 to 100 µs. Reject a change over 50 µs in first contact or 0.002 in the fraction of frames touching.

## Move a gayageum bridge while a pluck rings

Taloneth · [`taloneth_anjok_move`](../../tests/fixtures/acceptance/transfers/anjok_move.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling a gayageum, a Korean zither with an adjustable bridge under each string. Moving that bridge changes the vibrating length. Retuning only at the next pluck would leave a ringing note at its old pitch. He compares the sound during two bridge moves with the same moves in a reference synthesizer to decide whether his model follows the change while preserving the ringing string.

### Implementation

Pluck at 220 Hz and move the bridge after 1024 samples. Compare two delay sweeps with direct GayageumSynth captures including a reserved 0.72 m setting.

[`pluck_transfer.py`](../../src/submediant/pluck_transfer.py)

### Validation

Keep relative waveform error below 0.01 across both whole clips and both post-move tails without level or time adjustment.

**Control** — Require each reference tail to differ from the unmoved host by over 0.05 relative error and all reference RMS levels above 0.001.

## Recover harmonics hidden by the original plucking hand

Taloneth · [`taloneth_contact_nodes`](../../tests/fixtures/acceptance/transfers/contact_nodes.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a virtual string whose player can move a finger along it. A pluck cannot excite a harmonic at a point where that vibration stands still. If he treats a missing harmonic as a property of the wood or string, it will stay silent even when the hand moves. He combines measurements at two positions and compares the predicted harmonics at a third position with an independent measurement to decide which gaps he can safely fill.

### Implementation

Estimate signed string response from two simulated spectra, excluding contact weights below 0.05. Predict a third contact from the recovered bins.

[`pluck_transfer.py`](../../src/submediant/pluck_transfer.py)

### Validation

Require missing modes 4, 8, 12, 16, 20 and 24 initially and only 20 together. Relative errors across the 23 observable modes and the five recovered modes must each be below 1e-8.

**Control** — Use independently integrated contact patches and projected audio. Applying another hand to the first spectrum must exceed 0.2 relative error.

## Distinguish bridge motion from pickup sensitivity

Taloneth · [`taloneth_pick_load`](../../tests/fixtures/acceptance/transfers/pick_load.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting a virtual electric guitar. A louder signal could mean the pick pushed the string farther or the magnet that senses it was closer. The support under the string can also move sideways when pushed down. He changes the pick stiffness, string tension and magnet clearance separately and reverses that sideways motion. Comparing force and displacement with magnetic response tells him whether to adjust the support or the pickup.

### Implementation

Apply a one millimetre stroke in a static midpoint model. Measure support and string travel, pick force and normalized change of magnetic flux.

[`pluck_transfer.py`](../../src/submediant/pluck_transfer.py)

### Validation

Keep force error below 1e-9 N, displacement error below 1e-12 m and normalized flux error below 1e-9.

**Control** — Compare all sixteen settings with a coupled equilibrium solve and field integration. Require eight lateral reversals, over 0.001 N change for every stiffness and tension pair and over 0.001 flux change for each gap pair with unchanged mechanics.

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

## Strike a ringing piano course in opposite phases

Taloneth · [`taloneth_ringing_restrike`](../../tests/fixtures/acceptance/unison/ringing_restrike.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is modeling repeated notes on a piano. A player can deliver two equal blows while the wires are still moving toward the hammer or away from it. If every repetition starts from silence, the instrument loses the difference between those attacks. He tests whether keeping the motion of every wire gives the right second impulse.

### Implementation

Launch the same 2 m/s hammer twice. Preserve the three wires and two board modes through the release interval. At each pitch use the reference times of opposite peak mean velocities between 60 and 90 ms.

[`unison_work.py`](../../src/submediant/unison_work.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Require six pairs with correct velocity signs, at least one resolved pair per pitch, reference stability within 1e-7 N s and individual agreement within 1e-6 N s. Require momentum balance within 1e-9 N s, total error below 2% and at least 50% improvement.

**Control** — Compare second impulses against the independent adaptive solver. Repeat with a fresh state as the baseline. Exclude baseline errors at or below 1e-6 N s from improvement ratios.

## Trace energy into a wire missed by the hammer

Taloneth · [`taloneth_shifted_hammer`](../../tests/fixtures/acceptance/unison/shifted_hammer.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is adjusting the soft pedal of a virtual grand. One key sounds three wires together. Moving the hammer sideways can leave one of them untouched, yet the shared bridge can still set it vibrating. He needs to know whether its sound comes from the bridge or from an accidental blow before he adjusts the pedal.

### Implementation

Start from rest and launch one common hammer at 2 m/s. Resolve the 8 ms impulse of each wire with and without lateral shift, then disconnect the support springs. Measure net bridge work on the omitted wire.

[`unison_work.py`](../../src/submediant/unison_work.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`piano_hammer.py`](../../src/submediant/piano_hammer.py)

### Validation

Require 3, 2 and 2 hits. Resolve an impulse range over 1e-6 N s on each blow and individual impulses within 1e-6 N s. Require momentum balance within 1e-9 N s, no skipped impulse, over 1e-10 J of receiver work balanced to 1e-9 J and silence after disconnecting.

**Control** — Compare against an independent adaptive integration and account for mechanical energy and free loss. Uniform division of the total impulse among equal impedances would hide differences between struck wires.

## Separate aftersound from bridge sampling error

Taloneth · [`taloneth_support_motion`](../../tests/fixtures/acceptance/unison/support_motion.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a piano note change as it fades. Wires can vibrate sideways, and the short length behind the bridge can ring too. A coarse model of the bridge might produce a similar change. He needs to distinguish those effects before attributing the decay to a particular part of the instrument.

### Implementation

Give the middle wire 1 m/s. Change one mechanism at a time by adding a sideways layer, a rear duplex layer, or interpolated board modes on four then sixteen intervals. Compare speaking energy decline over 0.28 s and signed work into the first wire.

[`unison_work.py`](../../src/submediant/unison_work.py) · [`luthier_bridge.py`](../../src/submediant/luthier_bridge.py)

### Validation

Require six cases, errors below 1e-5/s and 1e-8 J, no growth above 1e-10 J per step, positive work only when connected and both interpolation errors smaller with more pins. Each change must exceed 1e-6/s and 1e-10 J at coarse resolution.

**Control** — Use a continuous modal reference and infer receiver work from its energy and loss independently of force integration. Disconnect the bridge to check that no other path can drive the receiver.

## Predict bass partials away from the tuning anchor

Taloneth · [`taloneth_winding_setback`](../../tests/fixtures/acceptance/unison/winding_setback.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding whether winding detail belongs in a virtual bass string. A plain length at either end lets the wire turn around its supports. A single stiffness setting might match one measured partial while missing changes higher in the tone. He tests a different length of bare wire at each end on three keys.

### Implementation

Use a sine basis for distributed stiffness and mass. Fit only the sixteenth partial from the declared stiffness. Compare the remaining ratios on MIDI 29, 33 and 37 with Open Grand, moving the front and rear setbacks from 16 and 10 mm to 24 and 14 mm.

[`winding_scale.py`](../../src/submediant/winding_scale.py)

### Validation

Require six cases within 0.3 cent, each setback change above 0.001 cent on some partial and a uniform-wire miss above 0.01 cent. Require at least four resolved partials with median error below 12 cents on every event.

**Control** — Compare a uniform wire against the withheld setback. Independently compare the first eight modes with interior spectral peaks in the corresponding one-second rendered events.

## Keep the jump between wound and plain strings

Taloneth · [`taloneth_winding_transition`](../../tests/fixtures/acceptance/unison/winding_transition.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a keyboard scale for a virtual concert grand. The copper wrap on a bass string lets a shorter wire carry extra mass. Extending the plain wire length curve across the transition can give a believable pitch with the wrong dimensions. He checks both sides of the change before trusting the simulated load.

### Implementation

Probe the unsampled-piano Rust engine for MIDI 38 through 43 with the concert scale. Predict lengths from the wound and plain laws, then recover line mass and 16 stiff modes from tension, flexible frequency and stiffness.

[`winding_scale.py`](../../src/submediant/winding_scale.py)

### Validation

Require six lengths within 1e-10 m, relative mass within 1e-9 and frequencies within 0.001 cent. The step must exceed 0.25 m and smooth interpolation must miss by over 0.1 m. Require four or more resolved lines with median error below 12 cents per note.

**Control** — Withhold keys 40 and 41 from the smooth interpolation between 39 and 42. Check the first eight modes against resolved peaks in the held one-second notes. The scale parameters are model inputs.

## Distinguish a grid step from a change at the lips

Taloneth · [`taloneth_grid_tap`](../../tests/fixtures/acceptance/vents/grid_tap.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth hears a click as he changes the length of a virtual trombone. The simulation stores air pressure and air speed at alternating points along its tube. Switching to the nearest point as the slide moves could create a false click. He moves the pickup across a known wave, first with steady lips and then with a brief pressure change. He wants a reading that follows the wave smoothly while keeping the real pressure change audible.

### Implementation

Use StaggeredProbe.sample across one cell of a frozen 440 Hz travelling wave on a 48 kHz grid. At the midpoint repeat with a uniform 0.2 Pa pressure increment.

[`vent_response.py`](../../src/submediant/vent_response.py)

### Validation

Require pressure and impedance-scaled velocity errors below 0.001 Pa and recovered increment error below 1e−12 Pa. The nearest-cell jump must exceed 0.01 Pa. This validates spatial remapping in a manufactured field only.

**Control** — Compare with exact sine values and sample the nearest pressure cell to demonstrate a false step.

## Check whether harder blowing changes the dominant register

Taloneth · [`taloneth_pressure_break`](../../tests/fixtures/acceptance/vents/pressure_break.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth wants a player to be able to switch the register of a virtual brass instrument by blowing harder. A model can sound the right pitch at one setting yet miss the pressure where the sound jumps to another register. He compares isolated breaths on the same vented tube in two simulations, then lowers lip tension to expose a jump. If the simulations disagree he cannot use the faster one to choose that playing threshold.

### Implementation

Use RegisterResponse.blow for 16384 samples at 48 kHz per breath. Measure the strongest 20–300 Hz bin in the last 8192 samples, testing three vent positions at 85 Hz lip frequency and one eighth opening at 40 Hz.

[`vent_response.py`](../../src/submediant/vent_response.py)

### Validation

Require pitch errors below 100 cents at 85 Hz. Preserve the refutation of transition prediction at 40 Hz. The external peak first crosses 60 Hz at 6500 Pa, the native model never crosses (zero sentinel) and one held pressure disagrees. This measures a spectral crossover, not sustained playing.

**Control** — Compare with pinned Trombolese voice measurements. Hold out 3300 Pa at 85 Hz and four interior pressures from 5000 to 6500 Pa at 40 Hz.

## Hear pressure left in a disconnected valve slide

Taloneth · [`taloneth_sealed_slide`](../../tests/fixtures/acceptance/vents/sealed_slide.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is building a virtual trumpet. A piston routes air through an extra loop of tubing to lower the note. When the player lets go, both ends of that loop close. Taloneth sends a short pressure pulse into the closing valve and presses it again after two different waits. He wants to know whether the faint returning sound comes from air still moving in the loop, so that he can decide whether to keep simulating the disconnected tube.

### Implementation

Use SlideLoop.scatter with opposite incident waves at 48 kHz and an 18 ms stroke. Release valve three and subsequently press it at frame 864 or 981.

[`vent_response.py`](../../src/submediant/vent_response.py)

### Validation

Require absolute errors below 1e−8 in signed sums, squared sums and absolute peaks of both pressure ports before and after frame 864 in each case. Flushing must lose a return above 1e−6 Pa on both trials. This excludes the bell and exciter.

**Control** — Compare with isolated Chimera Brass ports at the pinned revision in the vent controls study. Deliberately flush the slide on disconnection.

## Follow the intended resonance as a register hole opens

Taloneth · [`taloneth_vent_track`](../../tests/fixtures/acceptance/vents/vent_track.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is designing a virtual wind instrument that can play in two registers. Opening a small hole should weaken the low note while keeping the upper note in tune. Another resonance may become louder as the hole opens and mislead a tuner. He follows the original resonance through several hole openings and checks whether a player could still rely on its pitch.

### Implementation

Use RegisterResponse.impedance and shunt on a 2.8 m cylinder with the vent at one third length. Track the closest local maximum from 90 Hz through ten vent areas.

[`vent_response.py`](../../src/submediant/vent_response.py)

### Validation

For both pipes require shut drift below 10 cents, upper drift below 60 cents and upper peak loss below 3 dB. Full opening must suppress the 20–50 Hz maximum by over 6 dB. Require native determinant error below 1e−12 and upper track within 10 cents of the host. No claim about sounding pitch.

**Control** — Use a plain cylinder and independent Trombolese impedance sweeps. Choosing the loudest peak instead must cause over 100 cents of error on both sweeps.

## Check what a change of fingering does to pressure peaks and dips

Taloneth · [`taloneth_vent_extrema`](../../tests/fixtures/acceptance/ventsweep/vent_extrema.json) · [Luthier2 experiments](../requirements/luthier.md#lut-10--luthier2-experiments) · `LUT-10`

### Description

Taloneth is deciding how to model the holes on a woodwind. A simple opening can give the right pitch with every hole covered yet miss which frequencies the air column reinforces or suppresses when a finger lifts. He compares the pressure peaks and dips with an independent calculation, including an unfamiliar combination of open and closed holes, so he can tell where modeling the air in each chimney helps and where the frequency grid hides any difference.

### Implementation

Compare the injected BoreSolver with VentedBore on four fingerings. Use a common unflanged foot load and the air constants in the saved OpenWInD reference. Inspect three maxima and three minima and the complex impedance at each reference frequency.

[`hole_network.py`](../../src/submediant/hole_network.py) · [`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

Require extrema within 0.5 Hz and complex relative error below 1% in every row. Check the original worst frequency errors and strict improvement on the three vented rows only. The all-closed row refutes universal improvement. This is a numerical comparison with lossless tube walls.

**Control** — Preserve the ideal junction errors including the closed-hole tie. Removing radiation from the chimneys must break the comparison. The proximal-only opening was reserved.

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

Match the first five strict maxima in order on the AIR01 quarter-hertz grid. Targets come from the independent nodal solver in luthier_holes_study.target at dec7828. Require relative complex L2 error at most 1e−9, no additional first-peak error and lower mean absolute cents error on peaks two through five. With branches removed require relative L2 agreement within 1e−10 and first three ideal closed and open inlet frequencies within 1%.

**Control** — Solve all junction pressures simultaneously and fit a plain tube to its first peak. Check the unbranched solution against a reflected wave. With a perfectly open foot check both impedance and admittance peaks.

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

For P74a, bracket the sum of pressure losses at density 1.2 kg/m³. Require exact reversal, so the two signed lower bounds together enforce relative error at most 1e−10. Check all 24 combinations of opening, loss and signed drop. Positive loss must improve on the zero-loss law at every opening and pressure. Blade motion and bore loading are outside this check.

**Control** — Use the archived bracketed pressure-loss roots at both signs and the no-loss Bernoulli reference for each opening.

## Distinguish a wider tube from a longer one

Taloneth · [`taloneth_tube_dimensions`](../../tests/fixtures/acceptance/wind/tube_dimensions.json) · [WIND01 — Validate a passive tube](../inspiration/luthier2-bore.md) · `luthier2_bore`

### Description

Taloneth needs to choose which dimension to change when tuning a virtual wind instrument. A stronger pressure response can make a resonance more prominent without changing its pitch. He doubles the radius of an ideal tube, then restores the radius and adds a quarter to the length. He checks that the wider tube weakens the pressure peaks while the longer tube moves them to lower frequencies.

### Implementation

BoreSolver.impedance in submediant.wind_acoustics measures a cylindrical BoreSection with a resistive foot load equal to one ninth of its characteristic impedance. ImpedanceReader imports the response with real and imaginary columns or magnitude with phase in degrees or radians.

[`wind_acoustics.py`](../../src/submediant/wind_acoustics.py)

### Validation

WIND01 predicts three strict peaks between 20 and 1100 Hz. Check all peak bins and the first magnitude rounded to the nearest Pa s/m³. Doubling radius quarters the magnitude. Lengthening lowers each frequency by 20%. Require identical peaks, maximum complex error at most 1e−6 Pa s/m³ and phase error at most 1e−12 rad in all three column formats and directly. Require area scaling error within 1e−12 and reject undeclared columns.

**Control** — A traveling wave reflected at the foot with coefficient −0.8 gives the full complex reference. Doubling radius must quarter impedance at every frequency.

## Distinguish a vibrating support from a doubled frequency

Taloneth · [`taloneth_axial_work`](../../tests/fixtures/acceptance/wire/axial_work.json) · [REF09 XK04 XK05 P02c — Explain a change in piano decay](../inspiration/luthier2-piano-evidence.md) · `luthier2_piano_scale`

### Description

Taloneth hears a component at twice the frequency of a piano note. Squaring the sideways displacement can create the same frequency without moving the support. He checks whether the support actually draws energy from the string by comparing the force and remaining sideways motion at three playing strengths.

### Implementation

WireMechanics.axial couples a 55 Hz mode on a 1.65 m wire to one 125 Hz support using quadratic shortening. Integrate momenta by fourth-order Runge–Kutta with four substeps per sample. Observe four cycles at 128 samples per cycle.

[`wire_mechanics.py`](../../src/submediant/wire_mechanics.py)

### Validation

At 0.15, 0.30 and 0.60 m/s require refinement below 1e−7, lower relative force L2 and peak transverse energy errors below 1e−5 of their reference scales, drift below 1e−7 and peak transfer above 1e−6 of launch. Both 110 Hz amplitudes must exceed 1e−5 N. No soundboard or radiated sound claim.

**Control** — Compare with the force-free quadratic output and independent DOP853 velocity integration at relative tolerances 1e−10 and 1e−12. Include axial kinetic and spring energy in the work balance.

## Compare the ringing of piano wires with different cores

Taloneth · [`taloneth_core_loss`](../../tests/fixtures/acceptance/wire/core_loss.json) · [REF09 XK04 XK05 P02c — Explain a change in piano decay](../inspiration/luthier2-piano-evidence.md) · `luthier2_piano_scale`

### Description

Taloneth is investigating why the high vibrations of two equally tuned piano strings fade at different rates. Changing the core alters how much energy goes into bending. He holds the total mass fixed and checks whether the added loss explains faster fading on thicker cores while preserving the expected pitch of every vibration.

### Implementation

WireMechanics.partials adds a bending loss tangent of 0.002 to the first eight modes of a 1.65 m wire at 55 Hz and 25 g/m. Compare radii 0.45, 0.60 and 0.75 mm. The original decay law uses 8 s to fall 60 dB and slope 0.001.

[`wire_mechanics.py`](../../src/submediant/wire_mechanics.py) · [`piano_string_scale.py`](../../src/submediant/piano_string_scale.py)

### Validation

Require all five mappings. For each radius bound mesh changes and errors below 0.0001 cent and 1e−5 per second. Keep tuning within 1e−8 cent, density within 1e−12 kg/m and frequencies identical after adding loss. Improve every maximum decay error. Eighth partial stretch and added loss must increase with radius.

**Control** — Compare with 65,536 and 131,072-cell difference operators and the original decay without bending. Check the five REF09 citation mappings in the archived evidence. Primary texts, measurements and reuse rights remain unverified.

## Locate a damper that can stop the fourth vibration

Taloneth · [`taloneth_pad_nodes`](../../tests/fixtures/acceptance/wire/pad_nodes.json) · [REF09 XK04 XK05 P02c — Explain a change in piano decay](../inspiration/luthier2-piano-evidence.md) · `luthier2_piano_scale`

### Description

Taloneth is checking why a piano note keeps a high ringing tone when a player partly releases the pedal. A felt pad may sit where that vibration barely moves. He holds pedal depth fixed and moves the pad to three locations to tell a placement problem from a change in the wire itself.

### Implementation

BridgeSolver advances four coupled 3 g coordinates for 1200 frames at 24 kHz under the half-pedal resistance. Test positions 1/2, 1/4 and 1/8 independently of bending and axial return.

[`luthier_bridge.py`](../../src/submediant/luthier_bridge.py) · [`piano_action.py`](../../src/submediant/piano_action.py)

### Validation

Require refinement below 0.001 per second, relative rate errors within 5% and lower mean absolute error at every position. Fourth-mode rates at the two nodes must agree within 1e−6 per second and decay fastest at 1/8. The pad, bending and axial checks run separately.

**Control** — Compare launch-mode energy decay against a uniform scalar envelope and a DOP853 pad reference with step ceilings of 250 and 125 µs.

## Measure the effect of moving the winding along a piano string

Taloneth · [`taloneth_winding_ends`](../../tests/fixtures/acceptance/wire/winding_ends.json) · [P78a P79a P82a — Validate a wound string design](../inspiration/luthier2-piano-wire.md) · `luthier2_piano_wire`

### Description

Taloneth needs to know whether a piano model can spread the winding evenly over a bass string. Two wires with identical mass and tuning can have different bare lengths at their ends. He moves the winding while keeping its length fixed, then checks the sideways motion at both joins and the force the bridge must withstand.

### Implementation

WireMechanics tunes three pinned segments at MIDI 39 and solves for the response to 0.1 mm drive at 0.35, 1.35 and 2.35 times the fundamental. The winding covers 75% of 1.45 m starting at 1/16, 2/16 and 3/16 with mass and rigidity factors 1.6 and 1.4.

[`wire_mechanics.py`](../../src/submediant/wire_mechanics.py) · [`piano_string_scale.py`](../../src/submediant/piano_string_scale.py)

### Validation

Require refinement and relative L2 errors below 0.001, strict reduction on every channel and position, relative tension error below 1e−5, mass error below 1e−10 kg and displacement, slope, moment and force jumps below 1e−8 in SI units. Require over 1% change from centered reaction and mirror error below 1e−6 relative. Synthetic lossless sections only.

**Control** — Compare with the uniform core at equal mass and an independent cubic Hermite beam at 64 and 128 elements. Double the mesh and check all channels and tension.

## Catch wire measurements that look plausible but disagree

Taloneth · [`taloneth_wire_audit`](../../tests/fixtures/acceptance/wire/wire_audit.json) · [P78a P79a P82a — Validate a wound string design](../inspiration/luthier2-piano-wire.md) · `luthier2_piano_wire`

### Description

Taloneth is importing a piano scale. A number can fall inside the allowed range and still describe the wrong string, especially if the diameter includes a copper winding or a measurement was entered in millimetres. He compares line mass and tension against independent measurements to catch mistakes before they change the tuning.

### Implementation

Check 18 synthetic rows with PianoWire bounds and WireMechanics.audit at MIDI 38–41. All cores are 1.20 mm and all lengths 1.45 m. For the two lower keys use 1.50 mm and 7000 kg/m³ for mass only.

[`wire_mechanics.py`](../../src/submediant/wire_mechanics.py) · [`piano_string_scale.py`](../../src/submediant/piano_string_scale.py)

### Validation

Accept four clean rows within 1e−8 relative mass and tension error. Reject all 14 faults. Real measurements would need separate uncertainty limits.

**Control** — Inject eight length or diameter unit errors, four 3% tension increases and two bulk steel density substitutions. Native bounds alone miss six faults.

## Check partials across the wound-to-plain break

Taloneth · [`taloneth_wound_pitch`](../../tests/fixtures/acceptance/wire/wound_pitch.json) · [P78a P79a P82a — Validate a wound string design](../inspiration/luthier2-piano-wire.md) · `luthier2_piano_wire`

### Description

Taloneth is comparing neighboring notes where a piano switches from wound to plain strings. Treating the winding as solid steel can make the upper tones too sharp even if the note itself is tuned. He keeps total mass and pitch fixed and checks whether using only the steel core for bending corrects both bass notes without changing the plain notes.

### Implementation

WireMechanics.partials compares the 1.20 mm core with the mass-equivalent diameter on MIDI 38–41. Keep 39 and 40 out of any tuning of model parameters.

[`wire_mechanics.py`](../../src/submediant/wire_mechanics.py) · [`piano_string_scale.py`](../../src/submediant/piano_string_scale.py)

### Validation

Require maximum pitch error below 0.001 cent and mass error below 1e−10 kg/m on every key. Improve both wound keys and preserve both plain results exactly. These are assumed dimensions.

**Control** — Use a 65,536-cell second difference for partials 2–8 and match the fundamental tension for each diameter. Compare equal mass at 1.45 m.

## Archive entries awaiting a first stage

Every historical entry has a first stage. See the [partial migration checklist](luthier2-partial-migrations.md) for comparison details.
