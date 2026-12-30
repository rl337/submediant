# Luthier2 project and reference register

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

Track each finding in the [investigation plan](luthier2-plan.md#project-gaps). Add its checkbox in the same commit as the gap.

Start here after a workspace change. The [family review](luthier2-review.md) ranks experiments. This register records the evidence behind them at Submediant [30d8696](https://github.com/rl337/submediant/tree/30d869624ca1e484594899a261093285f651d492). It covers 89 project entries across the original five, 23 citation discoveries, 25 [GitHub search studies](#github-instrument-search) and 24 [brass and woodwind studies](#brass-and-woodwind-search), four [piano bibliography leads](#piano-bibliography-leads) and eight [additional reference leads](#additional-reference-leads), followed by [reference data](#reference-data) and [literature](#reading-beyond-repositories).

See the [REF15 comparison inventory](luthier2-comparison-inventory.md) for the revision, rights, build status and related engines behind each comparison.

**How to update this record.** When a study uncovers a project, add a block under its name with a description, repository revision, source location, referring citation, finding and evidence status. For each gap describe the difference on the affected Submediant path, why it matters and how to test it. Link the resulting experiment and verdict back here. Keep earlier revisions and failed results when the finding changes. For a dataset add origin, version, rights, units, controls, preparation, hashes, storage or recovery instructions and limitations. Commit and push the update to `exploration/luthier2` with that study so it survives the session.

**Evidence key.** “Source” means the linked implementation was inspected. “Lead” means the item still needs confirmation. “R01” refers to a prior single-example calibration. Gaps identify capabilities or comparisons missing from a particular path. Only a paired experiment can establish improvement. License notes are starting points for review. Consult the pinned source before reuse.

For the latest studies jump to [brass](#brass-players-bores-and-measurement), [flutes](#flutes-and-pipes), [clarinet and free reeds](#single-reeds-free-reeds-and-air-columns), [oboe and bassoon](#double-reeds-and-narrow-bores) or the [wind comparison plan](luthier2-review-air.md#first-comparisons-for-brass-and-woodwinds).

Jump to the [original projects](#original-projects), [strings and keyboards](#string-keyboard-and-contact-models), [bores](#bores-and-controls), [modes and estimation](#mode-shapes-estimation-and-propagation), [plate and circuit references](#second-round-from-jaxdiffmodal-and-chowdsp_wdf) or [additional air and electronic sources](#additional-air-and-electronic-sources).

## Original projects

The [inspiration note](luthier2-physical-modeling-families.md) identified these five. The [experiment history](luthier2-experiments.md#what-the-five-implementations-actually-do) contains the detailed mechanisms. See also the family studies of [strings](luthier2-review-strings.md), [struck instruments](luthier2-review-struck.md) and [air and electronics](luthier2-review-air.md).

### FrankenSim

[Repository](https://github.com/Dicklesworthstone/frankensim/tree/f6740452b0c1927cbb09e7e4bc737a95286c3ca8) · [Existing concept note](luthier2-experiments.md#frankensim)

Component-based simulation by Jeffrey Emanuel. The existing summary describes unplayed strings participating at shared supports. Restricted rider at this revision. Concept only, no source, execution or sample used here.

**Submediant gaps**

* Our shared network can carry passive coordinates. Guitar playback can still excite the dry source and the sympathetic layer separately. Changing a silent string’s damping should also change the driven string when a physical load joins them.
* A recipe name alone does not identify attachment direction, contact material and support history for a particular trial.

**Batch 31.** [REF19 and P83a](luthier2-piano-eligibility.md) trace reconstructed scale rows and conflicting array radii. Verify the specimen and observation plane before fitting.

**Next check.** Attach a passive receiver in our own network. Alter only its damping, log the port definitions and repeat disconnected. Never label this an upstream capture.

**[Batch 15](luthier2-history.md).** P01b recovered signed nodal histories and distinguished direction and material. Concept only. P01a receiver loading remains open.

**[Batch 20](luthier2-bow-recovery.md).** REF10 found separate transcriptions for bow-hair properties and rosin heat transport. Confirm the primary sources and uncertainty before use as measured targets.

**[Batch 21](luthier2-bridge-loading.md).** P01a tested the idle receiver concept independently. Raising its damping changed donor velocity by 81.32% over three frequencies. Detachment recovered the isolated response. No upstream implementation used.

### Resonant Grand

[Repository](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d) · [Source](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L183)

A physical piano by cyrcule / Nefoxya. Two nearby bridge pins exchange impulses before a batched board update. Compact pin sampling and reduction of board modes control different costs. MIT notice. R01 piano.

**Submediant gaps**

* Our piano can model a hammer and board response separately. A receiver’s velocity does not automatically return to a second hammer impact. Preserve wire state across strikes and couple unisons through signed bridge ports.
* B01 and P01 test specific reductions. A reduced board can pass a global error target while missing a weak high-register resonance. Test pin density separately from retained modes.
* A wire scale alone cannot account for amplitude-dependent longitudinal motion, wound-wire stiffness uncertainty or fractional pedal loading at individual damper locations.

**Local evidence.** [HIT01](luthier2-contact-results.md) tests wire motion at contact through first separation.

[CORE01](luthier2-preview.md) — A shared six-mode basis retained overlapping bridge motion.

[HIT05](luthier2-damper.md) — Pad placement and fractional pedal pressure selected which partials decayed.

[MOVE21 and XK06](luthier2-keyboard.md) separated pedal timing from board and key energy. Four substeps passed unchanged energy limits after the first midpoint failure.

[REF09, XK04, XK05 and P02c](luthier2-piano-evidence.md) separated core stiffness and decay, axial work and damper position under assumed dimensions. The bibliography provides leads only.

[REF13](luthier2-archive.md) found exact piano replay depends on the generated model table.

**[Batch 13](luthier2-holdouts.md).** Both new velocities passed, but lower-key error rose. Separate register from strike strength in RE21.

**[Smooth transfer](luthier2-smooth-transfer.md).** Only one of six fresh controls met both transfer limits. Separate receiver coloration from key response.

**[Batch 18](luthier2-unison-work.md).** XK01, P02a and XK03 used a reduced unison with separate wire forces. The shifted wire received 11.589 µJ through the bridge and no direct blow. Preserving motion for the next strike reduced the second impulse error. Lateral motion, duplex excitation and pin sampling changed both silent-wire work and decay. The [XK02 patch test](luthier2-felt-contact.md) refuted a simple broad-contact prediction. At 5 mJ of matched work the upper share rose 0.253 dB. Memory at fixed width changed the force loop and rebound.

**Batch 30.** [REF22](luthier2-piano-ports.md) separated local velocity, pressure and microphone filtering with synchronous taps at three bridge locations. Key dependence remains even with the microphone held fixed. [REF19](luthier2-piano-sources.md) records remaining primary-source limits.

[Batch 34 · RE55, RE57 and RE59](luthier2-piano-boundaries.md) measured pressure and velocity on the corresponding bridge pins. Pin thinning still dominated modal deletion at the third string. Point loading had not converged by 512 modes. [RE35 and RE56](luthier2-edit-cost.md) found savings in repeated spatial orders and unchanged board layouts. Changing the board still invalidates the preparation.

**Batch 35.** [Point and front forces](luthier2-piano-forces.md) isolated a width increase and only two passing strikes despite exact host replay. [Reduced boards](luthier2-bridge-reduction.md) changed error ordering only in bass and missed exact matrix parity.

**Next check.** Separate width from force history, couple bearing velocity to the native board and check pressure and matrix identity independently.

**[Batch 15](luthier2-ports.md).** P02b found greater transfer error from thinning linear pins than from removing three modes. CORE02 saved allocation but missed the assembly speed target.

### PMS

[Repository](https://github.com/xirtus/pms/tree/e788369a3627d0229de073af0173968975e3efc7) · [Source](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L625)

A Rust instrument collection by xirtus. It separates wear domains and uses returning string motion, thermal memory and surface motion in bow contact. MIT or Apache 2.0 declaration. R01 bow.

**Submediant gaps**

* S02 changes slip under prescribed motion. The pitched cello still needs feedback from the nut, bridge and torsion before a thermal model can explain self-sustained onset.
* W01 refuted a universal output fade. Changing tuning, loss, excitation, noise and structural state independently during an ongoing contact remains open.
* A fresh triangular pluck loses the touch and unloading of a ringing string. Fixed spectral weights can also imprint an old pluck position. Bass harmonics, pedal harp, paired courses and movable bridges need persistent string identity.
* Our kit hits lack an interacting wire bed and two contacting hat rims. A mallet pulse with a fixed shape cannot distinguish a change in contact duration from a change in the bar.
* We lack native jet transit, bore-specific reed reflection, returning valve paths, free-reed clearance, wind-driven drones and a nasal junction. Output-level breath wander and a pressure change inside a feedback loop need different controls.

**Local evidence.** [STR01](luthier2-hand.md) isolates saddle distance. [STR03](luthier2-transfer.md) measures receiver loading. [STR02](luthier2-landing.md) tests selective damping and release separately. [STR04](luthier2-slip.md) recovers slip regimes with two velocity returns. [HIT02](luthier2-mallet.md) compares a moving contact with the fitted pulse.

**Third batch.** [STR07](luthier2-harp.md) verifies ideal paired strings and pedal changes. [AIR04](luthier2-valve.md) verifies junction power but misses two endpoint peak bins.

[AIR07](luthier2-tract.md) — Nasal coupling shifted the notch in three ideal ducts.

[MOVE10](luthier2-pedal.md) — Foot release changed residual energy and separate grip thresholds suppressed chatter.

[AIR06](luthier2-clearance.md) — Free-reed side flow affected the reduced onset and bend limits.

[AIR05](luthier2-supply.md) — Shared supply predicted pressure sag and recovery on a chest, bag and bellows.

[STR05](luthier2-collision.md) — Clearance and retreat changed first contact and decay for a single bass mode.

[STR06](luthier2-shear.md) — Distributed shear changed edge slip at fixed ribbon loading.

[HIT06](luthier2-resonator.md) — Returning tube force split the tuned bar peak.

[HIT04](luthier2-unison.md) — A shared loss port transferred energy between unison and detuned wires.

[HIT07](luthier2-snare.md) — Snare wires responded to tom excitation only through a connected path.

[CORE04](luthier2-cold.md) — Subframe resolution isolated torsional delay at matched thermal state on S01.

[CORE05](luthier2-fade.md) — Multi-phase switching met the absolute bound but retained relative failures.

[XA08](luthier2-trombone.md) recovered signed power conservation under unequal area changes in an isolated two-port test.

[RE06](luthier2-minimax.md) met the historical fault-step ratio on all 320 phases with offline lookahead. Continuous retuning still needs a moving-state test.

[MOVE12 and MOVE26](luthier2-recovery.md) checked contact-driven choke timing and a local per-hand recovery model. Human effort coefficients remain uncalibrated.

[XS07 and XS10](luthier2-polarization.md) separated beating from damping with equal launch work and compared ideal bass and ukulele observation operators.

[REF13](luthier2-archive.md) verified exact cello source replay.

**[Batch 13](luthier2-holdouts.md).** The frozen cello correction increased error at all four new pitches. Check harmonic imprinting in RE23.

**[Batch 14](luthier2-flute-boundary.md).** Aperture and offset separated passive tuning from even flow in the synthetic tilt study.

**[Batch 15](luthier2-history.md).** P03b failed on three single-pluck changes. RE31 improved all 30 offline cases, including prescribed maintained loads. Continuous nonlinear wear remains untested.

**[Batch 16](luthier2-pressure-controls.md).** XA07 borrowed the trumpet’s distinction between displacement and velocity. At matched aperture amplitude and zero swept flow, changing their phase mix moved the onset threshold by at least 128.84 Pa across two cup volumes in a reduced model. The earlier cello capture supplies no brass evidence.

**[Batch 17](luthier2-reed-motion.md).** XA05 replayed slow breath wander inside a reduced reed and on output gain alone. At matched level variation the blade opening changed by over 0.085 of rest only under pressure modulation. Neither arm changed registers. Verify competing registers on held fingerings before claiming a gain advantage.

**Batch 25.** [XA06 and P03e](luthier2-wind-paths.md) distinguish cut recovery from a retrigger and drive modulation from changing output level in five linear return paths. [XA11](luthier2-pipe-ranks.md) ties noise timing to pressure. [XA13](luthier2-tract-motion.md) checks moving delays before a parallel cascade fills the notch. Each is a synthetic mechanism test.

**Batch 30.** [REF21](luthier2-bow-speed.md) found that doubling travel speed increased normal load by 92–116% at fixed pressure settings. The manual route cannot support an isolated speed comparison. Keep RE23 blocked.

**Batch 31.** [XS22](luthier2-string-ports.md) recovered the two-input harp board response and distinct wood and nail markers, coincident at both observed releases. [REF21](luthier2-string-evidence.md) found another expression dependency before slip. Independent contact control remains unresolved.

**Next check.** Begin with [strings 2 and 4](luthier2-review-strings.md#ranked-experiments). For wear repeat W01 across switch phases with an absolute error limit. For valves measure incident and returned power.

**Batch 19.** [XS03](luthier2-pluck-transfer.md) recovered five missing harmonics from two synthetic pluck positions. Mode 20 remained a node of both. [P03c](luthier2-string-release.md) separated course and pedal identity from landing and unloading in analytic controls with amplitude errors under 4e-15. The same report refutes XS04 at its declared threshold. The modeled board and nail changed onset centroid by only 0.017 and 0.041 Hz on the specified attacks. These numerical controls leave measured release spectra open.

**[Batch 20](luthier2-bow-return.md).** P03a confirmed both end returns. XS12 reduced summed reversal error from 12.25 to 1.25 ticks with delayed torsion. [XS11](luthier2-bow-recovery.md) isolated lift diffusion. [XS14 and XS15](luthier2-cello-motion.md) found no qualifying wolf bursts with a saturating drive but measured transmission past a compliant stop. The two PMS page ranges for Mansour remain unverified.

**[Batch 21](luthier2-course-motion.md).** XS16–18 separated harp retuning work, paired release timing and transfer beyond the bridge. [XS19–20](luthier2-string-feedback.md) found enhanced decay at a tuned head and a different trajectory for in-loop grazing at matched output level. [XS08](luthier2-bridge-loading.md) located the pitch split missed by scalar bridge loss. These are controlled models.

**[Batch 22](luthier2-gong-motion.md).** XK17 separated passive steelpan energy exchange from unbounded one-way growth on a synthetic pair. [XK13](luthier2-bar-impact.md) separated bandwidth and restrike phase. [XK14](luthier2-box-response.md) distinguished rotating aperture loading from output gain.

**[Batch 23](luthier2-drum-drive.md).** XK20 separated snare contact and decay. P03d missed the minimum net work on the long rim drive. Keep gross and returned work separate before any later trial. [XK21](luthier2-cymbal-motion.md) distinguished a localized choke from fixed release.

### Pajupilli

[Repository](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) · [Source](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407)

A multi-family synthesizer by jyrkialakuijala. The guitar returns directional bridge motion to two string polarizations. Its room path treats early reflections separately. Apache 2.0 notice. R01 pluck.

**Submediant gaps**

* G01 fixes pickup geometry but keeps a fractional hand. G02 retains local loss without signed cross transfer. Missing effects include compliant pick release, dynamic tension, pickup gap and polarization-dependent loading.
* RB01 distributes normal force between strings. It cannot determine local stick and slip along the bow hair. Pedal retuning also needs existing displacement and velocity to survive a disc change.
* The native struck paths need separate tests of mallet restrikes, off-centre torsion, resonator loading, reed and tine pickups, pedal transitions and longitudinal motion.
* There is no equivalent construction path for side holes, pad clearance, lip swept flow, upstream tract, through-plate tongue flow, shared organ chest or singer cycle variation. Each needs a distinct control.
* A01 checks onset grouping. It leaves the source’s moving radiation pattern and directional cancellation untested.

**Local evidence.** [STR03](luthier2-transfer.md) checks signed transfer and [HIT03](luthier2-contact-results.md) checks finite membrane excitation. [STR02](luthier2-landing.md) tests a compliant pick and [HIT02](luthier2-mallet.md) a moving mallet. In [AIR02](luthier2-jet.md) we ran the pinned flute directly. At all three ramp speeds, the longer jet gave earlier attack, opposite the isolated travel correction. Retain the fixed clock for [WIND05](luthier2-plan.md#wind-comparisons) and separate growth from transit.

**Third batch.** [AIR03](luthier2-reed.md) reduced upper-band error by less than the predicted 0.25 dB. [STR07](luthier2-harp.md) verifies selective retuning on ideal strings.

[AIR08](luthier2-wheel.md) — Staggered gates preserved shared phase, foldback and leakage on a synthetic wheel bank.

[HIT08](luthier2-hats.md) — Two moving rims matched five ideal impacts and two silent controls.

[AIR06](luthier2-clearance.md) — Free-reed side flow affected the reduced onset and bend limits.

[AIR09](luthier2-feedback.md) — Two-operator history matched the Pajupilli control across host partitions.

[BODY04](luthier2-direction.md) — Delayed signed patches predicted cancellation at a fixed microphone.

[AIR05](luthier2-supply.md) — Shared supply predicted pressure sag and recovery on a chest, bag and bellows.

[STR06](luthier2-shear.md) — Distributed shear changed edge slip at fixed ribbon loading.

[HIT06](luthier2-resonator.md) — Returning tube force split the tuned bar peak.

[HIT04](luthier2-unison.md) — A shared loss port transferred energy between unison and detuned wires.

[HIT05](luthier2-damper.md) — Pad placement and fractional pedal pressure selected which partials decayed.

[HIT07](luthier2-snare.md) — Snare wires responded to tom excitation only through a connected path.

[RE01](luthier2-jet-growth.md) used fresh ramp measurements. A pressure-integral clock recovered the longer-edge leads but missed the timing gate.

[RE04](luthier2-envelope.md) recorded internal pressure crossings for 64 seeded external attacks. Aggregate timing improved while short-edge timing regressed. [MOVE09](luthier2-kick.md) separated pedal recovery from beater hold in a local single-mode fixture.

[RE05](luthier2-curvature.md) added 144 seeded flute observations. Nonlinear pressure interpolation failed the separate edge gates. [MOVE13/14](luthier2-strum.md) measured moving pick position and carryover of pick deflection in local synthetic strums.

[XA20](luthier2-lag.md) added 40 paired pressure and output measurements. [RE07](luthier2-lag-curve.md) measured 84 fresh pairs and retained three short-edge failures. [XK06](luthier2-keyboard.md) checked undamped treble in a local reduced fixture.

[XA21](luthier2-residual.md) restored the signed dry and direct interaction on 200 windows. [RE09](luthier2-hiss.md) failed to predict new short-edge onsets. [XS05](luthier2-legato.md) checked initial geometric stretching on a local string.

[XS06](luthier2-polarization.md) tested relative pickup velocity under joint motion. [XK12](luthier2-grip.md) examined lateral torsion. [XA22 and follow-ups](luthier2-dry-onset.md) measured seed dependence of pressure and lag predictions.

[XA23](luthier2-turbulence.md) verified early turbulence measurements without observing the crossing. [REF13](luthier2-archive.md) reproduced the R01 pluck.

**[Batch 13](luthier2-holdouts.md).** Only one new guitar course passed. Separate pitch from course in RE22. The [jet forecasts](luthier2-jet-forecast.md) also missed dry timing gates. Check phase before reuse.

**[Batch 14](luthier2-flute-boundary.md).** Jet phase can be recovered before onset under the fixed cutoff with matched and swapped controls.

**[Smooth transfer](luthier2-smooth-transfer.md).** Both [new phase forecasts](luthier2-jet-phase.md) failed despite accurate measurement. Two of six guitar cases passed both transfer gates. Check saddle distance at each fret.

**[Batch 16](luthier2-wave-retry.md).** RE32 passed the known-pulse checks after correcting staggered pressure sampling. All 20 intact flute attacks confirmed the direction of energy flow, yet six exceeded the 0.05 rad return-phase tolerance. This blocked RE29 and RE30 pending a new phase calibration.

**[Batch 17](luthier2-face-clock.md).** XA29 aligned the finite observation windows on growing traveling waves. Worst held synthetic phase error was below 0.00353 rad. RE39 retained the separator and recovered intact phase within 0.00975 rad across 32 host attacks. In [RE29 and RE30](luthier2-incoming-forecast.md), growth beat net pressure only at 100 µm and missed the rotated-control margin. Phase lost to net pressure in every group. Measure travel time and carrier drift before retrying.

**Batch 24.** [XK25 and XK26](luthier2-grip-cavity.md) separate grip redistribution from an overall fade and cavity loading from a bare roof. [XK27 and XK28](luthier2-grain-motion.md) separate grain packets and secondary contacts from count and tooth rate. [XA09](luthier2-reed-ports.md) isolates chamber compliance and duct inertia at fixed reed clearance. These are reduced tests.

**Batch 25.** [XA10](luthier2-wind-paths.md) separates directional onset from loaded beat rates. [XA11, XA12 and P04d](luthier2-pipe-ranks.md) test attack timing, chimney area and six isolated controls. [XA14 and XA15](luthier2-choir-source.md) recover ideal pulse changes and move the first resonance closer to its target in ten of sixteen vowel and range cases. Two high rounded vowels remain below the fundamental.

**Batch 28.** [XA33](luthier2-jet-timing.md) recovered all twelve known delays. Ten of sixteen carrier fits reached a search limit on development attacks. XA36 will measure how reliably we can reject ambiguous estimates.

**Batch 29.** [XA36](luthier2-jet-quality.md) retained 18 of 18 clear sweeps and rejected 90 of 90 adverse controls. All eight development attacks were too weak to qualify. XA37 must establish usable coverage before forecasts.

**Batch 30.** [XA37](luthier2-jet-search.md) retained the synthetic safeguards but recovered no usable development timings. Require independent timing evidence in RE52 before using these observations for forecasts.

**Batch 31.** [REF24](luthier2-string-ports.md) separates the acoustic body from a magnetic pickup. [String and bell references](luthier2-string-evidence.md) still lack independent measured controls. [XK33](luthier2-control-audit.md) distinguishes simultaneous tip and hoop work from a rendered click.

[Batch 34 · RE53](luthier2-jet-return.md) found the expected direction of the late return at two faces, but the peaks lay beyond the original causal window. The slower early ramps reached both search boundaries. Isolate a known first pass before using jet timing as an onset predictor.

**Batch 35.** [First-pass timing](luthier2-first-pass.md) recovered lossless delays. Loaded returns arrived at 56 and 59 frames, too late for either forecast.

**Next check.** Isolate an earlier reflection from outgoing leakage before using the first 32 frames.

**[Batch 15](luthier2-bore-waves.md).** XA26 used the grid convention to test known pulses. False return exceeded 0.005 Pa on a narrow pulse. Require RE32 before the next intact forecast.

**[Guitar hand position](luthier2-saddle-distance.md).** REF23 verified distance conversion and detected the high-fret clamp. In RE28 the fixed 130 mm hand position reduced spectral shape error on all eight notes, but only two met the matched dry and fixed-filter gates. Separate pickup and body responses under independent excitation.

**Batch 19.** [P04a](luthier2-pluck-transfer.md) separated static pick, tension and gap effects from signed load in eight reversals. [XK08](luthier2-tine-response.md) ran the isolated [tine rotations and bar](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tinepiano.cc#L715) directly. The one-way bar changed projected beat depth by at least 5.50 dB with identical intrinsic axes. [XK09](luthier2-pickup-observations.md) changed current H2/H1 by a factor of 2.082 through slot half-width in a numerical pickup. The shared linear RC bar preserved superposition.

**[Batch 20](luthier2-bow-spatial.md).** XS13 found lift and recontact timing changes at both tilt rates and residual load after leveling. This is a two-support stick comparison, without individual hair shear.

**[Batch 21](luthier2-course-motion.md).** XS16 matched intermittent fork contact to two joined analytic arcs. Disengaging the disc silenced its reaction without removing retune work. Redistribution among upper modes remains outside this test.

**[Batch 22](luthier2-bar-bending.md).** XK11 improved upper bending frequencies with shear and rotation. [P04c](luthier2-bar-impact.md) isolated restrike, torsion, pickup, damper, tube and axial motion. [XK15](luthier2-box-response.md) used estimated geometry. XK16 still needs strike labels independent of the partials. The bar and mallet citations remain leads under REF11.

**[Batch 23](luthier2-head-waves.md).** XK18 separated angular stiffness, air mass and relative head motion. XK24 preserved phase through pedal reversal at prescribed ratios. [XK19 and XK20](luthier2-drum-drive.md) measured head restraint and wire contact. [XK21 and XK22](luthier2-cymbal-motion.md) isolated grip and tilted rim effects. [XK23](luthier2-palm-motion.md) measured palm rotation at fixed area. These are isolated numerical controls.

### DustyTable

[Repository](https://github.com/aike/DustyTable/tree/95db756f1563b50ee120641cd7686458130ffbd2) · [Source](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L69)

A turntable mechanics model by aike. Stylus penetration runs on a finer clock with filtering before decimation. Groove travel controls spatial events. Standalone DSP has an MIT notice. R01 surface.

**Submediant gaps**

* H01 and C01 address hammer integration and filtering. Other contacts still need their own impact convergence checks. Reusing piano felt parameters for a stylus or hard rim would conflate material and integration error.
* Seeded wear does not locate a defect along a moving surface. Reversals, stops, mechanical inertia and different switch thresholds on press and return can change event timing.

[BODY03](luthier2-defect.md) — Travel-based defects stopped at rest and followed reversals.

[REF13](luthier2-archive.md) verified the empty-groove source independently of the fitted filter.

**[Batch 13](luthier2-holdouts.md).** 45 rpm passed the shape gate but magnitude error rose. Speed transfer needs more seeds.

**[Batch 18](luthier2-piano-support.md).** XK07 used the load from the [button stops](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/Mechanics.cpp#L376-L401) as a mechanical analogy. The independent piano key and pedal controls separated signed momentum from housing pressure across 18 speed pairs. Two thresholds gave four switches across the reversal probes, compared with twelve at a single threshold. These are prescribed strokes with inelastic stops.

**Next check.** Compare contact impulse at two time steps and event positions at two speeds in [shared trial 3](luthier2-review.md#shared-mechanics-and-capture).

**[Batch 23](luthier2-cymbal-motion.md).** P05a measured convergence separately by force law. Coarse stylus peak error reached 11.92%. The rim and felt results cannot set a common step budget for every contact.

## String, keyboard and contact models

### stk

[Repository](https://github.com/thestk/stk/tree/6aacd357d76250bb7da2b1ddf675651828784bbc) · Source [stk](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Bowed.cpp#L103) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/modalinst.h#L104) · STK notice

Cook and Scavone’s Synthesis ToolKit provides compact waveguide, modal and mesh instruments. Its bow receives motion from both string segments.

**Submediant gaps**

* Prescribed cello motion misses propagation feedback. The guitar study needs separate checks of loop phase, dispersion, pickup cancellation and retained wave state. The current kit has no spatial mesh control for head dispersion.

**[Batch 14](luthier2-reference-controls.md).** Three pressures produced exact internal bridge wave replay at integer delays. Fractional travel remains open.

**Batch 24.** [XK27](luthier2-grain-motion.md) found much longer bursts from compact grain packets than from count-matched uniform random times. The control does not represent all stochastic processes or an STK capture.

**Next check.** Split the propagation delay at the bow. Also inspect [replucking](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/StifKarp.cpp#L135) for retained wave state before a second attack.

**[Batch 20](luthier2-bow-return.md).** IR29 used the STK settings as a control. A shared bow law alone did not transfer the controller mapping and loop settings to violino.

**[Batch 21](luthier2-loop-phase.md).** XS21 and P06a separated filter phase from dispersion, verified two path delays and pickup cancellation, and measured grid dispersion independently. No STK renderer parity is implied.

**[Batch 23](luthier2-head-waves.md).** XK29 reduced worst rectangular mesh dispersion error by 94.04% when refining both axes fourfold. The air comparison uses a separate supported plate.

### BowedStringJUCE

[Repository](https://github.com/SilvinWillemsen/BowedStringJUCE/tree/e1d701beb5ab28b3d2deff09c33aba863563292c) · Source [BowedStringJUCE](https://github.com/SilvinWillemsen/BowedStringJUCE/blob/e1d701beb5ab28b3d2deff09c33aba863563292c/Source/ViolinString.cpp#L123) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L406) · No root license located

Silvin Willemsen’s bowed-string finite difference demonstration solves relative velocity with a nonlinear iteration.

**Submediant gaps**

* The prescribed source bypasses this root selection. Our contact study cannot tell whether a branch jump at bow reversal reflects actual slip or solver failure.

**Next check.** Seed a relative velocity solve from the previous step. Log residuals and cap iterations in our solver. Count failures during reversals.

**[Batch 20](luthier2-bow-recovery.md).** P07a resolved 249 unique roots with a bounded Newton solve. The original step tolerance left residuals up to 7.67e-8 m/s. Multiple-root selection remains untested.

### ness

[Repository](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/tree/14c7b47e4cb32eda09bc75ad938cff90d5ff245b) · Source [ness](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/GuitarString.cpp#L8) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L24) · MIT

Edinburgh’s network simulator resolves spatial finger, fret and board collisions. It also offers a nonlinear embedded plate and an air grid.

**Submediant gaps**

* Bass playback lacks a moving obstacle solve. A separate bowed contact cannot validate both polarizations. Our reduced plate and kit paths need an independent comparison for air loading and amplitude-dependent transfer.

[HIT09](luthier2-crash.md) — A three-mode numerical plate reproduced delayed transfer under time refinement.

**Next check.** Separate finger motion, fret and backboard collisions. Check interpenetration and work as the active contact set changes.

**[Batch 20](luthier2-bow-spatial.md).** IR08 matched the directly hosted coupled strings and moving finger. P08a separately tested modal bow axes and a nonlinear plate against spatial grids. The pressure comparison covers sealed uniform air only.

**[Batch 23](luthier2-head-waves.md).** XK29 compared dry and loaded bending poles with an independent fluid energy integral. This is an ideal two-sided inertial limit, without full room or radiation dynamics.

### faustlibraries

[Repository](https://github.com/grame-cncm/faustlibraries/tree/ed5bc32ef5f6eae360805c9bf92357457cb77a52) · Source [faustlibraries](https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/physmodels.lib#L243) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L15) · Per file, check exception

GRAME’s physical modeling libraries describe directional wave ports and a pluck spring that tips into release. Some guitar bridge ports are placeholders.

**Submediant gaps**

* Starting with a triangle skips force buildup and reaction on the pick. A moving bow point also needs both segment delays to change while their sum and filter phase stay controlled.

**Next check.** Keep traveling waves separate from the observation tap. Compare Leonard and Michon’s [pluck interaction](https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/mi.lib#L504) with an imposed force. Convert sample-dependent coefficients before comparing rates.

**Batch 19.** [P09a](luthier2-string-release.md) matched signed pick reactions to within 3e-17 and counted exact geometric returns at three bow positions for a fixed 240-sample round trip. These are analytic controls without a Faust runtime.

### ddsp-piano

[Repository](https://github.com/lrenault/ddsp-piano/tree/e868b7ccd3fe31b39132048a72561d7fcf1b465f) · Source [ddsp-piano](https://github.com/lrenault/ddsp-piano/blob/e868b7ccd3fe31b39132048a72561d7fcf1b465f/ddsp_piano/modules/inharm_synth.py#L20) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L511) · Apache 2.0

A differentiable piano synthesizer with stretched partials and filtered residual noise. Its frequency law also shifts the first partial.

**Submediant gaps**

* Our keyboard prior has no comparable held-out separation of partial drift, decay and residual energy. G01 anchors the first partial, so copying a stretch parameter would create a pitch error.

**[Batch 18](luthier2-piano-partials.md).** P10a normalized stretch to the measured first partial and recovered held upper frequencies within 0.000414 cent. IR10 matched the isolated oscillator bank within 0.00152 relative L2 using analytical strike envelopes and no weights. XK10 failed despite accurate pitch and drift. Key 79 had a decay error of 0.379/s against a 0.05/s limit. At least 99.97% of the wrong-parameter error survived fitting the two residual bands.

**Batch 28.** [XK32](luthier2-partial-drift.md) measured how a drifting partial can look like damping. Tracking frequency kept amplitude error below 0.036% across isolated synthetic sweeps. We still need evidence for overlapping partials.

**Next check.** Check transfer to an independently measured transient with an estimated noise phase. Preserve separate error limits for drift and decay.

### Moan

[Repository](https://github.com/xirtus/Moan/tree/9019bcb0ac50a12fd9245d6e09f26f8ec09ed47e) · Source [Moan](https://github.com/xirtus/Moan/blob/9019bcb0ac50a12fd9245d6e09f26f8ec09ed47e/crates/prowave-engine/src/epiano.rs#L11) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/README.md#L152) · Check ProWave GPL terms

A Rust workstation containing ProWave and SYMP. Its electric piano places electrostatic conversion at the reed before common amplification.

**Submediant gaps**

* A common nonlinear effect after a mix can introduce interactions absent from independent reed pickups. Our struck keyboard path cannot isolate that ordering. Shared PMS ancestry also limits independent validation.

**Batch 24.** [P11a](luthier2-reed-ports.md) found sum and difference tones when mixing displacements before nonlinear conversion. Separate ideal pickups suppressed both. This is an analytic circuit control.

**Next check.** A reed-local electrostatic pickup precedes shared amplification. Test simultaneous tones for cross-products before and after the sum.

## Bores and controls

### cppBrass

[Repository](https://github.com/SilvinWillemsen/cppBrass/tree/40be9586d73fa2655d402f982980bbaf09830c6b) · Source [cppBrass](https://github.com/SilvinWillemsen/cppBrass/blob/40be9586d73fa2655d402f982980bbaf09830c6b/Trombone/Source/Tube.cpp#L314) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L24) · No root license located

A trombone simulation with staggered bore updates and changes to the grid as the slide moves.

**Submediant gaps**

* We cannot yet represent a moving bore or distinguish pressure loss at a moving boundary from a lip transient.

**[Batch 16](luthier2-vent-controls.md).** P12a recovered a 0.2 Pa pressure increment across a moving probe on a manufactured staggered field. The nearest-cell readout introduced a 0.057 Pa step. No upstream code ran. Dynamic remeshing and a live lip boundary remain open.

**Next check.** Couple time-staggered pressure and velocity updates to moving lips. At a [moving grid boundary](https://github.com/SilvinWillemsen/cppBrass/blob/40be9586d73fa2655d402f982980bbaf09830c6b/Trombone/Source/Tube.cpp#L560) inspect artificial pressure jumps independently of lip motion.

### Ness-Brass-Interface

[Repository](https://github.com/tommmmudd/Ness-Brass-Interface/tree/09ffe84648f28afeaaf489e581700fc3979b6bbb) · Source [Ness-Brass-Interface](https://github.com/tommmmudd/Ness-Brass-Interface/blob/09ffe84648f28afeaaf489e581700fc3979b6bbb/format_score_and_instrument.js#L73) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/trumpet.md#L506) · No root license located

A control front end that writes NESS instrument and score descriptions, including valve trajectories.

**Submediant gaps**

* Our request types have no reusable bore plus fingering and valve timeline. A single pitch does not encode slide position, transition timing or the path taken.

[P13a](luthier2-trombone.md) replayed a shared reopening schedule on two tubes. The same exit time could correspond to opposite ends.

**Next check.** Preserve separate geometry and gesture descriptions. This is a NESS front end. Pajupilli warns that the example valve lengths describe a generic demonstration.

### OpenWInD

[Repository](https://gitlab.inria.fr/openwind/openwind) · Inspected release [OpenWInD 0.12.4](https://pypi.org/project/openwind/0.12.4/) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L12) · GPLv3

An Inria wind acoustics solver with multi-fingering impedance and separate resonance and antiresonance extraction.

**Submediant gaps**

* Our modeler has no passive bore comparison across fingerings. Peak frequency alone cannot identify partial openings or a side branch that moves an impedance minimum.

[BODY02](luthier2-aperture.md) — Longer necks shifted both poles at constant aperture area.

[P14a](luthier2-vent.md) recovered two complex maxima and minima under partial opening and cross fingering in a local network.

[MOVE23](luthier2-wind-gesture.md) found an intermediate passive peak selection under staggered pad travel.

**[Batch 16](luthier2-bore-controls.md).** REF01 used 0.12.4 to regenerate the hose response. The normalized Cartesian convention recovered the solver impedance. P60a also preserved both steps in an independent tube test. [REF03](luthier2-brass-evidence.md) found different low-frequency slopes for flanged and unflanged ends in the implementation. The paper and correction still need review. NF14 still needs an unseen fingering.

**Batch 26.** [NF14](luthier2-vent-sweep.md) matched the first three maxima and minima in every fingering. Worst frequency error dropped from 39 Hz to zero bins on the reserved cross-fingering. Both models matched on the closed grid, refuting strict improvement everywhere. XA34 and RE50 preserve this distinction.

**Batch 27.** [XA34](luthier2-extrema.md) bounded interpolation errors using independent noiseless resonators and a held tube family. This leaves NF14 unchanged. The original closed-hole tie and any new geometry wait for RE50 after ARCH01.

**Batch 31.** [REF03](luthier2-wind-literature.md) traces the radiation correction and [XA31](luthier2-probe-loads.md) the moving reed derivative. Neither supplies measured effective area.

**Next check.** Inspect input impedance over fingerings. Match dips as well as peaks before adding a reed. See release details below.

## Mode shapes, estimation and propagation

### jaxdiffmodal

[Repository](https://github.com/rodrigodzf/jaxdiffmodal/tree/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0) · Source [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/jaxdiffmodal/coupling.py#L898) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L512) · GPLv3

A differentiable modal simulator with separate spatial excitation, modal transforms and geometric coupling coefficients.

**Submediant gaps**

* Fitted tom and cymbal responses lack an explicit way to vary impact width independently of geometry and nonlinear transfer.

**Next check.** Separate geometric coupling coefficients from [spatial forcing](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/jaxdiffmodal/excitations.py#L54). A wider hit can suppress a mode without changing the plate.

**[Batch 15](luthier2-ports.md).** NF15 and P15a verified modal derivatives and finite footprint attenuation at a withheld contact position.

### flamo

[Repository](https://github.com/gdalsanto/flamo/tree/bf93df28b3aa22b43b1fc1acba146c3c9c7cbad2) · Source [flamo](https://github.com/gdalsanto/flamo/blob/bf93df28b3aa22b43b1fc1acba146c3c9c7cbad2/flamo/auxiliary/scattering.py#L7) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L516) · MIT

A differentiable audio processing library. Its scattering design combines orthogonal mixing, parallel delays and attenuation over travel time.

**Submediant gaps**

* A01 checks early response selection. It does not demonstrate passive late decay when path lengths or scattering density change.

**Next check.** Use orthogonal mixing and delay-dependent attenuation as a passive room control. Compare decay by elapsed time when lengths change.

**[Batch 15](luthier2-ports.md).** NF16 and P16a verified attenuation per elapsed second across two delay grids and rotations.

### ddsp

[Repository](https://github.com/magenta/ddsp/tree/676aa9d8016e9b0e962d02cb9133081439e4a435) · Source [ddsp](https://github.com/magenta/ddsp/blob/676aa9d8016e9b0e962d02cb9133081439e4a435/ddsp/losses.py#L132) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L505) · Apache 2.0

Magenta’s differentiable DSP library includes a multi-resolution spectral objective with linear and log options.

**Submediant gaps**

* A single R01 spectral shape score can hide attack smearing or loss of a quiet tail. Separate windows and time scales would expose that tradeoff.

**Next check.** Score linear and log magnitude at several window lengths. Report attack and tail separately. Retain signed pressure or velocity for causality.

**[Batch 15](luthier2-bandwidth.md).** NF17 and P17a separated attack blur from lost quiet tails. Native windowed scores matched all 72 pinned measurements.

### chowdsp_wdf

[Repository](https://github.com/Chowdhury-DSP/chowdsp_wdf/tree/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1) · Source [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/include/chowdsp_wdf/util/defer_impedance.h#L10) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L199) · BSD 3-clause

A C++ wave digital filter library with deferred propagation of impedance updates through connected elements.

**Submediant gaps**

* There is no tested ordering contract for a prospective circuit or tone-hole tree when several impedances change in the same frame. A stale parent value could cause an artificial transient.

**Next check.** Batch changes to dependent impedances. Refresh parent values before the next sample and permute update order as a regression test.

**[Batch 15](luthier2-circuits.md).** NF18 and P18a matched the wave and energy sequence across all six edit orders. Stale parent impedance changed the wave.

## Second round from jaxdiffmodal and chowdsp_wdf

### VKPlate

[Repository](https://github.com/Nemus-Project/VKPlate/tree/bf842a6dd775d530ba28440f4233bb5225157725) · Source [VKPlate](https://github.com/Nemus-Project/VKPlate/blob/bf842a6dd775d530ba28440f4233bb5225157725/private/eigenMAC.m#L12) · Via [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/README.md#L101) · GPLv3

A plate modeling toolkit with common-grid eigenvector comparisons and sign alignment.

**Submediant gaps**

* P01 mobility does not establish which mode moved through a near crossing. Comparing only the loudest peaks can reverse identities.

[BODY01](luthier2-tracking.md) — Mass-weighted shapes preserved mode identity across two rib sweeps.

**Next check.** Compare mode shapes on a common grid using modal assurance. Align sign before comparing signed residues. Match a subspace for a near-degenerate pair.

**[Batch 22](luthier2-bar-bending.md).** NF19 directly exercised eigenMAC with a grid change and a two-mode exchange. The host preserved input signs. The native assignment also orients the shapes. Repeated modes require subspace checks.

### magpie-python

[Repository](https://github.com/Nemus-Project/magpie-python/tree/9779bbd9f461de55c196ca7080c12ea6a6056407) · Source [magpie-python](https://github.com/Nemus-Project/magpie-python/blob/9779bbd9f461de55c196ca7080c12ea6a6056407/magpie/youngcalc.py#L8) · Via [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/README.md#L102) · GPLv3

A plate eigenmode toolkit that estimates Young’s modulus from selected frequencies under specified boundary conditions.

**Submediant gaps**

* Our equivalent plate can trade support stiffness against material parameters. An in-sample modal match does not distinguish them.

**Next check.** Infer modulus from a subset of modes with specified edge supports. Hold out modes and a second support condition to expose compensating errors.

**[Batch 22](luthier2-bar-bending.md).** NF20 verified all three unseen modes. P20a transferred the fitted modulus to six prescribed restrained modes. The upstream unused test slice skips the first withheld index. Score every withheld frequency independently.

### VKGong

[Repository](https://github.com/rodrigodzf/VKGong/tree/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3) · Source [VKGong](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/matlab/VK-Gong/Code/Nonlinear%20characteristics%20functions/Circular/H_tensorCircular.m#L10) · Via [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/README.md#L103) · CC BY-SA 4.0

A nonlinear gong model that computes coupling between transverse and in-plane modes under specified supports.

**Submediant gaps**

* An independent crash profile cannot predict delayed transfer between modes or distinguish that transfer from a stiffer initial strike.

**Next check.** Distinguish transverse and in-plane modes in a circular plate. Hold [strike duration](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/matlab/VK-Gong/Code/Excitation%20and%20damping%20functions/Common/StrikeExcitation.m#L9) fixed in seconds during rate changes.

**[Batch 22](luthier2-gong-motion.md).** NF21 directly measured launch-dependent energy conversion with the original kernel on synthetic modes. P21a disconnected the stress coupling and varied duration at fixed impulse across two rates. Injected energy still depends on duration.

### ChowKick

[Repository](https://github.com/Chowdhury-DSP/ChowKick/tree/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2) · Source [ChowKick](https://github.com/Chowdhury-DSP/ChowKick/blob/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2/src/dsp/PulseShaper.cpp#L22) · Via [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/README.md#L17) · BSD 3-clause

An electronic kick synthesizer with separate pulse shaping and a resonant filter.

**Submediant gaps**

* Pitch changes in a kick profile can come from excitation or resonance. Our fitted hit alone cannot attribute the glide to membrane tension.

**Next check.** Vary pulse shaping independently of the [resonator](https://github.com/Chowdhury-DSP/ChowKick/blob/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2/src/dsp/ResonantFilter.cpp#L5). An electronic kick provides a control for apparent pitch glide.

**[Batch 23](luthier2-drum-drive.md).** IR22 matched the isolated linear processor on withheld excitation duration. P22a found a 10.953 Hz apparent shift early versus 0.097 Hz late with unchanged resonance. Separate estimator timing from true pitch change.

### BYOD

[Repository](https://github.com/Chowdhury-DSP/BYOD/tree/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9) · Source [BYOD](https://github.com/Chowdhury-DSP/BYOD/blob/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9/src/processors/modulation/scanner_vibrato/ScannerVibrato.cpp#L188) · Via [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/README.md#L16) · GPLv3

An effects collection with a scanner vibrato model using weighted taps and channel phase.

**Submediant gaps**

* An event-level pitch modulation does not reproduce phase-dependent tap mixing or distinguish it from rotating radiation.

**Next check.** Track scanner tap weights and channel phase separately from rotor speed and mechanical reed motion.

**[Batch 15](luthier2-circuits.md).** NF23 matched both scanner channels at 14 nodes.

**Batch 19.** [P23a](luthier2-pickup-observations.md) combined BYOD scanner position and channel checks with independent hypothetical free-field rotor snapshots. Peak error was 3.27e-7. The rotor belongs to the control only.

### WaveDigitalFilters

[Repository](https://github.com/jatinchowdhury18/WaveDigitalFilters/tree/f391774967fa29aa595de6b594077167a9502765) · Source [WaveDigitalFilters](https://github.com/jatinchowdhury18/WaveDigitalFilters/blob/f391774967fa29aa595de6b594077167a9502765/TR_808/HatResonator/src/HatResonatorWDF.h#L8) · Via [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/README.md#L14) · GPLv3

A collection of wave digital circuit examples including a capacitor-based electronic hi-hat resonator.

**Submediant gaps**

* A hat profile selected per event has no equivalent circuit memory. A second hit can reveal state even in the absence of mechanical contact.

**Next check.** Check capacitor memory on a second hat pulse. Use this as a circuit control for attack history, distinct from cymbal contact.

**[Batch 15](luthier2-circuits.md).** NF24 and P24a recovered capacitor memory across unequal pulses without mechanical contact.

## Additional air and electronic sources

### flute-thesis

[Repository](https://github.com/buha/flute-thesis/tree/7294fe5410f024338d95dc97f23a7d2efdbf633b) · [Source](https://github.com/buha/flute-thesis/blob/7294fe5410f024338d95dc97f23a7d2efdbf633b/Woodwind.c#L394-L455) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/keywork.md#L9-L13) · Terms pending review

Paul Dickens’ flute research includes a transfer-matrix impedance calculation and [instrument geometry](https://github.com/buha/flute-thesis/blob/7294fe5410f024338d95dc97f23a7d2efdbf633b/xml/ModernFlute.xml#L3-L12).

**Submediant gaps**

* The native modeler has no geometry-based check for chimney mass or cross-fingering. An effective length cannot capture the complete resonance pattern.

**[Batch 17](luthier2-duct-studies.md).** P25a cropped the downstream head through the first open trill hole. The upper two peaks moved at least 113 Hz on removing the chimney. The four peak frequencies agreed with an independent finite element solve within 0.0061%. This checks the dimensional reading only.

**Next check.** Add the upstream stub and a full fingering. Compare upper peaks with a second solver using identical end corrections and temperature.

### setBfree

[Repository](https://github.com/pantherb/setBfree/tree/39a2106444ed253912ccae10ee0e2ec1476f5863) · [Source](https://github.com/pantherb/setBfree/blob/39a2106444ed253912ccae10ee0e2ec1476f5863/src/tonegen.c#L310-L313) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/tonewheel_organ.md#L1017-L1018) · Terms pending review

A tonewheel organ simulator with explicit leakage locations and foldback.

**Submediant gaps**

* The chip renderer generates oscillators per event. It does not preserve a common shaft phase, leakage between physical neighbors or reuse of a wheel across folded keys.

[AIR08](luthier2-wheel.md) — Staggered gates preserved shared phase, foldback and leakage on a synthetic wheel bank.

**Batch 25.** [IR26](luthier2-pipe-ranks.md) matched the terminal, peak bin and relative level for two upper-manual keys with low foldback and two drawbar settings. A steady key tests routing and gain. It leaves startup and absolute level unqualified.

**Next check.** Stagger key gates and compare the phase and leakage spectrum of two keys sharing a wheel.

### dexed

[Repository](https://github.com/asb2m10/dexed/tree/6b85c8e3f81e461b32372007660156bf88479ed8) · [Source](https://github.com/asb2m10/dexed/blob/6b85c8e3f81e461b32372007660156bf88479ed8/README.md#L7-L15) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/fmsynth.h#L1-L12) · Terms pending review

A digital FM instrument. Its credits trace the synthesis engine to Google’s Android synthesizer. Evidence here is the project description and lineage.

**Submediant gaps**

* Our chip path has no equivalent operator graph and envelope timing comparator. Counting Dexed and its ancestor as independent targets would overstate validation.

[AIR09](luthier2-feedback.md) — Two-operator history matched the Pajupilli control across host partitions.

**Batch 25.** [IR27](luthier2-choir-source.md) matched the scalar operator pair under a held feedback setting. Baseline samples matched Android exactly. Count both engines as one related family.

**Next check.** Use one documented algorithm with original numeric settings. Verify envelope timing separately from feedback.

### music-synthesizer-for-android

[Repository](https://github.com/google/music-synthesizer-for-android/tree/f67d41d313b7dc85f6fb99e79e515cc9d208cfff) · [Source](https://github.com/google/music-synthesizer-for-android/blob/f67d41d313b7dc85f6fb99e79e515cc9d208cfff/app/src/main/jni/fm_core.cc#L110-L139) · Via [dexed](https://github.com/asb2m10/dexed/blob/6b85c8e3f81e461b32372007660156bf88479ed8/README.md#L7-L15) · Terms pending review

Google’s FM synthesis engine routes operator outputs through buses and maintains feedback history.

**Submediant gaps**

* Wiggle’s oscillator behavior cannot serve as an FM feedback reference. A new path needs persistent operator state independent of render block size.

[AIR09](luthier2-feedback.md) — Two-operator history matched the Pajupilli control across host partitions.

**Batch 25.** [IR28](luthier2-choir-source.md) reproduced a held carrier attack under a fixed frequency ratio. The direct kernel shares ancestry and baseline samples with Dexed. No complete patch or device claim.

**Next check.** Check a two-operator analytic control, enable feedback, then change block partitions without resetting history.

## GitHub instrument search

The first direct GitHub pass returned 131 distinct repositories across 13 queries, taking up to 35 results apiece. We selected 25 for source review, favoring mechanisms that could be isolated with a control. Search results change. Use the pinned links for replication. We did not run these projects or acquire audio. A reference to a named upstream sample records the author's observation only.

Search terms included `waveguide piano`, `"physical modelling" synthesis`, `"physical modeling" synthesis`, `FDTD instrument`, `"physical modeling" violin`, `"physical modeling" drum`, `"digital waveguide" flute`, `"physical modeling" guitar`, `"physical modeling" synthesizer`, `"modal synthesis" bell`, `"physical modelling" cymbal`, `"physical modelling" snare`, `"physical modeling" percussion`.

Start with [strings](#strings-and-moving-contacts), [keys and bars](#keys-and-bars), [winds and voice](#winds-and-voice) or [percussion and resonators](#percussion-and-resonators). Earlier citations and the direct search overlap. Count a given implementation once.

Two screening results explain exclusions. [SpringyDrums](https://github.com/albin0e/SpringyDrums/tree/73696606279ba5bed2397a79df24e280c8a4e04e) has a [registration stub](https://github.com/albin0e/SpringyDrums/blob/73696606279ba5bed2397a79df24e280c8a4e04e/SpringyDrums/src/plugin.cpp#L5-L10) and built modules without the corresponding module implementation at that path. [Chinese chime bells](https://github.com/wizonce9/A-Novel-Physical-Modeling-Approach-for-Sound-Synthesis-of-Chinese-Chime-Bells/tree/d5fd2b634d692bfba32a2e369feb5c99fcaf4a02) contains sample instrument assets. Neither tree established a reproducible contact law for comparison.

## Strings and moving contacts

### violino

[Repository](https://github.com/knoguchi/violino/tree/50a2123c1191245e2bb04dddeb8737cb4f827052) · [Source](https://github.com/knoguchi/violino/blob/50a2123c1191245e2bb04dddeb8737cb4f827052/violino-core/src/string.rs#L42-L57) · [Friction curve](https://github.com/knoguchi/violino/blob/50a2123c1191245e2bb04dddeb8737cb4f827052/violino-core/src/bow.rs#L4-L16)

A Rust bowed-string library by knoguchi, found through GitHub search. The STK-inspired junction widens the sticking region as pressure rises. Both delay segments have a two-sample minimum **after** a fixed four-sample correction. Close to the bridge, moving the bow can therefore change the total delay. [MIT or Apache 2.0 declaration](https://github.com/knoguchi/violino/blob/50a2123c1191245e2bb04dddeb8737cb4f827052/Cargo.toml#L6-L10).

**Submediant gaps**

* [Bowed physics](../../src/submediant/bowed_physics.py#L79) weights prescribed harmonics by position. It cannot expose detuning from a minimum segment length in a replacement waveguide.
* [Pressure excitation](../../src/submediant/bowed_pressure.py#L73) shapes prescribed spans. A friction curve can instead alter how long a returning wave sticks to the bow.

**Next check.** At a fixed fundamental and sample rate, sweep bow position across the minimum-delay boundary. Compare independent segment clamping with redistributing the same total delay. Reject the correction if steady pitch still jumps by over one cent at the boundary. Report loss of sustained motion separately.

**[Batch 20](luthier2-bow-return.md).** IR29 and P29b reproduced the Rust bridge trace and a rise from 171 to 341 sticking samples per 900. [P29a](luthier2-bow-spatial.md) identified a pitch deficit near the shortest segment. Controller values are uncalibrated.

### GuitarPhys

[Repository](https://github.com/puchinya/guitar-phys/tree/5b77d47ded7709cd9669490c80773e662463b63a) · [Source](https://github.com/puchinya/guitar-phys/blob/5b77d47ded7709cd9669490c80773e662463b63a/crates/guitar-phys-core/src/string_wg.rs#L1287-L1303) · [Loss update](https://github.com/puchinya/guitar-phys/blob/5b77d47ded7709cd9669490c80773e662463b63a/crates/guitar-phys-core/src/string_wg.rs#L1531-L1536) · [Smoothing](https://github.com/puchinya/guitar-phys/blob/5b77d47ded7709cd9669490c80773e662463b63a/crates/guitar-phys-core/src/string_wg.rs#L1608-L1619)

A six-string Rust engine by puchinya, found through GitHub search. During a slide, a change in rounded pitch triggers a body tap and briefly changes high-frequency loss differently in the two transverse directions. Wound strings can add squeak. The roughly 1.4 ms loss command passes through a slower smoother, so its duration alone does not specify the acoustic effect. [MIT workspace declaration](https://github.com/puchinya/guitar-phys/blob/5b77d47ded7709cd9669490c80773e662463b63a/Cargo.toml#L10-L13).

**Submediant gaps**

* [Expressive Cedar](../../src/submediant/cedar_native.py#L79) carries a slide through one attack. [Handling](../../src/submediant/string_handling.py#L32) keys movement to note changes. Intermediate fret crossings can change the sounding string even with the handling layer muted.
* Rounding pitch would also detect some bends. Distinguish finger travel from tension changes before introducing any crossing force.

[P30a/b](luthier2-slide.md) counted five interior crossings across equivalent slide partitions and none during bends. Directional loss remains a research option.

[MOVE16](luthier2-legato.md) separated slides from finger excitation and position-dependent damping on matched Cedar endpoints.

**Next check.** Run the same five-semitone trajectory as a slide and as a bend, then subdivide the slide into linked segments. Require five interior threshold events for either slide representation and zero for the bend. With tap and squeak muted, compare high-partial energy against the loss-disabled control at each crossing.

**Batch 19.** [IR30](luthier2-string-release.md) checked two release speeds against the pinned Rust host on a wound sixth string. Both decay caps matched within 10 ns and both runs placed the fret crown on samples 255 through 321 at 48 kHz.

### GayageumSynth

[Repository](https://github.com/dhilowitz/GayageumSynth/tree/3f7348eb65966b17d1c027560c90a3ae0c49e02e) · [Source](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L50-L99) · [Decay compensation](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L107-L135) · [Loop](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/Source/GayageumString.cpp#L208-L231)

David Hilowitz’s JUCE model of the twelve-string Korean gayageum, found through GitHub search, [credits Cho and colleagues](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/README.md#L63-L67). Direct tuning sets delay immediately. Moving an anjok (movable bridge) changes the target delay gradually. The loop gain compensates for repetition rate but interpolation, filtering and a further feedback factor also affect decay. [MIT notice](https://github.com/dhilowitz/GayageumSynth/blob/3f7348eb65966b17d1c027560c90a3ae0c49e02e/LICENSE#L1-L9).

**Submediant gaps**

* The [ukulele bank](../../src/submediant/ukulele_dsp.py#L64) can bend phase within an event. A movable bridge requires an independent setting for each physical string that survives the event and can change while its tail rings.
* A modal T60 is specified in seconds. Porting that parameter to a delay loop requires measuring total round-trip attenuation at the actual pitch.

**Next check.** Set three otherwise identical strings one octave apart with the same target T60. Compare fundamental decay before and after correcting for total loop gain. Reject equal-decay behavior if any fitted T60 misses the target by over 5%. Separately move only the middle bridge during ring-down and verify phase continuity and unchanged neighbors with coupling off.

**Batch 19.** [IR31](luthier2-pluck-transfer.md) ran the pinned string class directly with a triangular pluck and fixed damping. Both the 0.55 m bridge setting and held 0.72 m setting gave relative tail waveform errors under 0.003%. This leaves plugin behavior and adjacent strings outside the comparison.

**[Batch 21](luthier2-course-motion.md).** P31a directly compared two C++ strings at different movable bridge settings. Both the step and gradual moves matched within 2.51e-5 relative suffix error. [P31b](luthier2-loop-phase.md) recovered the target decay in the isolated native loop after accounting for filter and return losses.

### Yaybahar

[Repository](https://github.com/PelleJuul/yaybahar/tree/53cb71b465509732add3e04f9575c194203d4641) · [Source](https://github.com/PelleJuul/yaybahar/blob/53cb71b465509732add3e04f9575c194203d4641/source/Yaybahar.cpp#L23-L100) · [Spring](https://github.com/PelleJuul/yaybahar/blob/53cb71b465509732add3e04f9575c194203d4641/source/Spring.cpp#L30-L50) · [String tension](https://github.com/PelleJuul/yaybahar/blob/53cb71b465509732add3e04f9575c194203d4641/source/BowedString.cpp#L51-L65)

PelleJuul’s finite-difference model, found through GitHub search. Two distributed springs attach at the same string node and terminate at different membrane centers. The model computes all four connection forces before advancing the components, applying opposite signs at the two ends of each connection. The string also derives a tension multiplier from integrated squared slope. Reuse license unconfirmed. Source inspection only.

**Submediant gaps**

* The [bowed playback path](../../src/submediant/bowed_dsp.py#L237) passes motion through a body response. Two compliant branches could transmit the effect of damping one membrane back to the string and onward to the other membrane.
* [GuitarBridge](../../src/submediant/luthier_strings.py#L94) has shared mechanical coordinates but a separate impulse drives them. Dispersive propagation between a string and a remote radiator needs a two-way connection to the actual string state.

**Next check.** Start with symmetrical branches and a single displacement on the string. Swap branch labels and require mirrored traces. Increase damping on one membrane only. A change at the opposite membrane must vanish when the altered branch is detached. Reject any sustained energy growth during free decay.

**[Batch 21](luthier2-bridge-loading.md).** P32a found 10.13% donor change with remote damping in a symmetric lumped model. [P32b](luthier2-loop-phase.md) found 19.28% in the distributed model against no donor change from an overlay. The models use different geometries.

### cellophysicalmodelling

[Repository](https://github.com/3mr3kurt/cellophysicalmodelling/tree/8eabb464c69e0fbc5018445d0f0023e4759c8a5c) · [Source](https://github.com/3mr3kurt/cellophysicalmodelling/blob/8eabb464c69e0fbc5018445d0f0023e4759c8a5c/cellomodel.h#L36-L63) · [Release](https://github.com/3mr3kurt/cellophysicalmodelling/blob/8eabb464c69e0fbc5018445d0f0023e4759c8a5c/cellomodel.h#L73-L93)

A compact C cello delay loop by 3mr3kurt, found through GitHub search. Useful as a negative control. The code computes a vibrato-modulated delay but reads the next fixed buffer index regardless. A release ramp acts inside the feedback loop, then stops applying attenuation while bow noise can still enter. Reuse license unconfirmed. Source inspection only.

**Submediant gaps**

* [Bowed continuity](../../src/submediant/bowed_continuity.py#L45) already advances phase along a bend or vibrato trajectory. An external benchmark needs evidence that the requested control reaches its observed pitch before it can serve as a target.
* [Rosin contact](../../src/submediant/luthier_equipment.py#L116) and radiated sound need distinct release checks. A lingering resonator can be physical while continued input after lift would invalidate the comparison.

**Next check.** In Luthier, hold all seeds fixed and compare zero and nonzero vibrato depth on the same sustained gesture. Disqualify a reference if the commanded modulation produces identical pitch traces. After lift, measure exciter work and residual string energy separately. Require no renewed input after the specified release interval.

**[Batch 20](luthier2-cello-motion.md).** P33a and P33b verified tap movement and passive lift in independent loops. The pinned C source supplied inspection controls only. No execution or instrument parity claim.

## Keys and bars

### qiano

[Repository](https://github.com/claytonotey/qiano/tree/36513417ddbb0d5fb8d8668d4e231f80dc67e20b) · [Source](https://github.com/claytonotey/qiano/blob/36513417ddbb0d5fb8d8668d4e231f80dc67e20b/src/hammer.cpp#L42) · [GPL v2 text](https://github.com/claytonotey/qiano/blob/36513417ddbb0d5fb8d8668d4e231f80dc67e20b/COPYING#L1)

Clayton Otey's digital waveguide piano interpolates incoming string velocity during each hammer step. Its force depends on both powered compression and the rate of that powered quantity. [Escape](https://github.com/claytonotey/qiano/blob/36513417ddbb0d5fb8d8668d4e231f80dc67e20b/src/hammer.cpp#L73) requires a run of zero-force steps. A renewed load resets the counter.

**Submediant gaps**

* [PianoHammer](../../src/submediant/piano_hammer.py#L115) stops on separation with retreat. A reflected wave arriving shortly afterward could reload the felt. H01's reflection-free cases cannot detect that.
* Varying the escape time and the felt rate term together would conflate extra contacts with dissipation during one contact.

**[Batch 18](luthier2-felt-contact.md).** P34a and IR34 recovered the additional force pulse for the 5 ms and withheld 2.75 ms escape windows. No second pulse appeared with 0.25 ms or with no imposed reflection. P34b varied rate at fixed escape. Rebound magnitude fell from 0.662 to 0.435 m/s at the strongest rate term. The imposed return supplied energy independently of the hammer.

**Batch 30.** [XK31](luthier2-piano-ports.md) replayed one simulated felt force over three widths. A wider patch reduced high-frequency work under prescribed force. Feedback between contact and wire remains separate.

**Next check.** Generate the return from a coupled string and compare secondary impulse while keeping the felt law fixed.

### fan455 piano synthesis

[Repository](https://github.com/fan455/fan455_piano_synthesis/tree/ea868d57794b7ab97eb983035c71e227a443a4cc) · [Source](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/bin/piano_01.rs#L36) · [MIT](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/LICENSE#L1)

This Rust finite-element project adds rib mass and stiffness to a common board system with [rotated material coefficients](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_ribs.rs#L39). There is a caveat. The [mesh](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_fem_3d.rs#L156) distinguishes rib and bridge groups, yet both the [rib loop](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_ribs.rs#L69) and [bridge loop](https://github.com/fan455/fan455_piano_synthesis/blob/ea868d57794b7ab97eb983035c71e227a443a4cc/project/fan455_piano_rust/src/fan455_piano_lib/src/piano_bridges.rs#L73) select bridge groups at this revision. Confirm the intended mesh tags before using its output as a reference.

**Submediant gaps**

* [P01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_panel_study.py#L13) tests finite rib width against integrated line ribs. It leaves rib grain angle and the effect of separate bridge and rib footprints on local mobility open.

**[Batch 18](luthier2-piano-support.md).** The pinned maps distinguish four bridge-only groups, 48 rib-only groups and 20 shared groups. P35a rejected the rib loop’s dispatch because the 0.45 kg perturbation went entirely to bridge-only cells in the disjoint control. With explicit tags, rotating the grain left mass unchanged and shifted driving mobility by 2.538 relative L2. NF35 matched the isolated PlateModel entries through 24 unit drives, including twelve held drives. Only normal displacement and transverse shear participated.

**Next check.** Check layer identity through thickness before allowing bending and in-plane motion. Validate mesh refinement at the held ports.

### jstolberg rhodes

[Repository](https://github.com/jstolberg/rhodes/tree/dedf7156f159c85e1c43802cb0764497d0f361fb) · [Source](https://github.com/jstolberg/rhodes/blob/dedf7156f159c85e1c43802cb0764497d0f361fb/step2_pickup.py#L10) · [Hammer fit](https://github.com/jstolberg/rhodes/blob/dedf7156f159c85e1c43802cb0764497d0f361fb/step3_hammer.py#L6)

This Rhodes model estimates a magnetic pickup from a decaying fundamental and its first four harmonics, removing one global gain from the fit. It defers coil filtering. The hammer stage removes a per-key scale to isolate dynamic ratios. No license file found in the pinned tree. Treat the implementation, example recordings and fit results as reference material only.

**Submediant gaps**

* Our [keyed string model](../../src/submediant/struck_string_keyboard.py#L353) has no equivalent tine-to-magnet geometry. Harmonics created by the pickup could be misidentified as additional vibrating modes.
* [Mallet transfer](../../src/submediant/mallet_transfer_study.py#L24) holds out pitches. This pickup problem also needs held-out strike strengths to detect a gain that hides a geometry error.

**Next check.** Drive an independent magnetic field calculation with one prescribed decaying mode at three amplitudes. Fit two, then compare the five harmonic levels on the third with a linear pickup at fixed gain. Reject the nonlinear fit if it fails to reduce held-out log-magnitude error.

**Batch 19.** [P36a and P36b](luthier2-tine-response.md) tested the two gain separations on isolated Pajupilli flux observations. Two fixed-amplitude cycles predicted a third within 0.1 dB across five harmonics. Matching each key at one strike still left 0.645–3.70 dB of linear strike error. Recorded decays and the original fitting pipeline remain untested.

### Tines

[Repository](https://github.com/BenFordTytherington/Tines/tree/32449a40061f60935b2ecb00238d7e73c1964e40) · [Source](https://github.com/BenFordTytherington/Tines/blob/32449a40061f60935b2ecb00238d7e73c1964e40/src-tauri/src/sources.rs#L256) · [Feedback loop](https://github.com/BenFordTytherington/Tines/blob/32449a40061f60935b2ecb00238d7e73c1964e40/src-tauri/src/dsp/delay_line.rs#L31)

BenFordTytherington's Rust project offers a Karplus–Strong loop. The name alone does not establish a physical tine model. The loop interpolates adjacent delay samples, filters only the feedback and mixes the unfiltered delayed tap into the output. The cutoff setter assumes 44.1 kHz. No license file or Cargo license declaration found at this revision. Reference only.

**Submediant gaps**

* The [stiff string scale](../../src/submediant/guitar_scale.py) provides modal pitch targets. A low-cost delay realization still needs to distinguish interpolation loss and low-pass phase delay from the intended material losses and pitch.

**Next check.** Sweep fractional delay over one sample at 24 and 44.1 kHz. Compare a period-only tuning rule with one corrected for loop phase. Reject the correction if worst-case fundamental error in cents fails to fall at either rate. Measure decay separately.

**Batch 19.** [P37a](luthier2-tine-response.md) measured both stages of a reduced loop. Fractional taps lost up to 0.395 dB per pass and the feedback filter added 0.839–0.874 sample of delay. Solving for both phases closed the target cycle within 0.001 equivalent cent at both rates. Full decay, transient pitch and Rust engine parity remain open.

### synxylo

[Repository](https://github.com/mosmeh/synxylo/tree/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331) · [Source](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/src/worklet.js#L102) · [MIT](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/LICENSE#L1)

This browser model credits [stmlib](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/src/worklet.js#L1), [Csound](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/src/worklet.js#L30) and [Mutable Instruments Elements](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/src/worklet.js#L61). Check their terms separately. Material progressively changes modal Q. Strike weights use rounded frequency ratios. Modes above Nyquist are repeatedly halved, which can put an unrelated low partial into a high note.

**Submediant gaps**

* Our [bar strike path](../../src/submediant/xylophone_runtime.py#L30) can compare spatial shape weights against this inexpensive position rule. The distinction matters most near a node where a rounded ratio moves the null.
* [Effective bar modes](../../src/submediant/struck_bar_response.py#L58) need a register sweep that distinguishes missing upper energy from energy moved to the wrong frequency.

[P38a](luthier2-grip.md) recovered 14 nodal zeros with free-bar shapes. [XK12](luthier2-grip.md) tested the odd response to mirrored strikes.

[REF15](luthier2-comparison-inventory.md) verified worklet syntax only. The component origins still need individual clearance.

**Next check.** Sweep a single upper mode across Nyquist. Compare octave folding and omission to a high-rate low-pass reference at the same output rate. Reject folding if it creates an in-band line absent from the reference above a predeclared noise floor.

**[Batch 15](luthier2-bandwidth.md).** P38b verified omission over folding for four local bar controls. No upstream execution.

## Winds and voice

### Voc

[Repository](https://github.com/PaulBatchelor/voc/tree/35b38ac3f7f92be685731c11d4c8d071220aa723) · [Source](https://github.com/PaulBatchelor/voc/blob/35b38ac3f7f92be685731c11d4c8d071220aa723/tract.w#L286-L314) · [Origins](https://github.com/PaulBatchelor/voc/blob/35b38ac3f7f92be685731c11d4c8d071220aa723/README.md#L1-L7) · [Terms](https://github.com/PaulBatchelor/voc/blob/35b38ac3f7f92be685731c11d4c8d071220aa723/README.md#L60-L68)

Paul Batchelor's vocal tract model follows Pink Trombone. When the last oral obstruction clears, the model places a transient at its former position only if the nasal entrance area is below 0.05 in model units. The project declares MIT for core CWEB, public domain for generated C and separate terms for documentation.

**Submediant gaps**

* A [performance voice](../../src/submediant/performance_model.py#L34-L66) identifies a part. A tract needs a time history of constriction position, aperture and velum opening across notes.
* A [noise layer](../../src/submediant/sound_effects.py#L42-L115) can imitate a timed release. It cannot infer whether nasal venting relieved the oral pressure before release.

**Batch 25.** [P39a, P39b and IR39](luthier2-tract-motion.md) distinguish carried geometry, a simulated pressure release and the direct silent-drive Voc release. The independent two-pocket reference supports a pressure proxy. The direct comparison preserves the upstream vent gate.

**Next check.** Hold excitation and closure duration fixed. Compare a timed burst, an area gate and a pressure-dependent release against a separate tract simulation. Reject the extra pressure state if it fails to reduce held-out burst energy error across velum openings. Require zero release events without a preceding closure.

### Dizi Modeler

[Repository](https://github.com/wrisyours/Dizi-Modeler/tree/39400601cd541fb054b9a73a6c362593c2b104c4) · [Source](https://github.com/wrisyours/Dizi-Modeler/blob/39400601cd541fb054b9a73a6c362593c2b104c4/Source/Instrument.cpp#L170-L193) · [Project description](https://github.com/wrisyours/Dizi-Modeler/blob/39400601cd541fb054b9a73a6c362593c2b104c4/README.md#L1-L3)

A bamboo flute model by wrisyours. The jet and bore receive a filtered reflection. The dimo membrane branch applies tension-tuned filters and asymmetric saturation after the bore update. Above the pressure threshold its drive increases, while below the threshold the membrane path still carries signal. No project-wide license confirmed in the reviewed files.

**Submediant gaps**

* The [modeler requests](../../src/submediant/physical_modeler.py#L87-L143) lack a flute with distinct reflected and radiated pressure. A membrane in the output path can add buzz without loading the jet.
* [Sustained harmonic measurements](../../src/submediant/luthier_harmonic_detail.py#L1-L20) alone cannot distinguish an added harmonic from a changed oscillation threshold.

[WIND05](luthier2-jet-growth.md) separated an output-only membrane from a pressure return in an impulse probe. Sustained buzz and startup still need testing.

**[Batch 17](luthier2-duct-studies.md).** P40a and P40b isolated the post-bore branch. The bore was unchanged and membrane output remained nonzero below the knee. The high-breath harmonic power ratio changed by about 0.0742. In a separate synthetic oscillator pair, reciprocal loading raised the dimensionless threshold by 0.00509. Neither test identifies an actual membrane stiffness.

**Next check.** Measure a side-port load and held-out startup times at fixed jet geometry. Compare the two routing choices at matched radiation level.

### Openhorn

[Repository](https://github.com/gazillion101/openhorn/tree/7dbf224c3fbf1a5814f445b56cbefd9ba9028d65) · [Window classifier](https://github.com/gazillion101/openhorn/blob/7dbf224c3fbf1a5814f445b56cbefd9ba9028d65/rt/src/check.rs#L112-L124) · [Start verdict](https://github.com/gazillion101/openhorn/blob/7dbf224c3fbf1a5814f445b56cbefd9ba9028d65/rt/src/check.rs#L185-L201) · [License](https://github.com/gazillion101/openhorn/blob/7dbf224c3fbf1a5814f445b56cbefd9ba9028d65/LICENSE#L1-L4)

A wind-controller instrument collection by gazillion101 with a useful test for failed attacks. Correlation at the intended period can remain high when the oscillator locks an octave high. Openhorn checks half and third periods too, separates quiet windows from low periodicity and scores a run of wrong starts separately from a wrong settled register. Apache 2.0.

**Submediant gaps**

* Our [harmonic detail protocol](../../src/submediant/luthier_harmonic_detail.py#L8-L20) starts its window centers around 285 ms. An instrument can fail during the first 100 ms and recover before that measurement.
* [FamilyProtocol](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_measurement.py#L12-L22) freezes mechanical targets. A wind study also needs independent labels for silence, unstable start, persistent register error and recovery time.

**Third batch.** [WIND02](luthier2-onset.md#register-controls) resolved all octave and twelfth errors on aligned windows, retaining quiet and unstable controls.

**[Batch 16](luthier2-brass-starts.md).** IR41 used gazillion101’s trumpet voice with the output chain off. With settled host pressure, the local oscillator passed onset, register and high-band fraction gates at all three breath controls, including the withheld 80/127. The tone remained darker and the locked mode cannot test overblowing.

**Batch 30.** [REF08](luthier2-brass-primary.md) traces a newer revision to a UNSW workbook and an Edinburgh geometry lead. Reference planes and permission to reuse the data remain unresolved. [REF07](luthier2-double-probes.md) checks the provisional oboe geometry. [XA30](luthier2-branch-map.md) separates sustained registers from short attacks.

**Batch 31.** [REF08](luthier2-wind-literature.md) found five matching bell sections in PrintBone. Agreement between transcriptions does not locate the measurement plane.

**Next check.** Before building a reed, supply numeric fixtures at the intended period, half and third periods, plus silence, a strong second harmonic and short wrong-register intervals. Compare period-only and multi-lag classification at two sample rates with equal window durations. Require fewer missed register errors without more false alarms on valid attacks.

### Physical Modeling Saxophone

[Repository](https://github.com/mplanton/pm_sax/tree/a9218f6fa32fb5da94d25c74f219ededcc8d3ed8) · [Source](https://github.com/mplanton/pm_sax/blob/a9218f6fa32fb5da94d25c74f219ededcc8d3ed8/abs/sax/dsp_B~.pd#L12-L40) · [Development history](https://github.com/mplanton/pm_sax/blob/a9218f6fa32fb5da94d25c74f219ededcc8d3ed8/README.md#L4-L19)

Manuel Planton's Pure Data study builds from Winfried Ritsch's acre/wg clarinet. Variant B assigns a cylindrical section one third of the missing cone length. Separately, a fixed delay correction is documented for a particular low-pass loop filter. No project-wide license confirmed in the reviewed files. Check dependencies independently.

**Submediant gaps**

* The [physical request set](../../src/submediant/physical_modeler.py#L87-L143) has no truncated cone geometry. A single fitted pitch cannot distinguish missing apex volume from a delay introduced by loss filtering.
* The [family pole comparison](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_measurement.py#L25-L30) could be complemented by a frequency-dependent phase comparison before a reed enters the loop.

**[Batch 17](luthier2-duct-studies.md).** P42a found up to 2.96% difference in upper peaks after matching the fundamental of a missing-apex compliance and a narrow extension. P42b found at least 0.01035 rad residual with a fixed 35 µs correction. The frequency-aware correction matched the isolated filter. This does not reproduce the complete Pure Data patch.

**Next check.** Separate missing-apex, bore loss and sampling delay with measured complex impedance and held-out fingerings.

### Aulos

[Repository](https://github.com/duddex/aulos/tree/2423fea3e269c4934ce27e0d11bfc48d16fb4638) · [Source](https://github.com/duddex/aulos/blob/2423fea3e269c4934ce27e0d11bfc48d16fb4638/dsp/AulosEngine.cpp#L63-L104) · [Credits and licenses](https://github.com/duddex/aulos/blob/2423fea3e269c4934ce27e0d11bfc48d16fb4638/README.md#L123-L136)

Duddex's port of Cody Geary's CV funk wind synthesizer separates fresh attacks from re-entry while energy remains. A rising gate resets the chiff counter, but resetting finger delay depends on breath and residual level. Legato also protects startup gain. The port declares AGPLv3 and identifies the DSP engine as MIT.

**Submediant gaps**

* [Chip event rendering](../../src/submediant/chip_music_studio.py#L142-L195) gives a useful independent-note control. A wind player can rearticulate without clearing the prior pressure field.
* The [note description](../../src/submediant/performance_model.py#L34-L66) needs a separate player control for tongue closure while breath continues. An amplitude ramp alone cannot specify which resonator state survives.

[P43a/b](luthier2-wind-gesture.md) compared cold and ringing starts and distinguished tongue closure from output muting.

**Batch 27.** [IR43](luthier2-pipe-reentry.md) reproduced the isolated reed after four interruptions. At the longest gap the attack faded in again while the delay lines still held samples. A new voice lost the returning motion. This does not establish how the plugin allocates voices.

**Next check.** Compare unconditional resets, retained state and conditional resets across gaps spanning the measured decay time. Hold fingering and breath constant. Reject conditional resets if they increase onset discontinuity or register errors against continuous propagation. Fully decayed trials must agree with a fresh attack.

## Percussion and resonators

### Tao

[Repository](https://github.com/MindBuffer/tao/tree/2b0941882bd51598a5bd6a08f02a7927f13615dc) · [Source](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoAccessPoint.cc#L270-L291) · GPLv2 license file

Tao connects vibrating grids through movable contact points. For four populated neighbors it reads displacement and distributes force with the same bilinear weights. Its [hammer](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoHammer.cc#L100-L129) counts separations and can remain active for later collisions.

**Submediant gaps**

* The [bridge study](../../src/submediant/luthier_bridge.py) addresses discrete ports. A sliding stop or hand on a head also needs a consistent transfer of work between off-grid contact and grid velocities. Boundary cells with missing neighbors need a separate test.
* The [piano contact loop](../../src/submediant/piano_hammer.py#L114-L126) stops after compression vanishes with negative hammer speed. A returning wave can then catch up to the hammer outside that loop.

**[Batch 18](luthier2-felt-contact.md).** P44b compared the isolated update at 192, 384 and 768 kHz. With four departures allowed, two impacts completed at all three rates. Limiting the hammer to one removed the later impact. The moving point followed a prescribed trajectory, leaving grid feedback open.

**Next check.** At fixed off-grid coordinates require contact power to equal the sum of nodal powers. Retain the separation count when the coupled grid drives the return.

**[Batch 23](luthier2-palm-motion.md).** IR44 matched the direct off-grid host. P44a exposed force loss at missing corners and redistribution to connected cells. Use the same interpolation weights and boundary treatment on velocity and force when testing reciprocal power.

### Darbuka Plugin

[Repository](https://github.com/JoeCleveland/Darbuka-Plugin/tree/64087aa57a35588cefa9720f2f1d7fec814efedc) · [Source](https://github.com/JoeCleveland/Darbuka-Plugin/blob/64087aa57a35588cefa9720f2f1d7fec814efedc/source/PluginProcessor.cpp#L135-L202) · No top-level license located

This hand drum instrument maps strike position and velocity to an excitation, aftertouch to pressing force and location, and gesture class to both force pattern and convolution. The routing alone does not establish how accurately pressure changes the head.

**Submediant gaps**

* Our [drum events](../../src/submediant/percussion_events.py#L23-L58) can identify articulation and cymbal zone. They cannot hold one finger at a moving location while the other hand strikes the drum.
* Changing convolution and force together makes a brighter slap ambiguous.

**Local evidence.** Our [assignment](luthier2-limb.md) and [travel](luthier2-reach.md) studies test synthetic player constraints independently of drum sound.

[P45a and MOVE08](luthier2-coordination.md) separated the holding finger from the striking hand in an occupancy and modal damping fixture. Human motion and real drum attenuation remain uncalibrated.

**Next check.** Cross two impact footprints with two return filters, retaining dry head motion. Then press at a modal node and an antinode between hits. Reject a purely mechanical explanation if only the filtered trace changes.

**[Batch 23](luthier2-palm-motion.md).** P45b crossed gesture force with an independently varied filter on synthetic impulses. The project supplied a concept only. A change in convolution does not identify a new hand force.

### Los Platos

[Repository](https://github.com/kuttor/Disting-NT-Plugin--Los-Platos/tree/ecfc416508ec478efdd74ac7b076dc89cbc3b2e4) · [Source](https://github.com/kuttor/Disting-NT-Plugin--Los-Platos/blob/ecfc416508ec478efdd74ac7b076dc89cbc3b2e4/losPlatos.cpp#L621-L648) · MIT

This cymbal model leaves light pressure undamped, damps wash and modes at different rates, and uses separate opening and closing thresholds. It [smooths incoming pressure](https://github.com/kuttor/Disting-NT-Plugin--Los-Platos/blob/ecfc416508ec478efdd74ac7b076dc89cbc3b2e4/losPlatos.cpp#L1284-L1287). The mode tables include manual adjustments, so treat their values as authored settings.

**Submediant gaps**

* Our [cymbal model](../../src/submediant/percussion_models.py#L117-L126) uses a frame-count choke. A timed choke cannot represent continued finger pressure or distinguish ringing wash from a localized ping.
* A noisy pedal moving near a threshold should not repeatedly switch the hat bank. A single opening value hides direction history.

[MOVE10](luthier2-pedal.md) — Foot release changed residual energy and separate grip thresholds suppressed chatter.

**Next check.** Apply ascending and descending ramps with bounded jitter. Require one transition each way, unchanged open decay under light contact and greater integrated loss at full pressure. Match smoothing time in seconds across rates. Check for a jump at the change of damping law.

**[Batch 23](luthier2-cymbal-motion.md).** IR46 directly measured the crash modal and wash channels before mixing. Assigning both a shared decay missed the held wash by 22.68%. The comparison concerns damping of an already sounding crash.

### Bell Web

[Repository](https://github.com/FunkyDruid/bell-web/tree/5dbe57c93a255c2b4f2a4cdfdf4ef4a19bbc6bd4) · [Source](https://github.com/FunkyDruid/bell-web/blob/5dbe57c93a255c2b4f2a4cdfdf4ef4a19bbc6bd4/bell-worklet.js#L226-L254) · No top-level license located

This browser bell engine splits selected modes around their original frequency. Sine and cosine weights redistribute amplitude within a pair while preserving the sum of squared weights. A [separate hardness control](https://github.com/FunkyDruid/bell-web/blob/5dbe57c93a255c2b4f2a4cdfdf4ef4a19bbc6bd4/bell-worklet.js#L178-L179) changes excitation time with velocity.

**Submediant gaps**

* A single damped mode in a [bar model](../../src/submediant/physical_modeler.py#L101) cannot produce a close doublet’s periodic nulls. Tremolo on the whole output would modulate unrelated partials too.

**Next check.** Split just one normalized mode. At equal weights and matched decay require successive envelope minima separated by the reciprocal of the frequency difference. Rotate the weights and check null depth changes while the gap and the other modes remain fixed. Equal squared weights alone do not prove equal physical energy.

**[Batch 22](luthier2-box-response.md).** P47a used analytic doublets at fixed sums of squared weights. Rotating the weights changed null depth without moving beat spacing. The reference supplied an idea only.

### FM1 Fimba

[Repository](https://github.com/andrewrasta/fm1-fimba/tree/16acfea57c74ffe1686ea4f5580b0558aa2833eb) · [Source](https://github.com/andrewrasta/fm1-fimba/blob/16acfea57c74ffe1686ea4f5580b0558aa2833eb/firmware/src/dsp/kalimba.c#L630-L652) · GPL-3.0-only

A kalimba synthesizer models hand coverage by shifting the cavity mode with the square root of remaining area and applying a separate muffling filter. It bypasses both for a body without a hole. The mapping retains a residual opening.

**Submediant gaps**

* The [cavity proxy](../../src/submediant/luthier_hollow_body.py) exposes a fixed air frequency. The [feed filter](../../src/submediant/luthier_body_feed.py) can remove treble without moving that pole. Neither supplies a changing hand aperture on a ringing box.

[BODY02](luthier2-aperture.md) — Longer necks shifted both poles at constant aperture area.

**Batch 24.** [P48a and IR48](luthier2-grip-cavity.md) separated the air pole from direct muffling. The native body matched windowed observations from the pinned firmware at four cover settings including reserved 73% cover. Only the left body path under a synthetic tine was compared.

**Next check.** Drive the same tine through the model with pole shift only, filtering only and both. At one quarter effective area expect half the air frequency in the ideal fixed-neck limit. Reject the mapping if the no-hole control changes, or if a held-out area sweep disagrees with a coupled reference.

### Balatube

[Repository](https://github.com/SantiJay7/Balatube/tree/716ee260e650607addea01ee475cde40c97ccddd) · [Source](https://github.com/SantiJay7/Balatube/blob/716ee260e650607addea01ee475cde40c97ccddd/src/Balatube.cpp#L7-L29) · GPLv3 license file

A VCV Rack instrument contrasts free-bar bending modes with a stopped tube. The author reports compensating modal gains for a particular excitation and [lengthening the noise burst](https://github.com/SantiJay7/Balatube/blob/716ee260e650607addea01ee475cde40c97ccddd/src/Balatube.cpp#L424-L434). The reported recordings are leads. The burst observation is specific to this implementation.

**Submediant gaps**

* Fitting [mallet transfer](../../src/submediant/mallet_transfer_study.py) from a single impact risks absorbing the exciter spectrum into material gains. The same physical object may support bending and air modes, so a label such as “tube” is insufficient.

**Next check.** Compare unit impulse, equal-energy short and long noise ensembles and a measured force pulse. Divide the response by the measured drive only in well-excited bins. Reject the correction if it fails on a held-out duration. Do not assume a universal minimum noise duration.

**[Batch 22](luthier2-bar-impact.md).** IR49 directly exercised the isolated bar and stopped tube voices. P49a recovered material gains through held-out impacts. These comparisons exclude the Rack host and measured mallet forces.

### PercPhysicalModel

[Repository](https://github.com/fgkouv/PercPhysicalModel/tree/95f75f29182558f908e5ffa1ee3525ed715a12f5) · [Source](https://github.com/fgkouv/PercPhysicalModel/blob/95f75f29182558f908e5ffa1ee3525ed715a12f5/Source/PhysicalModel.h#L166-L198) · No top-level license located

A square membrane and plate model uses thickness cubed in flexural rigidity, thickness in areal mass, and tension and sample rate to choose a mode budget. A [separate gain envelope](https://github.com/fgkouv/PercPhysicalModel/blob/95f75f29182558f908e5ffa1ee3525ed715a12f5/Source/PhysicalModel.h#L240-L252) multiplies the modal output.

**Submediant gaps**

* The [kit models](../../src/submediant/percussion_models.py) do not derive a spatial mode budget from head geometry, tension and bending together. Fitting decay after a global envelope can double-count loss.

**Next check.** Compare the tension-dominated and bending-dominated limits at fixed density and dimensions. Doubling thickness should scale limiting frequencies by 1/√2 and 2 respectively at fixed force per length. Disable the envelope and compare retained poles across two rates against a refined reference.

**[Batch 23](luthier2-head-waves.md).** P50a recovered opposite thickness limits and the full spatial cutoff without a gain envelope. A 256 by 256 control missed 2406 qualifying modes on the thick tension-only head at 24 kHz. Independent 512 and 1024 sweeps agreed.

### Resonarium

[Repository](https://github.com/gabrielsoule/resonarium/tree/a4004aa67f1519adaf7c06447c2e441d145406d4) · [Source](https://github.com/gabrielsoule/resonarium/blob/a4004aa67f1519adaf7c06447c2e441d145406d4/plugin/Source/dsp/WaveguideKernel.cpp#L335-L353) · GPLv3 license file

This waveguide bank keeps enabled silent resonators advancing. On reassignment it [consumes the initial delay reset](https://github.com/gabrielsoule/resonarium/blob/a4004aa67f1519adaf7c06447c2e441d145406d4/plugin/Source/dsp/WaveguideKernel.cpp#L474-L491) even when the pitch matches a cached value. Otherwise the first later bend could jump instead of gliding.

**Submediant gaps**

* The [string study](../../src/submediant/luthier_strings.py) and dry pickup are separate. A reduced coupled instrument needs to distinguish muted observation from removed mechanics, then distinguish both from voice reassignment. An equal-pitch cache hit alone cannot decide which state to keep.

**Next check.** Compare an always-running receiver with its observation muted and restored. Their underlying coordinates must match. Then reassign a voice at identical pitch and bend it. Compare against a fresh voice over several block sizes and reject any inherited tail or skipped first glide.

**[Batch 15](luthier2-history.md).** P51a verified silent advancement, same-pitch reassignment and a later bend on one local delay voice. IR51 remains open.

**[Batch 21](luthier2-bridge-loading.md).** IR51 directly verified a distinction missing from the earlier lane control. Silent enabled lanes advance while bank normalization remains possible. With all gains zero the host skips the entire block. The offline solo comparison excludes reassignment.

### GutterSynth

[Repository](https://github.com/madskjeldgaard/guttersynth-sc/tree/fb481d47336cdf45c1c19ca8392d982657a8c136) · [Source](https://github.com/madskjeldgaard/guttersynth-sc/blob/fb481d47336cdf45c1c19ca8392d982657a8c136/plugins/GutterSynth/GutterSynth.cpp#L237-L305) · GPLv3 license file

This SuperCollider instrument feeds a bank response into a nonlinear Duffing oscillator. Distortion and protective resets are distinct from the cubic restoring term. Filtering inside the update changes the trajectory.

**Submediant gaps**

* Our [body feed](../../src/submediant/luthier_body_feed.py) can color an excitation. A downstream distortion test cannot establish whether a bowed or reed oscillator changes its stable regime when the load changes.

**Next check.** Compare the same filter in the return loop and on the output under matched up and down drive sweeps. Record pre-filter motion, switching points and resets. Reject apparent hysteresis that vanishes at smaller steps or occurs only when state is clipped.

**[Batch 21](luthier2-string-feedback.md).** IR52 verified the pinned cubic oscillator and one filtered band through held feedback gain 1.1 without clipping. The original string label was incorrect. P52a measured hysteresis separately in a continuous double well. The plugin time control alone cannot establish integration convergence.

### Bing Bong

[Repository](https://github.com/GlobalSequence/bing-bong/tree/59fe2a46a1b49f224a1592c44d9ced2d30b51b0a) · [Source](https://github.com/GlobalSequence/bing-bong/blob/59fe2a46a1b49f224a1592c44d9ced2d30b51b0a/software/bing_bong_drum_module/pm_osc.h#L16-L26) · No top-level license located

An embedded drum module combines a phase accumulator with phase modulation. Its [pitch envelope](https://github.com/GlobalSequence/bing-bong/blob/59fe2a46a1b49f224a1592c44d9ced2d30b51b0a/software/bing_bong_drum_module/bing_bong_drum_module.ino#L169-L178) also changes frequency increment. This supplies an electronic control for a mechanical claim.

**Submediant gaps**

* A descending spectral peak in a [kick profile](../../src/submediant/percussion_models.py) can reflect changing sidebands or an actual pitch glide. Magnitude tracking alone cannot distinguish them.

**Batch 24.** [P53a](luthier2-carrier.md) produced identical downward peak shifts with a gliding carrier and with fading modulation at fixed pitch. The known phase offset distinguished them. No firmware ran.

**Next check.** Hold the carrier increment fixed while changing modulation depth, then sweep increment alone. Compare the estimator with the logged carrier. Reject it as a tension diagnostic if sideband motion mimics a glide.

## Brass and woodwind search

These 24 additional studies cover instrument algorithms, measurement tools, geometry and negative controls. The [wind comparison plan](luthier2-review-air.md#first-comparisons-for-brass-and-woodwinds) connects them to the original air studies. Go directly to [brass](#brass-players-bores-and-measurement), [shared wind designs](#shared-wind-designs), [flutes](#flutes-and-pipes), [single and free reeds](#single-reeds-free-reeds-and-air-columns), [double reeds](#double-reeds-and-narrow-bores), [brass data](#brass-geometry-and-response-data) or [woodwind data](#woodwind-geometry-controls-and-reed-references).

GitHub discovery used repository descriptions and README searches, followed by source and bibliography checks. Search phrases included `"brass" "waveguide"`, `"input impedance" trumpet in:readme`, `"brass instrument" in:readme impedance`, `"brass" "Webster" in:readme acoustics`, `"lip reed" in:readme synthesis`, `"physical modeling" clarinet`, `"physical modelling" flute`, `"physical modeling" saxophone`, `"tonehole" impedance in:readme`, `"double reed" in:readme synthesis oboe` and `"bassoon" "physical modelling" in:readme`. Search terms do not establish instrument type. A vocal tract can appear under “trombone” and a physical model can be disabled in a preset.

## Brass players, bores and measurement

### Chimera Brass

[Repository](https://github.com/Alchemist-Aloha/Chimera-Brass/tree/bae38435424bce955c88c377db1a4185c93597cd) · [Source](https://github.com/Alchemist-Aloha/Chimera-Brass/blob/bae38435424bce955c88c377db1a4185c93597cd/src/dsp/bore.js#L64-L86) · MIT code, assets separately licensed

A browser trumpet and trombone laboratory. The trumpet closes the current ports before switching paths. An unused valve loop stays sealed and advances its stored waves. The [slide](https://github.com/Alchemist-Aloha/Chimera-Brass/blob/bae38435424bce955c88c377db1a4185c93597cd/src/dsp/slide-bore.js#L29-L48) adds twice the hand travel to the bore and rate-limits playing and tuning slides separately.

**Submediant gaps**

* Our [brass proposal](luthier2-review-air.md#brass-and-lip-driven-drones) needs an alternative to lossless scattering during constriction. At equal impedances the matrix has eigenvalues 1 and 2r−1. At r = ½ it eliminates the differential wave. A passive valve can therefore lose energy even without a leak.
* A pitch curve alone has no memory of air trapped in a bypass. Clearing the unused path will alter a rapid second press.

**Third batch.** [P54a](luthier2-valve.md#p54a--common-and-differential-power) verifies common and differential power at fixed openings. That test excluded reopening.

[RE03](luthier2-peak.md) — Plateau-aware peak estimation resolved the static AIR04 endpoint ties.

[P54b](luthier2-trombone.md) measured stored return on reopening and double acoustic path change for a slide. Simultaneous continuous motion remains untested.

[MOVE24](luthier2-wind-gesture.md) tested slide timing independently of tongue and lip timing in prescribed envelopes.

**[Batch 16](luthier2-vent-controls.md).** IR54 matched both ports of the isolated third piston after two waits. Clearing the trapped wave lost over 0.0023 Pa at each reopening. No separately licensed assets or full voice were used.

**Next check.** Measure incident, returned, stored and dissipated energy during simultaneous slide and piston motion. Separate common and differential drives.

### Margaret Hopkins’ trumpet continuation examples

[Repository](https://github.com/MargaretHopkins/MA_thesis_2023/tree/31da66f5a3c714c486ee81b625f183cfb5529a81) · [Source](https://github.com/MargaretHopkins/MA_thesis_2023/blob/31da66f5a3c714c486ee81b625f183cfb5529a81/annotated_example_bifurcation/equations.m#L68-L85) · No top-level license located

The [2023 thesis examples](https://github.com/MargaretHopkins/MA_thesis_2023/blob/31da66f5a3c714c486ee81b625f183cfb5529a81/README.md#L1-L13) use Manlab to follow equilibrium as mouth pressure changes, locate a Hopf bifurcation and initialize continuation of a periodic solution. The bore uses complex modal coordinates.

**Submediant gaps**

* A detector that waits for an audible attack mixes growth time, noise floor and ramp speed with the pressure where an oscillation first becomes unstable. These are distinct observables for lip and reed models.

**Third batch.** [WIND02](luthier2-onset.md) checks small-signal lip growth against characteristic roots. That experiment did not address continuation or ramps.

**[Batch 16](luthier2-pressure-controls.md).** P55a verified the sign change of perturbation growth and periodic closure in a synthetic saturating model. Attack lagged the continued equilibrium threshold by at least 277 ms. The ramp and seed effects alone cannot establish hysteresis. The study used no upstream code or data.

**Next check.** Continue a nonlinear lip model with register competition. Compare ascending and descending pressure ramps at multiple rates before attributing a threshold gap to hysteresis.

### PeakPickingTools

[Repository](https://github.com/FredericAblitzer/PeakPickingTools/tree/89485c46ae5287f5248b9983a706f129877a24b0) · [Source](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/PeakPickingTools.m#L855-L875) · MIT, check example data separately

Frédéric Ablitzer’s MATLAB identification toolbox uses real and imaginary response components together to fit modal amplitudes. The [input contract](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/README.md#L19-L23) expects frequency and a Cartesian response pair.

**Submediant gaps**

* The [air study](luthier2-review-air.md#ranked-experiments) needs complex residues and losses before a peak list can drive a feedback bore. A magnitude-only fit can get the phase at a reed or lip wrong.

**[Batch 14](luthier2-reference-controls.md).** The local partial fraction solve matched all four prescribed-pole residues. That solve required supplied pole locations.

**[Batch 16](luthier2-pressure-controls.md).** P56a recovered both pole pairs without their locations and predicted the withheld notch to within 5.46e−12 of peak modulus per component. A one-pair fit missed by at least 37%. This verifies local identification at known order without noise. [REF02](luthier2-bore-controls.md) confirmed the cylinder format but could not establish units or reference plane.

**Next check.** Vary measurement noise and model order. Preserve the withheld notch and score the Cartesian residuals separately.

### SlideGuide

[Repository](https://github.com/dwiddows/slideguide/tree/9bed57cab850e547f79215e1fd3a8e15780355b0) · [Source](https://github.com/dwiddows/slideguide/blob/9bed57cab850e547f79215e1fd3a8e15780355b0/horn-equation.js#L33-L82) · MIT

A trombone position tool solves the Webster equation using logarithmic area slope and a rigid inlet with a pressure-release outlet. It can isolate a bell flare’s effect on resonance spacing before a radiation load is introduced.

**Submediant gaps**

* The existing [equipment path](../../src/submediant/equipment_model.py) cannot infer slide position from the combination of partial index, bell shape and bore length. Ideal Webster frequencies alone also cannot identify the absolute bore area.

**Local evidence.** [WIND01](luthier2-bore.md) separates area and length on ideal cylinders.

**[Batch 16](luthier2-bore-controls.md).** NF57 and P57a matched the pinned Webster calculation, including an unseen flare slope. Quadrupling area at fixed slope left the first three roots unchanged and quartered pressure per volume flow. These ideal ends exclude radiation.

**Next check.** Repeat with radiation and track whether flare and entrance area still separate when the end correction depends on outlet radius.

### Gabriel’s Horn

[Repository](https://github.com/MichaelMcCulloch/Gabriels-Trombone/tree/fba660ed673d1959098d148ce9327e9d3c2f7abf) · [Source](https://github.com/MichaelMcCulloch/Gabriels-Trombone/blob/fba660ed673d1959098d148ce9327e9d3c2f7abf/src/exterior.rs#L332-L358) · MIT

This Rust horn solver forms an exterior impedance matrix, checks reciprocity, then tests the smallest eigenvalue of its Hermitian part without repairing the matrix. It also [checks the boundary residual](https://github.com/MichaelMcCulloch/Gabriels-Trombone/blob/fba660ed673d1959098d148ce9327e9d3c2f7abf/src/exterior.rs#L305-L319).

**Submediant gaps**

* Our [spatial body study](../../src/submediant/luthier_spatial_body.py) observes radiation at points. A multimode bell also needs a load returning to the bore. Positive diagonal resistance alone can hide a combination of aperture modes that creates power.

[P58a](luthier2-bell-load.md) checked joint passivity and convergence in a compact projection. Full bell geometry remains open.

**[Batch 16](luthier2-bore-controls.md).** NF58 compared two aperture modes with the Rust solver at 1800 and 2600 Hz. The full load predicted pressure and mean power on the held combination. Removing off-diagonal terms missed pressure by 147–201 Pa. This qualifies a disk, with no complete bell or listener model.

**Next check.** Inject a two-mode test impedance with positive diagonals and excessive mutual resistance. Require rejection on the negative-power eigenvector. Refine panels and frequency spacing before accepting a real bell load. Treat listener position separately.

### Brazz

[Repository](https://github.com/GreasyCratez/Brazz/tree/5c122f1f166f64498f68c04e12d691ee62b506aa) · [Source](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L754-L774) · MIT

A hybrid synthesizer approximates brass brightness with a modulated delay, sample gradient and asymmetric saturation. This is a useful inexpensive comparator for nonlinear propagation.

**Submediant gaps**

* Our [instrument requests](../../src/submediant/physical_modeler.py#L101) have no way to separate brightness generated at the lips from amplitude-dependent travel inside a long bore. A final spectrum cannot localize the effect.

**[Batch 16](luthier2-brass-starts.md).** IR59 refuted the local hybrid at all three drive settings. It matched onset and register but fell short in power above 2 kHz. P59a matched crest advance and harmonic growth in a separate pre-shock analytical tube. The host’s final spectrum cannot identify where that brightness arose.

**Batch 30.** [XA27](luthier2-brass-color.md) isolated the digital bell and diode. More drive reduced the high-frequency power fraction in the measured low-pass configuration. The full brass loop remains a separate question.

[Batch 34 · RE58](luthier2-brass-continuation.md) isolated the changing cutoff and low-pass and band-pass mixture. With the measured schedule the native excitation passed seven attacks. XA38 still needs an independent source for the control trajectory.

**Batch 35.** [Native controls](luthier2-brass-controls.md) predicted eleven schedules and passed nine attack comparisons. Curved lips sustained more histories without producing a second note at matched pressure.

**Next check.** Use measured opening curves and demonstrate independent branches before modulation.

### Simplified Trumpet Lab

[Repository](https://github.com/drewsday/Simplified_Trumpet_Lab/tree/17bdf78055933df1a04ff564e603d651a76b98af) · [Source](https://github.com/drewsday/Simplified_Trumpet_Lab/blob/17bdf78055933df1a04ff564e603d651a76b98af/hose-o-phone.txt#L1-L7) · No top-level license located

An OpenWInD teaching example pairs a mouthpiece spline and segmented hose with a [calculated impedance table](https://github.com/drewsday/Simplified_Trumpet_Lab/blob/17bdf78055933df1a04ff564e603d651a76b98af/hose-o-phone-calculated-impedance.csv#L1-L5). Its adjacent segment radii include steps. See the reference audit below before using the columns.

**Submediant gaps**

* An importer that merges equal axial coordinates can silently remove a radius jump. Confusing radius and diameter preserves some pitch ratios while corrupting the load felt by a player.

**[Batch 16](luthier2-bore-controls.md).** REF01 resolved the new OpenWInD calculation with normalized real and imaginary columns. The original solver revision and table provenance remain uncertain. P60a verified a separate stepped geometry including withheld frequencies. Keep the teaching table out of calibration.

**Next check.** Establish the original writer version, normalization and air parameters before assigning physical units to the archived response.

### calcimp-python

[Repository](https://github.com/Yoshinobu-Ishizaki/calcimp-python/tree/2f31dd9bf51315858ff46847012564eece89e164) · [Source](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/calcimp/calcimp_wrapper.py#L12-L45) · No top-level license located

A Python front end for a C wind impedance engine. Its [valve fixture](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/sample/trumpet_valve.xmen#L1-L32) uses named split and merge points, millimetres and bore diameters. The file illustrates intended routing. Successful parsing was not tested.

**Submediant gaps**

* A series of lengths cannot express an alternate route that rejoins the main line. Threading an extra length into every valve state can double-count the bypass.

**Third batch.** [P61a](luthier2-valve.md#p61a--individual-assembled-tubes) verified both endpoint impedances against individually assembled cylinders.

[RE03](luthier2-peak.md) — Plateau-aware peak estimation resolved the static AIR04 endpoint ties.

**[Batch 16](luthier2-bore-controls.md).** REF02 confirmed the flare diameters and the 150 mm span between valve markers. The separate 300 mm path ends in OPEN_END. We cannot infer added length or flow through both paths until the solver’s routing semantics are known.

**Batch 30.** [REF03](luthier2-brass-primary.md) checked the original Webster and parallel-loop derivations. A two-ended branch shares pressure at both ports, unlike a blind side cavity.

**Next check.** Verify the graph and dimensions first. Compare fully selected paths against separately assembled tubes with equivalent terminations. Report unsupported syntax instead of silently replacing a branch with a straight pipe.

### calcimp-R

[Repository](https://github.com/Yoshinobu-Ishizaki/calcimp-R/tree/8d4b96f608fa0f7f54fd5e22381f1fccdfd2d8ae) · [Source](https://github.com/Yoshinobu-Ishizaki/calcimp-R/blob/8d4b96f608fa0f7f54fd5e22381f1fccdfd2d8ae/R/calcimp.R#L144-L155) · MIT

This related R package distinguishes simple open, unflanged and infinitely baffled pipe boundaries. Its [published validation](https://github.com/Yoshinobu-Ishizaki/calcimp-R/blob/8d4b96f608fa0f7f54fd5e22381f1fccdfd2d8ae/VALIDATION_RESULTS.md#L1-L14) compares components against an expected file. The Python and R packages share ancestry.

**Submediant gaps**

* A single length correction cannot validate the frequency-dependent magnitude and phase of a reflection across different bell surroundings. Agreement between ports alone does not validate the boundary physics.

[P62a and RE10](luthier2-bell-load.md) compared three terminations. An independent pressure-release check resolved a strict improvement attributable to roundoff.

**[Batch 14](luthier2-reference-controls.md).** Isolated radiation functions agreed for nine controls. PIPE scales resistance and reactance separately.

**Next check.** For the same cylinder compare input impedance and reflected pulse under each load. Check the ideal low-frequency limit and passive reflected power. Use a separate radiation calculation to decide between the two physical terminations.

### Virtual Trumpet

[Repository](https://github.com/t012093/virtual-trumpet/tree/8695404f51371b31fe4d9337cf2ccfd7ab9ecb81) · [Source](https://github.com/t012093/virtual-trumpet/blob/8695404f51371b31fe4d9337cf2ccfd7ab9ecb81/Source/Core/SynthEngine.cpp#L33-L49) · No top-level license located

A design repository with an [annotated brass bibliography](https://github.com/t012093/virtual-trumpet/blob/8695404f51371b31fe4d9337cf2ccfd7ab9ecb81/11_references_and_open_questions.md#L3-L28). The inspected engine scales a sine by breath. The proposed physical solver is a literature lead only.

**Submediant gaps**

* An amplitude envelope can satisfy a note-on test while missing register selection, lip closure and bore feedback. Our first brass acceptance test needs to discriminate these paths.

[P63a](luthier2-locking.md) rejected the pressure-independent sine despite its correct fundamental.

**Next check.** Hold commanded pitch fixed and vary bore length and lip resonance independently. Use the sine as a negative control. Do not score gain variation as pitch locking.

## Shared wind designs

### Woodwind and Brass Physical Modelling Synthesizer

[Repository](https://github.com/RaulPulsarOrtiz/Woodwind-and-Brass-Physical-Modelling-Synthesizer-Plugin/tree/f9734fe18603bf36a300106e13f47312456003a4) · [Source](https://github.com/RaulPulsarOrtiz/Woodwind-and-Brass-Physical-Modelling-Synthesizer-Plugin/blob/f9734fe18603bf36a300106e13f47312456003a4/src/SynthNote.cpp#L74-L128) · No top-level license located

Raul Pulsar Ortiz’s plugin independently selects breath, mouthpiece and resonator from flute, trumpet, clarinet and bassoon paths. This makes exchange of individual stages explicit. Routing alone does not establish a reciprocal pressure connection.

**Submediant gaps**

* Our [modeler](../../src/submediant/physical_modeler.py#L101) lacks independently injectable player and bore definitions. Changing a complete preset obscures which stage caused a shifted register.

[P64a](luthier2-locking.md) exchanged players and bore models independently. The measured return followed the bore delay. Sustained locking is still untested.

**Next check.** Cross two reeds with cylindrical and conical bores at fixed pressure. Then perturb the bell load. Require a delayed change at the reed before calling the implementation bidirectional. A serial filter should fail the return test.

### Trombolese

[Repository](https://github.com/KallumS/Trombolese/tree/f57b50fae1978e51c3e68b4cbf617171c89c1fdd) · [Source](https://github.com/KallumS/Trombolese/blob/f57b50fae1978e51c3e68b4cbf617171c89c1fdd/tests/test_vent.py#L34-L93) · GPLv3 license file

An experimental trombone and oboe hybrid. Its [reed model](https://github.com/KallumS/Trombolese/blob/f57b50fae1978e51c3e68b4cbf617171c89c1fdd/src/trombolese/reed.py#L1-L35) distinguishes inward and outward striking. Its register vent tests separate suppression of the low resonance from preservation of the intended upper one.

**Submediant gaps**

* An open vent might appear to improve upper-register attacks simply by detuning the target. Our [proposed fingering comparison](luthier2-review-air.md#ranked-experiments) needs mode tracking through opening, including a nearly invisible shut vent.

**[Batch 16](luthier2-vent-controls.md).** P65a suppressed the low band by over 21 dB with under 10 cents drift of the tracked upper resonance. A louder competing peak would misidentify that resonance. IR65 matched the 3300 Pa holdout but missed the host spectral jump between 6000 and 6500 Pa at lower lip tension. Separate sustained regimes from decays before using this as a playing threshold.

**[Batch 17](luthier2-register-tracks.md).** XA28 distinguished dispersion and late decay from apparent early register changes. RE38 recovered the spectral crossover with a calibrated termination and distributed delay. The 40 Hz lip probes decay, so this result cannot establish sustained playing in a new register.

**Batch 30.** [XA30](luthier2-branch-map.md) found no pair of sustained lip registers at fixed tuning and fingering in this grid. The lip test needs a qualified multi-resonance load before switch counts are meaningful.

**Next check.** Reserve a pressure sweep where competing registers persist through both late windows. Test dependence on vent opening and initial conditions.

## Flutes and pipes

### Flute Physical Modelling

[Repository](https://github.com/nbrochec/flute-physical-modelling/tree/d0fbe3c1f94357483367db5eca5dc0fa8d461049) · [Source](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/python/main_valimaki93.ipynb#L132-L184) · [Hole definitions](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/python/main_valimaki93.ipynb#L53-L57)

Nicolas Brochec’s Python and Max studies, found through GitHub search. The Välimäki notebook separates embouchure delay, cubic jet response, wall losses and reflection. Both hole functions simply return their inputs. Their sum reaches the observation and the returning wave, but neither hole distance determines the arrival time. Useful as a control for two identical taps. [MIT scope and third-party exclusions](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/README.md#L89-L95).

**Submediant gaps**

* A [construction request](../../src/submediant/physical_modeler.py#L87-L143) needs ordered bore segments, side branches and fingerings to distinguish a position change from a gain change.
* A [studio recording](../../src/submediant/studio_instruments.py#L14-L46) cannot tell us whether a side opening returned pressure to the main tube. Record pressure and flow at the branch alongside radiated output.

[P66a/b](luthier2-vent.md) measured a 28-frame return shift when moving a port 100 mm and separate flow changes with area.

**Batch 26.** [IR66](luthier2-flute-loop.md) matched the notebook windows for a held 31-frame jet delay. Published unity gain overflowed during qualification. The frozen half-gain challenge leaves a stability question for XA35.

**Batch 29.** [XA35](luthier2-loop-stability.md) matched attack growth and both failure clocks across 27 notebook trials. Eight unity-gain attacks produced nonfinite output. Finite attacks at lower gains only establish behavior through 100 ms.

**Next check.** Move one isolated open branch 10 cm down a uniform bore at 343 m/s. Its first return to the input should arrive 0.583 ms later within one sample. Keep the second branch disconnected. Repeat with coincident taps as the zero-shift control.

### Flute_DigitalWaveguide

[Repository](https://github.com/mariusono/Flute_DigitalWaveguide/tree/5818e83915a22215bbff7f0884866c8efc2317a9) · [Source](https://github.com/mariusono/Flute_DigitalWaveguide/blob/5818e83915a22215bbff7f0884866c8efc2317a9/Source/flute.cpp#L217-L266) · [Controls](https://github.com/mariusono/Flute_DigitalWaveguide/blob/5818e83915a22215bbff7f0884866c8efc2317a9/Source/MainComponent.cpp#L18-L48)

A JUCE flute by mariusono, found through GitHub search. The bore return enters both before and after the cubic nonlinearity. Breath and vibrato change the effective period as well as the drive. The embouchure delay tracks half that period, and both reads round down to whole samples. A separate envelope shapes the output. [GPL v3 license text](https://github.com/mariusono/Flute_DigitalWaveguide/blob/5818e83915a22215bbff7f0884866c8efc2317a9/LICENSE#L1-L6).

**Submediant gaps**

* [Note pitch and bends](../../src/submediant/performance_model.py#L34-L66) cannot establish whether changing breath altered jet travel, the bore period or just the radiated level. Sweep those independently.
* [Downstream equipment](../../src/submediant/equipment_model.py#L439-L538) cannot reproduce a pressure return that bypasses the nonlinear drive. Give each return path its own gain in the test fixture.

[P67a/b](luthier2-jet-growth.md) isolated passive return, delayed drive and pressure bypass on independent clocks.

**Batch 26.** [IR67](luthier2-flute-loop.md) matched the isolated process loop under an unseen .31 bypass gain at fixed .4 pre-jet return. No JUCE interface or complete plugin comparison.

**Next check.** Hold the passive bore fixed and sweep breath across an integer delay boundary. Compare whole-sample and fractional jet delays with the same input ramp. Reject the fractional-delay change if it fails to reduce the largest first-arrival timing error against continuous transit time. Report register jumps independently.

### ts-flute

[Repository](https://github.com/geon/ts-flute/tree/a3358fc5ed93980121ff45d34cca152da4c5a831) · [Source](https://github.com/geon/ts-flute/blob/a3358fc5ed93980121ff45d34cca152da4c5a831/src/synths/pan-flute/processor.ts#L14-L47) · [Whistle](https://github.com/geon/ts-flute/blob/a3358fc5ed93980121ff45d34cca152da4c5a831/src/ChamberlinOscillator.ts#L8-L25) · [Pipe length](https://github.com/geon/ts-flute/blob/a3358fc5ed93980121ff45d34cca152da4c5a831/src/utils.ts#L7-L18)

A TypeScript pan flute by geon, found through GitHub search. The requested pitch sets both a Chamberlin oscillator and a nominal full period of travel in [each of two delay lines](https://github.com/geon/ts-flute/blob/a3358fc5ed93980121ff45d34cca152da4c5a831/src/PipeSection.ts#L3-L16). Head pressure feeds the oscillator before a volume-dependent clamp. A correct sounding pitch could come from the oscillator even with a mistuned passive pipe. Reuse license unconfirmed. Source inspection only.

**Submediant gaps**

* The [chip renderer](../../src/submediant/chip_music_studio.py#L142-L215) supplies a useful commanded-pitch comparison. The [panpipe proposal](luthier2-review-air.md#flutes-recorders-stopped-pipes-and-vessels) needs a separate measurement of the unforced stopped pipe.
* Noise inside the whistle can change onset. Inject a repeatable noise source and keep its realization identical while varying the return gain.

[P68a/b](luthier2-excitation.md) separated driver pitch from passive pipe modes and detected shifts of up to 3 ms from changing the excitation realization.

**Next check.** With ideal open and rigid ends, remove the driver and measure the first three passive resonances. Require ratios 1, 3 and 5 within 1% and a fundamental near the sound speed divided by four times the physical length. Restore the driver and detune it alone by 5%. Report whether motion follows the driver or the pipe.

### FlutePhysicalModel

[Repository](https://github.com/joshprewer/FlutePhysicalModel/tree/7dda205a7796a7e5fd679e133a98abdec45c4eec) · [Source](https://github.com/joshprewer/FlutePhysicalModel/blob/7dda205a7796a7e5fd679e133a98abdec45c4eec/patchers/fluteModel~.maxpat#L242-L352) · [Feedback paths](https://github.com/joshprewer/FlutePhysicalModel/blob/7dda205a7796a7e5fd679e133a98abdec45c4eec/patchers/fluteModel~.maxpat#L530-L621) · [Voice](https://github.com/joshprewer/FlutePhysicalModel/blob/7dda205a7796a7e5fd679e133a98abdec45c4eec/patchers/fluteVoice.maxpat#L152-L220)

A Max instrument by joshprewer, found through GitHub search. The patch builds a 512-point, centered sigmoid table and routes a delayed signal through it. A separate delayed return passes through an allpass stage. The voice derives delay and filter cutoff from the same note frequency. Changing pitch therefore changes more than the travel time. Reuse license unconfirmed. Source inspection only.

**Submediant gaps**

* The [air model proposal](luthier2-review-air.md#flutes-recorders-stopped-pipes-and-vessels) needs a symmetric jet control to separate edge offset from saturation. A bounded sigmoid and a cubic jet law diverge even with identical slope at rest.
* A [candidate description](../../src/submediant/instrument_candidate.py#L76-L83) should preserve the law, input scale, offset and loop filter separately. A single brightness value hides whether the filter changed the returning wave.

[P69a/b](luthier2-offset.md) recovered the signed offset at known scale and law, then checked first-return filter memory after serialization.

**Next check.** Disable feedback and noise. Apply equal positive and negative deflections to each matched-slope jet law. Require odd symmetry within 1e-6 of peak at zero offset. Reverse a nonzero offset and verify that the signed even component reverses. Then close the loop while holding filter cutoff fixed across pitches.

## Single reeds, free reeds and air columns

### Air Column Modeling Toolkit (ACMT)

[Repository](https://github.com/garyscavone/acmt/tree/1224538478969a7bbeef4eaecedde9d5e517f770) · [Hole interactions](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m#L167-L182) · [End interaction](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m#L258-L267) · [Waveguide example](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/examples/dwgex6.m#L1-L21)

Gary Scavone's MATLAB toolkit at McGill compares frequency-domain transfer matrices and time-domain waveguides. The interacting model includes propagation phase between open holes. At equal separation its hole-to-hole mutual impedance coefficient is twice the hole-to-end coefficient. The clarinet demonstration starts with a simple pipe. No project-wide license confirmed in the reviewed files.

**Submediant gaps**

* Our [modeler requests](../../src/submediant/physical_modeler.py#L87-L143) have no branch geometry or fingering. Closing a pad changes the acoustic load along the bore and which openings interact through the exterior.
* The [family pole test](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_measurement.py#L25-L30) measures frequency displacement. A bore test also needs impedance phase and the depths of minima between peaks to distinguish external coupling from a retuned length.

**Local evidence.** [AIR01](luthier2-holes.md) validates ideal branch calculations against a nodal solve.

**[Batch 17](luthier2-hole-network.md).** REF04 checked the two versions independently. XA01 followed a moving junction at three lifts with fine-grid error below 0.027 Hz. XA04 found 5.17–5.50 Hz of broadening from the walls at matched gas absorption. P70a matched the directed end convention across three spacings within 5.15e−14 relative L2. P70b improved phase and minima against retuned independent holes but tied upper peak bins at 120 mm. The strict comparison failed.

**Batch 29.** [XA32](luthier2-hole-sweeps.md) checked five-point peak interpolation against finer ACMT solves, including 95 mm hole separation. Keep that spacing out of future validation. Independent measurements are still needed to judge the physical interaction.

**Next check.** Use independent measured impedance to test physical accuracy of the exterior coupling.

### ClarinetModelling

[Repository](https://github.com/5aola/ClarinetModelling/tree/77c634017adbe9672aa712fada831639f0147c2c) · [Reed and flow](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_reed_models/Chatziioannou/calc_chatziioannou.m#L96-L117) · [Contact solver](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_reed_models/Chatziioannou/calc_harmonic_osc_with_collision_newmark.m#L23-L69) · [Research trail](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/README.md#L5-L20)

5aola's MATLAB study models tongue and mouthpiece contact on opposite sides of reed travel. One path subtracts the reed's swept volume flow from the slit flow using its displacement convention. In optional adaptive mode the Newmark solver retries a step from saved state when its endpoint is in contact. The output named colldetect receives a substep count. No project-wide license confirmed in the reviewed files.

**Submediant gaps**

* [Performance notes](../../src/submediant/performance_model.py#L34-L66) cannot specify sustained mouth pressure during tongue release. Add separate controls and measure the first reed reopening and bore pressure rise.
* [Mechanical trial targets](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_measurement.py#L12-L22) need separate observables for contact duration, impulse and integration cost. A step can enter and leave contact before its endpoint.

[P71b](luthier2-reed-resolution.md) resolved grazing stop impulses with adaptive quadrature on prescribed loads.

**[Batch 17](luthier2-reed-motion.md).** P71a held the supply fixed and delayed tongue release. Both crossings shifted exactly 5 ms. Swept flow changed the peak by only 0.00323 to 0.00334 of closure pressure, missing the predicted 0.005. [REF04](luthier2-hole-network.md) separately checked fingerings and pitch indexing.

**Batch 30.** [XA31](luthier2-blade-area.md) separated slit gap and swept area on synthetic controls. Independent synchronized flow and blade measurements remain outstanding. [XA30](luthier2-branch-map.md) found two qualifying reed settings.

**Next check.** Measure the swept area and opening trajectory independently before repeating the attack test. Keep a clamped control and distinguish crossing time from peak height.

### Sheng free-reed simulator

[Repository](https://github.com/zuyuchen/acmt-sheng/tree/f4885093cca8c24914446ea7688aca0808565cc2) · [Reed loop](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/simulate_reed.m#L23-L44) · [Slot radiation](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/tuning_slot.m#L14-L26) · [ACMT dependency](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/README.md#L9-L14)

Zuyu Chen compares sheng and shō pipe variants with a common free reed. The side clearance depends on rest offset as well as instantaneous tip displacement. Motion contributes flow even when the pressure-driven term is small. For the tuning slot the code chooses a pressure-reflection convention giving low radiation impedance as reflection approaches minus one. No project-wide license confirmed in the reviewed files.

**Submediant gaps**

* A [native request](../../src/submediant/physical_modeler.py#L87-L143) needs independent rest offset, tip gap and swept area. Clamping flow at zero displacement would erase clearance in a through-going tongue.
* [Sustained harmonics](../../src/submediant/luthier_harmonic_detail.py#L1-L20) cannot tell whether brightness arose in the reed or at the slot. Log inlet flow, pipe pressure and slot radiation before comparing spectra.

[AIR06](luthier2-clearance.md) — Free-reed side flow affected the reduced onset and bend limits.

**[Batch 17](luthier2-reed-motion.md).** REF05 verified the constants file and its attribution. The quality factor is fitted, zero rest offset assumed and 353 Hz a target. The finger hole, slot and upper extension are assumed. No independently measured specimen follows from those settings.

**Batch 24.** [P72b](luthier2-reed-ports.md) separated inlet flow, slot flow and pipe pressure against independent impedance division. These are synthetic load tests without a radiation calibration.

**Next check.** Check the open-slot low-frequency limit first. At matched first impedance peak and fixed pressure ramp compare tip-only and side-clearance laws across held-out rest offsets. Reject the extra law if it fails to reduce harmonic onset-time error against a separate measurement. Keep assumed slot dimensions in the uncertainty sweep.

### Dynamics of a cylindrical reed instrument

[Repository](https://github.com/fedetamburlin/Dynamical-System-Clarinet/tree/2f3501b1d0d1080cf18d94e6a4fa381641d4d6d7) · [Report, printed pp. 9–11](https://github.com/fedetamburlin/Dynamical-System-Clarinet/blob/2f3501b1d0d1080cf18d94e6a4fa381641d4d6d7/Tamburlin%20Federico_DS_project.pdf#page=10) · [Limitations, p. 17](https://github.com/fedetamburlin/Dynamical-System-Clarinet/blob/2f3501b1d0d1080cf18d94e6a4fa381641d4d6d7/Tamburlin%20Federico_DS_project.pdf#page=18)

Federico Tamburlin's University of Padova project reduces a cylindrical reed instrument to one impedance mode and a polynomial flow relation. In equation 32 the small-signal damping changes sign when the linear flow slope crosses the minimum admittance. The author discusses reed resonance and additional bore modes as extensions. Paper only. No software or data reuse terms confirmed.

**Submediant gaps**

* Our [pole comparison](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_measurement.py#L25-L30) tracks oscillation frequency. A reed can remain close to that frequency while the real part of the pole crosses zero and a disturbance begins to grow.
* A [sustained spectrum](../../src/submediant/luthier_harmonic_detail.py#L1-L20) omits trajectories that never start. Preserve the initial perturbation, growth rate and failed trials.

**Third batch.** [WIND02](luthier2-onset.md#growth-and-failed-starts) recovered the reduced stability crossing within 1.24 Pa and retained missed attacks for two seeds.

**[Batch 17](luthier2-reed-motion.md).** REF05 recovered the sign change in equation 32 by differentiating the Bernoulli flow. Equation 27 uses 3γ−1 while the listing following equation 40 uses 2γ−1. The derivative supports the former. The single-mode calculation preserved eight growth signs.

**Next check.** Measure the effect of finite reed resonance on the local threshold before extending the criterion to competing bore modes.

## Double reeds and narrow bores

### Oscilla physical oboe

[Repository](https://github.com/Oscilla-Sound/Oscilla/tree/10a1536a099b9601a8738211aa1c56ee79a46e5b) · [Source](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/physical/doublereed.ts#L512) · [Apache 2.0](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/LICENSE#L1)

The [physical wind table](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/instruments/winds_phys.ts#L137) includes the oboe and the [registry](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/index.ts#L39) applies it after the additive winds, despite an earlier [preview comment](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/instruments/oboe_phys.ts#L2). A second-order reed responds to the previous pressure drop. Smooth progressive closure limits the opening. A separate staple head-loss term reduces effective area from A to A/√(1 + ψA²). **The preset sets [ψ to zero](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/instruments/oboe_phys.ts#L76).** The [missing cone tip](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/physical/doublereed.ts#L424) still contributes compliance. The model differentiates radiated flow from holes and bell.

**Submediant gaps**

* The [modeler request](../../src/submediant/physical_modeler.py#L87) lacks distinct controls for blade motion, reed cavity volume, staple pressure loss and vent geometry. Matching pitch with a length correction could hide an erroneous pressure–flow curve.
* A single effective reed coordinate cannot establish separate blade motion or a collision force between blades. Smooth saturation approaches closure gradually. Test leakage before treating it as hard contact.

[P74b](luthier2-reed-resolution.md) separated quasi-static stop reaction from residual slit flow. That study held blade motion fixed.

**[Batch 13](luthier2-reed-geometry.md).** Blade and cone compliance diverged at resonance despite equal static loading. Keep staple loss separate.

**[Batch 17](luthier2-reed-motion.md).** XA19 isolated two moving blades with a compliant stop. Worst relative impulse, rebound and loss error fell below 2.34e−7 under refinement. The prescribed bypass has no mechanical feedback. A coupled collision under varying pressure remains untested.

**Batch 27.** [IR74](luthier2-staple-motion.md) compared the pinned TypeScript bell response at zero and two nonzero loss coefficients. With loss applied to reed opening, the reserved attack matched within 3.41e−9 relative window error. The closed-hole note provides no empirical staple calibration for WIND06.

**Next check.** With noise off, fix the opening and impose equal positive and negative pressure drops. Compare flow with an independent solution of the two pressure losses in series. Require recovery of the zero-loss law at ψ = 0 and equal magnitude on flow reversal. Then hold cone geometry fixed and compare pressure–flow error on withheld openings with and without loss. Keep the mouthpiece compliance unchanged.

### Breathz

[Repository](https://github.com/GreasyCratez/Breathz/tree/669972be48e3e12126bcf7a1333180e7420f772e) · [Source](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_engine.h#L568) · [MIT](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/LICENSE#L1)

The [preset bank](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_bank.h#L112) includes oboe, cor anglais and bassoon. Single and double reeds share a clipped reflection law in the feedback loop. The [double-reed output](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_engine.h#L691) adds nonlinear products and a [resonance controlled by embouchure](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_engine.h#L494). A nasal spectral peak alone provides little evidence about the valve.

**Submediant gaps**

* Our [electronic voice](../../src/submediant/chip_music_studio.py#L142) can vary a spectrum without a pressure port. A wind implementation should expose the returning bore wave before coloration so we can distinguish a different exciter from downstream timbre shaping.
* Lowering the pitch of a conical model does not supply a bassoon bocal, changing bore profile, boot joint or long tone-hole chimneys. Keep those geometry changes independent of the common driver.

[P75a](luthier2-bell-load.md) varied output resonance independently of bore pressure in the local fixture.

**[Batch 13](luthier2-reed-geometry.md).** Matching the first peak concealed upper-mode shifts from bocal, boot and chimney changes.

**Batch 27.** [IR75](luthier2-bassoon-bell.md) isolated the first output resonance at 240, 420 and reserved 315 Hz in the direct bassoon voice. The pressure trace stayed identical as the output spectrum moved. This qualifies the simulated output path only.

**Next check.** Freeze feedback, drive and noise, then toggle only the output resonance. Require an identical pressure trace and a changed radiated spectral envelope. If pressure changes, the test has failed to isolate the output stage.

### Yvhann bassoon and clarinet acoustics

[Repository](https://github.com/Yvhann/bassoon-clarinet-acoustics/tree/7e579adbf5c55b74067926f7f6b4572d0fec7568) · [Source](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/tmm_simulation.py#L166) · [MIT](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/LICENSE#L1)

Found by searching GitHub for bassoon impedance. A transfer matrix for a truncated cone uses distances from the virtual apex separately from the physical radii. A [low-frequency unflanged load](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/tmm_simulation.py#L218) terminates the bore. The project compares it with a cylinder, checks [reciprocity and the cylindrical limit](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/tmm_simulation.py#L493), and reconstructs [internal fields](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/tmm_simulation.py#L399). This is an idealized bore comparison. A real bassoon's bends, bocal and fingerings remain separate questions.

**Submediant gaps**

* The [candidate families](../../src/submediant/instrument_candidate.py#L76) lack a passive bore with pressure and volume-flow observations at specified cross sections. Octave overblowing alone cannot establish that the spatial field or the reed model is correct.

**[Batch 17](luthier2-duct-studies.md).** NF76 compared internal cylinder and frustum pressures at 17 sections against the external calculation within 1.75e−15 relative L2. P76a reduced worst frustum field error from about 0.00730 to 0.000117 with 32 to 256 midpoint cylinders. These are ideal ducts.

**Next check.** Add measured wall loss and a nonideal termination before evaluating real bore geometry or reed operation.

### ImpedanceCalculation

[Repository](https://github.com/eti-hfmdetmold/ImpedanceCalculation/tree/aeb4f10df492661f664f979a2aee26a737cca5a2) · [Source](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/dickens_nmics_mcals.m#L43) · [Method](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/README.md#L3)

Found by searching GitHub for bassoon impedance. This Detmold project estimates a frequency-dependent microphone calibration matrix from several loads, then [solves for pressure and scaled volume flow](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/dickens_nmics_mcals.m#L85) at the probe reference plane. The code sets the normalization impedance to one. Check the calibration inputs' units before treating the result as absolute impedance. No license file appears in the pinned tree. Reference only.

**Submediant gaps**

* [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments) needs a comparable observable. A microphone spectrum cannot replace complex input impedance. Narrow input adapters and the distance from probe to reed seat can shift the apparent resonance before the simulated instrument enters the comparison.

**[Batch 16](luthier2-pressure-controls.md).** P77a used a local three-channel simulation. The largest ratio error consumed 44.13% of the propagated bound. Both rank-deficient calibrations were rejected. The result depends on exact calibration states and known planes. The study used no Detmold code or measurements.

**Next check.** Propagate uncertainty in the calibration states and the physical distance to the reed seat before interpreting measured spectra.

## Piano bibliography leads

[REF09](luthier2-piano-evidence.md) followed the Resonant Grand bibliography to these four documentation cross-checks. All four are leads. Only the linked documentation was examined. Code, sample rights, build reproducibility and independent measurements remain unqualified. No implementation or measured data was imported.

### unsampled-piano

[Repository](https://github.com/mgth/unsampled-piano/tree/e1d7886ec9e357394f0749daed931e8ee9bc6109) · [Steinway D dimensions](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/docs/steinway_d.md#L12)

The concert grand notes trace per-key speaking lengths and homogenized diameters to RT-425. An equivalent diameter can encode the effect of a winding without specifying the dimensions of a physical core.

**Submediant gaps**

* XK04 fixes the speaking length. Scaling to a keyboard needs a check that mapping equivalent diameters to physical wire does not bias the transition between wrapped and plain strings.

**[Batch 14](luthier2-piano-wire.md).** Physical core bending improved held-out partials in the synthetic scale.

**[Batch 18](luthier2-winding-probes.md).** IR78 reproduced the 0.453597 m speaking-length step on the held pair 40 and 41 using the concert scale and the pinned Rust host. The largest median sounding discrepancy was under 0.35 cent. Independent core and wrap dimensions remain unmeasured.

**Batch 30.** [P81a](luthier2-piano-sources.md) follows the reader to a second version of the Plath archive. Reader assumptions cannot establish the acquisition clock or synchronization on their own.

**Batch 31.** [P78a](luthier2-piano-eligibility.md) distinguishes a documented winding break from a tension rule. Independent masses are still needed.

**Next check.** Withhold keys adjacent to a winding transition. Compare line mass and partial stretch for equivalent and physical sections at matched tuning.

### open_grand

[Repository](https://github.com/o-zhu/open_grand/tree/f1e77c0a900c6841f443ee666dc9ec5cda4cb781) · [Bass wire sections](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/src/methods.html#L93)

The method notes describe bare ends and a wound center on the lowest 20 keys. Both mass and stiffness change at the joins. The cited winding setbacks are estimates.

**Submediant gaps**

* The uniform XK04 wire cannot distinguish equal amounts of bare wire placed symmetrically or near one support.

**[Batch 14](luthier2-piano-wire.md).** Winding placement mattered at fixed mass and fundamental in a synthetic wire.

**[Batch 18](luthier2-winding-probes.md).** IR79 checked both end setbacks at three bass keys. A distributed model matched the held ratios within 0.00048 cent using the sixteenth partial as the anchor. The largest sounding median discrepancy was below 1.44 cents. The host does not establish an actual wire's dimensions or bridge force.

**Batch 31.** [P79a](luthier2-piano-eligibility.md) checked both estimated winding offsets in a newer revision. Rendering geometry supplies no measured support reaction.

**Next check.** Shift the wound section at fixed total mass and fundamental. Compare mode shapes and bridge force after checking continuity at both joins.

### forte

[Repository](https://github.com/jdthaler/forte/tree/6428c4d0b9e2f101ed0e130fa01c26da38c9302c) · [Tine piano](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/tines/README.md#L178-L180) · [Electric grand](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/grand/README.md#L501-L505)

The electric grand describes short strings without a soundboard and cites longitudinal modes. The tine project describes a nonlinear pickup and cites felt hysteresis. That citation alone does not qualify the same material law for neoprene.

**Submediant gaps**

* XK05 distinguishes a quadratic output from support reaction. It leaves open whether the same separation holds with a moving nonlinear pickup sensing the short string.
* A single summed bridge-force channel cannot tell whether an electric grand pickup has changed its directional sensitivity or the string is moving differently. Isolate the horizontal contribution while holding the vertical and longitudinal drives fixed.

**[Batch 18](luthier2-piano-partials.md).** IR80 stays open. The pinned [electric grand engine](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/native/instruments/grand/grand-engine.cpp#L336-L340) senses bridge force through a piezo with no pickup clearance control. P80b instead held horizontal sensitivity at 0.37 on keys 60 and 84. The vertical and longitudinal contributions plus the scaled horizontal force reproduced the pre-pan signal exactly. Omitting horizontal force missed by more than 3.76% relative L2 on both keys.

**Batch 31.** [IR80](luthier2-piano-eligibility.md) checked the updated electric grand. Pickup clearance is still absent.

**Next check.** Require an actual clearance control on a short-string host for IR80. Keep the tine pickup and electric grand force sensor separate.

**Batch 19.** [P80a](luthier2-pickup-observations.md) narrowed the clearance of a hypothetical inverse-gap sensor at unchanged wire work and raised the second harmonic by a factor of 4.55. The actual forte piezo has no such setting. IR80 remains open.

### bBpiano

[Repository](https://github.com/opus-arc/bBpiano/tree/3df959f310811a2c2cfcf6116568b697834ff8be) · [References](https://github.com/opus-arc/bBpiano/blob/3df959f310811a2c2cfcf6116568b697834ff8be/README.md#L41-L47)

The piano project links the grand piano simulation paper and [Plath’s experimental dataset](https://doi.org/10.5281/zenodo.3271370). Establish which excitation, instrument state and observation channels the archive actually records before choosing a target.

**Submediant gaps**

* An assumed support oscillator does not establish a measured relationship between bridge motion, board motion and microphone pressure.

**[Batch 14](luthier2-piano-wire.md).** The Plath DOI led to P87. Original channel and rights review remains open.

**Batch 30.** [P81a](luthier2-piano-sources.md) traced the Plath record family and sensor metadata. Verify the actual files, rights and channel alignment before joint response tests.

**Batch 31.** [P81a](luthier2-piano-eligibility.md) reconciled the byte count from two readers. The actual archive, license and sample alignment still require verification.

**Next check.** Verify the dataset rights, calibration and alignment. Identify which independent response comparisons it supports and leave missing channels unscored.

## Additional reference leads

### soundgen

[Repository](https://github.com/blal1/soundgen/tree/4f2723c5537361810bc9f29f0a066acadd210516) · [Scale data](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/soundgen/physical/piano_data.py#L1-L16)

[REF19](luthier2-reference-qualification.md#ref19--piano-parameters) found this piano scale transcription by searching for the RT-0425 identifier. Its 84 entries pair equivalent diameter and density. The [license](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/LICENSE) specifies Apache-2.0 with separate Klang terms for parts of the repository. The [third-party notices](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/THIRD_PARTY_NOTICES.md#L3-L18) identify Klang ancestry. Shared RT-0425 citation with unsampled-piano and Pajupilli makes this a dependent data reference. Original measurement rights remain unverified. No build attempted. Reference only.

**Submediant gaps**

* A scale importer could silently combine a homogenized diameter with bulk steel density. An ordinary range check on length or diameter alone would miss this mismatch.

**[Batch 14](luthier2-piano-wire.md).** Independent line mass and tension rejected substitutions left undetected by constructor bounds.

**Next check.** Create a synthetic mixed-unit scale. Test whether a line-mass and tension consistency check detects density substitution and millimeters interpreted as meters.

### LumiViz

[Repository](https://github.com/PatrikNeunteufel/LumiViz/tree/299866174dbb89b30ca51187b462bc78700ceaf3) · [Reference audit](https://github.com/PatrikNeunteufel/LumiViz/blob/299866174dbb89b30ca51187b462bc78700ceaf3/projects/apps/LumiViz/docs/modellierung/gemeinsam/ic/quellen.md#L20-L22)

[REF07](luthier2-reference-qualification.md) located this instrument modeling bibliography through the double-reed citation. It flags different rights statements on the [anechoic array dataset](https://doi.org/10.14279/depositonce-19858) record and its documentation. It separately lists a directivity paper. The visualizer lists [MIT or Apache-2.0 for its own code](https://github.com/PatrikNeunteufel/LumiViz/blob/299866174dbb89b30ca51187b462bc78700ceaf3/LICENSE), with separate third-party terms and a required proprietary BASS dependency. The shared Almeida citation with cantus-daw is bibliographic evidence only. No build attempted, archive rights verified or recordings retrieved.

**Submediant gaps**

* A single microphone spectrum cannot tell us whether a resonance disappears at other angles. Before using array measurements we need channel geometry and rights for the specific edition.

**[Batch 16](luthier2-brass-evidence.md).** P83a found secondary documentation of a 32-channel array for guitar and harp. The reported diameter and integration area imply a 5.96 dB difference in power normalization. Verify channel positions and file-specific terms separately before using any recordings. No held-angle test ran.

**Batch 31.** [P83a](luthier2-array-ports.md) checked an angular estimator on synthetic data. Resolve the radius before withholding real observation angles.

**Next check.** Verify the archive version, terms and array calibration. If qualified, hold out directions and compare angular nulls at constant source excitation.

### cantus-daw

[Repository](https://github.com/luis314159/cantus-daw/tree/9a0a1cdde5173cf0b9a34ac7ba7b0d210a3e5d01) · [Double-reed notes](https://github.com/luis314159/cantus-daw/blob/9a0a1cdde5173cf0b9a34ac7ba7b0d210a3e5d01/research/instruments-next/winds-design.md#L292-L301)

[REF07](luthier2-reference-qualification.md) found this wind design study while tracing Vergez and Almeida. Its notes distinguish static pressure recovery along the staple from aerodynamic loss. The diffuser interpretation is an abstract-level lead. The DAW [licenses by crate](https://github.com/luis314159/cantus-daw/blob/9a0a1cdde5173cf0b9a34ac7ba7b0d210a3e5d01/LICENSE), including MPL-2.0 engine crates and GPL-3.0-or-later application crates. The citation overlaps LumiViz and Oscilla. No shared code established. No build attempted or measurement rights verified. Concept only.

**Submediant gaps**

* One pressure difference across the entire assembly cannot distinguish pressure recovery from dissipation, even if it reproduces measured flow.

**[Batch 13](luthier2-reed-geometry.md).** A downstream static pressure rise can coexist with positive total loss. Record tap geometry before inferring dissipation.

**Next check.** Move the downstream pressure tap through a synthetic diffuser while preserving the same flow. Track static pressure rise and total pressure loss independently.

### flute-lv2

[Repository](https://github.com/timowest/flute-lv2/tree/f9c46c8a4a3836cf8377fa95c5ba6ce33e26d7d9) · [Faust delay paths](https://github.com/timowest/flute-lv2/blob/f9c46c8a4a3836cf8377fa95c5ba6ce33e26d7d9/faust/flutelib.dsp#L59-L97)

[REF06](luthier2-turbulence.md#ref06--flute-equations-and-citation-limits) found separate fractional delays for jet and bore, a compensated lower delay, saturating drive and a DC blocker. The shared 1992 citation with Brochec does not establish independent validation. Documentation and source review only. Build and reuse rights remain unqualified.

**Submediant gaps**

* Matching pitch alone leaves unresolved whether a delay compensates for a feedback tap or hides filter phase in the bore.

**Batch 26.** [P85a](luthier2-flute-loop.md) isolated one sample of tap compensation from the blocker and jet phase contributions on a reduced serial path. No Faust host was run.

**Next check.** Measure the passive round trip with and without tap compensation. Reintroduce the DC blocker and jet delay separately.

### synthetic-instruments

[Repository](https://github.com/iieo/synthetic-instruments/tree/a4edc872ce74caff52389d9623d206e1c4aef9d2) · [Oboe](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/instruments/oboe.mjs#L79-L100) · [Bassoon](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/docs/bassoon.md#L35-L66) · [MIT](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/LICENSE)

A GitHub search for the Almeida double-reed paper during [REF07](luthier2-reed-geometry.md) led to this instrument collection. The [oboe return](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/instruments/oboe.mjs#L146-L152) combines the main bore with a short parallel path corresponding to the distance to the virtual cone apex. The bassoon notes place an inertive register vent near the desired pressure node. [The correction switch](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/instruments/bassoon.mjs#L21-L23) makes precomputed tuning separable from model prediction. The Almeida citation overlaps Oscilla. Source and documentation inspected only. No build, capture or primary calibration.

**Submediant gaps**

* P74a models an omitted cone by a lumped volume. Even when low-frequency inlet response is matched, that test cannot identify the phase accumulated along a finite apex return or its interaction with a register vent.

**Batch 26.** [P86a and IR86](luthier2-apex-motion.md) separated finite and lumped upper poles under a near-identical low-frequency response. The direct host comparison covered first-register pressure at a held 60 mm apex with wander and tuning corrections disabled.

**Next check.** Compare finite and lumped apex returns with tuning correction off. Match the low-frequency inlet response, hold the main bore and vent inertia fixed and withhold upper peaks from calibration. Move the vent around the second-mode pressure node.

### algo-piano

[Repository](https://github.com/CWBudde/algo-piano/tree/a1fe3bec922261665a15d028dd836febe9bc1f2b) · [Treble investigation](https://github.com/CWBudde/algo-piano/blob/a1fe3bec922261665a15d028dd836febe9bc1f2b/docs/experiments/plath-treble.md#L84-L109) · [Reader](https://github.com/CWBudde/algo-piano/blob/a1fe3bec922261665a15d028dd836febe9bc1f2b/internal/study/prediction/reports/plath.go#L155-L190)

A Go piano project with modal and waveguide implementations. Following the Plath DOI from bBpiano uncovered its five-column, force-aligned checks. [Secondary evidence only](luthier2-piano-wire.md). The project cites a license for the archive. We could not inspect the original grant.

**Submediant gaps**

* A single pressure decay cannot tell whether the bridge and the listener observe different changes during the same strike.

**Batch 31.** [P87a](luthier2-array-ports.md) checked time alignment on synthetic acceleration, force and pressure. Actual sessions remain behind P81a.

**Next check.** Verify permissions and channel calibration. Align on key force and compare late/attack power at the bridge and both ears, retaining repeats and withholding sessions.

### FastBowedString

[Repository](https://github.com/SilvinWillemsen/FastBowedString/tree/9b7c9ffbd52a6ecc36b50869a1e8d7a78d89a9e4) · [Modal solve](https://github.com/SilvinWillemsen/FastBowedString/blob/9b7c9ffbd52a6ecc36b50869a1e8d7a78d89a9e4/Source/ModalStiffStringProcessor.cpp#L137-L190) · [MIT](https://github.com/SilvinWillemsen/FastBowedString/blob/9b7c9ffbd52a6ecc36b50869a1e8d7a78d89a9e4/LICENSE)

Silvin Willemsen projects modal velocities onto the bow and uses the friction tangent in a rank-one correction to independent modal solves. Found via GitHub search for stiff string bowed synthesis. Same author as P07. Source review only.

**Submediant gaps**

* Our contact studies leave the conditioning and cost of this update across zero or negative friction slopes unresolved.

**Batch 26.** [P88a and IR88](luthier2-bow-update.md) recovered all 19 slope crossings in the dense control and matched the pinned processor at an unseen bow site. Its stiffness and linear loss terms were inactive. XS24 tracks the missing material controls.

**Batch 28.** [XS24](luthier2-bow-material.md) carried string motion into a free release. On an analytic wire, bending raised the eighth partial by at least 21.187 Hz while velocity loss mainly changed decay. Material calibration on real strings remains open.

**Next check.** Match a dense implicit solve at fixed mode count. Compare slip timing, work residual, conditioning and runtime separately.

### diff-apf

[Repository](https://github.com/abargum/diff-apf/tree/3c3eb98dc75879f414832ad638a586b6557bd851) · [Phase comparison](https://github.com/abargum/diff-apf/blob/3c3eb98dc75879f414832ad638a586b6557bd851/losses.py#L161-L191) · [MIT](https://github.com/abargum/diff-apf/blob/3c3eb98dc75879f414832ad638a586b6557bd851/LICENSE)

The [PMS bibliography](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L509) led to Anders Bargum's differentiable allpass work. Its loss unwraps STFT phase along the frequency axis in the first FFT size / 8 bins. The initial review covered source only.

**Submediant gaps**

* A magnitude match can conceal dispersion. We need a phase comparison that remains interpretable near spectral nulls.

**Next check.** Compare an allpass and pure delay with equal magnitudes, known group delays and independent impulses. Mask nulls before unwrapping.

**[Batch 15](luthier2-dispersion.md).** NF89 and P89a separated seven samples of delay from an allpass with matching magnitude. Masking nulls before unwrapping isolated dispersion without spurious delay peaks. This comparison covers the window and unwrap routines, not the complete training loss.

## Reference data

### Jamaican Jonkonnu

**Batch 31.** [REF18, MOVE27 and MOVE28](luthier2-jonkonnu.md#batch-31--group-and-measurement-eligibility) separate costume records from permission and synchronized performance evidence.

**[Batch 15 access review](luthier2-jonkonnu.md).** Two additional National Library of Jamaica leads concern Miss Lou’s archive and festival photographs. Neither establishes a specific performance. The proxy rejected official catalog connections. Keep community context, access and reuse rights open.

REF18 remains open. Start with the [CARIFESTA archive index, doc015](https://github.com/rjkooiker/carifesta-archives/blob/e7da8f1578e28ac3c75cf69a6bda6661a8eb1745/carifesta.csv). It locates **Jonkonnu performer interviews** in the [Judith Bettelheim Papers](https://txarchives.org/utlac/finding_aids/00520.xml), Benson Latin American Collection, UT Austin, box 5, tape 4, side A. The same entry lists the 29 July 1976 Roots & Rhythm program at the Garden Theatre, Jamaica House, with Jamaican, Surinamese and Belizean participants. Do not infer an interviewee's community, performance date or ensemble from the shared tape. The archive, JCDC, JIS and National Library of Jamaica endpoints returned HTTP 403 here. No recording was accessed. Interview consent, transcription, sample and redistribution rights remain unverified.

For a distinct period, Swithin Wilmot's [historical account, ICE-JA W2A-007, paragraphs 7–14](https://github.com/EmilienPelosse/Text-Mining-Project/blob/4dfb547da304740330e4a645233acb4278104934/Data/ICE-JA/ICE-JA/CORPUS/W2A-007.TXT) describes drumming and dancing in the Christmas parade tradition and the political conflict in Kingston in 1840–41. Follow its citation to Bettelheim, *Jamaican Jonkannu and related Caribbean Festivals* (1980), pp. 80–100. Neither this history nor a festival catalogue identifies instrument dimensions or movement for a specific present-day troupe. Keep Jamaican John Canoe separate from Bahamian Junkanoo.

For each authorized Jamaican account record participant role, locality, period, instrument name, materials, mounting, hand occupancy and travel. Cross-check against a documented performance from the same community. Test whether carrying changes damping at fixed strikes and whether visible dancer cues predict subsequent attacks beyond a shared walking pulse. Preserve disagreement across groups. These are questions, not attributed practices.


### Brass geometry and response data

**[Batch 16](luthier2-bore-controls.md).** REF02 recovered the registered files and qualified each input separately. Use the cylinder for detector stress, the valve for dimensions only and the hose for a new calculation. Preserve the two step radii at each hose joint and convert the valve diameters to radii once.

These are candidate inputs from GitHub. Retrieve the pinned file and compare the SHA-256 of its original bytes before interpretation. The calculations below read numbers directly. The initial audit used no upstream solver. [Batch 16](luthier2-bore-controls.md) regenerated the hose with OpenWInD 0.12.4. Redistribution terms for these data require separate review.

| Source | SHA-256 | Use and limits |
|---|---|---|
| [Hose geometry](https://github.com/drewsday/Simplified_Trumpet_Lab/blob/17bdf78055933df1a04ff564e603d651a76b98af/hose-o-phone.txt) | `2c78b326acea581fa0c8420a59880778ec16a68fc3ac728d5e41b2deb0e3ff58` | Six sections. Preserve the step from radius 0.00425 to 0.00582 at axial coordinate 0.088. Confirm metre convention on import. |
| [OpenWInD notebook](https://github.com/drewsday/Simplified_Trumpet_Lab/blob/17bdf78055933df1a04ff564e603d651a76b98af/Simplified%20Trumpet%20Impedance%20Calculations%20-%20for%20class%20use.ipynb) | `9978cffc755a11271814ae0f0d89834546c15c00e27382ec1acdcfce0aa9b426` | Reports a default of 25 °C. No exact solver version established. Inspect the write and read cells separately. |
| [Calculated response](https://github.com/drewsday/Simplified_Trumpet_Lab/blob/17bdf78055933df1a04ff564e603d651a76b98af/hose-o-phone-calculated-impedance.csv) | `e285cd38066639be8ac201716eff479cfc9219512902764e3f303d8862999798` | 1,980 whitespace-separated rows, 20 through 1,999 Hz. Simulated. Column ambiguity below precludes calibration. |
| [Ablitzer cylinder example](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/data/cylinder_holes_01.dat) | `3425f6027e94d5ba47fb9f48713d79cd365be299260061bcbfd1b6a5225656b9` | 5,981 Cartesian response rows with frequency 20 through 6,000 in steps of one. REF02 confirmed the Cartesian layout only. No calibrated units or physical provenance assumed. Useful for rejecting naive peak counters. |
| [Valve description](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/sample/trumpet_valve.xmen) | `895e2c9665e7d146c5b5fc176131d73b497ed1f2428b4bb83b71e5ab597e1cdd` | Example with 11.5 mm bore diameter and 300 mm branch. REF02 found no verified reconnection rule. Keep it out of valve comparisons. |

**Column audit.** The teaching notebook names the columns frequency, impedance and phase. The inspected OpenWInD 0.12.4 writer in `openwind/impedance_computation.py` describes frequency, real and imaginary components. Even the requested delimiter differs from the stored file. For columns f, b, c, count only interior values strictly above both neighbors without smoothing. The first eight maxima of |b| are 59, 180, 299, 415, 520, 607, 686 and 767 Hz. With √(b²+c²) they are 59, 180, 299, 414, 520, 608, 688 and 771 Hz. Matching the first three peaks would miss this ambiguity. [REF01](luthier2-bore-controls.md) verified normalized Cartesian output against a fresh 0.12.4 solve to 1.13e−7 relative error. It leaves the archived table uncalibrated. The same Cartesian magnitude rule on Ablitzer’s example yields 541 local maxima. These counts measure the behavior of the detector, not the number of physical resonances.

### Brass literature to verify

**Batch 31.** [REF03](luthier2-wind-literature.md) checks load and bore conventions. Valve travel remains unresolved.

**Batch 30.** [REF03](luthier2-brass-primary.md) checks the primary equations and records gaps in valve geometry and loss data.

**[Batch 16](luthier2-brass-evidence.md).** REF03 remains open. The workspace proxy returned HTTP 403 for the primary literature. The local propagation and load checks cannot verify the assumptions or limits of the primary studies below.

* [SlideGuide’s bibliography](https://github.com/dwiddows/slideguide/blob/9bed57cab850e547f79215e1fd3a8e15780355b0/README.md#L133-L142) points to [Benade on trumpet acoustics](https://ccrma.stanford.edu/marl/Benade/documents/Benade-Trumpet-1973.pdf) for flare shape and [Braden on bore optimisation](https://www.acoustics.ed.ac.uk/wp-content/uploads/Theses/Braden_Alistair__PhDThesis_UniversityOfEdinburgh_2006.pdf) for fitted profiles. Check the coordinate origin and whether each dimension is a radius or diameter.
* [Chimera Brass](https://github.com/Alchemist-Aloha/Chimera-Brass/blob/bae38435424bce955c88c377db1a4185c93597cd/README.md#L227-L233) cites [Silva et al.](https://doi.org/10.1016/j.jsv.2008.11.008) on cylindrical radiation. Check the [erratum](https://doi.org/10.1016/j.jsv.2014.10.001) under [REF11](luthier2-bar-bending.md) and establish the simple pipe limit before applying a bell correction.
* [Virtual Trumpet’s reading list](https://github.com/t012093/virtual-trumpet/blob/8695404f51371b31fe4d9337cf2ccfd7ab9ecb81/11_references_and_open_questions.md#L3-L28) connects [Berjamin et al.](https://arxiv.org/abs/1511.04247) to nonlinear transport and viscothermal losses, [Harrison, Bilbao and Perry](https://www.dafx.de/paper-archive/2015/DAFx-15_submission_55.pdf) to valves and [embouchure interaction](https://vbn.aau.dk/ws/files/335384955/SMCCIM_2020_paper_63.pdf) to the player boundary. Test each against a separate control.
* [Ablitzer’s identification method](https://doi.org/10.1051/aacus/2021046) accompanies [PeakPickingTools](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/README.md#L49-L51). Verify the fitted range and residual model before treating fitted poles as observations.

### Woodwind geometry, controls and reed references

These are reproducible source inputs and paper leads. No measured pressure series was acquired. Recover each file from the pinned revision and verify SHA-256 on the original bytes before conversion. Reuse rights remain unconfirmed.

| Input | SHA-256 | Interpretation and checks |
| --- | --- | --- |
| [ACMT stepped tube](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/geometries/sevenCylinders.m#L1-L9) | `45f53c012a8dd0c1d5d8f3edd4b7c4cb74f9e2a4e70401f23e58f7257bd94771` | The comment says six cylinders. The array contains seven 100 mm sections with radii scaled to metres. Preserve duplicate axial positions at abrupt radius changes. For actual side holes follow the [solver schema](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m#L33-L41), where protrusion precedes state. |
| [Clarinet dimensions](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_parameters/get_clarinet_geometry.m#L5-L110) | `8f6b5977a432a8bb90b4bda2505bd70a586036318277f362a46cee16362adf81` | Rows alternate by type between bore segments and side holes. Convert millimetres once. Accumulate lengths only for bore rows. Verify the meaning of hole width before treating it as chimney height. |
| [Clarinet fingerings](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_parameters/get_clarinet_configurations.m#L5-L57) | `b1cf75f27c66abf4126919e32f2d9a403f6e0529d4893c23d6952a4cc457b7ff` | Match 24 positions to the geometry. The exporter maps X to closed and O to open. Written E3 has a D♯3 comment and maps to 146.8 Hz (D3) in the frequency array. Keep the label and assigned frequency separate from measured pitch. |
| [Sheng parameters](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/sheng_constants.m#L9-L38) | `c2d7a00dd53ec4dcdeab5fbe9745fdebd29ac5bb0fea55fccbfe707ad974a6c3` | 20 °C, 48 kHz, 470 Hz reed, 353 Hz target pipe peak. Chen attributes reed parameters to Hikichi et al. and marks finger hole, slot dimensions and upper extension as assumptions. See [paper citations](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/README.md#L75-L78). |
| [Tamburlin report](https://github.com/fedetamburlin/Dynamical-System-Clarinet/blob/2f3501b1d0d1080cf18d94e6a4fa381641d4d6d7/Tamburlin%20Federico_DS_project.pdf) | `99f8bb16729a971a403204cbbe7e0422fa7a81edccf9b69da84500cfe38e0275` | Printed pp. 10 and 13 give a one-mode reduction and phase portrait setup. Use dimensionless stability checks. The plots cannot establish a calibrated real-world mouth pressure threshold. |

**[REF04](luthier2-hole-network.md) and [REF05](luthier2-reed-motion.md).** Batch 17 checked all five file pins and separated geometry and solver settings from measured quantities. The report’s numerical listing and analytical expansion disagree on the incremental flow coefficient.

**Version sensitivity.** Chen's [dependency note](https://github.com/zuyuchen/acmt-sheng/blob/f4885093cca8c24914446ea7688aca0808565cc2/README.md#L55-L61) describes an argument-order mismatch. In [ACMT 2a12c94](https://github.com/garyscavone/acmt/tree/2a12c94ebde6e71737bea5469ec938abe68b187d) the [call site](https://github.com/garyscavone/acmt/blob/2a12c94ebde6e71737bea5469ec938abe68b187d/tmm.m#L150) area occupies the [pressure argument](https://github.com/garyscavone/acmt/blob/2a12c94ebde6e71737bea5469ec938abe68b187d/sectionLosses.m#L1). The [reviewed revision](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmm.m#L150) supplies an empty pressure argument before area, consistent with its [signature](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/sectionLosses.m#L1). Record which version produced each reference curve. The reported percentage difference belongs to the earlier comparison.

**Paper leads.** ACMT cites [Lefebvre, Scavone and Kergomard on external interactions](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m#L46-L54). ClarinetModelling points to [Pámies-Vilá's articulation thesis](https://www.researchgate.net/publication/349216745_Expressive_performance_on_single-reed_woodwind_instruments_an_experimental_characterisation_of_articulatory_actions), [Chatziioannou et al. on artificial blowing](https://www.researchgate.net/publication/334513705_Investigating_Clarinet_Articulation_Using_a_Physical_Model_and_an_Artificial_Blowing_Machine) and [Schumacher on clarinet oscillation](https://www.ingentaconnect.com/contentone/dav/aaua/1981/00000048/00000002/art00003). These links come from the [project bibliography](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/README.md#L5-L20). Check instrument geometry, test pressures, tongue timing and measurement availability in the primary papers before using them as numerical targets.

### Flute references

**Batch 31.** [REF06](luthier2-wind-literature.md) checks the propagation clock against Smith and identifies a separate WhistleSim jet delay.

[REF06 and XA23](luthier2-turbulence.md) separate bibliographic uncertainty from the measured jet prefix.

[Brochec’s bibliography](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/README.md#L19-L25) connects Julius O. Smith’s *Physical Modeling Using Digital Waveguides* (1992) with Välimäki and colleagues’ *A Real-Time DSP Implementation of a Flute Model* (1992) and Välimäki, Karjalainen and Laakso’s *Modeling of Woodwind Bores with Finger Holes* (1993). Use the last paper to check how a side branch returns pressure. The linked notebook’s two pass-through functions cannot establish that behavior. These are secondary citations pending primary review.

[Flute_DigitalWaveguide’s README](https://github.com/mariusono/Flute_DigitalWaveguide/blob/5818e83915a22215bbff7f0884866c8efc2317a9/README.md#L1-L2) credits a [Csound modeling chapter](https://www.eumus.edu.uy/eme/ensenanza/electivas/csound/materiales/book_chapters/19mathmodels/19math_models.htm). [ts-flute’s whistle](https://github.com/geon/ts-flute/blob/a3358fc5ed93980121ff45d34cca152da4c5a831/src/ChamberlinOscillator.ts#L1-L11) cites [EarLevel’s digital state-variable filter note](https://www.earlevel.com/main/2003/03/02/the-digital-state-variable-filter/). Follow these leads to check delay compensation and oscillator tuning separately before attributing a pitch shift to jet dynamics. Neither citation supplies a measured flute response.

### Double reed references

**Batch 31.** [REF07 and WIND06](luthier2-probe-loads.md) qualify synthetic pressure ratios only. Real probe measurements remain missing.

**Batch 30.** [REF07](luthier2-double-probes.md) records the remaining calibration, loss and regime evidence needed to qualify the probes.

[REF07](luthier2-reference-qualification.md) separates reported registers and missing calibration evidence.

**Double-reed pressure and flow.** [Oscilla's source notes](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/physical/doublereed.ts#L12) cite Vergez, Almeida, Caussé and Rodet on aerodynamic losses between reed and bore (*Acta Acustica united with Acustica* 89, 2003) and Almeida, Vergez and Caussé, *Quasistatic nonlinear characteristics of double-reed instruments* (JASA 121, 2007). The latter citation is flagged for verification upstream. [UNSW's double-reed acoustics page](https://newt.phys.unsw.edu.au/jw/double-reed-acoustics.html) comes from [Oscilla's bibliography](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/docs/research/winds.md#L18). These are secondary leads. Verify the originals before assigning a coefficient. For oboe and bassoon separately, seek opening area in m² and flow in m³/s against pressure difference in Pa, with pressure taps identified on both sides of the staple or bocal. Keep opening and closing sweeps separate to detect hysteresis. A static curve alone cannot identify a reed resonance.

**Narrow-bore measurement.** Dustin Eddy's [DAGA 2016 poster](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/Eddy2016_poster.pdf) on an acoustic impedance probe for oboes and bassoons describes four microphones and four calibrations. The inspected poster uses a closed tube of diameter 4 mm and length 1 m for validation and shows oboe measurements for the longest and shortest air columns. Its [bibliography](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/README.md#L7) leads to [Dickens, Smith and Wolfe on calibration loads and error distribution](https://doi.org/10.1121/1.2434764) and the [DAGA proceedings paper](https://pub.dega-akustik.de/DAGA_2016/data/articles/000484.pdf). The plots are measurement leads. Recover raw complex data, pressure reference plane, adapter geometry, temperature, uncertainty and reuse rights before adopting a baseline.

**Bassoon register control.** [Yvhann's data description](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/README.md#L122) identifies four Oscar Adler bassoon observations, F2 and G2 in ordinary and overblown playing. [The analysis](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/audio_analysis.py#L68) takes the median voiced pYIN frequency in the central 30–70% of each event. Report each ratio and its deviation from an octave in cents. The FFT displays the spectrum separately. The playing pressure, exact fingerings and probe impedance are unknown. No recordings were retrieved or evaluated. Confirm rights and freeze file hashes before use.

### R01 internal calibration

[REF13](luthier2-archive.md) verified the private archive and reconstructed the four development sources. Preserve the piano model table fingerprint separately.

Prior direct probes used one development example per instrument. The original private archive is `Luthier2-private-R01.zip`. Its SHA-256 is `232ae98c533e2b2855163d7e6c7b97d50555a36ce744d6142278ff9b4ae567b7`. The numerical record below survives without that archive. The audio and fitted filters are private and are not recoverable from hashes. No distribution rights for the outputs are assumed. No FrankenSim capture exists here.

All inputs used the first 48,000 frames at 48 kHz, left channel for stereo. Preparation used polyphase resampling to 24 kHz, independent peak normalization to 0.75 and mono PCM16 quantization. Compare one second without alignment or noise correction. The metric was Luthier normalized spectral shape error in percent. Each observation filter had at most 2,049 taps and ±24 dB correction. The three native cases required at least 15% relative error reduction each. The empty groove required at most 25% absolute error. All met those limits **on the calibration cases only**. This leaves held-out performance, level, contact law and room matching unresolved.

| Project and controls at the revision above | Native error | Fitted error |
|---|---:|---:|
| Resonant Grand piano, key 60, velocity 76/127, room and stretch off | 35.0484% | 8.2648% |
| Pajupilli classical guitar, open A2, depth 1 mm, 130 mm from saddle, 1 rad, nail 0.3, native velocity 0.6 | 35.6562% | 6.8146% |
| PMS cello, MIDI 50, velocity 0.82, one player, no vibrato or ambience | 38.4154% | 9.4207% |
| DustyTable unmodulated groove, 40 particles per metre | Unavailable | 4.2270% |

Source identity for future matching follows. PMS supplied stereo WAV with release. The other probes supplied mono little-endian float32. The original run used GCC 14.2, Rust 1.85.1, Python 3.12.14, NumPy 2.5.5, SciPy 1.18.1 and pyiv 1.1.1. If originals are unavailable, treat any regenerated sample with a different hash as a new reference. Record it separately before comparing.

| Case | Original SHA-256 | Prepared WAV SHA-256 |
|---|---|---|
| piano | `1f834fc4cacc3b5b7ebfcfa2de909bf17cd562c65e4075ddfcd6e553958147cf` | `a79b8778b2f9ba1a48dece6f3434e3c3a6f087ef037dd8e5ba6bf40ba4ae9f78` |
| pluck | `03c0a96e3a1eea30c5a771cd56d47c8c01b179adbb83a92a9be0bfbebc3b7be7` | `dbf010a4dacac7924b60832a0311fb05fbf183a38676972c16f6c07120aa94d9` |
| bow | `ea0a2c6502b2031194de5e5c6630477ff1d355953ea6ae195a2eddd6b2d49ac2` | `3c6c0d96740e6e352088e74fbcfc181a8d3f43e02a4088963ba0e72cbe735122` |
| surface | `721889cf82c8fb113ec47a13a74716d709e0ea9d8e56f8cc6db36e092410350c` | `d8964015a08533a713340d464c58624c9f6c3886dc3f2b13d34b7eccbd9486c8` |

The archive records baseline identifier `e45f2f1942445ad173600e0fb8b0324e2704784abe2f5fb8789caf09a7abdd6d` and protocol identifier `aee956d20e08b4ad6cf13ef642358b55781daaca2d7abb037ae9668ee1ac58da`. Keep the [measurement implementation](../../src/submediant/luthier_comparison.py) and observation filter separate from the mechanical model.

### Existing Submediant studies

[REF12 requalification](luthier2-legacy-evidence.md) reproduced the archived cello scores, checked paired drum channels, corrected the violin source locator and traced reused bar partitions.

* [Cello reference fit](cello-reference-fit.json) records a CC0 source, hash, 2,048-frame analysis, distinct training and holdout intervals and seeds. Held-out mean absolute harmonic error fell from 7.007 to 6.754 dB. This supports a spectral comparison only.
* [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc) supplies the historical [per-file manifest](drum-synthesis-study/reference-files.json) for the [percussion study](drum-synthesis-study/README.md). It distinguishes hit positions, velocity layers and repeats. A single fitted kit response loses that variation. Check terms and use held-out repetitions for any new fit.
* [Violin dimensions](../../examples/instruments/violin-dimension-references.json) and [errata](../../examples/instruments/violin-dimension-reference-errata.json) constrain geometry in millimetres. A projected plate dimension and an over-arch measurement are different observables. Neither establishes timbre.
* [Marimba transfer](marimba-transfer-v1.protocol.json), [validation](marimba-validation-v1.protocol.json) and [xylophone mallet v1](xylophone-mallet-transfer-v1.protocol.json) and [v2](xylophone-mallet-transfer-v2.protocol.json) retain trial controls and holdout policies. Keep their original partitions when reusing results.

### Wind data and software leads

**Batch 31.** [REF08](luthier2-wind-literature.md) compares PrintBone with the Openhorn transcription. [REF11](luthier2-wind-literature.md) records bar and voice implementation leads and missing primary evidence.

**Batch 30.** [REF08](luthier2-brass-primary.md) traces the workbook and geometry references through Openhorn.

**[Batch 16](luthier2-brass-evidence.md).** REF08 remains open. Neither dataset has a verified reference plane, calibrated values and reuse terms for our comparison.

The [PMS dataset list](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/CHIMERAX_DEEP_LEADS_WOODWINDS_BRASS.md#L26-L30) names [UNSW](https://www.music.unsw.edu.au/) for impedance by fingering and [Edinburgh](https://www.acoustics.ed.ac.uk/) for bore profiles and brassiness. Leads only. Acquire calibrated units, version, fingering metadata, rights and checksums before treating either as a comparator.

The [OpenWInD origin](https://gitlab.inria.fr/openwind/openwind) was inaccessible here. The inspected PyPI wheel was `openwind-0.12.4-py3-none-any.whl`, SHA-256 `a0df790803527eec7664a984f253e949bda7bfe1eab4a04257717cdeca59fe9a`. In `openwind/frequential/frequential_solver.py` see lines 998, 1398 and 1443 for multi-note impedance, resonance and antiresonance extraction. Compare the opening factors in `openwind/technical/fingering_chart.py` before assuming identical hole states across solvers.

## Reading beyond repositories

[REF09](luthier2-piano-evidence.md) cross-checked the five piano citations. Primary findings and reuse conditions remain open under [REF19](luthier2-reference-qualification.md).

[Resonant Grand’s bibliography](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/docs/en/physics.md#L104-L108) suggests a useful order for isolating piano errors. Check [scale dimensions](https://inria.hal.science/hal-00688679) and [wound wire rigidity](https://past.isma-isaac.be/downloads/isma2016/papers/isma2016_0229.pdf) before attributing extra peaks to [longitudinal motion](https://doi.org/10.1121/1.1868212). Separate [felt hysteresis](https://doi.org/10.1121/1.411912) from [soundboard and air coupling](https://doi.org/10.1121/1.4809649). These are paper leads from the bibliography, pending independent review.

[DustyTable’s design notes](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/README.en.md#L63-L75) suggest a transferable control for wear. Mark a defect at a surface coordinate and move past it at two speeds. A repeatable scratch returns at the same location. Independent debris should preserve mean event count per distance. A fixed event rate per second fails that test. Apply this distinction to bow hair, key travel or a sliding finger before adding randomized noise.

The [air bibliography](luthier2-review-air.md#following-the-references) also links radiation impedance, free-reed flow and vocal resonance studies. The [string bibliography](luthier2-review-strings.md#following-the-references-one-level-further) flags conflicting pagination for Mansour and colleagues. [Bar references](luthier2-review-struck.md#following-the-references) include an abstract and a secondary citation. Leave quantitative targets open until the primary evidence is checked.
