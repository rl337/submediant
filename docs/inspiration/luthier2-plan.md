# Luthier2 investigation plan

Resume on `exploration/luthier2`. Use the [batch schedule](luthier2-batches.md) for parallel workstreams. Run `python scripts/luthier2_queue.py` and take the highest-ranked independent questions in [dependency order](#dependency-order). Use the planning IDs for assignments and evidence.

[Player technique](#player-technique) · [Retests](#retests) · [Ranked trials](#ranked-trials) · [Wind comparisons](#wind-comparisons) · [Shared work](#shared-work) · [Reference investigations](#reference-investigations) · [Family follow-ups](#family-follow-ups) · [Project gaps](#project-gaps)

## Parallel investigation workflow

Keep available subagents busy with independent questions. For a single hard trial, split the unchanged measurement, independent reference and adversarial controls across investigators. Have one integrator own the shared protocol, register and checklist. Assign each agent a base commit, one question, file ownership and a unique output directory under `build/luthier2/<id>/`. Use separate worktrees for changes to shared files or alternate implementations. Run read-only comparisons against the same commit. Keep candidate changes out of baseline and reference workspaces.

Record active assignments here before a long run. Include the owner, base SHA, scope, evidence location and next safe step. Retain durable results in the repository, including numeric summaries and recovery instructions for private evidence. A temporary directory is insufficient for a handoff.

Add an [experiment story](../requirements/stories/luthier2-experiments.md) for each new question. Link the ID, acceptance rule, controls, evidence and replay commit. Save baseline or qualified external reference details and record refutations. Verify the resolved dependencies in both runs. Use reusable injected measurements and keep one-off commands out of the live CLI.

See the [MechaHarness acceptance study](luthier2-story-acceptance.md) and [current executable coverage](../guides/luthier2-acceptance.md). Add an authored stage for each supported claim and retain unresolved comparisons in the backlog.

### Review skills after each batch

Compare the [Luthier modeling skill](../../.cursor/skills/luthier-modeling/SKILL.md) and relevant family skills with the commands, new mechanisms and failed controls. Record what changes, what stays, and why in the [review log](../guides/luthier2.md#batch-skill-reviews). Check live help and one failure path. Update command references and evaluation guidance alongside the evidence. Follow the [skill evaluation gate](../../.cursor/skills/skill-eval-gate/SKILL.md) for material skill revisions. Keep research results separate from playback instructions.

### Active assignments

Batch 35 closed on base `61827a2`. See the [paired results](luthier2-batches.md#batch-35). Prioritize RE64 and RE65 before attack or modulation forecasts.

The [first eight studies](../guides/luthier2.md#foundation-studies) used base `3093a7b`. The next four studies used base `3b7a251`. The [third batch](../guides/luthier2.md#foundation-studies) used base `2298a7a`. The fourth batch used base `fff5e98` and covered CORE07, AIR05–09, MOVE10, HIT08 and BODY01–04. The fifth batch used base `b4f5332`. Its 14 studies include three [retests](#retests). Batch six at `6c6f2e8` covered 13 questions in four paired reports, including RE01 and RE02. Batch seven at `58ee04c` covered 12 questions in six paired studies, including the RE04 prerequisites and retest. Batch eight at `e5f0fa7` covered 11 questions in five studies including RE05 and RE06. Batch nine at `0a35645` covered 13 questions in six paired studies, including XA20, RE07 and the shared RE08 refinement. Batch ten at `494185c` covered 11 questions in six paired reports, including XA21, RE09 and the RE10 bell resolution check. Batch eleven on `134cd57` covered piano sources and controls, mallet grip, string observation and independent flute replications. Batch twelve at `af8e8c6` verified the private R01 archive, inventoried 85 projects, tested pre-onset jet observation and fixed portable keyboard cleanup. Batch thirteen at `97972f5` tested reference transfer, playback edits, jet forecasts and double-reed geometry. Batch fourteen at `f83f0a8` compared external hosts, smooth transfer, jet phase, flute boundaries, wire scale, playback and archival evidence. The records include scope and replay instructions.

### Closing a checkbox

Follow [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments) and the [experiment record](luthier2-experiments.md#what-counts-as-an-experiment). For each trial, freeze the hypothesis, cases, units, tolerances and rejection rule. Build and validate the measurement in Luthier. Save unchanged behavior for a change claim, a qualified external target for agreement, or both for improvement. Only then implement one change, rerun and report paired deltas and failures. Inject native implementations through the owning Config. Check exported playback separately from a successful probe.

Mark a trial complete when a linked record supports a **verified** or **refuted** verdict. Leave inconclusive and blocked items open with the missing evidence named. Close a source or data review with its findings, rights and outstanding limits. Keep follow-up experiments separate. One report may close related rows only if it answers each question explicitly. Commit and push the evidence, checkbox changes and [register](luthier2-sources.md) updates together after each completed investigation.

Run `python -m unittest discover -s tests -p test_luthier2_plan.py` to check IDs and coverage after updating the register or ranking tables.

## Dependency order

Run `python scripts/luthier2_queue.py` to list the ready investigations, including their number of unfinished downstream tasks. Prioritize the most reused foundations, then independent follow-ups, then leaf checks. Use plan order to break ties. An investigation with several prerequisites waits for all of them. The count measures downstream scope, not how many trials become immediately ready.

These are proposed reuse relationships, not restrictions on independent research. The left side provides an observable, fixture or control used on the right. Each row lists only immediate downstream IDs. An omitted edge means no planned dependency. Add edges as evidence reveals them. A checked box records a verdict. Review any refutation before relying on the mechanism and revise the edge if only the negative control survives.

| Foundation | Direct follow-ups | Reuse |
|---|---|---|
| WIND01 | AIR01 WIND02 WIND03 WIND08 REF01 REF02 XA02 XA04 P12a P14a P42a P42b P56a P57a P58a P60a P62a P76a P77a | Complex pressure and volume flow, area and length controls |
| AIR01 | AIR02 AIR03 AIR04 AIR05 AIR06 WIND04 WIND05 WIND06 MOVE23 XA01 XA12 P25a P65a P66a P66b P70a P70b | Matched pitch and explicit branches |
| AIR02 | XA03 P40a P40b P67a P67b P68a P68b P69a P69b | Jet onset measurements and fixed timing control. AIR02 refuted the transit correction. |
| AIR03 | XA05 P43a P43b P71a P71b P74a P74b P75a P75b | Reed closure and pressure return controls. AIR03 missed its effect size. |
| AIR04 | XA08 MOVE24 P13a P54a P54b P61a | Static valve power and assembled tubes. AIR04 missed exact endpoint bins. |
| AIR05 | XA06 XA10 XA11 | Shared air supply |
| AIR06 | WIND07 XA09 P72a P72b | Through-plate motion |
| AIR07 | XA13 XA14 XA15 P39a P39b | Oral and nasal pressure |
| AIR08 | XA16 XA17 P23a P26a | Rotor and wheel timing |
| AIR09 | XA18 P27a P28a | Feedback and key state |
| WIND02 | XA07 P41a P41b P55a P63a P73a P73b | Growth versus attack |
| WIND03 | MOVE24 P59a | Travel and amplitude |
| WIND04 | MOVE23 P64a | Finger transitions |
| MOVE01 | MOVE02 MOVE08 MOVE11 MOVE12 MOVE25 | Assignment and occupancy |
| MOVE02 | MOVE03 MOVE04 MOVE05 MOVE09 MOVE22 MOVE26 | Reach and recovery |
| MOVE03 | MOVE07 MOVE25 | Sticking alternatives |
| MOVE05 | MOVE06 MOVE07 | Rebound |
| MOVE09 | XK19 | Beater return |
| MOVE10 | MOVE12 HIT08 P46a P46b | Pedal force and residual state |
| STR01 | STR02 MOVE13 MOVE14 XS01 XS03 XS06 XS10 P04a | Hand geometry and pickup separation |
| STR02 | STR05 MOVE16 XS04 XS05 XS15 P03c P09a P49a | Force driven contact and release |
| STR03 | STR04 HIT04 XS07 XS08 XS09 XS19 XS20 CORE01 P01a P32a P32b P51a | Signed bridge transfer and work |
| STR04 | STR06 MOVE17 XS11 XS12 XS13 XS14 CORE04 P03a P06a P07a P29a P29b P33a P33b | Closed bow velocity |
| STR05 | P08a P30a P30b | Unilateral contact |
| STR06 | MOVE18 MOVE19 P04b | Finite bow contact |
| STR07 | XS16 XS17 XS18 P31a P31b | Persistent courses |
| MOVE15 | MOVE16 MOVE18 | Hand position and occupied fingers |
| HIT01 | HIT04 HIT05 MOVE20 XK01 XK02 XK03 XK05 P02a P34a P34b P44b | Impulse and moving-wire state |
| HIT02 | HIT06 MOVE22 XK11 XK12 XK13 P38a P38b | Contact footprint and force |
| HIT03 | HIT07 HIT08 HIT09 MOVE06 XK18 XK23 XK24 XK29 P15a P44a P45a P45b P50a | Spatial head modes |
| HIT04 | XK01 XK03 | Unison loading |
| HIT05 | MOVE21 XK06 | Partial damping |
| HIT06 | XK14 XK15 XK26 | Tube or cavity loading |
| HIT07 | XK20 P03d | Snare bed |
| HIT08 | XK22 | Hat contacts |
| HIT09 | XK17 XK21 P21a | Plate transfer |
| BODY01 | P19a P20a P35a P47a | Mode correspondence |
| BODY02 | P48a | Aperture controls |
| BODY03 | P05b XK28 | Spatial defect events |
| BODY04 | P04e P16a | Directional observation |
| CORE01 | CORE08 CORE09 CORE10 | Preview basis |
| CORE07 | CORE08 CORE09 CORE10 CORE11 P01b | Replay provenance |
| REF07 | WIND06 | Probe calibration |
| REF09 | XK04 P02c | Wire material references |
| REF13 | REF14 | Archive identity |
| REF15 | REF16 | Eligible references |
| REF16 | IR02 IR03 IR04 IR05 IR06 IR08 IR10 NF14 NF15 NF16 NF17 NF18 NF19 NF20 NF21 IR22 NF23 NF24 IR26 IR27 IR28 IR29 IR30 IR31 IR34 NF35 IR39 IR41 IR43 IR44 IR46 IR48 IR49 IR51 IR52 IR54 NF56 NF57 NF58 IR59 NF62 IR65 IR66 IR67 IR74 IR75 NF76 IR78 IR79 IR80 IR86 IR88 NF89 | Comparison routes |
| WIND05 | RE01 | Jet transit and passive bore measurements |
| P67b | RE01 | Isolated drive feedback |
| P71b | RE02 XA19 | Calibrated grazing and hard contact reference |
| P74b | RE02 XA19 | Independent leakage and closure controls |
| P68b | RE04 | Repeatable excitation for onset comparisons |
| P69a | RE04 | Offset calibration independent of nonlinear symmetry |
| CORE05 | RE06 | Matched phases and absolute transition steps |
| RE05 | RE07 | Matched calibration and lead errors |
| MOVE21 | RE08 | First keyboard energy report |
| XK06 | RE08b | First key and board report |
| RE07 | RE09 | Lag comparison by edge |
| P62a | RE10 | Ideal termination control |
| RE09 | XA22 RE11 | Fresh short-edge failures |
| XA22 | RE12 RE13 | Initial short dry forecast |
| RE12 | RE13 | Independent seed offset comparison |
| RE13 | XA23 RE15 | Fresh and pooled dry failures |
| RE12 | RE14 | Seed calibration errors |
| XK02 | XK31 | Separate the force spectrum and modal truncation from patch geometry |
| XK31 | RE45 | Require a resolved width comparison before retrying |
| XK10 | XK32 | Bound drift-induced amplitude bias |
| XS04 | XS22 | Identify release time and bridge modes independently |
| XS14 | XS23 | Separate instability from a small response maximum |
| XS23 | RE48 | Require measured impedance and an independently observed wolf |
| XS22 | RE47 | Require synchronized bridge and separation measurements |
| P03d | XK33 | Resolve the long rim contact work deficit |
| XK33 | RE49 | Require time-aligned force and velocity with separate returned work |
| NF14 | XA34 | Quantify frequency resolution independently of missing radiation |
| XA34 | RE50 | Bound interpolation errors before testing the closed-hole tie |
| IR66 | XA35 | Separate gain stability from delay agreement |
| IR88 | XS24 | Distinguish effective processor settings from declared string constants |
| XK32 | RE46 | Require a qualified decay estimator |
| XK30 | RE16 | Keyboard cleanup and numerical parity |
| XS01 | RE17 | Independent block sizes and PCM parity |
| XA23 | RE14 RE15 | Independent pre-onset jet controls |
| RE14 | XA24 RE18 | Scalar prefix failed |
| RE15 | XA24 RE19 | Binned forecast failed |
| XA24 | RE18 RE19 | Qualified phase and magnitude |
| RE18 | XA25 | Amplitude lost to swapped controls |
| RE19 | XA25 | Signed phase missed output controls |
| XA25 | RE25 RE26 | Joint pre-onset return and jet observations |
| RE25 | XA26 | Growth lost to rotation |
| RE26 | XA26 | Net pressure could not reliably distinguish attacks |
| XA26 | RE32 | Narrow pulse leakage exceeded the matched return limit |
| IR59 | XA27 | Isolate brightness losses before retuning |
| XA27 | RE37 | Require separate transfer and drive observations |
| IR65 | XA28 | Distinguish sustained registers from decays |
| XA28 | RE38 | Require measured dispersion and register identity |
| RE32 | XA29 | Reproduce the finite window bias on growing waves |
| XA29 | RE39 | Require a phase reference on identical support |
| RE39 | RE29 RE30 | Require independent directional calibration and intact capture |
| CORE02 | RE33 | Pin assembly cost |
| P02b | RE34 | Receiver participation at fixed interpolation |
| CORE03 | CORE14 | Keep perception separate from numerical rejection |
| P03b | RE31 | All wear domains with two excitation histories |
| RE06 | RE31 | Bounded offline weight increments |
| CORE13 | CORE15 | Radiation dominated both keys |
| RE24 | RE35 | Retain balanced repeats |
| CORE15 | RE35 | Identify and validate a cheaper radiation path |
| XA05 | XA30 | No competing registers in the original level-matched breaths |
| RE38 | XA30 | Separate decays from sustained voices before counting flips |
| XA30 | RE51 | A sustained reed pair alone cannot qualify a lip switch |
| RE51 | RE40 | Require two sustained branches for each family |
| P71a | XA31 | Qualify the swept coefficient independently of the effect size |
| XA31 | RE41 | Require calibrated blade motion |
| P70b | XA32 | Retain the tie at one hertz resolution |
| XA32 | RE42 | Reserve finer reference sweeps |
| RE29 | XA33 | Calibrate propagation time before predicting growth |
| RE30 | XA33 | Check the carrier trajectory before predicting phase |
| XA33 | XA36 | Separate arithmetic agreement from uncertainty in the delay and carrier |
| XA36 | XA37 | Separate warning accuracy from usable coverage on development attacks |
| XA37 | RE52 | Existing causal pairs all failed qualification |
| RE52 | RE43 RE44 | Require qualified timing at both aims and ramps before forecasting |
| RE44 | RE11 | Verified dry forecast required |
| RE21 | REF22 | Stationary envelope missed new keys |
| RE22 | REF23 | Physical pluck position mismatch |
| REF22 | RE27 | Separate key and observation response |
| REF23 | RE28 | Shared physical pluck positions |
| RE28 | REF24 | Hand position alone missed the transfer target |
| REF24 | RE36 | Independent course and body observations |
| CORE08 | RE20 | Quantization sensitivity |
| CORE10 | CORE13 | Slow piano preview |
| CORE13 | RE24 | Stage timings and balanced session order |
| REF18 | MOVE27 MOVE28 | Community-specific evidence and permission |
| P81a | P87a | Plath channels and rights |
| REF21 | RE23 | Matched bow speed |
| REF14 | REF20 | Mixed filter transfer |
| REF20 | RE21 RE22 RE23 | Locked observation controls |
| REF09 | REF19 P81a | Piano bibliography |
| REF19 | P78a P79a | Qualified wire dimensions |
| XK04 | P78a P79a | Uniform wire controls |
| XK05 | P80a | Axial work controls |
| XS06 | P80a | Relative pickup motion |
| XA21 | RE09 | Time-local direct output residual |
| XA20 | RE07 | Subframe pressure and output lag |
| RE04 | RE05 | Pressure and output crossings by edge and ramp |
| AIR04 | RE03 | Original strict peak labels and response hashes |
| IR43 IR74 IR75 XS22 XS24 XK31 XK32 | ARCH01 | Schedule only |
| XA27 XA30 XA32 XA33 XA34 XA35 XA36 XA37 | ARCH01 | Schedule only |
| RE52 | RE53 | Early pulse reached the delay search boundary |
| RE53 | RE43 RE44 | Independently bracketed return and usable development coverage |
| RE51 | RE54 | Test for a second lip branch at fixed tuning |
| RE54 | RE40 | Require two sustained lip branches before level modulation |
| RE27 | RE55 | Microphone alone has unity gain at the matched setting |
| RE33 | RE56 | Measure cold-start amortization with edits |
| RE34 | RE57 | Separate isolated mode ranking from interference across the sweep |
| RE37 | RE58 | Separate attack source and dynamic cutoff |
| RE45 | RE59 | Resolve the point-contact limit before extrapolating |
| RE53 | RE60 | Peak timing exceeded the causal observation window |
| RE60 | RE43 RE44 | First-pass timing must qualify before attacks can be scored |
| RE54 | RE61 | Continuation produced no second sustained lip state |
| RE61 | RE40 | Two independently verified branches before modulation |
| RE59 | RE62 | An unaveraged point still missed spatial convergence at 512 modes |
| RE58 | XA38 | Cutoff control still came from the host |
| RE57 | XK34 | Move beyond the repeatedly tested position and pin ordering |
| RE56 | XK35 | Amortization cannot speed up a stream of different boards |
| RE55 | RE63 | A matched direct path still missed five strikes |
| RE60 | RE64 | Loaded peak arrives outside the observation window |
| RE64 | RE43 RE44 | Qualify an earlier return before forecasting |
| RE61 | RE65 | Opening curvature produced no second note |
| RE65 | RE40 | Verify distinct branches at matched controls |
| RE63 | RE66 | Independent front inputs missed both held keys |
| XK34 | RE67 | Receiver changed the ordering only in bass |
| XK35 | RE68 | Matrix parity failed |
| RE62 | RE69 | Separate footprint averaging from contact force |
| ARCH01 | RE64 RE65 RE66 RE67 RE68 RE69 | Schedule only |
| ARCH01 | RE60 RE61 RE62 RE63 | Schedule only |
| ARCH01 | RE53 RE54 RE55 RE56 RE57 RE58 RE59 | Schedule only |
| ARCH01 | RE11 RE23 RE27 RE33 RE34 RE35 RE36 RE37 RE40 RE41 RE42 RE43 RE44 RE45 RE46 RE47 RE48 RE49 RE50 RE51 RE52 CORE15 | Schedule only |

## Evidence holds

Run `python scripts/luthier2_queue.py --evidence` alongside the ranked queue.
These rows park open work outside the ready list. Each ID retains its full
checkbox, evidence links and scientific dependencies. Remove an ID from this
table when its input arrives, then rerank and test before checking it off.
CORE12 is a continuing obligation on every adoption. REF21 needs control
engineering and calibration. Neither depends solely on finding a publication.

| IDs | Release condition |
|---|---|
| CORE12 | Apply the playback and substitution checks to each newly adopted mechanism. |
| CORE14 | Complete a blinded, delay-compensated and level-matched hammer listening session. |
| REF03 REF06 | Obtain the missing primary brass boundary and loss assumptions or flute jet, hole and delay equations respectively. |
| REF07 WIND06 | Qualify calibrated double-reed probes, losses, uncertainty and register observations before varying staple loss. |
| REF08 | Verify wind data licenses, calibrated impedances, bore geometry and reference planes. |
| REF10 REF11 REF19 | Verify the outstanding bow, mallet and voice, or piano originals and applicable reuse rights for the relevant study. |
| REF18 MOVE27 MOVE28 | Document Jamaican performers and group-specific sources, then obtain matched grip and support observations or synchronized dance and attack timings. |
| REF21 | Deliver common bow speed in calibrated units without changing load, pressure or gain in either engine. |
| REF24 | Match independent excitation, support, polarity and physical pickup and body observation points. |
| IR80 | Find a reference electric grand exposing measurable pickup clearance. |
| XS02 | Obtain measured course mass, open partials and held-out stopped notes and decays. |
| XS23 | Pair measured bridge impedance and closed stick-slip with independent steady-drive wolf observations. |
| XK16 | Obtain independent strike pitch labels on the same tubes. |
| XK33 | Synchronize measured cross-stick and brush forces with contact velocities. |
| XA31 | Measure blade opening and effective area independently with matched flow. |
| P78a P79a | Obtain real scale-break keys and wound-section geometry, join and bridge-force measurements for the respective trials. |
| P81a P87a | Confirm Plath rights, channels and force alignment before withholding bridge and binaural sessions. |
| P83a | Verify array radius, angles, excitation and rights before directional holdouts. |

## Object model and body review

- [x] ARCH01 Review the object hierarchy and physical body simulations across all families before any retest. [Ownership and decisions](../architecture/physics-instrument-hierarchy.md#arch01-body-ownership) · [Preservation](../architecture/body-preservation.md)

Rows marked `Schedule only` enforce order without adding to downstream reuse counts.
The review followed the runnable experiments. Batch 32 removed only schedule
edges into ARCH01 for unfinished evidence work. For each new retry keep ARCH01
alongside its scientific prerequisites.

  * [x] **Trace ownership.** Map each family from excitation through contact or coupling, body state, radiation and observation. Include offline and playback paths, units, clock, state lifetime, Config and injected collaborators. Trace a complete strike or gesture through each path and identify duplicated or orphaned implementations.
  * [x] **Review the hierarchy.** Compare `PassiveBowedBody → ReducedBowedBody → HollowBowedBody` with `UkuleleBody`, piano boards, bars, membranes and air cavities. For each repeated behavior, name the invariant an abstract parent could enforce and the variation left to each child. Prefer an injected component when only the calculation is shared. Document why distinct physics stay separate.
  * [x] **Organize the simulations.** Propose a coherent module layout by physical responsibility. Give each mechanism one implementation owner and identify its callers. Keep instrument configuration, measurement, historical reference adapters and acceptance scenarios outside the body solver. List concrete moves and extractions in dependency order, with representative tests.
  * [x] **Check preservation.** Apply the [parent extraction guidance](../../.cursor/skills/physics-parent-extraction/SKILL.md) and PMO-13. For any structural change, compare resolved models, internal state and deterministic audio before and after, including alternate block sizes, fresh instances and substituted providers. Keep fitted values, units, backend identities and historical verdicts intact. Record remaining risks and link the evidence before closing ARCH01.

## Retests

Run `python scripts/luthier2_queue.py --retests` to see pending retests and their remaining prerequisites. Review this list after each batch. A prerequisite's verdict prompts review of its evidence. A refuted prerequisite may leave the capability unavailable. Check that the named control works before proceeding and update the dependency if necessary.

For each refuted or inconclusive trial, add a linked checkbox starting with Revisit and the original ID in backticks. Add dependencies for the needed controls in the table above. For a retired question record Retired, its ID in backticks and the reason. Separate evidence of a missing mechanism from measurement limits, insufficient data and a prediction that failed despite adequate tools. Keep the original result, rerun its controls, and freeze a new version before implementing a change. Record what became possible since the first trial. A changed question cannot reverse an earlier verdict. Avoid selecting cases based on which ones the new method wins.

- [x] RE01 Revisit `AIR02` ([jet arrival](luthier2-jet.md)) after WIND05 and P67b. Compare transit alone with a pressure-driven growth proxy plus transit at matched geometry. Retain the reversed edge ordering, both hiss conditions, silence and wrong registers. Validate on new ramps. [Refuted](luthier2-jet-growth.md)
- [x] RE02 Revisit `AIR03` ([reed contact](luthier2-reed.md)) after P71b and P74b. The original 0.0988 dB error made the 0.25 dB improvement impossible. Establish a resolution budget on calibration cases, freeze a feasible absolute accuracy target and hold out a fresh sweep including grazing, leakage and hard closure. [Verified](luthier2-reed-resolution.md)
- [x] RE03 Revisit `AIR04` ([valve peak ties](luthier2-valve.md)) with a plateau-aware estimator, independent endpoint frequencies and an injected bias. [Verified](luthier2-peak.md)
- [x] RE04 Revisit `RE01` ([growth clock](luthier2-jet-growth.md)) after P68b and P69a. Measure feedback growth from pressure envelopes with fixed noise and calibrated jet offset. Compare against the pressure-integral proxy on fresh ramps and retain ties and register misses. [Verified](luthier2-envelope.md)
- [x] RE05 Revisit `RE04` ([short-edge error](luthier2-envelope.md)) with a calibration-matched output-only comparator, separate thresholds per edge, nonlinear growth and fresh seeds and ramps. Preserve the 6 mm regression and test the magnitude of the 10 mm lead. [Refuted](luthier2-curvature.md)
- [x] RE06 Revisit `L2-W01` with bounded offline weight increments on the full CORE05 phase grid. [Verified](luthier2-minimax.md)
- [x] RE07 Revisit `RE05` ([pressure curvature](luthier2-curvature.md)) after XA20. Model time-varying output lag on new seeds and ramps. Require per-edge improvement over matched output and retain sign and magnitude errors. [Refuted](luthier2-lag-curve.md)
- [x] RE08 Revisit `MOVE21` with four energy substeps per frame at fixed pedal timing and tolerance. [Verified](luthier2-keyboard.md)
- [x] RE08b Revisit `XK06` in the same RE08 run. Retain all key, board and pad work limits. [Verified](luthier2-keyboard.md)
- [x] RE09 Revisit `RE07` ([changing lag](luthier2-lag-curve.md)) after XA21. Predict short-edge crossings with a separate direct residual, test on fresh ramps and seeds and preserve every edge, sign and magnitude gate. [Refuted](luthier2-hiss.md)
- [x] RE10 Revisit `P62a` with an analytical zero-reactance control and a numerical resolution floor. [Verified](luthier2-bell-load.md)
- [ ] RE11 Revisit `RE09` only after RE44 demonstrates better dry onset prediction at both aims. [XA22 and its replication](luthier2-dry-onset.md) failed. Keep both aims, the separate-power control and all per-edge and lead limits on fresh seeds and ramps.
- [x] RE12 Revisit `XA22` with seed-balanced timing offsets for both predictors. [Refuted](luthier2-dry-onset.md)
- [x] RE13 Revisit `XA22` without offsets on a larger new grid and all three grids combined. [Refuted](luthier2-dry-onset.md)
- [x] RE14 Revisit `RE12` when early jet turbulence can be measured independently. Test whether pre-onset excitation predicts seed-specific timing errors without using output crossings. [Refuted](luthier2-jet-forecast.md)
- [x] RE15 Revisit `RE13` with a forecast from pre-onset jet information and the same matched dry gates. Require independent and pooled success before RE11. [Refuted](luthier2-jet-forecast.md)
- [x] RE16 Revisit `XK30` with owned keyboard state, two block sizes and independent PCM parity. [Verified](luthier2-playback-coverage.md)
- [x] RE17 Revisit `XS01` with two block sizes, exact PCM16 and a 1e−12 numerical limit. [Verified](luthier2-playback-coverage.md)
- [x] RE18 Revisit `RE14` using 1310 Hz prefix magnitude at fixed cutoff with shuffled seeds and independent ramps. [Refuted](luthier2-jet-phase.md)
- [x] RE19 Revisit `RE15` with phase-sensitive prefix prediction. Require improvement at both aims independently on fresh and pooled attacks before RE11. [Refuted](luthier2-jet-phase.md)
- [x] RE20 Revisit `CORE08` with simultaneous floating-point bridge and device signals and a PCM16 sensitivity sweep across excitations. [Verified](luthier2-playback-fidelity.md)
- [x] RE21 Revisit `REF14` on piano with locked smooth correction across unseen registers and strikes separately. [Refuted](luthier2-smooth-transfer.md)
- [x] RE22 Revisit `REF14` on guitar with matched pitches on different courses and a separate within-course pitch sweep. [Refuted](luthier2-smooth-transfer.md)
- [ ] RE23 Revisit `REF14` on cello with harmonic rejection during calibration and disjoint stopped pitches and bow speeds.
- [x] RE24 Revisit `CORE10` after piano stage profiling. Verify effective kit blocks of 2048 and 1024 during rendering and repeat the kit timings. Retain both controls and holdouts, balance run order and preserve the two-second gate. Kit verified, piano missed the budget. [Refuted](luthier2-history.md)
- [x] RE25 Revisit `RE18` with pre-onset growth ratios and shuffled and ramp-only controls. [Refuted](luthier2-joint-forecast.md)
- [x] RE26 Revisit `RE19` with pressure-relative phase on independent and pooled grids, retaining all gates before RE11. [Refuted](luthier2-joint-forecast.md)
- [x] RE27 Revisit `RE21` with independently measured receiver transfer and disjoint registers and strike velocities. [Refuted](luthier2-piano-retries.md)
- [x] RE28 Revisit `RE22` with fixed saddle distance and independently withheld same-pitch course pairs. [Refuted](luthier2-saddle-distance.md)
- [x] RE29 Revisit `RE25` with incoming wave growth after RE39, keeping matched ramp, rotated and net pressure controls on fresh attacks. [Refuted](luthier2-incoming-forecast.md)
- [x] RE30 Revisit `RE26` with incoming wave phase after RE39. Require fresh and pooled success at both aims, including rotated and net pressure controls, before RE11. [Refuted](luthier2-incoming-forecast.md)
- [x] RE31 Revisit `P03b` using bounded offline increments on the original cases and two additional starts. Preserve all five domains and both drives. [Verified](luthier2-history.md)
- [x] RE32 Revisit `XA26` with a causal reconstruction that compensates staggered pressure sampling. Preserve all pulse controls, withhold new widths and verify direction on the intact host before using return features. [Refuted](luthier2-wave-retry.md)
- [x] RE33 Revisit `CORE02` after caching immutable geometry and mass factors. Keep the uncached dense control and report cold and repeated costs separately. [Refuted](luthier2-cost-retries.md)
- [x] RE34 Revisit `P02b` with receiver-aware mode selection at fixed interpolation order and new observation positions across all registers. [Refuted](luthier2-piano-retries.md)
- [x] RE35 Revisit `RE24` with a qualified radiation reduction on both piano keys and additional held gestures. Preserve the two-second gate, edit errors and counterbalanced sessions. [Verified](luthier2-edit-cost.md)
- [ ] RE36 Revisit `RE28` once course pickup and body transfer have independent measurements. Hold out new pitch pairs, preserve the 130 mm control and require all gates on both members.
- [x] RE37 Revisit `IR59` after XA27 with frequency-dependent radiation and isolated drive on the original and unseen Brazz attacks. Retain onset, register and brightness limits. [Refuted](luthier2-drive-retries.md)
- [x] RE38 Revisit `IR65` after XA28. Reproduce the held Trombolese pressure crossing and a fresh sweep with sustained register checks. [Verified](luthier2-register-tracks.md)
- [x] RE39 Revisit `RE32` after XA29 with matched pressure and flow apertures. Keep all pulse, work and phase limits on intact and new attacks. [Verified](luthier2-face-clock.md)
- [ ] RE40 Revisit `XA05` after XA30, RE51, RE54, RE61 and RE65 on independently established competing branches. Retain identical modulation and equal output level variation.
- [ ] RE41 Revisit `P71a` after XA31. Preserve release, displacement flow and peak limits on new and old openings.
- [x] RE42 Revisit `P70b` after XA32 with all original phase, minimum and upper peak requirements, plus unseen spacing. [Verified](luthier2-air-retries.md)
- [ ] RE43 Revisit `RE29` after XA33, XA36, XA37, RE52, RE53, RE60 and RE64 with delay-aligned incoming growth on fresh attacks. Preserve net pressure, rotated, ramp and jet controls at both aims.
- [ ] RE44 Revisit `RE30` after XA33, XA36, XA37, RE52, RE53, RE60 and RE64 with a tracked return carrier. Require both aims and both fresh and pooled success before RE11.
- [x] RE45 Revisit `XK02` after XK31 with independent pitches, modal convergence and matched transferred work. Keep the original upper-band and felt-memory gates. [Refuted](luthier2-piano-retries.md)
- [x] RE46 Revisit `XK10` after XK32 with carrier tracking, the original matched-band controls and additional unseen keys and noise seeds. [Verified](luthier2-piano-retries.md)
- [x] RE47 Revisit `XS04` ([release transients](luthier2-string-release.md)) after XS22. Keep both pulls, signed impulses and the 0.1 Hz threshold. Test additional pulls without selecting for shift size. [Verified](luthier2-drive-retries.md)
- [ ] RE48 Revisit `XS14` ([wolf bursts](luthier2-cello-motion.md)) after XS23. Preserve both resonance centers, pitch sweep, uncoupled control and burst criteria, then test held pitches.
- [ ] RE49 Revisit `P03d` ([rim work](luthier2-drum-drive.md)) after XK33. Retain the one and eight millisecond pulses, one microjoule minimum, silent controls and disconnected wires. Hold out additional measured strikes.
- [x] RE50 Revisit `NF14` ([vent extrema](luthier2-vent-sweep.md)) after XA34. Preserve the closed-hole tie at 0.5 Hz, the three open patterns and complex limits. Reserve a second tube geometry for the finer comparison. [Verified](luthier2-air-retries.md)
- [x] RE51 Revisit `XA30` ([register map](luthier2-branch-map.md)) after ARCH01 with an independently qualified multi-resonance lip load. Retain late stability, harmonic exclusions and reed controls. Require distinct sustained notes at one tuning and fingering before RE40. [Refuted](luthier2-drive-retries.md)
- [x] RE52 Revisit `XA37` ([timing coverage](luthier2-jet-search.md)) after ARCH01 with a calibrated travel reference and a separate incoming wave observation. Preserve noise and ambiguity limits and require usable development readings in every group before RE43 or RE44. [Refuted](luthier2-air-retries.md)

- [x] RE53 Revisit `RE52` ([jet travel](luthier2-air-retries.md)) with an independently bracketed return beyond the 32-frame boundary, isolated incoming observation and causal support. Keep all adverse, ambiguity and development coverage gates before RE43 and RE44. [Refuted](luthier2-jet-return.md)
- [x] RE54 Revisit `RE51` ([stepped load](luthier2-drive-retries.md)) by continuing distinct initial lip states to one fixed tuning and fingering. Require two sustained nonharmonic branches with original late stability and reed controls before RE40. [Refuted](luthier2-brass-continuation.md)
- [x] RE55 Revisit `RE27` ([microphone](luthier2-piano-retries.md)) with simultaneous independent bridge drive and board radiation for each key. Match the physical input port before testing disjoint strikes. Keep dry and R01 limits. [Refuted](luthier2-piano-boundaries.md)
- [x] RE56 Revisit `RE33` ([assembly costs](luthier2-cost-retries.md)) with independent batched timings across board edits and changed strings. Separate cold time, retained bytes and break-even reuse counts. Preserve the uncached comparisons and accuracy gates. [Verified](luthier2-edit-cost.md)
- [x] RE57 Revisit `RE34` ([mode selection](luthier2-piano-retries.md)) with complex cross-mode interference across the band. Reserve new receivers. Preserve linear order, mode budget and both pin comparisons. [Refuted](luthier2-piano-boundaries.md)
- [x] RE58 Revisit `RE37` ([hybrid attacks](luthier2-drive-retries.md)) with synchronized pre-diode drive and blockwise cutoff observations. Keep both fresh and original brightness, onset and register gates. [Verified](luthier2-brass-continuation.md)
- [x] RE59 Revisit `RE45` ([coupled loading](luthier2-piano-retries.md)) after bracketing point-contact convergence beyond 192 modes. Keep modes 17–32, two pitches, matched work, release, memory and width gates. [Refuted](luthier2-piano-boundaries.md)

- [x] RE60 Revisit `RE53` ([jet return](luthier2-jet-return.md)) after isolating the first pass with frozen jet feedback, a known lossless path and a matched outgoing pulse. Then restore the load and require the original causal support, negative controls and coverage before RE43 or RE44. [Refuted](luthier2-first-pass.md)
- [x] RE61 Revisit `RE54` ([lip states](luthier2-brass-continuation.md)) with independently qualified bore spacing and a lip opening law checked against two pressure branches. Retain fixed tuning, fingering, level, stability and nonharmonic separation before RE40. [Refuted](luthier2-brass-controls.md)
- [x] RE62 Revisit `RE59` ([hammer contact](luthier2-piano-boundaries.md)) with an independent traveling-wave reference for the point limit. Keep both finite patches, signed contact work, the two pitches, upper band, memory and rebound gates. [Refuted](luthier2-piano-forces.md)
- [x] RE63 Revisit `RE55` ([isolated board](luthier2-piano-boundaries.md)) after separately measuring front bearing and action rail forces alongside bridge motion. Preserve direct-only replay and the ten dry and R01 comparisons. Reserve new keys and strikes before adding any path. [Refuted](luthier2-piano-forces.md)

- [ ] RE64 Revisit `RE60` with a first-reflection marker separated from outgoing leakage. Check known lossless junctions before restoring load. Retain 0–32 frames, both aims, ramps and negative controls.
- [ ] RE65 Revisit `RE61` using independently measured pressure and opening curves to select self-sustaining branches. Require distinct matched notes with unchanged tuning, level, stability and fingering before RE40.
- [ ] RE66 Revisit `RE63` with native bearing motion coupled to wire velocity and board reaction. Check phase and work before scoring the same fourteen strikes against all baselines.
- [ ] RE67 Revisit `XK34` with pressure-weighted mode selection. Reserve directions and positions independently and retain string mobility controls across all registers.
- [ ] RE68 Revisit `XK35` preserving cubic weight rounding and exact matrix identity while timing setup on changing boards. Retain response parity.
- [ ] RE69 Revisit `RE62` by replaying a frozen force across both footprints before restoring feedback. Measure spatial attenuation separately from force redistribution at both pitches. Preserve the negative coupled result.

Retired `RE57` for the specified 64 and nine linear pins and ten-mode budget. Three selection rules contradict the same ordering. [XK34](#family-follow-ups) changes the physical receiver and tests a separate prediction.

- [CORE04](luthier2-cold.md) revisits [S01](luthier2-experiments.md#l2-s01-and-s02--rosin-memory-and-slip-onset) with finer timing. [CORE05](luthier2-fade.md) revisits [W01](luthier2-experiments.md#l2-w01--switching-component-faults) with a phase sweep and absolute bounds.

## Ranked trials

The number matches the row within each linked table. The tables contain the comparison cases and proposed gates. The [first six priorities](luthier2-review.md#first-six-comparisons-across-families) describe the original ranking before dependency analysis.

### [Strings](luthier2-review-strings.md#ranked-experiments)

- [x] STR01 Test a saddle-fixed hand across six courses and four frets. Inspect signed pluck nulls before pickup weighting. [Verified](luthier2-hand.md)
- [x] STR02 Measure old motion removed at finger landing, then finite pull and release. [Verified](luthier2-landing.md)
- [x] STR03 Measure signed transfer to an idle string and loading of the donor against G02. [Verified](luthier2-transfer.md)
- [x] STR04 Close the single-string bow loop and map onset and loss of stable slip. [Verified](luthier2-slip.md)
- [x] STR05 Locate the bass board collision threshold and measure decay. [Verified](luthier2-collision.md)
- [x] STR06 Measure hair shear along the contact with RB01 normal load held fixed. [Verified](luthier2-shear.md)
- [x] STR07 Validate paired-course beating, then pedal retuning of a ringing harp string. [Verified](luthier2-harp.md)

### [Struck instruments](luthier2-review-struck.md#ranked-experiments)

- [x] HIT01 Compare second hammer impulses at opposite wire velocities and equal displacement. [Verified](luthier2-contact-results.md#hit01--second-hammer-impulse)
- [x] HIT02 Test moving mallet contact against fitted pulses over tip hardness and speed. [Verified](luthier2-mallet.md)
- [x] HIT03 Predict tom nodes with a finite spatial force before adding shell or air. [Verified](luthier2-contact-results.md#hit03--finite-tom-strike)
- [x] HIT04 Separate common and differential decay of two bridge-coupled wires. [Verified](luthier2-unison.md)
- [x] HIT05 Measure partial-specific damping at fractional pedal positions. [Verified](luthier2-damper.md)
- [x] HIT06 Sweep tube tuning and compare one-way and reciprocal bar mobility. [Verified](luthier2-resonator.md)
- [x] HIT07 Drive an isolated tom and measure snare-wire motion only through connected paths. [Verified](luthier2-snare.md)
- [x] HIT08 Test pedal-only contact between two moving hat rims. [Verified](luthier2-hats.md)
- [x] HIT09 Test delayed high-frequency transfer after a strong crash against a converged plate solution. [Verified](luthier2-crash.md)

### [Air, voice and electronics](luthier2-review-air.md#ranked-experiments)

- [x] AIR01 Match the first resonance and predict held-out peaks with explicit tone holes. [Verified](luthier2-holes.md)
- [x] AIR02 Compare jet travel time and prescribed onset under breath ramps. [Refuted](luthier2-jet.md)
- [x] AIR03 Vary reed contact progressively at fixed bore and pressure. [Refuted](luthier2-reed.md)
- [x] AIR04 Compare valve crossfades and power-normalized return through partial openings. [Refuted](luthier2-valve.md)
- [x] AIR05 Measure demand on a sounding pipe or drone through a shared air supply. [Verified](luthier2-supply.md)
- [x] AIR06 Vary free-reed clearance and measure onset and bend limits in both directions. [Verified](luthier2-clearance.md)
- [x] AIR07 Track tract antiresonances under nasal opening with fixed excitation. [Verified](luthier2-tract.md)
- [x] AIR08 Measure coherent leakage across keys sharing tonewheels. [Verified](luthier2-wheel.md)
- [x] AIR09 Separate FM feedback history from envelope cadence across block boundaries. [Verified](luthier2-feedback.md)

### [Shared bodies and capture](luthier2-review.md#shared-mechanics-and-capture)

- [x] BODY01 Prevent mode swaps at crossings using shape overlap and degenerate subspaces. [Verified](luthier2-tracking.md)
- [x] BODY02 Compare equal-area apertures with different effective neck lengths. [Verified](luthier2-aperture.md)
- [x] BODY03 Follow a moving surface defect through changes in speed, stops and reversals. [Verified](luthier2-defect.md)
- [x] BODY04 Test directional cancellation and addition from signed delayed surface sources. [Verified](luthier2-direction.md)

## Player technique

See [player motion and contact](luthier2-technique.md) for the measurement design and [comparison table](luthier2-technique.md#technique-comparisons) for each row. Reuse the MOVE01 and MOVE02 controls for follow-ups. Share only the event clock and frozen inputs. Use the results to extend STR01, HIT01, HIT08 and the wind trials.

### Drummer hands and feet

- [x] MOVE01 **Four-limb assignment** — Assign simultaneous hand and foot actions on a declared kit. [Verified](luthier2-limb.md)
- [x] MOVE02 **Reach and recovery** — Move a tom while keeping the strike sequence fixed. [Verified](luthier2-reach.md)
- [x] MOVE03 **Sticking and preparation** — Compare greedy sticking with planning through the next accent. [Verified](luthier2-sticking.md)
- [x] MOVE04 **Stick path and posture** — Compare crossed and open-handed approaches to the same hat and snare. [Verified](luthier2-stroke.md)
- [x] MOVE05 **Grip and rebound** — Repeat a stroke with a free or checked rebound. [Verified](luthier2-rebound.md)
- [x] MOVE06 **Impact geometry** — Move the tip from center toward rim and then change stick angle separately. [Verified](luthier2-stroke.md)
- [x] MOVE07 **Rolls and flams** — Separate independent grace strokes from rebounds and buzz rolls. [Verified](luthier2-stroke.md)
- [x] MOVE08 **Hand damping** — Reserve a hand for a choke or a held finger on a drum head. [Verified](luthier2-coordination.md)
- [x] MOVE09 **Kick technique** — Compare heel-up and heel-down trajectories, then buried and released beaters. [Verified](luthier2-kick.md)
- [x] MOVE10 **Hat foot** — Separate silent closure, foot chick and rapid-release splash. [Verified](luthier2-pedal.md)
- [x] MOVE11 **Shared feet** — Check double kick, hat pressure and pedal transfers. [Verified](luthier2-coordination.md)
- [x] MOVE12 **Hand and foot timing** — Sweep the stick strike through pedal closure and reopening. [Verified](luthier2-recovery.md)

### String players

- [x] MOVE13 **Picking hand** — Move the pick along the string between attacks. [Verified](luthier2-strum.md)
- [x] MOVE14 **Strum motion** — Carry one compliant pick across multiple courses. [Verified](luthier2-strum.md)
- [x] MOVE15 **Fretting hand** — Compare held fingers, substitution, shifts and barre reach. [Verified](luthier2-fretting.md)
- [x] MOVE16 **Legato and muting** — Separate slide, bend, hammer-on, pull-off and palm mute. [Slide and bend controls](luthier2-slide.md) are ready. [Verified](luthier2-legato.md)
- [x] MOVE17 **Bow travel** — Budget finite hair length through slurs and reversals. [Verified](luthier2-bow-travel.md)
- [x] MOVE18 **Bow coordination** — Coordinate both hands during string crossings and double stops. [Verified](luthier2-bow-travel.md)
- [x] MOVE19 **Bouncing and plucking** — Compare off-string bounce and a switch from arco to pizzicato. [Verified](luthier2-bow-travel.md)

### Keyboard and mallet players

- [x] MOVE20 **Keyboard hand** — Plan finger substitution, span, key travel and repeated notes. [Verified](luthier2-keyboard.md)
- [x] MOVE21 **Keyboard feet** — Track sustain, sostenuto and soft-pedal travel against key release. [Refuted](luthier2-keyboard.md)
- [x] MOVE22 **Mallet grip** — Test two-mallet travel and four-mallet span changes in a separate study. [Verified](luthier2-grip.md)

### Wind players

- [x] MOVE23 **Wind fingers** — Stagger hole or valve movements at constant breath. [Verified](luthier2-wind-gesture.md)
- [x] MOVE24 **Brass and breath** — Coordinate slide or valve travel with tongue and lip timing. [Verified](luthier2-wind-gesture.md)

### Whole-player coordination

- [x] MOVE25 **Coordination** — Change the sticking while both pedal tasks stay fixed. [Verified](luthier2-coordination.md)
- [x] MOVE26 **Effort and recovery** — Repeat matched movement patterns before and after a rest. [Verified](luthier2-recovery.md)

- [ ] MOVE27 [Jamaican Jonkonnu](luthier2-sources.md#jamaican-jonkonnu) — Measure damping at fixed strike with documented support and hand occupancy during movement. [Blocked on matched strikes](luthier2-jonkonnu.md)
- [ ] MOVE28 [Jamaican Jonkonnu](luthier2-sources.md#jamaican-jonkonnu) — Test whether dancer cues predict ensemble attacks beyond shared pulse, separately by group. [Blocked on group timing](luthier2-jonkonnu.md)

## Wind comparisons

Use the [eight comparison designs](luthier2-review-air.md#first-comparisons-for-brass-and-woodwinds) as cross-checks for the A trials. Keep the same pressure plane, sign and flow units throughout.

- [x] WIND01 Distinguish area errors from length errors and qualify the complex impedance reader. [Verified](luthier2-bore.md)
- [x] WIND02 Compare growth thresholds, register errors and failed attacks in lip and reed models. [Verified](luthier2-onset.md)
- [x] WIND03 Account for valve storage, losses and moving-boundary work in slide reversals. [Verified](luthier2-trombone.md)
- [x] WIND04 Separate vent suppression, cone geometry and reed changes under cross fingering. [Verified](luthier2-vent.md)
- [x] WIND05 Separate jet travel, passive tuning and membrane feedback. [Verified](luthier2-jet-growth.md)
- [ ] WIND06 Calibrate a narrow bore and vary staple loss independently of cone geometry. [Blocked on REF07](luthier2-probe-loads.md)
- [x] WIND07 Measure free-reed side flow near zero displacement on both sides of the plate. [Verified](luthier2-clearance.md)
- [x] WIND08 Distinguish changing bell load from moving the listener. [Verified](luthier2-bell-load.md)

## Shared work

The [earlier inventory](luthier2-experiments.md#integration-and-validation-inventory) records completed numerical checks. The [spike goals](luthier2-physical-modeling-families.md#success-criteria-for-the-spike) and [modeler gaps](luthier2-modeler.md#what-to-measure-next) still need the following evidence.

- [x] CORE01 Compare a shared preview basis with register-specific pruning during overlapping decays. Score quiet bands and state continuity. [Verified](luthier2-preview.md)
- [x] CORE02 Benchmark L2-B01 sparse pins against dense ports for simultaneous loads, runtime and peak memory. [Refuted](luthier2-ports.md)
- [x] CORE03 Test L2-C01 filtering beyond the contact budget, including tail and group delay. Evaluate audibility separately from rejection. Listener check in CORE14. [Verified numerically](luthier2-bandwidth.md)
- [x] CORE04 Revisit `L2-S01` — repeat the inconclusive cold case at finer resolution and isolate torsion from heating after STR04. [Verified](luthier2-cold.md)
- [x] CORE05 Revisit `L2-W01` — test the refuted fade at multiple switch phases with a frozen absolute limit. Keep the original failed result. [Verified](luthier2-fade.md)
- [x] CORE06 Test fault identity across reordered events, severity sweeps and zero-wear parity for guitar and bars. [Verified](luthier2-history.md)
- [x] CORE07 Validate component provenance through assembly, request serialization, export, equipment selection and replay. [Verified](luthier2-lineage.md)
- [x] CORE08 Pair detailed and playable guitar models. Time construction changes through studio playback against the original one-to-two-second target. [Refuted](luthier2-playback-budget.md)
- [x] CORE09 Repeat the preview and detailed comparison on bowed playback with identical gesture controls. [Verified](luthier2-playback-budget.md)
- [x] CORE10 Repeat on piano, bars and kit separately. Preserve independent state budgets, timing and held-out errors for each. [Refuted on piano, original kit control invalid](luthier2-playback-fidelity.md)
- [x] CORE11 Test construction and replay for equipment lacking standalone modeling requests, including cello, bass and drums. [Verified](luthier2-playback-fidelity.md)
- [ ] CORE12 Verify injected substitutes, fresh state, determinism, block invariance and unchanged legacy defaults for each adopted mechanism. [Partial coverage of 12 cases](luthier2-playback-coverage.md) [Eight additional session checks](luthier2-control-audit.md)

- [x] CORE13 Profile hammer contact, wire evolution, sympathy and radiation separately on full piano gestures. Measure instrumentation overhead. Wire dominance failed. [Refuted](luthier2-history.md)
- [ ] CORE14 Run a level-matched, blinded listening test on the CORE03 original and filtered hammer contacts with delay compensated. Keep audible detection separate from measured stop-band rejection. [Blinded kit prepared, listening pending](luthier2-control-audit.md)
- [x] CORE15 Revisit `CORE13` by timing board kernel creation and convolution separately. Test a cheaper alternative against unchanged output and natural release. [Verified](luthier2-cost-retries.md)

## Reference investigations

- [x] REF01 Resolve [trumpet column ambiguity](luthier2-sources.md#brass-geometry-and-response-data) by regenerating the hose example with explicit units, solver version and phase convention. [Verified](luthier2-bore-controls.md)
- [x] REF02 Qualify the cylinder response, valve graph and flare dimensions independently. Preserve unsupported cases. [Verified](luthier2-bore-controls.md)
- [ ] REF03 Check primary [brass literature](luthier2-sources.md#brass-literature-to-verify) for boundary assumptions, loss laws, valve geometry and identification limits. [Partial](luthier2-brass-evidence.md) [Primary evidence and limits](luthier2-brass-primary.md) [Boundary assumptions checked](luthier2-wind-literature.md)
- [x] REF04 Verify [ACMT versions and clarinet controls](luthier2-sources.md#woodwind-geometry-controls-and-reed-references), including step count, pitch labels and hole encoding. [Verified](luthier2-hole-network.md)
- [x] REF05 Separate assumed sheng geometry from measured reed parameters. Verify the reduced clarinet stability derivation. [Verified](luthier2-reed-motion.md)
- [ ] REF06 Trace the [flute papers](luthier2-sources.md#flute-references) to original jet, hole and delay equations. [Primary equations outstanding](luthier2-turbulence.md) [Propagation convention verified](luthier2-wind-literature.md)
- [ ] REF07 Qualify [oboe and bassoon probe data](luthier2-sources.md#double-reed-references), pressure losses, ordinary and overblown observations and uncertainty. [Calibration and uncertainty missing](luthier2-reference-qualification.md) [Access recheck](luthier2-reed-geometry.md#ref07--empirical-calibration-remains-open) [Probe requirements and access](luthier2-double-probes.md) [Three-standard control only](luthier2-probe-loads.md)
- [ ] REF08 Locate calibrated [UNSW impedance and Edinburgh bore data](luthier2-sources.md#wind-data-and-software-leads). Verify licenses and reference planes. [Partial](luthier2-brass-evidence.md) [Workbook and geometry leads](luthier2-brass-primary.md) [Five bell sections cross-checked](luthier2-wind-literature.md)
- [x] REF09 Verify [piano bibliography](luthier2-sources.md#reading-beyond-repositories) for scale, wound stiffness, felt, axial motion and air coupling. [Bibliography verified, empirical constants unqualified](luthier2-piano-evidence.md)
- [ ] REF19 Verify full piano primary texts and rights for measurement reuse before adopting empirical constants from [REF09](luthier2-piano-evidence.md). [Primary texts and rights outstanding](luthier2-reference-qualification.md) [Primary access blocked](luthier2-piano-wire.md) [Additional primary leads](luthier2-piano-sources.md) [Measured and inferred rows](luthier2-piano-eligibility.md)
- [ ] REF10 Resolve conflicting [bow citations](luthier2-review-strings.md#following-the-references-one-level-further) and verify finite-width and thermal benchmarks. [Two material records checked](luthier2-bow-recovery.md). Need original pagination, conditions and measurement rights. [Cambridge records located](luthier2-string-evidence.md)
- [ ] REF11 Check [bar and mallet originals](luthier2-review-struck.md#following-the-references) and the vocal tuning and radiation [paper leads](luthier2-review-air.md#following-the-references). [Bibliographies checked](luthier2-bar-bending.md). Need the original texts and the Silva erratum before using constants. [Implementation leads](luthier2-wind-literature.md)
- [x] REF12 Requalify [existing cello, percussion, violin and bar evidence](luthier2-sources.md#existing-submediant-studies) with original holdouts and dimensional errata. [Archive audit](luthier2-legacy-evidence.md)
- [x] REF13 Verify [R01 archive availability and hashes](luthier2-sources.md#r01-internal-calibration). Keep missing evidence explicit and new captures separately identified. [Verified](luthier2-archive.md)
- [x] REF14 Test the four R01 matches on held-out pitches, dynamics or surface speeds, one report per instrument. Keep observation filters out of mechanical inference. [Refuted](luthier2-holdouts.md)
- [x] REF15 Classify each registered project for direct comparison, including shared ancestry, permitted use and build reproducibility. Keep restricted sources concept-only. [Classified 85 projects](luthier2-comparison-inventory.md)
- [x] REF16 For each eligible engine add a separate linked task for an internal reference fixture and native instrument reproduction with matched controls. For tools preserve a numerical fixture instead. [Registered 51 comparisons](luthier2-comparison-inventory.md)
- [x] REF17 Follow new citations and repeat family searches. Add a project block, evidence status and corresponding gap checkboxes in the same commit. [Three studies added](luthier2-sources.md#algo-piano)
- [ ] REF18 **Jamaican Junkanoo (Jonkonnu, John Canoe)** — Start with Jamaican performers’ accounts and documented performances. Record the community, period, ensemble roles and instrument construction. Investigate how players hold and play each instrument while moving and how musicians and dancers cue one another. Distinguish local variations from Bahamian Junkanoo. Add sources and recording rights to the [register](luthier2-sources.md) and propose testable modeling gaps. [Interviews located, access pending](luthier2-sources.md#jamaican-jonkonnu) [Access and rights follow-up](luthier2-jonkonnu.md) [Contextual records only](luthier2-jonkonnu.md)

- [x] REF20 Separate stationary observation from note-specific spectral lines on known synthetic filters. Verify identity and equal-gain controls and freeze smooth envelope extraction before new captures. [Verified](luthier2-reference-controls.md)

- [ ] REF21 Establish a shared calibrated bow-speed control independent of pressure and gain for the native cello and PMS before RE23. ReturningBow has a speed probe but the native cello performance does not carry calibrated speed into the reference renderer. [Manual travel changes load](luthier2-bow-speed.md) [Expression also changes pre-slip gain](luthier2-string-evidence.md)

- [x] REF22 Separate key-dependent motion and receiver coloration with simultaneous bridge and output measurements under known excitation. CORE13 records stage timing only. The direct board capture supplies taps missing from the two output-only references. [Verified](luthier2-piano-ports.md)
- [x] REF23 Validate metre-to-speaking-length conversion and matched fixed saddle distance across Pajupilli and native fretted courses. [Verified](luthier2-saddle-distance.md)
- [ ] REF24 Separate course pickup response from body transfer under independently measured excitation. Verify support, polarity and physical observation point on both guitar models. [Pickup and body points incompatible](luthier2-string-ports.md)

## External comparisons

[REF16 inventory](luthier2-comparison-inventory.md) IDs share their numeric suffix with the source projects. Each IR task requires an internal external fixture **and** a native instrument reproduction with matched controls. Each NF task requires a numerical fixture with units, signs and tolerances. Confirm rights, pin a reproducible build, capture twice and reserve an independent control before testing. Leave conditional candidates open until those checks succeed. Record fixture reproduction separately from held-out transfer. Group shared ancestry when interpreting evidence. Hold rows have no build task.

- [x] IR02 [Resonant Grand](luthier2-sources.md#resonant-grand) — Piano key 60, two unseen pitches and two new strike velocities. [Calibration reproduced](luthier2-holdouts.md)
- [x] IR03 [PMS](luthier2-sources.md#pms) — Cello D3 and four stopped pitches on the same string. [Calibration reproduced](luthier2-holdouts.md)
- [x] IR04 [Pajupilli](luthier2-sources.md#pajupilli) — Open A2 and five held-out courses. [Calibration reproduced](luthier2-holdouts.md)
- [x] IR05 [DustyTable](luthier2-sources.md#dustytable) — Empty groove at 33⅓ and 45 rpm. [Calibration reproduced](luthier2-holdouts.md)
- [x] IR06 [stk](luthier2-sources.md#stk) — Bowed string, change pressure at fixed bow speed. [Verified](luthier2-reference-controls.md)
- [x] IR08 [ness](luthier2-sources.md#ness) — String network, hold out a moving finger trajectory. [Verified](luthier2-bow-spatial.md)
- [x] IR10 [ddsp-piano](luthier2-sources.md#ddsp-piano) — Piano note with unseen strike intensity and register. [Verified](luthier2-piano-partials.md)
- [x] NF14 [OpenWInD](luthier2-sources.md#openwind) — Impedance extrema with an unseen fingering. [Refuted](luthier2-vent-sweep.md)
- [x] NF15 [jaxdiffmodal](luthier2-sources.md#jaxdiffmodal) — Modal gradient with an unseen contact position. [Verified](luthier2-ports.md)
- [x] NF16 [flamo](luthier2-sources.md#flamo) — Delay network decay per second after changing lengths. [Verified](luthier2-ports.md)
- [x] NF17 [ddsp](luthier2-sources.md#ddsp) — Attack smearing and tail errors against synthetic spectra. [Verified](luthier2-bandwidth.md)
- [x] NF18 [chowdsp_wdf](luthier2-sources.md#chowdsp_wdf) — Port wave and stored energy after an impedance change. [Verified](luthier2-circuits.md)
- [x] NF19 [VKPlate](luthier2-sources.md#vkplate) — Plate eigenvectors up to sign on a common spatial grid. [Verified](luthier2-bar-bending.md)
- [x] NF20 [magpie-python](luthier2-sources.md#magpie-python) — Modal identification against unseen mode indices. [Verified](luthier2-bar-bending.md)
- [x] NF21 [VKGong](luthier2-sources.md#vkgong) — Gong mode conversion versus launch energy. [Verified](luthier2-gong-motion.md)
- [x] IR22 [ChowKick](luthier2-sources.md#chowkick) — Kick resonator, hold out excitation duration. [Verified](luthier2-drum-drive.md)
- [x] NF23 [BYOD](luthier2-sources.md#byod) — Scanner tap weights and stereo phase. [Verified](luthier2-circuits.md)
- [x] NF24 [WaveDigitalFilters](luthier2-sources.md#wavedigitalfilters) — Capacitor state between unequal pulses. [Verified](luthier2-circuits.md)
- [x] IR26 [setBfree](luthier2-sources.md#setbfree) — Tonewheel key, hold out drawbar position and foldback. [Verified](luthier2-pipe-ranks.md)
- [x] IR27 [dexed](luthier2-sources.md#dexed) — FM patch, change one feedback index and group results with P28. [Verified](luthier2-choir-source.md)
- [x] IR28 [music-synthesizer-for-android](luthier2-sources.md#music-synthesizer-for-android) — FM operator pair at fixed ratio with a held-out attack. [Verified](luthier2-choir-source.md)
- [x] IR29 [violino](luthier2-sources.md#violino) — Bow junction, sweep sticking pressure alongside P06. [Verified](luthier2-bow-return.md)
- [x] IR30 [GuitarPhys](luthier2-sources.md#guitarphys) — Guitar slide at two release speeds across a fret. [Verified](luthier2-string-release.md)
- [x] IR31 [GayageumSynth](luthier2-sources.md#gayageumsynth) — Gayageum pluck with a held-out movable bridge setting. [Verified](luthier2-pluck-transfer.md)
- [x] IR34 [qiano](luthier2-sources.md#qiano) — Hammer contact, hold out escape time at fixed impact. [Verified](luthier2-felt-contact.md)
- [x] NF35 [fan455 piano synthesis](luthier2-sources.md#fan455-piano-synthesis) — Board force and velocity at held-out mesh positions. [Verified](luthier2-piano-support.md)
- [x] IR39 [Voc](luthier2-sources.md#voc) — Vocal tract, hold out an obstruction release time. [Verified](luthier2-tract-motion.md)
- [x] IR41 [Openhorn](luthier2-sources.md#openhorn) — Wind start at a held-out pressure with register checks. [Verified](luthier2-brass-starts.md)
- [x] IR43 [Aulos](luthier2-sources.md#aulos) — Wind pipe re-entry with residual motion. [Verified](luthier2-pipe-reentry.md)
- [x] IR44 [Tao](luthier2-sources.md#tao) — Vibrating grid at an off-node strike. [Verified](luthier2-palm-motion.md)
- [x] IR46 [Los Platos](luthier2-sources.md#los-platos) — Cymbal strike and choke at a held-out pressure. [Verified](luthier2-cymbal-motion.md)
- [x] IR48 [FM1 Fimba](luthier2-sources.md#fm1-fimba) — Kalimba tine under different cover fractions. [Verified](luthier2-grip-cavity.md)
- [x] IR49 [Balatube](luthier2-sources.md#balatube) — Free bar and stopped tube with matched hit duration. [Verified](luthier2-bar-impact.md)
- [x] IR51 [Resonarium](luthier2-sources.md#resonarium) — Resonator bank after a silent interval. [Verified](luthier2-bridge-loading.md)
- [x] IR52 [GutterSynth](luthier2-sources.md#guttersynth) — Driven Duffing oscillator with a held-out feedback setting. Corrected the original string label after source inspection. [Verified](luthier2-string-feedback.md)
- [x] IR54 [Chimera Brass](luthier2-sources.md#chimera-brass) — Brass valve switch, isolate bore from bundled assets. [Verified](luthier2-vent-controls.md)
- [x] NF56 [PeakPickingTools](luthier2-sources.md#peakpickingtools) — Peak locations and complex residues of synthetic doublets. [Verified](luthier2-reference-controls.md)
- [x] NF57 [SlideGuide](luthier2-sources.md#slideguide) — Horn impedance for a matched slope and different absolute area. [Verified](luthier2-bore-controls.md)
- [x] NF58 [Gabriel’s Horn](luthier2-sources.md#gabriels-horn) — Exterior load matrix for a held-out aperture combination. [Verified](luthier2-bore-controls.md)
- [x] IR59 [Brazz](luthier2-sources.md#brazz) — Brass attack with a held-out saturation drive. [Refuted](luthier2-brass-starts.md)
- [x] NF62 [calcimp-R](luthier2-sources.md#calcimp-r) — Complex reflection from three prescribed terminations. [Verified](luthier2-reference-controls.md)
- [x] IR65 [Trombolese](luthier2-sources.md#trombolese) — Reed and vent, hold out register transition pressure. [Refuted](luthier2-vent-controls.md)
- [x] IR66 [Flute Physical Modelling](luthier2-sources.md#flute-physical-modelling) — Jet-driven note with a held-out embouchure delay. [Verified](luthier2-flute-loop.md)
- [x] IR67 [Flute_DigitalWaveguide](luthier2-sources.md#flute_digitalwaveguide) — Flute start with varied return gain. [Verified](luthier2-flute-loop.md)
- [x] IR74 [Oscilla physical oboe](luthier2-sources.md#oscilla-physical-oboe) — Oboe with a nonzero staple loss setting. [Verified](luthier2-staple-motion.md)
- [x] IR75 [Breathz](luthier2-sources.md#breathz) — Bassoon with independently varied radiation resonance. [Verified](luthier2-bassoon-bell.md)
- [x] NF76 [Yvhann bassoon and clarinet acoustics](luthier2-sources.md#yvhann-bassoon-and-clarinet-acoustics) — Cylinder and cone internal pressure on a withheld length. [Verified](luthier2-duct-studies.md)
- [x] IR78 [unsampled-piano](luthier2-sources.md#unsampled-piano) — Grand piano across a winding transition after implementation review. [Verified](luthier2-winding-probes.md)
- [x] IR79 [open_grand](luthier2-sources.md#open_grand) — Wound string with a held-out winding setback. [Verified](luthier2-winding-probes.md)
- [ ] IR80 [forte](luthier2-sources.md#forte) — Electric grand short string with a held-out pickup clearance. [Held](luthier2-piano-partials.md) until an electric grand exposes actual pickup clearance. The pinned piezo exposes directional sensitivity only. [Newer engine still lacks clearance](luthier2-piano-eligibility.md)
- [x] IR86 [synthetic-instruments](luthier2-sources.md#synthetic-instruments) — Oboe with an apex delay change and tuning corrections disabled. [Verified](luthier2-apex-motion.md)

- [x] IR88 [FastBowedString](luthier2-sources.md#fastbowedstring) — Bow feedback at fixed pressure and speed on an unseen bow position. [Verified](luthier2-bow-update.md)
- [x] NF89 [diff-apf](luthier2-sources.md#diff-apf) — Impulse response phase in radians and group delay in seconds across spectral nulls. [Verified](luthier2-dispersion.md)

## Family follow-ups

### Strings and bows

- [x] XS01 [Playback coverage](luthier2-review-strings.md#which-string-actually-plays) — Perturb one physical parameter through export and reload. Identify the affected guitar, Cedar, bass and ukulele factories and require unchanged legacy recipes. [Refuted](luthier2-playback-coverage.md)
- [ ] XS02 [Real string scale](luthier2-modeler.md#g01--which-string-played-the-pitch) — Fit plain and wound courses from measured mass and open partials. Hold out stopped pitches and decay rates to test core rigidity and material loss independently. [Numerical control passed](luthier2-pickup-observations.md). Still need weighed courses and paired measurements. [Independent mass missing](luthier2-string-evidence.md)
- [x] XS03 [Reference pluck removal](luthier2-review-strings.md#excitation-rest-contact-and-release) — Remove hand coloration from a measured spectrum, mask nodes and predict a held-out position. Check for residual nulls from the first hand. [Verified](luthier2-pluck-transfer.md)
- [x] XS04 [Release transients](luthier2-modeler.md#what-to-measure-next) — With the force history fixed, isolate board unloading and nail impact. Compare onset centroid and bridge impulse against a held-out attack. [Refuted](luthier2-string-release.md)
- [x] XS05 [Dynamic tension](luthier2-review-strings.md#excitation-rest-contact-and-release) — Double small displacement at fixed fret and test for fourfold initial pitch excursion. Disable bend and pickup nonlinearities. [Verified](luthier2-legato.md)
- [x] XS06 [Observation geometry](luthier2-modeler.md#what-to-measure-next) — Read two pickups and a microphone from one state. Move only the microphone and require identical dry traces. Translate pickup and string together to test relative-motion cancellation. [Verified](luthier2-polarization.md)
- [x] XS07 [Polarization](luthier2-review-strings.md#bridge-pickup-and-body) — Rotate equal-work excitation on one string. Distinguish beating and pickup cancellation from dissipation using both axes and stored energy. [Verified](luthier2-polarization.md)
- [x] XS08 [Strong bridge loading](luthier2-modeler.md#g02--where-does-the-energy-go) — Sweep a body pole through a string partial and locate where G02 misses pitch shifts or splitting. Check for duplicate scalar loss. [Verified](luthier2-bridge-loading.md)
- [x] XS09 [Mixed registers](luthier2-experiments.md#remaining-numerical-checks) — Compare midpoint, substeps and exact transition on identical force histories in one body basis. Report phase, work, pole drift, block invariance and cost. [Verified](luthier2-ports.md)
- [x] XS10 [Ukulele and bass observation](luthier2-review-strings.md#bridge-pickup-and-body) — Compare displacement, endpoint force and aperture velocity on one known mode. Locate observation nulls before fitting body gain or microphone response. [Verified](luthier2-polarization.md)
- [x] XS11 [Rosin recovery](luthier2-review-strings.md#bow-motion-and-load-sharing) — Match first-stroke work and temperature. Compare one cooling rate with diffusion memory on held-out rest intervals using restart force and onset time. [Verified](luthier2-bow-recovery.md)
- [x] XS12 [Torsional return](luthier2-experiments.md#l2-s01-and-s02--rosin-memory-and-slip-onset) — Replace instantaneous torsional admittance with delayed surface velocity. Hold heating fixed and test reversal timing against a refined two-motion solution. [Verified](luthier2-bow-return.md)
- [x] XS13 [Crossings](luthier2-review-strings.md#bow-motion-and-load-sharing) — Add stick inertia and rebound to RB01. Sweep tilt across two adjacent strings and compare lift, recontact and residual vibration with static loading. [Verified](luthier2-bow-spatial.md)
- [x] XS14 [Cello wolf](luthier2-review-strings.md#bow-motion-and-load-sharing) — Shift a bridge resonance at fixed bow controls. Test whether the unstable pitch region moves with that resonance and disappears when uncoupled. [Refuted](luthier2-cello-motion.md)
- [x] XS15 [Fingertip compliance](luthier2-review-strings.md#following-the-references-one-level-further) — Repeat identical vibrato with rigid and compliant stops. Compare upper-partial decay and energy behind the finger. [Verified](luthier2-cello-motion.md)
- [x] XS16 [Harp disc contact](luthier2-review-strings.md#harp-and-paired-courses) — Separate retuning work from intermittent disc grazing. Sweep deflection through clearance and require silence from disengaged discs. [Verified](luthier2-course-motion.md)
- [x] XS17 [Paired courses](luthier2-review-strings.md#harp-and-paired-courses) — Cross release offset with unison and octave pairings. Check onset cancellation separately from steady beating. [Verified](luthier2-course-motion.md)
- [x] XS18 [Zither and oud](luthier2-review-strings.md#harp-and-paired-courses) — Compare afterlength pressure, bridge travel and fretless stopping at matched pitch. Hold plectrum force fixed and track segment energy. [Verified](luthier2-course-motion.md)
- [x] XS19 [Banjo load](luthier2-review-strings.md#harp-and-paired-courses) — Replace a rigid support with a membrane and vary only its tension. Check string decay near moving membrane poles. [Verified](luthier2-string-feedback.md)
- [x] XS20 [Sitar bridge](luthier2-review-strings.md#harp-and-paired-courses) — Compare in-loop grazing with output buzz at matched level. Mute the sympathetic bank, then restore receivers individually and measure returned energy. [Verified](luthier2-string-feedback.md)
- [x] XS21 [Dispersive loops](luthier2-review-strings.md#following-the-references-one-level-further) — Vary dispersion and loop filtering separately. Compare uncompensated and phase-corrected fundamental tuning while preserving the target partial stretch. [Verified](luthier2-loop-phase.md)
- [x] XS22 [Release measurement](luthier2-string-release.md) Measure a multi-mode bridge response and separate board and nail event times independently of the onset spectrum. Qualify alignment on held pulls. [Verified on simulated harp](luthier2-string-ports.md)
- [ ] XS23 [Wolf reference](luthier2-cello-motion.md) Qualify a closed stick-slip source and measured bridge impedance against an independent cello wolf observation with synchronized steady drive and envelope data. [Impedance and motion missing](luthier2-string-evidence.md)
- [x] XS24 [Bow material controls](luthier2-bow-update.md) Vary nonzero stiffness and linear damping independently at fixed pressure and speed. Compare partial drift and decay with analytical modes before assigning either effect to bow position. [Verified](luthier2-bow-material.md)

### Struck instruments

#### [Keyboards and wire contact](luthier2-review-struck.md#piano-mechanisms-worth-separating)

- [x] XK01 Resolve per-wire forces under one hammer. Shift the hammer and check that the skipped wire receives only bridge work. [Verified](luthier2-unison-work.md)
- [x] XK02 Hold impact work fixed and vary contact width. Then hold width fixed and vary felt memory. Compare upper partials, force–compression loop area and rebound. [Refuted](luthier2-felt-contact.md)
- [x] XK03 Isolate sideways motion, duplex resonance and bridge attachment resolution one at a time. Track late decay and silent-wire work. [Verified](luthier2-unison-work.md)
- [x] XK04 Vary wound-wire core radius at fixed line density and tuned fundamental. Measure partial stretch separately from decay. [Verified](luthier2-piano-evidence.md)
- [x] XK05 Compare axial coupling with quadratic output coloration. Require axial bridge force and corresponding transverse energy exchange. [Verified](luthier2-piano-evidence.md)
- [x] XK06 Exercise sostenuto capture, re-pedaling and undamped treble during adjacent key releases. Track retained energy by key and board. [Refuted](luthier2-keyboard.md)
- [x] XK07 Separate key and pedal stop impulses from housing radiation. Sweep press and return speeds and test distinct switching thresholds. [Verified](luthier2-piano-support.md)
- [x] XK08 Disconnect the tonebar from a two-axis tine. Measure changes in beating and mechanical decay upstream of the pickup. [Verified](luthier2-tine-response.md)
- [x] XK09 Vary capacitive reed pickup gap at fixed motion. Compare harmonic asymmetry and shared RC current across simultaneous keys. [Verified](luthier2-pickup-observations.md)
- [x] XK10 [Separate drift, decay and residual noise](luthier2-review-struck.md#following-the-references) on held-out piano keys under matched bandwidth. Check whether parameter errors survive residual fitting. [Refuted](luthier2-piano-partials.md)

#### [Bars and struck metal](luthier2-review-struck.md#bars-plates-and-mallets)

- [x] XK11 Sweep thickness at fixed pitch on plain and undercut bars. Compare shear and rotary inertia corrections against refined higher bending modes. [Verified](luthier2-bar-bending.md)
- [x] XK12 Mirror lateral strikes with an off-axis pickup. Require opposite torsional polarity and unchanged symmetric bending. Repeat with a centered pickup. [Verified](luthier2-grip.md)
- [x] XK13 Match impulse across exponential, prescribed and moving mallet pulses. Compare bandwidth and phase-dependent bar restrikes before enabling hysteresis. [Verified](luthier2-bar-impact.md)
- [x] XK14 Compare a rotating vibraphone aperture with gain modulation at twice shaft frequency. Check whether bar motion changes beneath matching sidebands. [Verified](luthier2-box-response.md)
- [x] XK15 Detune the celesta box independently of plate supports. Measure plate mobility and radiated decay against separately documented box dimensions. [Verified](luthier2-box-response.md)
- [ ] XK16 Compare tubular bell pitch inferred from upper partial spacing with the lowest pole against independent pitch labels. [Numerical control only](luthier2-box-response.md). Need strike labels independent of upper partials for the same tubes. [Independent pitch labels missing](luthier2-string-evidence.md)
- [x] XK17 Test steelpan upper-mode growth against passive redistribution. Disable coupling and check the source mode's energy budget. [Verified](luthier2-gong-motion.md)

#### [Drums, cymbals and auxiliary percussion](luthier2-review-struck.md#from-independent-kit-hits-to-interacting-bodies)

- [x] XK18 Separate uneven lug splitting from two-head cavity coupling. Vary air loading and impact energy independently to identify pitch glide. [Verified](luthier2-head-waves.md)
- [x] XK19 Compare buried and rebounding kick beaters at equal speed. Vary vent area and pillow damping separately. Log repeat impacts and both head decays. [Verified](luthier2-drum-drive.md)
- [x] XK20 Match snare ghost and accent velocities across wire tensions. Compare contact fraction and decay. Isolate rim and shell work for cross-stick and brush strokes. [Verified](luthier2-drum-drive.md)
- [x] XK21 Sweep bell, bow and edge with tip, shoulder, brush and mallet. Compare moving choke locations with a fixed release using mode-specific decay. [Verified](luthier2-cymbal-motion.md)
- [x] XK22 Close and reopen tilted hats at equal speed. Disable squeezed air and wobble separately. Track contact arc and release impulse. [Verified](luthier2-cymbal-motion.md)
- [x] XK23 Vary palm angle at fixed area and hold time on a hand drum. Check angular mode balance and damping after release. [Verified](luthier2-palm-motion.md)
- [x] XK24 Retune a ringing timpani head continuously. Check phase continuity independently of kettle-induced frequency ratios. [Verified](luthier2-head-waves.md)
- [x] XK25 Move a triangle or cowbell grip during decay. Compare mode-specific loss against an equal overall fade. [Verified](luthier2-grip-cavity.md)
- [x] XK26 Change block cavity volume at fixed roof stiffness. Compare coupled roof and air resonances to the vented control. [Verified](luthier2-grip-cavity.md)
- [x] XK27 Compare explicit shaker grains and stochastic collisions over fixed seeds using inter-impact distributions and burst lengths. [Verified](luthier2-grain-motion.md)
- [x] XK28 Double scraper speed at fixed ridge spacing. Distinguish tooth-rate changes from stick-slip and rattling pin events at unchanged resonator pitch. [Verified](luthier2-grain-motion.md)
- [x] XK29 [Check mesh dispersion and air loading](luthier2-review-struck.md#following-the-references) separately. Refine a rectangular mesh at matched supports, then compare dry and air-loaded plate poles. [Verified](luthier2-head-waves.md)
- [x] XK30 [Check exported behavior](luthier2-review-struck.md#where-state-survives-today) for retained bar mobility, keyboard coupling and kit event order across block sizes. Preserve Pocket and Rock v1 replay and Rock v2 controls. [Refuted](luthier2-playback-coverage.md)
- [x] XK31 [Hammer footprint](luthier2-felt-contact.md) Check convergence with mode count and replay the same measured force through different spatial patches before allowing force feedback. [Verified](luthier2-piano-ports.md)
- [x] XK32 [Drift and damping](luthier2-piano-partials.md) Quantify the amplitude bias of fixed and moving analysis windows on constant-envelope chirps (fixed analytic signal power) and independently damped tones. [Verified](luthier2-partial-drift.md)
- [ ] XK33 [Rim and shell work](luthier2-drum-drive.md) Qualify measured cross-stick and brush forces with synchronized contact velocity. Separate gross delivered work from energy returned to the hand and net work at each port. [Signed work verified on controls only](luthier2-control-audit.md)
- [x] XK34 [Bridge reduction](luthier2-piano-boundaries.md) Compare modal and pin errors at an independently calibrated pressure receiver as well as at the third string. Keep the previous positions as controls and reserve additional directions. [Refuted](luthier2-bridge-reduction.md)
- [x] XK35 [Board changes](luthier2-edit-cost.md) Test analytic pin integration on cold and alternating boards against uncached dense and cubic assembly. Keep warm gains, transfer, retained storage and matrix accuracy controls. [Refuted](luthier2-bridge-reduction.md)

### Additional investigations for air, voice and electronic instruments

- [x] XA01 [Bore grid](luthier2-review-air.md#flutes-recorders-stopped-pipes-and-vessels) Move a hole across one cell in small increments at three pad lifts. Require peak trajectories to converge under refinement without jumps at cell edges. [Verified](luthier2-hole-network.md)
- [x] XA02 [Cork and foot](luthier2-review-air.md#flutes-recorders-stopped-pipes-and-vessels) Compare lumped cork volume with a resolved cavity. Independently recover the unflanged end correction from reflection phase and detect a deliberately duplicated correction. [Verified](luthier2-flute-boundary.md)
- [x] XA03 [Shakuhachi](luthier2-review-air.md#clarinet-saxophone-oboe-bassoon-and-bagpipes) Separate edge offset from aperture change during tilt. Compare passive tuning and driven even harmonics for each and both together. [Verified](luthier2-flute-boundary.md)
- [x] XA04 [Air losses](luthier2-sources.md#woodwind-geometry-controls-and-reed-references) Cross temperature and humidity at fixed geometry. Compare linewidth and phase with and without boundary losses. Check how the two ACMT revisions handle area before interpreting residuals. [Verified](luthier2-hole-network.md)
- [x] XA05 [Reed breath](luthier2-review-air.md#clarinet-saxophone-oboe-bassoon-and-bagpipes) Replay identical slow modulation on mouth pressure and output gain. Match level variation and count register flips near threshold. Gain alone must leave reed motion unchanged. [Refuted](luthier2-reed-motion.md)
- [x] XA06 [Bagpipe ornaments](luthier2-review-air.md#clarinet-saxophone-oboe-bassoon-and-bagpipes) Compare a short chanter cut with a full note retrigger at fixed bag pressure. Track recovery time and residual phase while shortening the cut to zero. [Verified](luthier2-wind-paths.md)
- [x] XA07 [Brass lip response](luthier2-review-air.md#brass-and-lip-driven-drones) Vary the displacement and velocity contributions at matched aperture amplitude. Measure pressure–flow phase and onset across cup volumes with swept flow disabled. [Verified](luthier2-pressure-controls.md)
- [x] XA27 [Brazz](luthier2-brass-starts.md) Measure bell and diode spectra separately at fixed input and multiple drive levels. [Verified](luthier2-brass-color.md)
- [x] XA28 [Trombolese](luthier2-vent-controls.md) Map waveguide dispersion and separate sustained registers from quiet peaks during decay across vent openings. [Verified](luthier2-register-tracks.md)
- [x] XA29 [Pajupilli](luthier2-wave-retry.md) Calibrate phase on growing analytic traveling waves with unequal end samples and fixed duration. Reserve new growth rates. [Verified](luthier2-face-clock.md)
- [x] XA30 [Sustained branches](luthier2-register-tracks.md) Map lip and reed tuning, vent opening, fingering and supply. Require late energy and two distinct sustained registers before counting switches. [Refuted](luthier2-branch-map.md)
- [ ] XA31 [Reed volume flow](luthier2-reed-motion.md) Establish effective swept area and opening independently from blade geometry and matched flow measurements. [Numerical control only](luthier2-blade-area.md) [Kinematics review](luthier2-probe-loads.md)
- [x] XA32 [Exterior interaction](luthier2-hole-network.md) Reserve finer ACMT sweeps with an unseen hole spacing. Bound peak interpolation error against direct complex solves. [Verified](luthier2-hole-sweeps.md) Reserve 55 mm for RE42. The 95 mm gap is now development evidence.
- [x] XA33 [Flute timing](luthier2-incoming-forecast.md) Measure propagation delay and carrier drift on known chirps and development attacks only. Preserve the previous fixed-frequency clock. [Verified](luthier2-jet-timing.md)
- [x] XA34 [Grid resolution](luthier2-vent-sweep.md) Bound peak and dip interpolation errors against independent continuous extrema on known resonators before comparing small closed-hole shifts. [Verified](luthier2-extrema.md)
- [x] XA35 [Flute stability](luthier2-flute-loop.md) Measure growth and first nonfinite frame across voiced gain, delay and seed. Keep the registered half-gain observations separate from unity-gain behavior. [Verified](luthier2-loop-stability.md)
- [x] XA36 [Flute timing confidence](luthier2-jet-timing.md) Distinguish a unique travel delay and carrier from weak correlation, competing maxima and search limits. Freeze rejection criteria on independent noisy sweeps with known delays. Report false acceptance, error and retained coverage on reserved synthetic cases and coverage by aim and ramp on development attacks. Leave forecast holdouts sealed. [Verified](luthier2-jet-quality.md)
- [x] XA37 [Usable flute timing](luthier2-jet-quality.md) The current filter rejects all eight development attacks. Test a wider frequency search, longer causal windows within the available history and broadband delay estimation separately. Freeze error and false acceptance limits on fresh noisy controls before scoring coverage by aim and ramp. Require usable observations in every group without relaxing XA36 safeguards or reading forecast holdouts. [Refuted](luthier2-jet-search.md)
- [x] XA38 [Brass filter motion](luthier2-brass-continuation.md) Predict the cutoff trajectory from native control signals without importing Brazz observations. Retain seven drives, unseen settings and all onset, register and brightness limits. [Verified](luthier2-brass-controls.md)
- [x] XA08 [Valve junctions](luthier2-review-air.md#brass-and-lip-driven-drones) Sweep unequal bore and bypass areas. Compare pressure-normalized and power-normalized scattering against signed acoustic power at both ports. Recover the equal-area result. [Verified](luthier2-trombone.md)
- [x] XA09 [Free-reed chamber](luthier2-review-air.md#free-reeds-pipe-ranks-and-organ-wind) Vary cell compliance and air inertance independently at fixed clearance. Compare flow lag and start pressure over fast and slow ramps. [Verified](luthier2-reed-ports.md)
- [x] XA10 [Bellows and ranks](luthier2-review-air.md#free-reeds-pipe-ranks-and-organ-wind) Reverse a bellows ramp with one rank, then two detuned ranks. Compare directional onset and beat rate at regulated pressure before restoring common demand. [Verified](luthier2-wind-paths.md)
- [x] XA11 [Pipe attacks](luthier2-review-air.md#free-reeds-pipe-ranks-and-organ-wind) Compare an added chiff with a pressure-driven attack across held-out wind ramps. Measure noise onset relative to stable pitch for flue and reed pipes separately. [Verified](luthier2-pipe-ranks.md)
- [x] XA12 [Organ chimney](luthier2-review-air.md#free-reeds-pipe-ranks-and-organ-wind) Match the fundamental of a chimney pipe and a simple stopped pipe. Sweep chimney area and compare upper-mode drift. Recover the closed limit at zero opening. [Verified](luthier2-pipe-ranks.md)
- [x] XA13 [Vocal tract](luthier2-review-air.md#voice-choir-and-electronic-paths) Sweep tract length smoothly across delay boundaries. Measure spurious sidebands and notch depth before and after adding the parallel formant cascade. [Verified](luthier2-tract-motion.md)
- [x] XA14 [Glottal source](luthier2-review-air.md#voice-choir-and-electronic-paths) Inject timing jitter, amplitude shimmer and aspiration separately at fixed jaw position. Test whether period, cycle amplitude and residual-noise measures recover the intended changes independently. [Verified](luthier2-choir-source.md)
- [x] XA15 [Choir tuning](luthier2-review-air.md#voice-choir-and-electronic-paths) Compare fixed vowels with range-specific jaw adjustment. Track first resonance relative to fundamental by vowel and section before introducing singer dispersion. [Verified](luthier2-choir-source.md)
- [x] XA16 [Tonewheel defects](luthier2-review-air.md#voice-choir-and-electronic-paths) Compare wheel-local eccentricity with shaft-wide speed variation. Measure cross-wheel phase-error coherence on the dry bus with leakage disabled. [Verified](luthier2-wheel.md)
- [x] XA17 [Foldback](luthier2-sources.md#setbfree) Enumerate edge-key drawbar assignments before mixing. Test which buses reuse physical wheels and whether foldback changes leakage attribution. [Verified](luthier2-wheel.md)
- [x] XA18 [FM key synchronization](luthier2-sources.md#dexed) Retrigger a carrier after unequal silent intervals with envelopes fixed and feedback off. Verify elapsed-time phase in free-running mode and identical initial phase in reset mode. [Verified](luthier2-feedback.md)
- [x] XA19 [Moving reed blades](luthier2-reed-resolution.md) Extend P74b beyond the quasi-static stop. Match incoming blade speed and residual leak, then measure impact impulse, rebound and energy loss under time refinement. [Verified](luthier2-reed-motion.md)

- [x] XA20 [Flute pressure lag](luthier2-curvature.md) Measure subframe onset uncertainty and time-varying window-to-output lag under paired excitation. Separate direct hiss from the resonant signal. [Verified](luthier2-lag.md)

- [x] XA21 [Direct edge hiss](luthier2-lag-curve.md) Measure time-resolved residual energy and its cross term with the paired dry output near the 6 mm threshold. Check on a shifted analysis window. [Verified](luthier2-residual.md)

- [x] XA22 [Dry onset](luthier2-hiss.md) Separate pressure and lag errors by seed and ramp at 6 mm. Compare against observed pressure as a diagnostic. Validate a dry forecast against matched output on independent attacks. [Refuted](luthier2-dry-onset.md)

- [x] XA23 [Jet turbulence](luthier2-dry-onset.md) Capture early turbulence independently from output and pressure thresholds. Verify a fixed observation cutoff precedes every onset and test shuffled seed controls. [Verified](luthier2-turbulence.md)

- [x] XA24 Validate sine and cosine projections of the fixed jet prefix against direct integration, known phases and shuffled seed controls before prediction. [Verified](luthier2-flute-boundary.md)

- [x] XA25 Capture returning bore pressure alongside jet motion strictly before onset. Include silence, open return and feedback-off controls. [Verified for the net junction contribution](luthier2-bore-return.md)
- [x] XA26 Separate incoming and outgoing waves at the flute junction before onset. Verify direction, delay and amplitude against known traveling pulses, a matched termination and a reflected pulse before using intact attacks. [Refuted](luthier2-bore-waves.md)

## Project gaps

Each P item follows one bullet in the linked project’s **Submediant gaps** section, in order. Read its **Next check** before starting. Append letters for new gaps and assign a fresh number for a new project. Keep existing IDs stable. Split a bundled question into separately named trials before closing it.

### Original five

- [x] P01a [FrankenSim](luthier2-sources.md#frankensim) — Measure donor loading when an idle receiver is damped and disconnected. [Verified](luthier2-bridge-loading.md)
- [x] P01b [FrankenSim](luthier2-sources.md#frankensim) — Record attachment direction, material and contact history for replay. [Verified](luthier2-history.md)
- [x] P02a [Resonant Grand](luthier2-sources.md#resonant-grand) — Return unison motion to the hammer on restrike. [Verified](luthier2-unison-work.md)
- [x] P02b [Resonant Grand](luthier2-sources.md#resonant-grand) — Separate pin density from mode pruning across registers. [Refuted](luthier2-ports.md)
- [x] P02c [Resonant Grand](luthier2-sources.md#resonant-grand) — Isolate wound-wire rigidity, longitudinal coupling and damper location in separate runs. [Verified](luthier2-piano-evidence.md)
- [x] P03a [PMS](luthier2-sources.md#pms) — Close the bow loop with nut and bridge returns before adding torsion or thermal history. [Verified](luthier2-bow-return.md)
- [x] P03b [PMS](luthier2-sources.md#pms) — Change each wear domain during ongoing contact and measure discontinuities. [Refuted](luthier2-history.md)
- [x] P03c [PMS](luthier2-sources.md#pms) — Separate hand landing, unloading and old pluck nulls from course and pedal identity. [Verified](luthier2-string-release.md)
- [x] P03d [PMS](luthier2-sources.md#pms) — Isolate snare wires, rim contact and mallet duration from fitted responses. [Refuted](luthier2-drum-drive.md)
- [x] P03e [PMS](luthier2-sources.md#pms) — Separate feedback from output expression for jets, reeds, valves, drones and nasal branches. [Verified](luthier2-wind-paths.md)
- [x] P04a [Pajupilli](luthier2-sources.md#pajupilli) — Separate pick compliance, tension and pickup gap from signed polarization loading. [Verified](luthier2-pluck-transfer.md)
- [x] P04b [Pajupilli](luthier2-sources.md#pajupilli) — Measure local bow shear and preserve ringing state through harp disc travel separately. [Verified](luthier2-shear.md)
- [x] P04c [Pajupilli](luthier2-sources.md#pajupilli) — Test mallet restrike, torsion, tubes, pickups, pedals and longitudinal motion individually. [Verified](luthier2-bar-impact.md)
- [x] P04d [Pajupilli](luthier2-sources.md#pajupilli) — Isolate hole, lip, tract, free-reed, organ chest and vocal controls. [Verified](luthier2-pipe-ranks.md)
- [x] P04e [Pajupilli](luthier2-sources.md#pajupilli) — Track directional cancellation with a moving source and fixed capture. [Verified](luthier2-direction.md)
- [x] P05a [DustyTable](luthier2-sources.md#dustytable) — Test impact convergence separately for rim, stylus and felt laws. [Verified](luthier2-cymbal-motion.md)
- [x] P05b [DustyTable](luthier2-sources.md#dustytable) — Drive defects by travel, stopping and reversal with distinct press and release thresholds. [Verified](luthier2-defect.md)

### First citation search

- [x] P06a [stk](luthier2-sources.md#stk) — Check split delays, dispersive loop phase, pickup cancellation and rectangular mesh dispersion independently. [Verified](luthier2-loop-phase.md)
- [x] P07a [BowedStringJUCE](luthier2-sources.md#bowedstringjuce) — Measure friction root choice, residual and failure count at reversal. [Verified](luthier2-bow-recovery.md)
- [x] P08a [ness](luthier2-sources.md#ness) — Validate moving obstacles, two-axis bowed traces and nonlinear air-loaded plates against spatial solves. [Verified](luthier2-bow-spatial.md)
- [x] P09a [faustlibraries](luthier2-sources.md#faustlibraries) — Match pick force and reaction at tipping, then hold total delay fixed while moving the bow. [Verified](luthier2-string-release.md)
- [x] P10a [ddsp-piano](luthier2-sources.md#ddsp-piano) — Normalize stretch to the measured first partial and hold out drift, decay and noise. [Verified](luthier2-piano-partials.md)
- [x] P11a [Moan](luthier2-sources.md#moan) — Compare nonlinear conversion per reed versus after summation using intermodulation products. [Verified](luthier2-reed-ports.md)
- [x] P12a [cppBrass](luthier2-sources.md#cppbrass) — Separate a moving-grid pressure discontinuity from true lip motion. [Verified](luthier2-vent-controls.md)
- [x] P13a [Ness-Brass-Interface](luthier2-sources.md#ness-brass-interface) — Replay the same valve trajectory across independently specified bore geometries. [Verified](luthier2-trombone.md)
- [x] P14a [OpenWInD](luthier2-sources.md#openwind) — Compare complex impedance maxima and minima under partial opening and cross fingering. [Verified](luthier2-vent.md)
- [x] P15a [jaxdiffmodal](luthier2-sources.md#jaxdiffmodal) — Vary strike footprint without changing plate geometry or nonlinear coefficients. [Verified](luthier2-ports.md)
- [x] P16a [flamo](luthier2-sources.md#flamo) — Check passive decay per second under changes to delay lengths and mixing density. [Verified](luthier2-ports.md)
- [x] P17a [ddsp](luthier2-sources.md#ddsp) — Score attack smearing and quiet tails separately at several window lengths. [Verified](luthier2-bandwidth.md)
- [x] P18a [chowdsp_wdf](luthier2-sources.md#chowdsp_wdf) — Permute concurrent impedance changes and detect stale parent states. [Verified](luthier2-circuits.md)
- [x] P19a [VKPlate](luthier2-sources.md#vkplate) — Track common-grid shape overlap and sign through a crossing. [Verified](luthier2-tracking.md)
- [x] P20a [magpie-python](luthier2-sources.md#magpie-python) — Infer modulus from training modes and predict held-out supports. [Verified](luthier2-bar-bending.md)
- [x] P21a [VKGong](luthier2-sources.md#vkgong) — Separate in-plane transfer from strike duration across rates. [Verified](luthier2-gong-motion.md)
- [x] P22a [ChowKick](luthier2-sources.md#chowkick) — Vary pulse shape at fixed kick resonance and measure apparent glide. [Verified](luthier2-drum-drive.md)
- [x] P23a [BYOD](luthier2-sources.md#byod) — Separate scanner taps and channel phase from rotor motion. [Verified](luthier2-pickup-observations.md)
- [x] P24a [WaveDigitalFilters](luthier2-sources.md#wavedigitalfilters) — Measure capacitor memory under paired pulses without hat contact. [Verified](luthier2-circuits.md)
- [x] P25a [flute-thesis](luthier2-sources.md#flute-thesis) — Validate flute geometry units, chimney mass and upper resonances against a second solver. [Verified](luthier2-duct-studies.md)
- [x] P26a [setBfree](luthier2-sources.md#setbfree) — Track wheel phase, leakage adjacency and foldback through staggered gates. [Verified](luthier2-wheel.md)
- [x] P27a [dexed](luthier2-sources.md#dexed) — Isolate operator routing from envelope cadence and shared engine ancestry. [Verified](luthier2-feedback.md)
- [x] P28a [music-synthesizer-for-android](luthier2-sources.md#music-synthesizer-for-android) — Verify two-operator feedback history across block sizes. [Verified](luthier2-feedback.md)

### String and keyboard discoveries

- [x] P29a [violino](luthier2-sources.md#violino) — Measure pitch floor near a short bow segment with delay clamps. [Verified](luthier2-bow-spatial.md)
- [x] P29b [violino](luthier2-sources.md#violino) — Sweep pressure against returned-wave sticking duration. [Verified](luthier2-bow-return.md)
- [x] P30a [GuitarPhys](luthier2-sources.md#guitarphys) — Detect interior fret crossings and transient directional losses during a slide. [Verified](luthier2-slide.md)
- [x] P30b [GuitarPhys](luthier2-sources.md#guitarphys) — Exclude bends from crossing events and preserve counts under segmentation. [Verified](luthier2-slide.md)
- [x] P31a [GayageumSynth](luthier2-sources.md#gayageumsynth) — Retain per-string movable bridge settings and compare stepped with gradual retuning. [Verified](luthier2-course-motion.md)
- [x] P31b [GayageumSynth](luthier2-sources.md#gayageumsynth) — Recover T60 across pitches after accounting for all round-trip losses. [Verified](luthier2-loop-phase.md)
- [x] P32a [Yaybahar](luthier2-sources.md#yaybahar) — Swap symmetric spring and membrane branches and test remote damping. [Verified](luthier2-bridge-loading.md)
- [x] P32b [Yaybahar](luthier2-sources.md#yaybahar) — Compare dispersive branch propagation with an independently driven bridge overlay. [Verified](luthier2-loop-phase.md)
- [x] P33a [cellophysicalmodelling](luthier2-sources.md#cellophysicalmodelling) — Verify that vibrato changes the delay actually read. [Verified](luthier2-cello-motion.md)
- [x] P33b [cellophysicalmodelling](luthier2-sources.md#cellophysicalmodelling) — Separate continued friction from freely ringing release. [Verified](luthier2-cello-motion.md)
- [x] P34a [qiano](luthier2-sources.md#qiano) — Vary hammer escape time and count reflected-wave recontacts. [Verified](luthier2-felt-contact.md)
- [x] P34b [qiano](luthier2-sources.md#qiano) — Vary felt rate sensitivity at fixed escape policy. [Verified](luthier2-felt-contact.md)
- [x] P35a [fan455 piano synthesis](luthier2-sources.md#fan455-piano-synthesis) — Audit rib and bridge mesh tags before varying grain angle at fixed mass. [Verified](luthier2-piano-support.md)
- [x] P36a [jstolberg rhodes](luthier2-sources.md#jstolberg-rhodes) — Fit tine pickup geometry separately from mechanical harmonics. [Verified](luthier2-tine-response.md)
- [x] P36b [jstolberg rhodes](luthier2-sources.md#jstolberg-rhodes) — Hold out strike strengths to expose per-key gain compensation. [Verified](luthier2-tine-response.md)
- [x] P37a [Tines](luthier2-sources.md#tines) — Separate delay interpolation error from filter phase in a reduced loop. [Verified](luthier2-tine-response.md)
- [x] P38a [synxylo](luthier2-sources.md#synxylo) — Compare rounded strike ratios to bar mode shapes at nodes. [Verified](luthier2-grip.md)
- [x] P38b [synxylo](luthier2-sources.md#synxylo) — Test Nyquist omission versus octave folding against a high-rate reference. [Verified](luthier2-bandwidth.md)

### Player and wind controls

- [x] P39a [Voc](luthier2-sources.md#voc) — Preserve oral constriction and velum history between events. [Verified](luthier2-tract-motion.md)
- [x] P39b [Voc](luthier2-sources.md#voc) — Test vent-dependent release bursts after closure. [Verified](luthier2-tract-motion.md)
- [x] P40a [Dizi Modeler](luthier2-sources.md#dizi-modeler) — Compare post-bore membrane buzz with reciprocal loading. [Verified](luthier2-duct-studies.md)
- [x] P40b [Dizi Modeler](luthier2-sources.md#dizi-modeler) — Measure threshold and startup separately from sustained harmonic enrichment. [Verified](luthier2-duct-studies.md)
- [x] P41a [Openhorn](luthier2-sources.md#openhorn) — Detect brief register errors using several period lags. [Verified](luthier2-onset.md#register-controls)
- [x] P41b [Openhorn](luthier2-sources.md#openhorn) — Classify silence, instability and incorrect registers independently. [Verified](luthier2-onset.md#register-controls)
- [x] P42a [Physical Modeling Saxophone](luthier2-sources.md#physical-modeling-saxophone) — Separate truncated apex compliance from length adjustment. [Verified](luthier2-duct-studies.md)
- [x] P42b [Physical Modeling Saxophone](luthier2-sources.md#physical-modeling-saxophone) — Measure loop phase after changing low-pass correction. [Verified](luthier2-duct-studies.md)
- [x] P43a [Aulos](luthier2-sources.md#aulos) — Compare cold starts with re-entry into a ringing pipe. [Verified](luthier2-wind-gesture.md)
- [x] P43b [Aulos](luthier2-sources.md#aulos) — Separate tongue closure from breath and output gain. [Verified](luthier2-wind-gesture.md)

### Percussion and resonator discoveries

- [x] P44a [Tao](luthier2-sources.md#tao) — Balance contact and nodal power at interpolated interior and boundary points. [Verified](luthier2-palm-motion.md)
- [x] P44b [Tao](luthier2-sources.md#tao) — Count converged recontacts after separation. [Verified](luthier2-felt-contact.md)
- [x] P45a [Darbuka Plugin](luthier2-sources.md#darbuka-plugin) — Hold finger pressure at a separate head position during a strike. [Verified](luthier2-coordination.md)
- [x] P45b [Darbuka Plugin](luthier2-sources.md#darbuka-plugin) — Cross gesture force and convolution independently. [Verified](luthier2-palm-motion.md)
- [x] P46a [Los Platos](luthier2-sources.md#los-platos) — Measure sustained grip effects on wash and ping decay. [Verified](luthier2-pedal.md)
- [x] P46b [Los Platos](luthier2-sources.md#los-platos) — Test noisy ramps for chatter and direction-dependent reopening. [Verified](luthier2-pedal.md)
- [x] P47a [Bell Web](luthier2-sources.md#bell-web) — Measure doublet beat spacing and null depth at fixed summed squared weights. [Verified](luthier2-box-response.md)
- [x] P48a [FM1 Fimba](luthier2-sources.md#fm1-fimba) — Separate cavity pole shift and muffling under changing aperture with a solid-board control. [Verified](luthier2-grip-cavity.md)
- [x] P49a [Balatube](luthier2-sources.md#balatube) — Vary burst duration and recover material gains on held-out impacts. [Verified](luthier2-bar-impact.md)
- [x] P50a [PercPhysicalModel](luthier2-sources.md#percphysicalmodel) — Test thickness scaling and mode budget in tension and bending limits without a gain envelope. [Verified](luthier2-head-waves.md)
- [x] P51a [Resonarium](luthier2-sources.md#resonarium) — Verify silent state advance, equal-pitch reassignment and the first later bend. [Verified](luthier2-history.md)
- [x] P52a [GutterSynth](luthier2-sources.md#guttersynth) — Compare in-loop and output filtering for genuine hysteresis under step refinement. [Verified](luthier2-string-feedback.md)
- [x] P53a [Bing Bong](luthier2-sources.md#bing-bong) — Distinguish carrier glide from moving modulation sidebands. [Verified](luthier2-carrier.md)

### Brass and shared wind designs

- [x] P54a [Chimera Brass](luthier2-sources.md#chimera-brass) — Check common and differential power during port constriction. [Verified](luthier2-valve.md#p54a--common-and-differential-power)
- [x] P54b [Chimera Brass](luthier2-sources.md#chimera-brass) — Measure stored loop return on reopening and double travel in a separate slide test. [Verified](luthier2-trombone.md)
- [x] P55a [Margaret Hopkins’ trumpet continuation examples](luthier2-sources.md#margaret-hopkins-trumpet-continuation-examples) — Compare perturbation growth with continuation onset independently of ramp speed. [Verified](luthier2-pressure-controls.md)
- [x] P56a [PeakPickingTools](luthier2-sources.md#peakpickingtools) — Recover complex residues of overlapping peaks and predict a held-out notch. [Verified](luthier2-pressure-controls.md)
- [x] P57a [SlideGuide](luthier2-sources.md#slideguide) — Scale absolute area at fixed logarithmic slope before changing flare. [Verified](luthier2-bore-controls.md)
- [x] P58a [Gabriel’s Horn](luthier2-sources.md#gabriels-horn) — Check passivity on combinations of aperture modes and converge the exterior load. [Verified](luthier2-bell-load.md)
- [x] P59a [Brazz](luthier2-sources.md#brazz) — Separate lip brightness from distance-dependent crest steepening. [Verified](luthier2-brass-starts.md)
- [x] P60a [Simplified Trumpet Lab](luthier2-sources.md#simplified-trumpet-lab) — Preserve radius steps and verify response column conventions before calibration. [Verified](luthier2-bore-controls.md)
- [x] P61a [calcimp-python](luthier2-sources.md#calcimp-python) — Check explicit split and merge routes against individual assembled tubes. [Verified](luthier2-valve.md#p61a--individual-assembled-tubes)
- [x] P62a [calcimp-R](luthier2-sources.md#calcimp-r) — Compare simple, unflanged and baffled terminations with independent radiation limits. [Strict Linux pass by roundoff, see RE10](luthier2-bell-load.md)
- [x] P63a [Virtual Trumpet](luthier2-sources.md#virtual-trumpet) — Reject a breath-controlled sine as evidence of pressure locking. [Verified](luthier2-locking.md)
- [x] P64a [Woodwind and Brass Physical Modelling Synthesizer](luthier2-sources.md#woodwind-and-brass-physical-modelling-synthesizer) — Exchange player and bore independently and require a delayed pressure return. [Verified](luthier2-locking.md)
- [x] P65a [Trombolese](luthier2-sources.md#trombolese) — Suppress the unwanted register without shifting the target upper mode. [Verified](luthier2-vent-controls.md)

### Flutes, reeds and measurement

- [x] P66a [Flute Physical Modelling](luthier2-sources.md#flute-physical-modelling) — Move a side hole separately from changing its opening. [Verified](luthier2-vent.md)
- [x] P66b [Flute Physical Modelling](luthier2-sources.md#flute-physical-modelling) — Verify nonzero shunt flow and reflected pressure against a pass-through control. [Verified](luthier2-vent.md)
- [x] P67a [Flute_DigitalWaveguide](luthier2-sources.md#flute_digitalwaveguide) — Change jet travel and bore delay independently of breath level. [Verified](luthier2-jet-growth.md)
- [x] P67b [Flute_DigitalWaveguide](luthier2-sources.md#flute_digitalwaveguide) — Isolate pressure bypass from feedback through the nonlinear drive. [Verified](luthier2-jet-growth.md)
- [x] P68a [ts-flute](luthier2-sources.md#ts-flute) — Disable the auxiliary oscillator before measuring passive pipe tuning. [Verified](luthier2-excitation.md)
- [x] P68b [ts-flute](luthier2-sources.md#ts-flute) — Repeat onset tests with fixed noise realizations. [Verified](luthier2-excitation.md)
- [x] P69a [FlutePhysicalModel](luthier2-sources.md#flutephysicalmodel) — Distinguish jet offset from nonlinear transfer symmetry. [Verified](luthier2-offset.md)
- [x] P69b [FlutePhysicalModel](luthier2-sources.md#flutephysicalmodel) — Serialize input scale, transfer law, offset and allpass separately. [Verified](luthier2-offset.md)
- [x] P70a [Air Column Modeling Toolkit (ACMT)](luthier2-sources.md#air-column-modeling-toolkit-acmt) — Compare adjacent and distant holes with exterior mutual loading. [Verified](luthier2-hole-network.md)
- [x] P70b [Air Column Modeling Toolkit (ACMT)](luthier2-sources.md#air-column-modeling-toolkit-acmt) — Test phase and minima against a retuned independent-hole model. [Refuted](luthier2-hole-network.md)
- [x] P71a [ClarinetModelling](luthier2-sources.md#clarinetmodelling) — Separate tongue release from continuous mouth pressure and reed displacement flow. [Refuted](luthier2-reed-motion.md)
- [x] P71b [ClarinetModelling](luthier2-sources.md#clarinetmodelling) — Compare adaptive and fixed steps on grazing and hard contact for impulse and cost. [Verified](luthier2-reed-resolution.md)
- [x] P72a [Sheng free-reed simulator](luthier2-sources.md#sheng-free-reed-simulator) — Compare tip-only and side leakage through the plate at varying offsets. [Verified](luthier2-clearance.md)
- [x] P72b [Sheng free-reed simulator](luthier2-sources.md#sheng-free-reed-simulator) — Observe inlet flow, slot output and pipe pressure independently. [Verified](luthier2-reed-ports.md)
- [x] P73a [Dynamics of a cylindrical reed instrument](luthier2-sources.md#dynamics-of-a-cylindrical-reed-instrument) — Locate the growth-rate sign change against the reduced stability condition. [Verified](luthier2-onset.md#growth-and-failed-starts)
- [x] P73b [Dynamics of a cylindrical reed instrument](luthier2-sources.md#dynamics-of-a-cylindrical-reed-instrument) — Preserve failed starts and seed-dependent trajectories. [Verified](luthier2-onset.md#growth-and-failed-starts)
- [x] P74a [Oscilla physical oboe](luthier2-sources.md#oscilla-physical-oboe) — Separate staple loss, reed compliance and missing cone volume. [Verified on synthetic controls](luthier2-reed-geometry.md)
- [x] P74b [Oscilla physical oboe](luthier2-sources.md#oscilla-physical-oboe) — Distinguish progressive closure from leakage and quasi-static stop contact. XA19 tracks dynamic blade collision. [Verified](luthier2-reed-resolution.md)
- [x] P75a [Breathz](luthier2-sources.md#breathz) — Keep bore pressure fixed while changing output resonance. [Verified](luthier2-bell-load.md)
- [x] P75b [Breathz](luthier2-sources.md#breathz) — Model bocal, boot joint and long tone holes independently of transposition. [Verified on synthetic controls](luthier2-reed-geometry.md)
- [x] P76a [Yvhann bassoon and clarinet acoustics](luthier2-sources.md#yvhann-bassoon-and-clarinet-acoustics) — Converge a stepped cone against analytic internal pressure and peak spacing. [Verified](luthier2-duct-studies.md)
- [x] P77a [ImpedanceCalculation](luthier2-sources.md#impedancecalculation) — Recover complex input impedance at the stated plane and reject deficient probe calibrations. [Verified](luthier2-pressure-controls.md)

### Piano and wind reference leads

- [ ] P78a [unsampled-piano](luthier2-sources.md#unsampled-piano) — Hold out keys around a scale break and compare equivalent and physical wire sections. [Synthetic only](luthier2-piano-wire.md) [Scale break assumptions](luthier2-piano-eligibility.md)
- [ ] P79a [open_grand](luthier2-sources.md#open_grand) — Move a wound center section at fixed mass and pitch. Test both joins and bridge force. [Synthetic only](luthier2-piano-wire.md) [Estimated gaps](luthier2-piano-eligibility.md)
- [x] P80a [forte](luthier2-sources.md#forte) — Separate pickup clearance and axial return on short electric grand strings. [Verified](luthier2-pickup-observations.md)
- [x] P80b [forte](luthier2-sources.md#forte) — Isolate sideways sensitivity from longitudinal and vertical force on the electric grand. Hold out sensitivity at fixed strike. [Verified](luthier2-piano-partials.md)
- [ ] P81a [bBpiano](luthier2-sources.md#bbpiano) — Qualify Plath archive rights, measurement channels and alignment for joint response tests. [Primary access blocked](luthier2-piano-wire.md) [Channel metadata and alignment limits](luthier2-piano-sources.md) [Archive size corroboration](luthier2-piano-eligibility.md)
- [x] P82a [soundgen](luthier2-sources.md#soundgen) — Detect mixed units and density substitutions with scale consistency controls. [Verified on synthetic controls](luthier2-piano-wire.md)
- [ ] P83a [LumiViz](luthier2-sources.md#lumiviz) — Qualify array geometry and rights, then withhold observation angles at fixed excitation. [Partial](luthier2-brass-evidence.md) [Unresolved radius](luthier2-piano-eligibility.md) [Numerical controls](luthier2-array-ports.md)
- [x] P84a [cantus-daw](luthier2-sources.md#cantus-daw) — Move the pressure tap while preserving flow and separate static pressure recovery from total pressure loss. [Verified on synthetic controls](luthier2-reed-geometry.md)
- [x] P85a [flute-lv2](luthier2-sources.md#flute-lv2) — Separate tap compensation from DC blocker phase and jet delay in the passive period. [Verified](luthier2-flute-loop.md)
- [x] P86a [synthetic-instruments](luthier2-sources.md#synthetic-instruments) — Compare finite and lumped apex returns at fixed low-frequency response with tuning corrections disabled. Hold out upper peaks and move the register vent. [Verified](luthier2-apex-motion.md)
- [ ] P87a [algo-piano](luthier2-sources.md#algo-piano) — Compare changes in late/attack power between local bridge velocity and binaural pressure on force-aligned strikes. Withhold sessions. [Held behind P81a](luthier2-piano-wire.md) pending original channel and rights evidence. [Clock mismatch risk](luthier2-piano-eligibility.md) [Numerical controls](luthier2-array-ports.md)
- [x] P88a [FastBowedString](luthier2-sources.md#fastbowedstring) — Compare rank-one and dense implicit friction updates through zero and negative slopes at fixed mode count. [Verified](luthier2-bow-update.md)
- [x] P89a [diff-apf](luthier2-sources.md#diff-apf) — Distinguish dispersion from pure delay at matched magnitudes and test phase near spectral nulls. [Verified](luthier2-dispersion.md)
