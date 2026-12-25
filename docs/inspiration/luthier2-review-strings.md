# Luthier2 review of plucked and bowed strings

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Recommendation.** Start with the plucking hand. The same pitch on two strings can have different brightness because the pick is a fixed distance from the saddle. Even on one string the next attack depends on when the finger lands on the vibrating string. Both effects are testable before introducing a new resonator. In parallel, make the first bowed target a single string moving under its own contact force. A more detailed friction law has limited value while the pitched source follows a prescribed trajectory.

This is a source review at Submediant `30d8696`. The proposed tests below have no experimental verdicts yet. See the [experiment record](luthier2-experiments.md) for the scope of earlier results. Struck keyboards need their own hammer, unison and damper tests.

## Which string actually plays?

| Entry point | What reaches that path | Limit on comparisons |
|---|---|---|
| [Legacy guitar and four-string bass recipes](../../src/submediant/equipment_model.py#L211) | [StringGenerators, slide, lift and PickupTone](../../src/submediant/equipment_dsp.py#L173) combine prescribed oscillator ratios, envelopes, transients and filtering. | A change to the dimensional guitar compiler can leave these instruments untouched. Capture the factory and recipe identity with every baseline. |
| [Open ukulele probe](../../src/submediant/plucked_string_model.py#L171) | A graph impulse selects triangular displacement with zero initial velocity. Observe signed motion on a normalized open string. | The observation point can suppress a harmonic. Comparing it directly to a bridge signal would misdiagnose the excitation. |
| [Playable ukulele](../../src/submediant/ukulele_dsp.py#L27) | Endpoint slope, Gaussian contact width, frequency-dependent decay, fretting, bend phase and release tails feed a [persistent body filter](../../src/submediant/ukulele_dsp.py#L122). | The unknown tension/length factor is absorbed into scale. Body filtering provides no mechanical return. Preserve the reentrant string order. |
| [Physical guitar](../../src/submediant/guitar_candidate.py#L138) | Initial displacement, velocity averaged over a rectangular pickup, electrical filtering. Optional [dimensional courses](../../src/submediant/guitar_scale.py#L12) separate total linear density from load-bearing core, add stiffness and internal losses. The pickup position and width scale with fret in normalized coordinates. | Pluck fraction stays constant. Optional [bridge conductance](../../src/submediant/guitar_scale.py#L73) adds weak local decay. Its squared mode shape loses the sign needed for transmission. |
| [Native Cedar](../../src/submediant/cedar_native.py#L75) | Expressive pitch and handling layers with [sympathetic response](../../src/submediant/sympathetic_resonance.py). An [alternate Cedar factory](../../src/submediant/luthier_cedar.py#L28) can add a shared bridge under narrower gesture constraints. | The [study bridge](../../src/submediant/luthier_strings.py#L94) carries two transverse fundamental coordinates per string through fret changes. An extra impulse drives it separately from the dry magnetic motion. Its return can ring without taking energy from the dry partials. |
| [Batch bass](../../src/submediant/batch_trial_models.py#L65) | A normalized magnetic pluck prior in a separate study. | Neither the legacy bass recipe nor a dimensional four-course instrument follows automatically from this prior. |
| [Bowed playback](../../src/submediant/bowed_dsp.py#L155) | Pitched and contact layers, [stroke constraints](../../src/submediant/bowed_performance.py), [continuity](../../src/submediant/bowed_continuity.py) and optional [pressure response](../../src/submediant/bowed_pressure.py#L73). [Violin, viola and cello scratch models](../../src/submediant/bowed_physics.py#L50) use a prescribed harmonic drive. | The [rosin path](../../src/submediant/luthier_equipment.py#L116) modulates contact noise. The [ribbon study](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_ribbon_trial.py) solves static normal load. Neither closes the tangential force loop that determines pitch onset. |

The [candidate formats](../../src/submediant/instrument_candidate.py#L64) distinguish Cedar, physical guitar and the effective plucked profile. There is no general harp or paired-course instrument in that union. Keep string identity, course membership and sounding pitch separate when extending it. Reentrant tuning, paired strings and enharmonic pedal settings all break pitch-only assignment.

## What to borrow and how to tell the mechanisms apart

### Excitation, rest contact and release

[PMS plucked][pms-pluck] partly removes the reference pluck position and flesh attenuation from measured partial weights, with limits around spectral nulls. Otherwise applying a new hand position would imprint two sets of missing harmonics. Preserve the raw measurement, its reference geometry and a confidence mask. Near a reference node a small recorded coefficient cannot identify a material loss. Hold those bins out of the fit and predict them from a second position.

[PMS release][pms-release] treats touching a ringing string, the pull, release and unloading the body as distinct events. A hand can dissipate stored energy before injecting more. Compare [Pajupilli pick contact][pj-pick], where finite stiffness and a release condition allow the string to influence separation. Start with a prescribed force history and only then introduce deflection-dependent release. Keep the body unloading impulse and nail noise disabled until the string alone passes. The [PMS guitar hand][pms-hand] also suggests a small independent change to fret geometry.

[Pajupilli guitar][pj-guitar] uses changes in string length to update tension. This predicts a decaying sharp attack even with fixed fingers. Test it independently of authored bends. A change in static stiffness shifts the partials even at arbitrarily small amplitude. A geometric increase in tension should diminish approximately with the square of displacement in the small-slope limit. Compare equal frets and equal excitation energy before changing the [pickup gap and field width][pj-field]. The [moving pickup example][pj-return] is especially useful. A pickup mounted to the vibrating top can see a stationary string. Translate both equally as a null test before coupling the body acceleration back into the strings.

### Bridge, pickup and body

The current scalar conductance is a useful limiting case. For one body mode with signed saddle amplitudes `s_i`, the transfer from saddle `i` to `j` is proportional to `s_i × s_j`. Reversing just one port flips the transfer sign while preserving both local decays. Reversing the entire mode leaves everything unchanged. This gives a test a decay-only comparison misses.

Use [PMS two-axis motion][pms-bridge] to separate slowly beating transverse components from an additional string. Excite perpendicular to the board, then rotate the force while holding total work fixed. Record each polarization, bridge velocity and pickup independently. A second decay slope at the pickup may reflect cancellation. Check stored energy before fitting new damping. A coupled board must replace any corresponding scalar loss term to avoid charging twice for the same dissipation. Keep room, microphone, electrical response and normalized ukulele body gain outside that balance.

[PMS bass][pms-bass] gives useful contrasts on a shared course. A magnetic pickup observes velocity through an aperture. An upright body receives endpoint force. A touching finger can suppress all but the harmonics with nodes at the touch point. A fret, fretless board or slap instead imposes a one-sided limit. The latter needs a clearance profile, a moving stop and a force history. A sample of fret noise cannot predict the transition from free decay to intermittent collision. Use a stopped string with a movable obstacle first, then add fretless slides and the short segment behind the stop.

### Bow motion and load sharing

[PMS bow][pms-bow] distinguishes motion returning from the bridge and nut, torsion at the string surface and a nonlinear contact decision. The [finite contact region][pms-width] averages across taps before a common solve. [Pajupilli hair bands][pj-hair] instead allow neighboring bands to shear. Band stiffness scales with physical width. Doubling the number of bands at fixed width should refine the solution while leaving total compliance nearly constant. [Stick bending and rebound][pj-stick] add another timescale.

There are two spatial questions. RB01 distributes normal force **across strings**. Hair bands can stick and slip at different points **along one string**. Keep the former fixed when testing the latter. A four-support static case does not expand the current performance contract for adjacent double stops. For a crossing, retain the state of the departing string, transfer normal load, and report the lift time on both strings.

Only after the returning velocity drives the pitched source should we compare [PMS thermal memory][pms-thermal] against the existing surface state. Several cooling rates can approximate diffusion over a limited time range. Match initial temperature and first-stroke work, vary the gap logarithmically, then measure force at renewed slip and onset latency. Add torsional surface speed separately. Finally sweep the cello bridge resonance near the [PMS mobility example][pms-wolf] and check whether alternating bursts follow the shifted resonance. Its frequency and Q are instrument-specific hypotheses.

### Harp and paired courses

[PMS harp][pms-pedal] and [Pajupilli pedals][pj-pedal] suggest keeping a string's natural identity through a retune. The latter visits every seventh physical string and checks which have discs. Its [optional graze][pj-disc] depends on deflection and the transition. Advance an existing oscillator through the change, log work due to retuning, and separately test whether a disc can touch. A pedal moving a family of strings differs from a local koto bend or selective hand damping.

[PMS world strings][pms-world] offers useful contrasts. Twelve-string bass courses pair octaves while treble and mandolin courses can pair near unisons. Vary release offset separately from detuning. For oud, split fretless pitch control from the plectrum transient. For koto and guzheng, move the bridge or press the afterlength independently of the observed speaking segment. For banjo, compare a membrane load with the same uncoupled string. For sitar, mute the sympathetic bank before testing bridge grazing, then restore receivers one at a time. [PMS loop tuning][pms-loop] includes filter phase and gain. Separate asymmetric in-loop loss from an output buzz layer. A limiter by itself establishes no energy bound.

## Following the references one level further

[Pajupilli explicitly credits STK][pj-stk]. The [PMS research index][research] names all four implementations below. These links point to the code inspected, independently of the descriptions in that index.

| Project | Useful independent control |
|---|---|
| Perry Cook and Gary Scavone's Synthesis ToolKit | [Bowed][stk-bow] computes relative bow velocity from two returning segments. Vibrato varies the neck delay. Use it as a small feedback comparator. [Twang][stk-twang] compensates loop phase, [StifKarp][stk-stiff] adds dispersive allpasses and a pickup comb, and [Mandolin][stk-mand] separates detuned strings from commuted body response. |
| Edinburgh Acoustics and Audio Group's NESS | [BowedString][ness-bow] resolves nonlinear contact on a spatial grid. Check which polarization reaches the exported trace. [GuitarString geometry][ness-guitar] and its [iterative solve][ness-solve] give a high-cost cross-check for moving fingers, frets and backboard contact. Record failed iterations even if a waveform exists. |
| GRAME Faust libraries | The [guitar body ports][faust-bridge] use pass-through placeholders. Inspect [nylon loop phase][faust-phase] and [split bow lengths][faust-bow]. Useful tests include a matched termination and a moving bow point at constant total delay. Account separately for each filter's phase before attributing pitch error to stiffness. |
| Silvin Willemsen's BowedStringJUCE | [Scalar nonlinear contact iteration][silvin] isolates convergence from body and orchestration. Compare residual, branch choice and iteration cap against an independent bracketed solve on intervals with a unique root. |

For literature follow-up, the [PMS bibliography][research] points to Smith and Woodhouse on rosin, Pitteroff and Woodhouse on bow width, and Mansour, Woodhouse and Scavone on bowed strings. The [second PMS research note][deep] adds viscoelastic fingertip motion and leakage beyond the stop. Test identical vibrato trajectories with a rigid and a compliant stop, measuring upper-partial decay and energy behind the finger. Treat these as leads. The two notes disagree on the Mansour page range. Verify the original papers and measurement rights before using numerical targets. Credit the project and source revision per intervention. The comparisons here import no code, presets or recordings.

## Ranked experiments

Use [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments) for **each** step. Build the measurement in Luthier first. Freeze the unmodified path, controls, units, sample rate, event and source hashes, measurement windows and rejection thresholds before writing the candidate. A qualified external reference can stand alone for agreement. Improvement requires measuring the original path against the same target. Report paired results including failures and distinguish numerical agreement from perceptual benefit.

The following are proposed gates for controlled fixtures. Freeze each independently and split extensions into later trials.

| Rank | Hypothesis and comparator | Measurement and decision |
|---|---|---|
| 1 | A saddle-fixed hand predicts the moving pluck nulls missed by the current fractional pluck. Use all six G01 strings at frets 0, 5, 12 and 24 with open fraction 1/10. | Integrate the triangle independently on the actual speaking length before pickup weighting. At fret 12 harmonic 5 should vanish. Require open parity, worst absolute normalized coefficient error below 1e-8 on the first eight in-band modes, and at least 90% less total fretted error. Include a constant-fraction hand as a separate valid control. |
| 2 | Landing before release attenuates old motion selectively. Compare independent note tails with a localized passive damper and then a finite pull. | Use a single ringing mode with the finger at a node or antinode. Freeze an exact damped oscillator reference for four landing phases. Require final energy within 1% of reference, unchanged node energy relative to free decay within 1e-8 of initial energy, and no added energy during stationary contact. In a separate pick trial measure separation time and work against a refined timestep. |
| 3 | Coupling actual partials to a signed bridge predicts cross-string motion and loading together. Compare G02 alone and the separate study return against a small independent mass, spring and damper system. | Drive one port, observe both, swap ports, invert one mode ordinate and mute a receiver. Require complex mobility error below 1% of peak over a frozen resonance grid, reciprocity within 1e-6 of peak and no net energy gain after release. Check the weak-load limit against G02. |
| 4 | Returned string velocity determines bow onset and loss of stable motion. Compare the prescribed bowed source and one closed contact against an independently refined single-string solve. | Freeze a force × speed × bow-position grid. Label no onset, one slip per period and multiple slips from motion over cycles 10–30. Require at least 90% agreement on cases stable under reference refinement, report excluded cells and require zero drive at lift. Missing internal slip traces stay unavailable. Use common bridge traces for comparisons with the old source. |
| 5 | Bass board contact appears above a clearance threshold and changes decay. Compare a free string with a stationary one-sided obstacle. | Sweep initial displacement through the known gap. Require free-motion parity below contact, first collision within one frame of the analytic free crossing above contact and zero tensile force. Repeat with a moving stop before adding slap or fretless presets. |
| 6 | Finite hair shear alters edge slip even at constant total load. Hold RB01 geometry, width, normal force and total stiffness fixed. | Compare one contact with 4, 8 and 16 bands. Require force conservation within 1e-8 N and less than 2% change in RMS tangential force from 8 to 16 bands. Report the edge-slip lag against the common-solve control. An unresolved lag gives no evidence for the added complexity. |
| 7 | An independently tuned pair predicts beating without a chorus effect. Then test a harp disc change on already ringing strings. | With uncoupled equal gains and 2 Hz detuning, require envelope minima spaced 0.5 s within 1% and no beating in the unison control. For the separate pedal trial require all eligible strings within one cent of target after settling, unchanged ineligible strings with coupling off and no phase reset. |

Use immutable Submediant course, contact and observation descriptions. Inject the geometry, contact solver, bridge and observer through the owning Config and factory hooks, following [PressureBowedConfig](../../src/submediant/bowed_pressure.py#L153) and [BridgeCedarFactory](../../src/submediant/luthier_cedar.py#L57). Allocate dynamic state per instrument and physical string. Keep it through block boundaries and reset it between comparisons. Require unchanged default output, deterministic block partitioning, bounded work and a candidate export/reload check before promoting an opt-in model to playback.

[pms-pluck]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L748-L813
[pms-release]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L978-L1155
[pms-hand]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L1666-L1799
[pms-bridge]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L650-L700
[pms-bass]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bass.rs#L1-L20
[pms-bow]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L1-L32
[pms-width]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2599-L2640
[pms-thermal]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L461-L478
[pms-wolf]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L114-L125
[pms-pedal]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L1614-L1630
[pms-world]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_plucked.rs#L1-L31
[pms-loop]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_plucked.rs#L525-L614
[pj-pick]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1096-L1127
[pj-guitar]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L722-L747
[pj-field]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L525-L558
[pj-return]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407-L1466
[pj-hair]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bass.cc#L927-L947
[pj-stick]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bass.cc#L2301-L2426
[pj-pedal]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/harp.cc#L313-L346
[pj-disc]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/harp.cc#L469-L480
[pj-stk]: https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/modalinst.h#L104-L107
[research]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L395-L407
[deep]: https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/CHIMERAX_DEEP_LEADS_STRINGS_BODY_SPACE.md#L34-L55
[stk-bow]: https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/include/Bowed.h#L104-L123
[stk-twang]: https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Twang.cpp#L70
[stk-stiff]: https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/StifKarp.cpp#L74
[stk-mand]: https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Mandolin.cpp#L86
[ness-bow]: https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/BowedString.cpp#L497-L660
[ness-guitar]: https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/GuitarString.cpp#L240
[ness-solve]: https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/GuitarString.cpp#L1030-L1328
[faust-bridge]: https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/physmodels.lib#L1526
[faust-phase]: https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/physmodels.lib#L1664
[faust-bow]: https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/physmodels.lib#L2130
[silvin]: https://github.com/SilvinWillemsen/BowedStringJUCE/blob/e1d701beb5ab28b3d2deff09c33aba863563292c/Source/ViolinString.cpp#L95-L145
