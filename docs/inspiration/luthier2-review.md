# Luthier2 instrument family review

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

Use the [investigation plan](luthier2-plan.md) to claim independent trials and record completion.

**The first studies included the [picking hand](luthier2-hand.md) and [second piano strike](luthier2-contact-results.md).** The first tests a spatial prediction with a known answer on an existing exported instrument. The second tests whether a contact responds to motion already in the instrument. That same question comes up when a player replucks a string, reverses a bow, rolls on a drum or closes a hi-hat.

This review covers Submediant at `30d8696`. It proposes **29 experiments**. The [experiment log](luthier2-experiments.md) and [physical guitar studies](luthier2-modeler.md) record earlier results. See the [plan](luthier2-plan.md) for current verdicts.

## Coverage and source trail

| Review | Available now | Further mechanisms to test | Trials |
|---|---|---|---:|
| [Plucked and bowed strings](luthier2-review-strings.md) | Ukulele, electric and acoustic guitar paths, Cedar, bass recipes, bowed playback and study models | Hand position, re-contact, signed saddle force, self-sustained bowing, fret collisions, hair shear, paired courses and harp | 7 |
| [Struck instruments and percussion](luthier2-review-struck.md) | Piano, marimba, xylophone, Pocket and Rock kits | Hammer and mallet return, drum head nodes, unisons, half pedal, bar tubes, wire beds, hats and plate transfer | 9 |
| [Air, voice and electronics](luthier2-review-air.md) | Chip synthesis, Wiggle, studio graphs, recordings and effects | Bores, jets, single and double reeds, brass, organ wind, free reeds, voice, tonewheels and FM | 9 |
| [Shared mechanics and capture](#shared-mechanics-and-capture) | Geometry and cavity studies, board reinforcement, component faults, microphones and rooms | Mode tracking, aperture loading, wear in motion and directional capture | 4 |

The [project register](luthier2-sources.md) now covers 77 projects. Beyond the [original five](luthier2-physical-modeling-families.md), the first citation search added 23 projects. Subsequent GitHub searches added [25 instrument studies](luthier2-sources.md#github-instrument-search) and [24 brass and woodwind studies](luthier2-sources.md#brass-and-woodwind-search). The 29 ranked experiments above are the original queue. Each new project has its own follow-up check. See the [wind comparison plan](luthier2-review-air.md#first-comparisons-for-brass-and-woodwinds) for the recommended order.

The register distinguishes solvers, analysis tools, effects, teaching examples and paper leads. Count the NESS interface and NESS solver as one simulation path. The [existing access note](../guides/luthier2.md) still applies to FrankenSim.

### What reaches a player?

[ModelingRequest](../../src/submediant/physical_modeler.py#L101) accepts two bar hypotheses, a ukulele profile, Cedar, physical guitar and struck-string keyboard. The two bar routes converge in the [candidate family list](../../src/submediant/instrument_candidate.py#L76). A keyboard prior can compile without a fitting method. [Component labels](../../src/submediant/component_model.py#L65) do not establish a compiler or identify which renderer ran.

For example, changing the guitar compiler can leave a bass recipe untouched. Cello and kit equipment can play without a corresponding standalone request. A bowed study may measure slip while the pitched source continues a prescribed motion. Save the request, compiled type, actual factory, control stream and observation point together. Repeat the measurement after export and replay before claiming that a mechanism is available to the player.

## First six comparisons across families

Rank favors a decisive control, reuse across families and a short path to playback. Numbers in the second column refer to each review's ranked table. Each line is one entry in the 29, with its own baseline.

| Order | Trial | Why now | What could fool us |
|---:|---|---|---|
| 1 | [Strings 1](luthier2-review-strings.md#ranked-experiments) | At fret 12 a hand one tenth of the open length from the saddle sits at one fifth of the speaking length. Partial five should disappear at excitation. | A pickup null also suppresses partial five. Inspect the signed initial coefficient first. |
| 2 | [Struck 1](luthier2-review-struck.md#ranked-experiments) | Strike again at equal displacement with opposite wire velocities. A responsive hammer should produce different impulses. | Two overlaid decays also change the output. Integrate the second contact force alone. |
| 3 | [Strings 3](luthier2-review-strings.md#ranked-experiments) | Replace the separate bridge drive in a small fixture with reciprocal force on the observed partials. Reuse the test for piano unisons. | A larger return mix can sound sympathetic. Verify energy lost by the donor and the sign of the receiver. |
| 4 | [Strings 4](luthier2-review-strings.md#ranked-experiments) | Close one bow contact before extending RB01 to several moving strings. | Faster noise modulation can imitate roughness. Measure capture, periodic slip and release in string velocity with the noise path muted. |
| 5 | [Struck 3](luthier2-review-struck.md#ranked-experiments) | A tom head supplies a simple spatial test before adding cavity, shell or snare coupling. | A microphone node can look like a missed strike. Move the impact and observer independently. |
| 6 | [Air 1](luthier2-review-air.md#ranked-experiments) | A passive bore gives several new families an independent reference before introducing players. | A fitted length matches one peak. Hold out further peaks, dips and cross fingerings. |

### First experiment in detail

The [current coefficient](../../src/submediant/guitar_candidate.py#L158-L176) uses a fixed pluck fraction while dimensional pickup coordinates change with fret. Both hand conventions are playable. Test which reproduces a **specified stationary hand**.

1. Build a Luthier observer for the signed, unit-height initial displacement coefficients before pickup averaging and a second trace at the pickup. Validate the first against independent integration of the two straight segments of a triangle against each sine mode. Split the integral at the corner. Double the integral on the unit interval for the sine-series convention.
2. Freeze the unchanged six courses at frets 0, 5, 12 and 24 with open fraction 0.1. Use the first eight in-band modes and the same dimensional scale, pickup and losses. For each case store the physical distance, speaking length, target, observed values and absolute errors. Check integration convergence well below the trial threshold.
3. Introduce one opt-in hand coordinate through the guitar configuration. Resolve distance divided by speaking length for each course and fret. Reject unreachable contact. Keep fractional input as the default and preserve old serialized candidates.
4. Apply the [strings trial 1 gates](luthier2-review-strings.md#ranked-experiments) to paired coefficients. Report every failure and replay both hand choices with the original pickup. A passing test establishes geometric agreement. Preference and human hand movement need separate evidence.

## Shared mechanics and capture

The [equivalent plate](../../src/submediant/luthier_geometry_body.py) exposes directional stiffness. The [cavity proxy](../../src/submediant/luthier_hollow_body.py) couples a small set of coordinates. [Body feed](../../src/submediant/luthier_body_feed.py) changes the input spectrum with fixed modes. [Radiation snapshots](../../src/submediant/luthier_body_assembly.py) and [spatial quadrature](../../src/submediant/luthier_spatial_body.py) let us move the listener with mechanics held fixed. Use these distinctions to tell a moving pole from a changing peak height.

These four proposals extend the family tables. Freeze numerical limits and fixture sets before collecting evidence.

| Rank | Hypothesis and source | Measurement and rejection rule |
|---:|---|---|
| 1 | Tracking shapes across the [P01 board sweep](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_panel_study.py) prevents mistaken identity near crossings. Use VKPlate's modal assurance idea. | Sweep rib width and offset. Compare frequency sorting and mass-weighted shape overlap on a common grid against a refined continuation. Require fewer swaps, no new swaps away from crossings and unchanged driving-point mobility. Score a degenerate span by principal angles. Without a resolved crossing the test is inconclusive. |
| 2 | Two apertures of equal area with different neck lengths alter air loading even when plate mass stays fixed. Compare the cut body with a lumped cavity limit informed by OpenWInD. | Hold volume and end correction fixed. Double effective neck length. In the rigid-wall, low-loss limit require the frequency ratio within 1% of 1/√2. Then restore plate motion and compare both split poles to a refined coupled reference. A change only in microphone gain fails. |
| 3 | A fixed surface defect recurs by travel distance under a speed change. Follow DustyTable's surface model and retain [W01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fault_study.py) seed controls. | Compare a clocked event and one marked coordinate at two speeds, a stop and a reversal. Require one event per crossing within one integration step, none at rest and identical positions across block partitions. Score switch artifacts separately with an absolute limit fixed before the run. |
| 4 | Signed surface delays predict a directional cancellation that a single source misses. Extend [A01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_room_study.py) with two equal opposite volume velocities before adding reflections. | Compare collapsed and separated sources to analytic free-field delayed sums at equal and unequal distances. Require an equal-distance null below −80 dB relative to one source, lower off-axis complex error and identical dry state. Swap signs to turn cancellation into addition. |

## How to carry results into instruments

Use [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments) for every row. Freeze unchanged code for a change claim, an independent reference for absolute agreement, and **both** for improvement toward a target. Record versions, rights, hashes, units, alignment, numerical uncertainty, thresholds and case identities before implementing the change. Publish paired deltas including failures. Missing evidence is inconclusive.

* **Separate the measurements.** At a contact record signed force and both local velocities. At a bore record pressure and volume flow. Integrate power with a declared sign convention and account for external drive, stored energy, loss and radiation. At a pickup or microphone record the observation separately. A spectrum alone cannot locate an energy transfer.
* **Share the test method.** Keep wire, membrane, reed and circuit state in native types. Inject the solver, observer and optional reference reader through the owning Config and constructor. Give each run fresh state. Share state within a performance only where the physical parts interact. Keep offline reference dependencies out of playback.
* **Preserve internal comparisons.** Pair each authorized upstream fixture with a Submediant definition, a common control timeline and a map of matched quantities, omitted features and units. Keep raw evidence separate from transformed comparisons. Credit the source revision. Never fill missing force channels from an audio recording. For an analysis library preserve the expected measurement instead of inventing an instrument.
* **Check the reduced model.** Compare the detailed solver and playable reduction on held-out controls, including repeated events and block boundaries. Record runtime, state size and stability alongside physical error. Recheck serialized replay. A faster approximation that fails the decisive test stays a separate preview.
