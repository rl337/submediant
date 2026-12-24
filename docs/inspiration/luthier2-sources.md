# Luthier2 project and reference register

Start here after a workspace change. The [family review](luthier2-review.md) ranks experiments. This register records the evidence behind them at Submediant [30d8696](https://github.com/rl337/submediant/tree/30d869624ca1e484594899a261093285f651d492). It covers five original projects and 23 additional projects, followed by [reference data](#reference-data) and [literature](#reading-beyond-repositories).

**How to update this record.** When a study uncovers a project, add a block under its name with a description, repository revision, source location, referring citation, finding and evidence status. For each gap describe the difference on the affected Submediant path, why it matters and how to test it. Link the resulting experiment and verdict back here. Keep earlier revisions and failed results when the finding changes. For a dataset add origin, version, rights, units, controls, preparation, hashes, storage or recovery instructions and limitations. Commit and push the update to `exploration/luthier2` with that study so it survives the session.

**Evidence key.** “Source” means the linked implementation was inspected. “Lead” means the item still needs confirmation. “R01” refers to a prior single-example calibration. Gaps identify capabilities or comparisons missing from a particular path. Only a paired experiment can establish improvement. License notes are starting points for review. Consult the pinned source before reuse.

Jump to the [original projects](#original-projects), [strings and keyboards](#string-keyboard-and-contact-models), [bores](#bores-and-controls), [modes and estimation](#mode-shapes-estimation-and-propagation), [plate and circuit references](#second-round-from-jaxdiffmodal-and-chowdsp_wdf) or [additional air and electronic sources](#additional-air-and-electronic-sources).

## Original projects

The [inspiration note](luthier2-physical-modeling-families.md) identified these five. The [experiment history](luthier2-experiments.md#what-the-five-implementations-actually-do) contains the detailed mechanisms. See also the family studies of [strings](luthier2-review-strings.md), [struck instruments](luthier2-review-struck.md) and [air and electronics](luthier2-review-air.md).

### FrankenSim

[Repository](https://github.com/Dicklesworthstone/frankensim/tree/f6740452b0c1927cbb09e7e4bc737a95286c3ca8) · [Existing concept note](luthier2-experiments.md#frankensim)

Component-based simulation by Jeffrey Emanuel. The existing summary describes unplayed strings participating at shared supports. Restricted rider at this revision. Concept only, no source, execution or sample used here.

**Submediant gaps**

* Our shared network can carry passive coordinates. Guitar playback can still excite the dry source and the sympathetic layer separately. Changing a silent string’s damping should also change the driven string when a physical load joins them.
* A recipe name alone does not identify attachment direction, contact material and support history for a particular trial.

**Next check.** Attach a passive receiver in our own network. Alter only its damping, log the port definitions and repeat disconnected. Never label this an upstream capture.

### Resonant Grand

[Repository](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d) · [Source](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L183)

A physical piano by cyrcule / Nefoxya. Two nearby bridge pins exchange impulses before a batched board update. Compact pin sampling and reduction of board modes control different costs. MIT notice. R01 piano.

**Submediant gaps**

* Our piano can model a hammer and board response separately. A receiver’s velocity does not automatically return to a second hammer impact. Preserve wire state across strikes and couple unisons through signed bridge ports.
* B01 and P01 test specific reductions. A reduced board can pass a global error target while missing a weak high-register resonance. Test pin density separately from retained modes.
* A wire scale alone cannot account for amplitude-dependent longitudinal motion, wound-wire stiffness uncertainty or fractional pedal loading at individual damper locations.

**Next check.** Use [struck trials 1, 4 and 5](luthier2-review-struck.md#ranked-experiments). Compare impulse, receiver work and local decay before fitting the radiated spectrum.

### PMS

[Repository](https://github.com/xirtus/pms/tree/e788369a3627d0229de073af0173968975e3efc7) · [Source](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L625)

A Rust instrument collection by xirtus. It separates wear domains and uses returning string motion, thermal memory and surface motion in bow contact. MIT or Apache 2.0 declaration. R01 bow.

**Submediant gaps**

* S02 changes slip under prescribed motion. The pitched cello still needs feedback from the nut, bridge and torsion before a thermal model can explain self-sustained onset.
* W01 refuted a universal output fade. Changing tuning, loss, excitation, noise and structural state independently during an ongoing contact remains open.
* A fresh triangular pluck loses the touch and unloading of a ringing string. Fixed spectral weights can also imprint an old pluck position. Bass harmonics, pedal harp, paired courses and movable bridges need persistent string identity.
* Our kit hits lack an interacting wire bed and two contacting hat rims. A mallet pulse with a fixed shape cannot distinguish a change in contact duration from a change in the bar.
* We lack native jet transit, bore-specific reed reflection, returning valve paths, free-reed clearance, wind-driven drones and a nasal junction. Output-level breath wander and a pressure change inside a feedback loop need different controls.

**Next check.** Begin with [strings 2 and 4](luthier2-review-strings.md#ranked-experiments). For wear repeat W01 across switch phases with an absolute error limit. For valves measure incident and returned power.

### Pajupilli

[Repository](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) · [Source](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407)

A multi-family synthesizer by jyrkialakuijala. The guitar returns directional bridge motion to two string polarizations. Its room path treats early reflections separately. Apache 2.0 notice. R01 pluck.

**Submediant gaps**

* G01 fixes pickup geometry but keeps a fractional hand. G02 retains local loss without signed cross transfer. Missing effects include compliant pick release, dynamic tension, pickup gap and polarization-dependent loading.
* RB01 distributes normal force between strings. It cannot determine local stick and slip along the bow hair. Pedal retuning also needs existing displacement and velocity to survive a disc change.
* The native struck paths need separate tests of mallet restrikes, off-centre torsion, resonator loading, reed and tine pickups, pedal transitions and longitudinal motion.
* There is no equivalent construction path for side holes, pad clearance, lip swept flow, upstream tract, through-plate tongue flow, shared organ chest or singer cycle variation. Each needs a distinct control.
* A01 checks onset grouping. It leaves the source’s moving radiation pattern and directional cancellation untested.

**Next check.** Start with [the stationary hand](luthier2-review.md#first-experiment-in-detail). Compare pressure and flow without a player for [air trial 1](luthier2-review-air.md#ranked-experiments).

### DustyTable

[Repository](https://github.com/aike/DustyTable/tree/95db756f1563b50ee120641cd7686458130ffbd2) · [Source](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L69)

A turntable mechanics model by aike. Stylus penetration runs on a finer clock with filtering before decimation. Groove travel controls spatial events. Standalone DSP has an MIT notice. R01 surface.

**Submediant gaps**

* H01 and C01 address hammer integration and filtering. Other contacts still need their own impact convergence checks. Reusing piano felt parameters for a stylus or hard rim would conflate material and integration error.
* Seeded wear does not locate a defect along a moving surface. Reversals, stops, mechanical inertia and different switch thresholds on press and return can change event timing.

**Next check.** Compare contact impulse at two time steps and event positions at two speeds in [shared trial 3](luthier2-review.md#shared-mechanics-and-capture).

## String, keyboard and contact models

### stk

[Repository](https://github.com/thestk/stk/tree/6aacd357d76250bb7da2b1ddf675651828784bbc) · Source [stk](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Bowed.cpp#L103) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/modalinst.h#L104) · STK notice

Cook and Scavone’s Synthesis ToolKit provides compact waveguide, modal and mesh instruments. Its bow receives motion from both string segments.

**Submediant gaps**

* Prescribed cello motion misses propagation feedback. The guitar study needs separate checks of loop phase, dispersion, pickup cancellation and retained wave state. The current kit has no spatial mesh control for head dispersion.

**Next check.** Split the propagation delay at the bow. Also inspect [replucking](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/StifKarp.cpp#L135) for retained wave state before a second attack.

### BowedStringJUCE

[Repository](https://github.com/SilvinWillemsen/BowedStringJUCE/tree/e1d701beb5ab28b3d2deff09c33aba863563292c) · Source [BowedStringJUCE](https://github.com/SilvinWillemsen/BowedStringJUCE/blob/e1d701beb5ab28b3d2deff09c33aba863563292c/Source/ViolinString.cpp#L123) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L406) · No root license located

Silvin Willemsen’s bowed-string finite difference demonstration solves relative velocity with a nonlinear iteration.

**Submediant gaps**

* The prescribed source bypasses this root selection. Our contact study cannot tell whether a branch jump at bow reversal reflects actual slip or solver failure.

**Next check.** Seed a relative velocity solve from the previous step. Log residuals and cap iterations in our solver. Count failures during reversals.

### ness

[Repository](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/tree/14c7b47e4cb32eda09bc75ad938cff90d5ff245b) · Source [ness](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/GuitarString.cpp#L8) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L24) · MIT

Edinburgh’s network simulator resolves spatial finger, fret and board collisions. It also offers a nonlinear embedded plate and an air grid.

**Submediant gaps**

* Bass playback lacks a moving obstacle solve. A separate bowed contact cannot validate both polarizations. Our reduced plate and kit paths need an independent comparison for air loading and amplitude-dependent transfer.

**Next check.** Separate finger motion, fret and backboard collisions. Check interpenetration and work as the active contact set changes.

### faustlibraries

[Repository](https://github.com/grame-cncm/faustlibraries/tree/ed5bc32ef5f6eae360805c9bf92357457cb77a52) · Source [faustlibraries](https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/physmodels.lib#L243) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L15) · Per file, check exception

GRAME’s physical modeling libraries describe directional wave ports and a pluck spring that tips into release. Some guitar bridge ports are placeholders.

**Submediant gaps**

* Starting with a triangle skips force buildup and reaction on the pick. A moving bow point also needs both segment delays to change while their sum and filter phase stay controlled.

**Next check.** Keep traveling waves separate from the observation tap. Compare Leonard and Michon’s [pluck interaction](https://github.com/grame-cncm/faustlibraries/blob/ed5bc32ef5f6eae360805c9bf92357457cb77a52/mi.lib#L504) with an imposed force. Convert sample-dependent coefficients before comparing rates.

### ddsp-piano

[Repository](https://github.com/lrenault/ddsp-piano/tree/e868b7ccd3fe31b39132048a72561d7fcf1b465f) · Source [ddsp-piano](https://github.com/lrenault/ddsp-piano/blob/e868b7ccd3fe31b39132048a72561d7fcf1b465f/ddsp_piano/modules/inharm_synth.py#L20) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L511) · Apache 2.0

A differentiable piano synthesizer with stretched partials and filtered residual noise. Its frequency law also shifts the first partial.

**Submediant gaps**

* Our keyboard prior has no comparable held-out separation of partial drift, decay and residual energy. G01 anchors the first partial, so copying a stretch parameter would create a pitch error.

**Next check.** Check whether stretching also moves partial one. Normalize by the actual first partial before estimating stiffness. No training data or weights needed.

### Moan

[Repository](https://github.com/xirtus/Moan/tree/9019bcb0ac50a12fd9245d6e09f26f8ec09ed47e) · Source [Moan](https://github.com/xirtus/Moan/blob/9019bcb0ac50a12fd9245d6e09f26f8ec09ed47e/crates/prowave-engine/src/epiano.rs#L11) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/README.md#L152) · Check ProWave GPL terms

A Rust workstation containing ProWave and SYMP. Its electric piano places electrostatic conversion at the reed before common amplification.

**Submediant gaps**

* A common nonlinear effect after a mix can introduce interactions absent from independent reed pickups. Our struck keyboard path cannot isolate that ordering. Shared PMS ancestry also limits independent validation.

**Next check.** A reed-local electrostatic pickup precedes shared amplification. Test simultaneous tones for cross-products before and after the sum.

## Bores and controls

### cppBrass

[Repository](https://github.com/SilvinWillemsen/cppBrass/tree/40be9586d73fa2655d402f982980bbaf09830c6b) · Source [cppBrass](https://github.com/SilvinWillemsen/cppBrass/blob/40be9586d73fa2655d402f982980bbaf09830c6b/Trombone/Source/Tube.cpp#L314) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L24) · No root license located

A trombone simulation with staggered bore updates and changes to the grid as the slide moves.

**Submediant gaps**

* We cannot yet represent a moving bore or distinguish pressure loss at a moving boundary from a lip transient.

**Next check.** Compare staggered pressure and velocity updates. At a [moving grid boundary](https://github.com/SilvinWillemsen/cppBrass/blob/40be9586d73fa2655d402f982980bbaf09830c6b/Trombone/Source/Tube.cpp#L560) inspect artificial pressure jumps independently of lip motion.

### Ness-Brass-Interface

[Repository](https://github.com/tommmmudd/Ness-Brass-Interface/tree/09ffe84648f28afeaaf489e581700fc3979b6bbb) · Source [Ness-Brass-Interface](https://github.com/tommmmudd/Ness-Brass-Interface/blob/09ffe84648f28afeaaf489e581700fc3979b6bbb/format_score_and_instrument.js#L73) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/trumpet.md#L506) · No root license located

A control front end that writes NESS instrument and score descriptions, including valve trajectories.

**Submediant gaps**

* Our request types have no reusable bore plus fingering and valve timeline. A single pitch does not encode slide position, transition timing or the path taken.

**Next check.** Preserve separate geometry and gesture descriptions. This is a NESS front end. Pajupilli warns that the example valve lengths describe a generic demonstration.

### OpenWInD

[Repository](https://gitlab.inria.fr/openwind/openwind) · Inspected release [OpenWInD 0.12.4](https://pypi.org/project/openwind/0.12.4/) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L12) · GPLv3

An Inria wind acoustics solver with multi-fingering impedance and separate resonance and antiresonance extraction.

**Submediant gaps**

* Our modeler has no passive bore comparison across fingerings. Peak frequency alone cannot identify partial openings or a side branch that moves an impedance minimum.

**Next check.** Inspect input impedance over fingerings. Match dips as well as peaks before adding a reed. See release details below.

## Mode shapes, estimation and propagation

### jaxdiffmodal

[Repository](https://github.com/rodrigodzf/jaxdiffmodal/tree/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0) · Source [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/jaxdiffmodal/coupling.py#L898) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L512) · GPLv3

A differentiable modal simulator with separate spatial excitation, modal transforms and geometric coupling coefficients.

**Submediant gaps**

* Fitted tom and cymbal responses lack an explicit way to vary impact width independently of geometry and nonlinear transfer.

**Next check.** Separate geometric coupling coefficients from [spatial forcing](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/jaxdiffmodal/excitations.py#L54). A wider hit can suppress a mode without changing the plate.

### flamo

[Repository](https://github.com/gdalsanto/flamo/tree/bf93df28b3aa22b43b1fc1acba146c3c9c7cbad2) · Source [flamo](https://github.com/gdalsanto/flamo/blob/bf93df28b3aa22b43b1fc1acba146c3c9c7cbad2/flamo/auxiliary/scattering.py#L7) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L516) · MIT

A differentiable audio processing library. Its scattering design combines orthogonal mixing, parallel delays and attenuation over travel time.

**Submediant gaps**

* A01 checks early response selection. It does not demonstrate passive late decay when path lengths or scattering density change.

**Next check.** Use orthogonal mixing and delay-dependent attenuation as a passive room control. Compare decay by elapsed time when lengths change.

### ddsp

[Repository](https://github.com/magenta/ddsp/tree/676aa9d8016e9b0e962d02cb9133081439e4a435) · Source [ddsp](https://github.com/magenta/ddsp/blob/676aa9d8016e9b0e962d02cb9133081439e4a435/ddsp/losses.py#L132) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L505) · Apache 2.0

Magenta’s differentiable DSP library includes a multi-resolution spectral objective with linear and log options.

**Submediant gaps**

* A single R01 spectral shape score can hide attack smearing or loss of a quiet tail. Separate windows and time scales would expose that tradeoff.

**Next check.** Score linear and log magnitude at several window lengths. Report attack and tail separately. Retain signed pressure or velocity for causality.

### chowdsp_wdf

[Repository](https://github.com/Chowdhury-DSP/chowdsp_wdf/tree/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1) · Source [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/include/chowdsp_wdf/util/defer_impedance.h#L10) · Via [pms](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L199) · BSD 3-clause

A C++ wave digital filter library with deferred propagation of impedance updates through connected elements.

**Submediant gaps**

* There is no tested ordering contract for a prospective circuit or tone-hole tree when several impedances change in the same frame. A stale parent value could cause an artificial transient.

**Next check.** Batch changes to dependent impedances. Refresh parent values before the next sample and permute update order as a regression test.

## Second round from jaxdiffmodal and chowdsp_wdf

### VKPlate

[Repository](https://github.com/Nemus-Project/VKPlate/tree/bf842a6dd775d530ba28440f4233bb5225157725) · Source [VKPlate](https://github.com/Nemus-Project/VKPlate/blob/bf842a6dd775d530ba28440f4233bb5225157725/private/eigenMAC.m#L12) · Via [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/README.md#L101) · GPLv3

A plate modeling toolkit with common-grid eigenvector comparisons and sign alignment.

**Submediant gaps**

* P01 mobility does not establish which mode moved through a near crossing. Comparing only the loudest peaks can reverse identities.

**Next check.** Compare mode shapes on a common grid using modal assurance. Align sign before comparing signed residues. Match a subspace for a near-degenerate pair.

### magpie-python

[Repository](https://github.com/Nemus-Project/magpie-python/tree/9779bbd9f461de55c196ca7080c12ea6a6056407) · Source [magpie-python](https://github.com/Nemus-Project/magpie-python/blob/9779bbd9f461de55c196ca7080c12ea6a6056407/magpie/youngcalc.py#L8) · Via [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/README.md#L102) · GPLv3

A plate eigenmode toolkit that estimates Young’s modulus from selected frequencies under specified boundary conditions.

**Submediant gaps**

* Our equivalent plate can trade support stiffness against material parameters. An in-sample modal match does not distinguish them.

**Next check.** Infer modulus from a subset of modes with specified edge supports. Hold out modes and a second support condition to expose compensating errors.

### VKGong

[Repository](https://github.com/rodrigodzf/VKGong/tree/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3) · Source [VKGong](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/matlab/VK-Gong/Code/Nonlinear%20characteristics%20functions/Circular/H_tensorCircular.m#L10) · Via [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal/blob/6980979dfb8a07b8664bddf7cf3e3d2f097d5ff0/README.md#L103) · CC BY-SA 4.0

A nonlinear gong model that computes coupling between transverse and in-plane modes under specified supports.

**Submediant gaps**

* An independent crash profile cannot predict delayed transfer between modes or distinguish that transfer from a stiffer initial strike.

**Next check.** Distinguish transverse and in-plane modes in a circular plate. Hold [strike duration](https://github.com/rodrigodzf/VKGong/blob/35dfbf41f0f9d197a2e64fc44841d611dad8b9f3/matlab/VK-Gong/Code/Excitation%20and%20damping%20functions/Common/StrikeExcitation.m#L9) fixed in seconds during rate changes.

### ChowKick

[Repository](https://github.com/Chowdhury-DSP/ChowKick/tree/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2) · Source [ChowKick](https://github.com/Chowdhury-DSP/ChowKick/blob/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2/src/dsp/PulseShaper.cpp#L22) · Via [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/README.md#L17) · BSD 3-clause

An electronic kick synthesizer with separate pulse shaping and a resonant filter.

**Submediant gaps**

* Pitch changes in a kick profile can come from excitation or resonance. Our fitted hit alone cannot attribute the glide to membrane tension.

**Next check.** Vary pulse shaping independently of the [resonator](https://github.com/Chowdhury-DSP/ChowKick/blob/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2/src/dsp/ResonantFilter.cpp#L5). An electronic kick provides a control for apparent pitch glide.

### BYOD

[Repository](https://github.com/Chowdhury-DSP/BYOD/tree/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9) · Source [BYOD](https://github.com/Chowdhury-DSP/BYOD/blob/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9/src/processors/modulation/scanner_vibrato/ScannerVibrato.cpp#L188) · Via [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/README.md#L16) · GPLv3

An effects collection with a scanner vibrato model using weighted taps and channel phase.

**Submediant gaps**

* An event-level pitch modulation does not reproduce phase-dependent tap mixing or distinguish it from rotating radiation.

**Next check.** Track scanner tap weights and channel phase separately from rotor speed and mechanical reed motion.

### WaveDigitalFilters

[Repository](https://github.com/jatinchowdhury18/WaveDigitalFilters/tree/f391774967fa29aa595de6b594077167a9502765) · Source [WaveDigitalFilters](https://github.com/jatinchowdhury18/WaveDigitalFilters/blob/f391774967fa29aa595de6b594077167a9502765/TR_808/HatResonator/src/HatResonatorWDF.h#L8) · Via [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/blob/1df5843aef2c8ba85ef2f8022bdc463c0cb0f1f1/README.md#L14) · GPLv3

A collection of wave digital circuit examples including a capacitor-based electronic hi-hat resonator.

**Submediant gaps**

* A hat profile selected per event has no equivalent circuit memory. A second hit can reveal state even in the absence of mechanical contact.

**Next check.** Check capacitor memory on a second hat pulse. Use this as a circuit control for attack history, distinct from cymbal contact.

## Additional air and electronic sources

### flute-thesis

[Repository](https://github.com/buha/flute-thesis/tree/7294fe5410f024338d95dc97f23a7d2efdbf633b) · [Source](https://github.com/buha/flute-thesis/blob/7294fe5410f024338d95dc97f23a7d2efdbf633b/Woodwind.c#L394-L455) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/keywork.md#L9-L13) · Terms pending review

Paul Dickens’ flute research includes a transfer-matrix impedance calculation and [instrument geometry](https://github.com/buha/flute-thesis/blob/7294fe5410f024338d95dc97f23a7d2efdbf633b/xml/ModernFlute.xml#L3-L12).

**Submediant gaps**

* The native modeler has no geometry-based check for chimney mass or cross-fingering. An effective length cannot capture the complete resonance pattern.

**Next check.** Validate radius and diameter conventions, then compare upper peaks against OpenWInD at the same temperature and termination.

### setBfree

[Repository](https://github.com/pantherb/setBfree/tree/39a2106444ed253912ccae10ee0e2ec1476f5863) · [Source](https://github.com/pantherb/setBfree/blob/39a2106444ed253912ccae10ee0e2ec1476f5863/src/tonegen.c#L310-L313) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/tonewheel_organ.md#L1017-L1018) · Terms pending review

A tonewheel organ simulator with explicit leakage locations and foldback.

**Submediant gaps**

* The chip renderer generates oscillators per event. It does not preserve a common shaft phase, leakage between physical neighbors or reuse of a wheel across folded keys.

**Next check.** Stagger key gates and compare the phase and leakage spectrum of two keys sharing a wheel.

### dexed

[Repository](https://github.com/asb2m10/dexed/tree/6b85c8e3f81e461b32372007660156bf88479ed8) · [Source](https://github.com/asb2m10/dexed/blob/6b85c8e3f81e461b32372007660156bf88479ed8/README.md#L7-L15) · Via [pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/fmsynth.h#L1-L12) · Terms pending review

A digital FM instrument. Its credits trace the synthesis engine to Google’s Android synthesizer. Evidence here is the project description and lineage.

**Submediant gaps**

* Our chip path has no equivalent operator graph and envelope timing comparator. Counting Dexed and its ancestor as independent targets would overstate validation.

**Next check.** Use one documented algorithm with original numeric settings. Verify envelope timing separately from feedback.

### music-synthesizer-for-android

[Repository](https://github.com/google/music-synthesizer-for-android/tree/f67d41d313b7dc85f6fb99e79e515cc9d208cfff) · [Source](https://github.com/google/music-synthesizer-for-android/blob/f67d41d313b7dc85f6fb99e79e515cc9d208cfff/app/src/main/jni/fm_core.cc#L110-L139) · Via [dexed](https://github.com/asb2m10/dexed/blob/6b85c8e3f81e461b32372007660156bf88479ed8/README.md#L7-L15) · Terms pending review

Google’s FM synthesis engine routes operator outputs through buses and maintains feedback history.

**Submediant gaps**

* Wiggle’s oscillator behavior cannot serve as an FM feedback reference. A new path needs persistent operator state independent of render block size.

**Next check.** Check a two-operator analytic control, enable feedback, then change block partitions without resetting history.

## Reference data

### R01 internal calibration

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

* [Cello reference fit](cello-reference-fit.json) records a CC0 source, hash, 2,048-frame analysis, distinct training and holdout intervals and seeds. Held-out mean absolute harmonic error fell from 7.007 to 6.754 dB. This supports a spectral comparison only.
* [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc) supplies the historical [per-file manifest](drum-synthesis-study/reference-files.json) for the [percussion study](drum-synthesis-study/README.md). It distinguishes hit positions, velocity layers and repeats. A single fitted kit response loses that variation. Check terms and use held-out repetitions for any new fit.
* [Violin dimensions](../../examples/instruments/violin-dimension-references.json) and [errata](../../examples/instruments/violin-dimension-reference-errata.json) constrain geometry in millimetres. A projected plate dimension and an over-arch measurement are different observables. Neither establishes timbre.
* [Marimba transfer](marimba-transfer-v1.protocol.json), [validation](marimba-validation-v1.protocol.json) and [xylophone mallet v1](xylophone-mallet-transfer-v1.protocol.json) and [v2](xylophone-mallet-transfer-v2.protocol.json) retain trial controls and holdout policies. Keep their original partitions when reusing results.

### Wind data and software leads

The [PMS dataset list](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/CHIMERAX_DEEP_LEADS_WOODWINDS_BRASS.md#L26-L30) names [UNSW](https://www.music.unsw.edu.au/) for impedance by fingering and [Edinburgh](https://www.acoustics.ed.ac.uk/) for bore profiles and brassiness. Leads only. Acquire calibrated units, version, fingering metadata, rights and checksums before treating either as a comparator.

The [OpenWInD origin](https://gitlab.inria.fr/openwind/openwind) was inaccessible here. The inspected PyPI wheel was `openwind-0.12.4-py3-none-any.whl`, SHA-256 `a0df790803527eec7664a984f253e949bda7bfe1eab4a04257717cdeca59fe9a`. In `openwind/frequential/frequential_solver.py` see lines 998, 1398 and 1443 for multi-note impedance, resonance and antiresonance extraction. Compare the opening factors in `openwind/technical/fingering_chart.py` before assuming identical hole states across solvers.

## Reading beyond repositories

[Resonant Grand’s bibliography](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/docs/en/physics.md#L104-L108) suggests a useful order for isolating piano errors. Check [scale dimensions](https://inria.hal.science/hal-00688679) and [wound wire rigidity](https://past.isma-isaac.be/downloads/isma2016/papers/isma2016_0229.pdf) before attributing extra peaks to [longitudinal motion](https://doi.org/10.1121/1.1868212). Separate [felt hysteresis](https://doi.org/10.1121/1.411912) from [soundboard and air coupling](https://doi.org/10.1121/1.4809649). These are paper leads from the bibliography, pending independent review.

[DustyTable’s design notes](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/README.en.md#L63-L75) suggest a transferable control for wear. Mark a defect at a surface coordinate and move past it at two speeds. A repeatable scratch returns at the same location. Independent debris should preserve mean event count per distance. A fixed event rate per second fails that test. Apply this distinction to bow hair, key travel or a sliding finger before adding randomized noise.

The [air bibliography](luthier2-review-air.md#following-the-references) also links radiation impedance, free-reed flow and vocal resonance studies. The [string bibliography](luthier2-review-strings.md#following-the-references-one-level-further) flags conflicting pagination for Mansour and colleagues. [Bar references](luthier2-review-struck.md#following-the-references) include an abstract and a secondary citation. Leave quantitative targets open until the primary evidence is checked.
