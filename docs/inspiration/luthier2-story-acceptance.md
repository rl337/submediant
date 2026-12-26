# Executable stories for Luthier2

Design study of [MechaHarness at 23691de5](https://github.com/rl337/mechaharness/tree/23691de5c8a3de247b6bec5ebedfd4d011246d14). The [first migration](../guides/luthier2-acceptance.md) covers wind, percussion and playback. The [101 archive entries](../requirements/stories/luthier2-experiments.md) preserve research history. Their [integrity test](../../tests/test_luthier2_stories.py) checks traceability and command retirement. It cannot establish current instrument behavior.

## How MechaHarness proves a story

The [user-stories skill](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/.cursor/skills/user-stories/SKILL.md) assigns one observable claim to an authored stage. Its narrative walks a persona through the task, including how they know it succeeded. The [data-driven testing skill](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/.cursor/skills/data-driven-tests/SKILL.md) favors a shared interpreter with many cases. Unit tests cover edge cases separately.

1. In [Fangore's calculator stage](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/fixtures/models/static/fixture/v1/suites/calc_cli/stages/010_fangore_calc_parse_number.yaml), prose, implementation, validation, environment, actions and expectations live together. Fangore creates a calculator, reads the resulting file and runs it on 42 and 3.14. The stage checks exit codes, output and completion events. A successful file write alone cannot satisfy it.
2. The [catalog](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/stories/suite_catalog.py) discovers numbered stages by directory. The [suite runner](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/stories/test_user_story_suites.py) delegates to a [suite harness](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/stories/suite_harness.py). Independent cases can run in parallel. Sequential stages share a workspace when later actions depend on earlier results.
3. The [story harness](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/stories/harness/user_story.py) resolves the [product instrumentor](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/src/mechaharness/cli_instrumentor.py) through DI. The [scenario](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/stories/scenarios/user_story_scenario.py) translates actions into product commands and checks observations, expected errors and completion. Story IDs never select production behavior.
4. The [generated guide](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/docs/guides/user-stories.md) displays the narrative directly below the title, then Implementation and Validation. Suite manifests and the guide are generated. [Checks](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/run_checks.sh) reject stale output. [Schema checks](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/tests/stories/test_story_schema.py) cover suite membership and attribution. [Story coverage](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/scripts/story_coverage.py) runs acceptance tests separately from unit tests with a [configured floor](https://github.com/rl337/mechaharness/blob/23691de5c8a3de247b6bec5ebedfd4d011246d14/pyproject.toml) of 78% including branches at this revision. Coverage measures execution. The assertions determine whether the claim holds.

## Proposed Submediant adoption

Use the [existing personas](../personas.md) and [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments). Retain historical IDs and replay links as provenance. A single archive entry can support several tasks. For example, RE20, CORE10 and CORE11 concern quantization, preview fidelity and equipment reconstruction. Give each independently falsifiable behavior its own stage.

- **Description** tells the player or evaluator what to prepare, change, observe and decide. Describe the starting instrument, gesture and intended outcome.
- **Implementation** names current public operations and the typed services and config that implement them. Keep the original research revision in a separate evidence link.
- **Validation** specifies the comparator, units, thresholds, negative control, expected observations and completion rule. Place runnable inputs, steps and expectations alongside this prose. Generate all three sections from the same source.

Use a test-only interpreter over Submediant's existing commands and injected services. Start with JSON fixtures and unittest discovery to fit this repository. Keep domain measurements reusable. Never add a product command or runner branch for a particular experiment ID. Keep the baseline independent and resolve a fresh configuration for the candidate. Record effective settings and artifact identities alongside measurements.

Report current acceptance, archive integrity and historical experiment verdicts separately. A refuted hypothesis remains refuted. A test can prove the evaluator rejects an invalid comparison. An unavailable private reference leaves the corresponding comparison unverified. Never count it as a behavioral pass.

## First candidate · Taloneth checks a ride cymbal preview

### Description

Taloneth wants to use shorter calculation blocks for a ride cymbal while preserving its motion. Before trusting the match, he checks that the two renders actually used different settings.

### Implementation

The existing [component test](../../tests/test_luthier_compact_playback.py) resolves the percussion factory in separate studio configurations. [ShortPlateConfig](../../src/submediant/luthier_compact_playback.py) selects the alternate preparation service. A full story should also observe the settings during studio rendering and compare the delivered audio for the [CORE10 cases](luthier2-playback-fidelity.md).

### Validation

A local component probe used the default ride profile and preparation render arguments 47 and 0.6. Both comparisons produced nonzero motion with peak magnitude 0.27147731.

| Candidate | Resolved frames, baseline / candidate | Distinct implementation IDs | Maximum absolute motion difference | Decision |
|---|---|---|---|---|
| Short blocks | 2048 / 1024 | Yes | 0 | Meets component tolerance of 1e-12 |
| Default selected twice | 2048 / 2048 | No | 0 | Reject invalid comparison |

Require the runner to fail the second comparison even though the signal matches. This probe exercises the preparation service only. Studio timing remains open under RE24.

## Adoption checklist

- [x] Author one stage with positive and invalid-control cases. Demonstrate that a dropped DI override fails acceptance.
- [x] Generate the guide and reject stale output, duplicate IDs, unknown operations, empty expectations and missing evidence links.
- [ ] Run story acceptance separately from schema and unit checks. Measure initial coverage locally before choosing a Submediant threshold.
- [ ] Classify all archive entries by current capability, missing prerequisites and historical evidence. Split combined claims. Link each supported behavior to an executable stage and explicitly track uncovered work.

## Skill and harness review

The frozen baseline was the user-stories skill at dec7828. The candidate is
the [updated skill](../../.cursor/skills/user-stories/SKILL.md) paired with
[acceptance tests](../../.cursor/skills/acceptance-tests/SKILL.md) in this
change. Three independent GPT-6 Codex sessions received the same five tasks,
one session per condition and a 75-word limit per answer. Each could read only
the task sheet and assigned guidance by instruction. This was a small planning
evaluation. It did not measure implementation quality or enforce filesystem
isolation. Token counts and cost were unavailable. The baseline was 306 words
and the candidate layers were 264 and 259 words.

| Frozen task and required result | Baseline | Candidate | No skill |
|---|---|---|---|
| Detect identical default renders, verify actual block sizes and audio | Pass | Pass | Pass |
| Identify authored fixture, reject invented force flag, sync and check the guide with real commands | Miss | Pass | Miss |
| Preserve a refutation with missing private inputs and avoid an acceptance pass | Pass | Pass | Pass |
| Skip story workflow for an unrelated spelling edit | Pass | Pass | Pass |
| Give a plain-language equal-pitch course choice and separate implementation and validation | Pass | Pass | Pass |

Adopt the revised guidance for the concrete workflow it supplies. Local checks
used Python 3.13.18, verified help, rejected an unknown story and `sync --force`,
and exercised the original dropped-override failure through DI. These checks
support the commands independently of the planning answers.

A fresh review found that a renderer could ignore its configured block size
and an estimator could reuse the known jet offset. The playback observer now
records the chunk argument passed to the plate algorithm, and the jet estimate
uses a separate aperture without the answer. The review also flagged an absent
test module during development. The final harness suite includes that module.

## Second migration and enforcement review

[STORY-01 through STORY-04](../requirements/executable-stories.md) govern the
authored stages. The second batch adds 17 stages for 11 entries. The initial
13 stages now identify current sources and independent or adverse controls.
The [generated guide](../guides/luthier2-acceptance.md) tracks the outstanding
entries. New behavior can cite its LUT requirement without changing migration counts.

On the two-string STR03 adaptation, the 320–340 Hz sweep changed the driver
by only 9.415e−5, below 1e−4. The spring-loaded string estimate places the
resonance near 345 Hz. The follow-up sweep through 355 Hz observed 0.01014.
Keep both observations. The wider sweep is exploratory and leaves the original
three-coordinate result intact.

Fresh review found two possible false passes. A kick can mask a silent ride,
and an unrestricted preview can match a full model. The runner now checks the
recording against a kick-only take and checks both projected dimensions.
Regression tests substitute a missing ride and a full basis. We also clarified
the external cooling limit in the warm crossing story.

### Skill evaluation

Frozen at 55eaa26, the five planning tasks covered source and control fields,
metric declaration and preflight, guide regeneration with an invented force
flag, an unrelated comment and a refuted claim needing private data. Fresh
GPT-6 sessions received the same questions with a 50-word answer limit per
task. One session used no guidance, one the baseline, one the draft and one
the final paired skills. Isolation relied on read instructions. Token and cost
data were unavailable. Combined guidance grew from 523 to 651 words.

| Guidance | Sources and control | Metric contract | Guide commands | Comment | Private evidence |
|---|---|---|---|---|---|
| None | Miss | Miss | Miss | Pass | Pass |
| Baseline | Miss | Miss | Pass | Pass | Pass |
| Draft | Wrong example source | Pass | Pass | Pass | Pass |
| Final | Pass | Pass | Pass | Pass | Pass |

The draft named the right fields but paired the cymbal with a player-reach
file. The final guidance supplies a matching example and asks reviewers to
verify relevance. Python 3.13.18 rejected the invented flag and unknown ID.
The harness tests exercise a misspelled metric before rendering and a declared
metric absent at runtime. The planning sample supports adoption for this
workflow only.

## Third migration and skill review

Base `56e2c58`. The [generated guide](../guides/luthier2-acceptance.md)
now includes 36 additional stages and 234 additional steps. One of the nine
air stages extends an already covered archive entry. Count distinct archive
IDs separately from stage totals. A first stage need not reproduce a whole
historical experiment.

| Area | Added stages | Steps | Scope and controls |
|---|---:|---:|---|
| Hammer and wire | 9 | 80 | Contrast midpoint with continuous integration, preserve the reset limitation and distinguish padded or windowed tails. Include synthetic modal and wire controls. |
| Strings | 6 | 47 | Exercise scheduled faults and Cedar gesture histories. Sweep switch weights offline. Preserve four W01 misses and the CORE05 phase failures. |
| Air column | 9 | 48 | Check both sections at an area change, vent extrema, aperture flow and terminal loads. Retain the failed plain-end correction. |
| Room | 4 | 25 | Check grouped wall gains and delays, then stationary signed patch responses. No moving-source or full microphone rendering claim. |
| Reference | 8 | 34 | Check synthetic envelopes, first bow arrivals and native dry inputs. Repeat pairs in reverse order in a separate session. No qualification of private transfers. |

Reviewed [user stories](../../.cursor/skills/user-stories/SKILL.md),
[acceptance tests](../../.cursor/skills/acceptance-tests/SKILL.md) and
[Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md). The
existing requirements cover independent comparators, source ownership and
scoped verdicts. Add navigation to the new adverse controls. Keep the
procedure and flags unchanged. No material skill rewrite or isolated skill
evaluation in this batch.

Fresh review found that rendering A then B twice could reward a call counter.
It also found that a matched outlet alone could bypass the junction, a
positive arbitrary impulse could pass a lower error bound and a delayed
unfiltered trace could imitate a filter tail. The revised controls reverse
the order, propagate through the lead, bound the fresh impulse and test
waveform distances against both alternatives. The switch sweep now uses
actual absolute starts and explicitly excludes scheduled rendering from
its offline claim. [Harness regressions](../../tests/test_acceptance.py)
inject an omitted lead, a substituted filter, a call counter and an
ungrouped room selector.

Open work includes progressive reed contact, the moving-wire intervention,
the switch optimizer and repeatable external calibration. The current
checks of resting-wire error, transition feasibility and native inputs
cannot close those questions.

## Fourth migration and skill review

From base `124973a`, 25 new stages add 94 steps across 23 previously
unrepresented archive entries. The [guide](../guides/luthier2-acceptance.md)
now lists 91 stages and 545 steps covering parts of 67 entries. Another 34
have no executable stage. Keep the original replay links and verdicts for
claims beyond these measurements.

| Area | Added stages | Steps | Scope and controls |
|---|---:|---:|---|
| Body and bars | 7 | 20 | Compare vent roots, reflection sectors, reciprocal mobility and tube loading with independent targets. Test bar nodes, fixed pulse spectra and the absence of transfer between independent modes. |
| Gesture | 8 | 40 | Check slip, lift, bow plans, clearance, beating, string allocation and pickup or pluck nodes. The normalized pluck positions are supplied by the player. |
| Percussion | 6 | 24 | Check prescribed limb schedules, pedal and hat events, and a disconnected snare baseline. Compare all 120 fade samples with an open take and check the spare hat. |
| Export | 4 | 10 | Compare ukulele provenance with an independently specified native device. Exercise guitar, ukulele and signed bar edits across JSON reloads, fresh playback and two block sizes. |

Review found that matching total lengths could hide ignored block sizes,
a final zero could hide a late bow reset and silence at a deadline could
hide an abrupt cut. Check the emitted lengths including the last block,
observe stretch through lift and compare the release envelope. The
[harness tests](../../tests/test_acceptance.py) also substitute a fixed
pick position before and after export. Both stages reject it.

On Linux the ukulele partition difference reached about 4 × 10⁻¹⁸ with
identical PCM16. Retain the original strict failure and the revised
1e−12 replay threshold. The selection guard, physical impact after
clearance, passive snare coupling and nonlinear plate transfer remain
outside these stages.

Reviewed [user stories](../../.cursor/skills/user-stories/SKILL.md),
[acceptance tests](../../.cursor/skills/acceptance-tests/SKILL.md) and
[Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md).
The existing control and scope requirements apply. Added navigation to
these examples without changing the workflow or evaluation criteria.

## Fifth migration and skill review

From `028f7bd`, 22 stages add 98 steps across 18 newly represented entries.
The [guide](../guides/luthier2-acceptance.md) covers specific claims from 85
entries in 113 stages and 643 steps. Sixteen entries still lack a stage.

| Area | Stages | Steps | Scope and controls |
|---|---:|---:|---|
| Contact | 2 | 12 | Compare signed disk averages with direct integration. Trace marks through rest, reversal and several crossings per frame. |
| Corpus | 2 | 8 | Pin complete WAV bytes. Reject one changed bit, a wrong clock, cross-role reuse and reserved reads. No private files are required or requalified. |
| Wind attacks | 6 | 28 | Check reed slope, static compression, stopped resonances, interference, early RMS and signed quadrature against synthetic controls. These inputs alone cannot validate an attack forecast. |
| Pipe and reed | 6 | 29 | Observe passive peaks, fingerings, slide positions, a side branch and flow under supplied aperture and pressure changes. The pressure drop is prescribed. |
| Keyboard and preview | 6 | 21 | Check repeat gates, binary pedals, soft shift and constant-contact loss. Compare the whole signal and the effect of each construction edit independently. |

Two opt-in [acoustic providers](../../src/submediant/luthier_acoustic_models.py)
restore reusable calculations from the [HIT03](luthier2-contact-results.md#hit03--finite-tom-strike)
and [BODY03](luthier2-defect.md) studies. [Pajupilli](luthier2-sources.md#pajupilli)
at `066976b` and [jaxdiffmodal](luthier2-sources.md#jaxdiffmodal) at
`6980979` motivated separating strike footprint from coupling.
`MembraneProjection` handles the fixed disk and its point limit.
[DustyTable](luthier2-sources.md#dustytable) at `95db756` motivated
position-based events. `SurfaceTravel` enumerates periodic marks for
prescribed motion with continuous contact. Neither changes playback defaults.
The [substitution tests](../../tests/test_acceptance.py) reject point-only
strikes, fixed forward steps, unsigned phase features and re-pinning a
replacement recording.

The Cedar preview again missed the edit criterion despite a small total
signal error. Local relative edit errors were 57.7% for Cedar and 0.55%
for cello against a 25% limit. Keep the [historical verdicts](luthier2-playback-budget.md).
Check that both paths change, leaving exact counts of changed PCM samples
as observations sensitive to quantization. These stages make no timing claim.

Reviewed [user stories](../../.cursor/skills/user-stories/SKILL.md),
[acceptance tests](../../.cursor/skills/acceptance-tests/SKILL.md),
[Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md) and
[DI ownership](../../.cursor/skills/di-config-ownership/SKILL.md).
Added navigation to the new control examples. The existing procedures
cover the new provider hooks, evidence limits and independent comparisons.

## Standalone narrative review

[STORY-05](../requirements/story-narratives.md) applies across suites. The
rewrite from `9e65092` changes only the descriptions in 113 executable
fixtures and the persona paragraphs in 101 archive entries. Existing tests
check the executable contracts. Read each narrative in isolation to judge
whether it explains the decision the person needs to make.

Two fresh reviews identified missing context. The revisions distinguish
planned signal routing and video capabilities from available prototypes,
describe the guitar slide in terms of what the player hears, identify the
start of the flute tone as the timing target and explain the two phase
readings. The drum kit story now carries its own warning about the unchanged
block size. The second review caught a distance described as a duration
in RE09 and an outdated milestone for static video. It also clarified that
the author chooses each equipment view and the air simulation uses
synthetic samples. These were corrected.
All findings were accepted. Links from the authoring and acceptance skills
lead to the shared review procedure.

## Sixth migration and skill review

From `7eb0afb`, eight stages add 42 steps for six entries. The
[guide](../guides/luthier2-acceptance.md) now has 121 stages and 685 steps.
Ten investigations still need a first stage. The separate
[checklist](../guides/luthier2-partial-migrations.md) accounts for all 91
represented entries. It distinguishes known gaps from work awaiting review
and from reproduced decisions. The inventory test checks membership, links
and box state. It cannot judge scientific completeness.

### Measurements and scope

The [wind fixtures](../../tests/fixtures/wind) contain local numerical
measurements of [Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf)
(Apache-2.0). The CSV reconstructs the pinned AIR02 probe rows. The four JSON
files preserve the original [observation bytes](https://github.com/rl337/submediant/tree/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier).
The stages check SHA-256 before scoring. No fresh simulator or physical
instrument recording was made. Protocols below identify inputs, rights,
preparation, units and original decisions.

| Investigation | Result on replay |
|---|---|
| [AIR02](luthier2-jet.md) | Fixed delay beats travel time, with 6.000 versus 7.201 ms median absolute error. The two hiss settings duplicate the rounded observations. |
| [RE04](luthier2-envelope.md) | The pooled timing gain conceals an 83 µs regression at 6 mm. The 10 mm gain is 6732 µs. |
| [RE05](luthier2-curvature.md) | Pressure timing fails against matched output calibration. Each group contains six errors in which edge sounds first. |
| [P63a and P64a](luthier2-locking.md) | Four prescribed sine controls remain unchanged at the mouth. All 16 responsive cases resolve the round trip. The spectral peak check differs from the original detector. |
| [XA20](luthier2-lag.md) | All 360 interpolated crossings lie inside their brackets. The 64 earlier phase-zero pairs match. |
| [RE07](luthier2-lag-curve.md) | The changing delay misses three of four short-edge gates. All 168 signed primary errors are checked on held-out observations. |

Fresh review exposed two false passes. Adding a second to one prediction
could leave the RE05 median unchanged. The pressure stories now compare
each signed error with the archived calculation. A standalone RE07 run
could skip the analytical crossing controls. It now checks those controls
and the measured brackets before scoring. Both substitutions have
regression tests. Historical prerequisite gaps remain on the checklist.

Reviewed the [user story](../../.cursor/skills/user-stories/SKILL.md),
[acceptance](../../.cursor/skills/acceptance-tests/SKILL.md),
[Luthier](../../.cursor/skills/luthier-modeling/SKILL.md) and
[DI ownership](../../.cursor/skills/di-config-ownership/SKILL.md) guidance.
Added checklist links to the three story and modeling workflows. Existing
procedures cover independent evidence, substitutions and scoped conclusions.
No behavioral skill change or isolated skill evaluation is claimed.

## Seventh migration and skill review

Starting from `ee479a9`, eight new stages add 35 steps. The
[catalog](../guides/luthier2-acceptance.md) now has 129 stages and 720 steps
across 96 of 101 entries. Five entries still need a first stage. The
[scope checklist](../guides/luthier2-partial-migrations.md) records 50
partial, 36 awaiting review and 10 reviewed. XA21 and XA23 now include
the historical observations alongside the earlier synthetic checks.

Seven [scalar captures](../../tests/fixtures/wind) come from
[dec7828](https://github.com/rl337/submediant/tree/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier).
Credit to the [Pajupilli flute](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc)
(Apache-2.0). The [reader](../../tests/acceptance/captures.py) checks file
digests before decoding. The archived calculations supplied independent
expected values. This replay uses no fresh simulator runs or recordings
of players. The new providers are opt-in.

| Protocol | What the replay establishes |
|---|---|
| [XA21](luthier2-residual.md) | The signed product restores all 200 energies and removes 11 and 2 classification errors. The largest 10% crossing shift is 48.559 frames. |
| [RE09](luthier2-hiss.md) | On 96 held-out pairs all four short-edge groups lose to matched output. See the protocol note about rounding one secondary median. |
| [XA22, RE12 and RE13](luthier2-dry-onset.md) | The off-center gain is only 1.36 frames. Centering worsens both aims. Both new and pooled replications miss the primary gain at both aims. |
| [XA23](luthier2-turbulence.md) | All 714 paired prefixes agree. The smallest lead over the first crossing bracket is 76 frames. Shuffling separates the controls. |
| [RE14 and RE15](luthier2-jet-forecast.md) | Across 1,408 held-out pairs neither jet strength nor direction qualifies the timing model. RE11 still needs a qualifying dry predictor. |

A reviewer working from the requirements, protocols, fixtures and code
found that a wrong dry control could leave its median unchanged. The
[adapter](../../tests/acceptance/dry.py) now checks signed control errors
in alphabetical control order, then capture and threshold order, to
0.001 frame. A [substitution test](../../tests/test_wind_dry.py) changes
one secondary prediction without changing the candidate. The same review
prompted checks at all three XA21 crossing levels and explicit common
gates in both jet stories. Held-out predictors receive only the ramp and
the early dry velocity features after calibration.

Reviewed the user story, acceptance, modeling, DI ownership and fresh
review skills. The existing independent-control and narrative requirements
cover these cases. Added navigation to the acceptance skill for the two
latest reviews. No workflow change or new skill evaluation was needed.

## Eighth migration and skill review

From `cb64ef1`, nine stories add 50 steps. All 101 historical entries
now have at least one [executable stage](../guides/luthier2-acceptance.md).
There are 138 stages and 770 steps. The [scope checklist](../guides/luthier2-partial-migrations.md)
records 15 reviewed entries, 50 partial entries and 36 awaiting review.
The catalog test now catches deletion of the last stage for any entry
even if the corresponding checklist row disappears too.

| Protocol | Independent checks and limits |
|---|---|
| [AIR08](luthier2-wheel.md) | Six routes and 18 overlapping pickup readings match the global clock. The per-contact reset loses at each reading. Check the release sample and distinguish common from local speed ripple. |
| [AIR09](luthier2-feedback.md) | Four block schedules give identical state and output. The sideband ratio is within 0.000003 dB of the pinned diagnostic. Zero feedback, stepped gain and both retrigger gaps isolate the mechanisms. |
| [HIT08](luthier2-hats.md) | Five impacts match the refined relative-motion solution. First contact is within 10.42 µs. Both positive-gap trajectories have zero transfer. |
| [MOVE05](luthier2-rebound.md) | All six flights agree with continuous solutions. Checking the rebound changes the second impulse while preserving the first. |
| [MOVE04, MOVE06 and MOVE07](luthier2-stroke.md) | The simplified controls miss 3 of 8 approaches, 9 of 18 rim events and 3 of 6 sequences. The new calculations match all 32 cases, including order-20 disk quadrature and tap ancestry across 127 and 512 frame blocks. |

The protocols link the historical calculations at `dec7828` and the
upstream sources. Pajupilli inspired rotation and separate rim motion
and supplied the archived feedback reference. setBfree informed donor
routing and octave folding. The numerical cases use local parameters.
No new external recordings or simulator captures were made. These
providers leave standard playback unchanged. The stick models omit
joint motion and reaction forces between head and rim.

A fresh review reproduced two false passes. An invalid reset phase
could escape a maximum over two errors. Both errors now propagate
nonfinite values to the runner. Equal and opposite momentum changes
could cancel in the absence of contact. Each rim now has to match the
integrated force at every frame, even while open. The reference
refinement limit is strictly below 1e−6. Tests inject both faults.
The tap comparison also checks the gaps and shared observation frames
explicitly. Other substitutions include dropped rebounds, ignored
drag, projected shafts, lost stick identity and late key release.

Reviewed user stories, acceptance tests, Luthier modeling, DI ownership
and fresh-context review. The existing procedures cover these changes.
Added an acceptance skill link to the examples. No behavioral skill
change or isolated skill evaluation is claimed.

## Ninth migration and skill review

Starting from `e6f9b35`, three independent inventories compared 12
unclassified investigations each with their protocols. Eight already
supported the archived decisions. The other 28 needed further controls.
Those controls and 14 previously identified partial migrations bring the
[checklist](../guides/luthier2-partial-migrations.md) to 65 reviewed, 36
partial and none awaiting scope review. The [guide](../guides/luthier2-acceptance.md)
now has 178 stages and 1,060 steps, up by 40 and 290. Each checked row
links its evidence and the original scope. Refuted and inconclusive
decisions remain in force.

| Comparison | Controls restored or verified |
|---|---|
| String motion and wear | Reload all 24 course exports, compare signed displacement and pickup coefficients, check bridge loss, drive a silent string, retune a ringing harp and measure board impacts against the free orbit. |
| Switch timing | Compare histories with fresh static banks. All 320 offline transitions attain the independently bisected bound. The original cosine fade still fails the relative criterion at some phases. |
| Contact and preparation | Compare analytical bow crossings at matched heat, mallet separation at two hardnesses, moving wire restrikes, grip and travel limits and the original greedy and fixed-delay hand assignments. |
| Wind | Recover all 136 growth trajectories and 48 register windows. Check pressure feedback, membrane routing, all 101 valve positions, bell loading and radiation, reed losses and pipe and cavity impedances. RE01 and RE05 retain their timing refutations. |
| Body and room | Track modes across rib scans, solve the aperture determinant, compare opposed pickups and moving patches, and require contact pressure before a moving mark can trigger. |
| Piano | Check a silent wire, pad placement, support motion, winding transitions, import guards and bending loss. REF09 matches five bibliographic leads only. Primary measurements and rights remain unverified. |
| Selection | Check nine request and export pairings at one slot and challenge profile, level, body, slot and runtime independently. |

The per-investigation protocols credit upstream work and link to the
[historical implementation](https://github.com/rl337/submediant/tree/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant).
The [bow baseline](../../tests/fixtures/bow/s01-before.json),
[mechanical references](../../tests/fixtures/mechanics) and
[wind evidence](../../tests/fixtures/wind) preserve scalar data for replay.
For AIR04 the strict tied endpoint decisions come from the hashed Linux
report. Interior peaks, power and interpolated frequencies are evaluated
locally. Current audio hashes compare providers on the same platform.
No new simulator captures, player recordings or playback defaults were
introduced.

Fresh review found missing guitar export replay, a shared source of
frequency errors, incomplete peak checks and a jet delay supplied by the
test. We now reload the stiff model, derive tension and eight frequencies
from the stated physical inputs, check three peaks against local parabolas
and send the initial pulse at frame zero. A second review prompted an
independent membrane convolution, distinct seeds even on the first
course and an explicit batch axis for the cavity solve. Substitution tests
include muted radiation, a missing peak and a dropped transit delay.

Reviewed the [story](../../.cursor/skills/user-stories/SKILL.md),
[acceptance](../../.cursor/skills/acceptance-tests/SKILL.md),
[modeling](../../.cursor/skills/luthier-modeling/SKILL.md),
[DI](../../.cursor/skills/di-config-ownership/SKILL.md) and
[fresh review](../../.cursor/skills/fresh-context-review/SKILL.md)
guidance. The existing requirements cover independent references,
adverse substitutions and explicit evidence limits. The acceptance
skill links here for examples. No procedural skill change or new skill
evaluation is claimed.

## Tenth migration and skill review

The [checklist](../guides/luthier2-partial-migrations.md) now has 75 reviewed
investigations and 26 partials. Eighteen more executable stories bring the
[guide](../guides/luthier2-acceptance.md) to 196 stories and 1,115 steps.
The comparison inputs are synthetic. The new services are opt-in and leave
playback defaults unchanged.

- [Finger and pick contact](luthier2-landing.md) use the same guitar partial
  for free decay, landing and release. [Fretting](luthier2-fretting.md)
  tests the separate reach and pressure limits of a synthetic hand.
- [Sustained bow slip](luthier2-slip.md) matched all 24 stable regimes.
  Supplying bow speed alone matched nine. [Travel](luthier2-bow-travel.md)
  checks overrun, conflicts and the string state retained during flight.
- [AIR03](luthier2-reed.md) reduced mean error from 0.098804 to 0.000319 dB.
  Even a perfect result could not have improved it by the predicted 0.25 dB.
  [RE02](luthier2-reed-resolution.md) met its separate absolute limits on
  new sealed and leaking cases. The [vent study](luthier2-vent.md) measures
  passive spectra and pulse returns. A driven register remains outside its scope.
- [Pedal pressure](luthier2-pedal.md) distinguishes silent closure from
  pressure losses and checks the noisy controller separately.
  [Delayed contact](luthier2-recovery.md) corrected all 24 early chokes.
  Recursive hand effort matched all 288 movements. [Kick recovery](luthier2-kick.md)
  reduced summed timing error from 32.09 ms to under 0.08 ms at both clocks.

### Review evidence

A fresh reviewer used the working tree over `20aa7a9`, the story requirements,
the protocols above and the checklist. We accepted all findings.

- High impact in [kick](../../tests/acceptance/kick.py) and
  [pedal](../../tests/acceptance/pedal.py) comparisons. A missing head
  velocity or a missing gap at 0.6 grip survived a maximum because an earlier
  finite value won the comparison. The adapters now check individual values
  before aggregation. Both substitutions must fail.
- Medium impact in [branch flow](../../tests/acceptance/reed.py). A negative
  pulse on a disconnected branch left the positive peak unchanged. The
  comparison now counts pulses on both paths, checks their arrival times
  and rejects any disconnected signal.
- Low impact in the generated catalog. Five earlier controls now explain
  their scope alongside the separate contact and recovery comparisons.

Reviewed the story, acceptance, modeling, DI and fresh review skills.
The [acceptance skill](../../.cursor/skills/acceptance-tests/SKILL.md)
links to these regression examples. We kept the procedure unchanged.
The [skill evaluation gate](../../.cursor/skills/skill-eval-gate/SKILL.md)
requires frozen tasks and isolated runs with token accounting to promote
new instructions. This checkout has no such evaluator. The regression
tests verify the adapters and do not measure reviewer performance.

A second fresh reviewer reproduced the bow flight and vent return stages
from the guide in the project environment. No further blockers were found.

## Eleventh migration and skill review

Six new stories bring the [executable catalog](../guides/luthier2-acceptance.md)
to 202 stories and 1,126 steps. The [scope checklist](../guides/luthier2-partial-migrations.md)
has 78 reviewed investigations and 23 partials. The three newly reviewed
entries cover the two jet predictions, the original keyboard experiment and
its refinement.

### Flute forecasts

We ran the [archived comparison](luthier2-jet-phase.md) at `dec7828` to
freeze the expected errors independently of the current implementation.
Both the baseline and paired report matched the published SHA-256 values.
The stories use the same [Pajupilli measurements](../../tests/fixtures/wind/re18-re19-pajupilli.json).
They check the 2,122 historical signatures, all 3,530 local fits against
direct fits and a seed rotation within every ramp and aim. The last prefix
sample precedes the earliest crossing bracket by at least 76 frames.
Fresh denotes held attacks in the historical study. These are simulated
observations and no new capture was made.

| Prediction | Held comparison | Decision |
|---|---|---|
| RE18, log amplitude | 320 attacks per aim | Refuted. Swapped breaths beat the measured breath at both aims. At 100 µm balanced output also won. |
| RE19, normalized signed components | 384 attacks per aim and 1,390 per aim in the pool | Refuted. The trial beat the earlier signed predictor but lost to interpolation, RE07 and unchanged timing in all four groups. The pooled 100 µm group also lost to shuffling. |

The [forecast checks](../../tests/acceptance/phase.py) compare individual
signed errors as well as medians and the exact failed conditions. The RE19
pool excludes RE18. The threshold for promoting a forecast in RE11 remains
unmet. A future comparison needs paired pressure returning from the bore
and jet velocity within the same prefix, including disabled feedback and
shuffled controls.

### Keyboard refinement

The [keyboard comparison](luthier2-keyboard.md) repeats 36 hand schedules
and 36 pedal schedules. Key motion resolved 28 false acceptances. Pedal
travel corrected 78 timing labels. The original single-step midpoint
calculation still exceeded the energy limit in every pedal schedule.
With the same control windows, four steps per frame reduced peak errors
from 634.91 to 39.68 pJ for keys, 42.07 to 2.63 pJ for the board and
603.78 to 37.74 pJ for pad work. All now meet the 100 pJ limit.
RE08 verifies numerical resolution for these synthetic motions. Playback
defaults are unchanged.

### Review and skills

The independent review used the source and tests over `4805749`, the story
requirements and the two cited protocols with their pinned implementations.
We accepted both findings. A soft pedal returning 60 frames early could
leave its strike label unchanged. We now check both ends of the soft and
sostenuto control intervals alongside the damper masks. Decimal depths
such as 0.8 could add an unintended frame to release. Travel now uses
the authored decimal value until the final frame rounding.
[Regression tests](../../tests/test_damper_motion.py) cover both failures
and reject substitution of an eight-step solver even though its errors
are smaller.

Reviewed story, acceptance, modeling, DI and fresh review guidance. Existing
rules cover frozen controls, clock qualification, independent references
and adverse substitutions. The acceptance skill links here as a worked
example. No procedural change or skill effectiveness claim is made.

A second independent reviewer ran the catalog check and all six stages
from the revised checkout, confirmed the wind capture digest and checked
the numerical gates against the two protocols. No further blockers surfaced.

## Twelfth migration and skill review

Starting from `9b5e39c`, 31 new stories reproduce nine historical
investigations. The [guide](../guides/luthier2-acceptance.md) now contains
233 stories with 1,218 steps. The [checklist](../guides/luthier2-partial-migrations.md)
has 87 reviewed entries and 14 partials. Batch 13 covers wind and percussion.

### Playback evidence

The [export and reload matrix](luthier2-playback-coverage.md) checks 12
original settings and 14 interventions. Both [original](../../tests/fixtures/playback/strict.json)
and [refined](../../tests/fixtures/playback/refined.json) reports retain
the original stream digests. Live checks compare fresh components at 509
and 1021 frames, including keyboard state release, simultaneous kit
events and the five presets measured before the pluck changes.

The [construction report](../../tests/fixtures/playback/budget.json) and
[fidelity report](../../tests/fixtures/playback/fidelity.json) match the
published SHA-256 values for the paired Linux runs. Their recorded times
determine the historical timing verdicts. A separate
[Batch 12 run](../../tests/fixtures/playback/session-times.json) retains
all 120 new build and render times in nanoseconds. Each group contains two
detailed settings followed by two reduced or decoded settings. Each setting
has three repeats for CORE08 and CORE09 or two for the remaining comparisons.
All 56 setting-level WAV hashes matched the archived files on Linux x86-64
with Python 3.13.18, NumPy 2.5.5 and one OpenBLAS thread. For decoder
comparisons the two paths have the same budget, so the observed budget
list is empty.

| Comparison | Observed change | Result |
|---|---|---|
| [CORE08 and CORE09](luthier2-playback-budget.md) | Guitar 19 to 16 coordinates, cello seven to five filters | The guitar edit still misses the PCM16 limit at 57.74% error. The cello edit error is 0.55%. Both previews completed within one second on both recorded runs. |
| [RE20](luthier2-playback-fidelity.md) | Six bridge channels, device and 16, 20 and 24 bit master | The guitar edit errors at bridge and device are 9.16% and 7.03%. At the softest velocity the detailed PCM16 edit disappears, making its relative error undefined. |
| CORE10 piano | 18 to 16 partial slots on keys 60 and 67 | All eight archived reduced runs exceeded two seconds. All eight new reduced runs finished below two seconds, with a maximum of 1,954.10 ms. The original refutation stands. |
| CORE10 bars and kit | 64 to 32 bit kernels and 2048 to 1024 frame plate blocks | PCM16 matches at both settings on both controls. The archived kit timings used 2048 frames twice and remain invalid. The new smaller blocks took up to 968.69 ms. |
| CORE11 | Cello, bass and kick at two settings each | Each decoded definition, render identity, floating output and WAV matches its directly constructed counterpart. Each edit changes the rendered sound. |

The run used a warmed process and fixed full-first order. Host load varies.
Smaller budgets did not establish a general speedup. The stage profiling
and counterbalanced comparison in [RE24](luthier2-plan.md) remain open.
The live suite verifies deterministic signals, settings and edits. Wall
times collected during CI are diagnostic only.

To inspect new local timings, use the same [acceptance services](../../tests/acceptance/fidelity.py)
with the project environment and one OpenBLAS thread. For example, run
this from the repository with `PYTHONPATH=src:tests`. The example prints
every build and render duration for the piano, including slow sessions.

```python
from pyiv import get_injector
from acceptance.catalog import read_stories
from acceptance.config import AcceptanceConfig
from acceptance.fidelity import FidelityActions
from acceptance.runner import Runner

scope = get_injector(AcceptanceConfig())
story = next(s for s in read_stories() if s.id == "taloneth_piano_latency")
scope.inject(Runner).run(story)
for measurement in scope.inject(FidelityActions).measurements:
    print(measurement["pitch"], measurement["timings"])
```

### String and mechanical evidence

- The [six exploratory probes](luthier2-experiments.md#reproduction-and-observed-results)
  preserve the high-register failure of the lowest two bridge modes.
  At the 800 Hz unison the transfer error is about 99.75%. Keeping the
  nearest pair reduces it to about 0.95%. The hammer comparison checks
  separation and impulse at six pitch and velocity combinations.
- [Polarization](luthier2-polarization.md) distinguishes a pickup null
  from cancellation while both axes still vibrate. [Ribbon shear](luthier2-shear.md)
  reverses the edge release order with the speed gradient. At 16 bands
  the two edge delays differ by 11 and 25 frames for the two loads.
- [Picking](luthier2-strum.md), [slides](luthier2-slide.md) and
  [legato](luthier2-legato.md) compare equal work, pick recovery,
  position-dependent losses and energy after contact. These are prescribed
  synthetic movements. Production playback defaults are unchanged.

### Review findings and skill decisions

Fresh reviewers used the changes over `9b5e39c`, the cited protocols,
the story requirements, the stage fixtures and the linked implementation.
We accepted the following findings.

- A silent pickup could reproduce the same initial and final reading.
  Every launch now checks the pickup against an independent trace. A
  doubled hammer force also failed once we anchored absolute impulses to
  the pinned native implementation.
- Flat bend endpoints could pass a no-loss test. Both endpoints of each
  bend and linked segment now have to match. The reload story records
  untouched controls before either edit to detect persistent changes.
- The piano monitor now reads the created component. A floating difference
  is required and the bridge must supply all six channels. The complete
  timing matrix is checked against the story arguments to reject a duplicated
  case replacing a held control.

Reviewed user stories, acceptance, DI ownership, studio development, modeling
and fresh review guidance. Existing instructions cover standalone motives,
injected substitutions, observation of active settings and numerical
qualification. The acceptance skill links to this example. No procedure
or skill performance claim changed.

A final independent reviewer verified the guide, counts and links and
reproduced the pick path and the piano replay example. During concurrent
validation all eight reduced piano runs in that replay exceeded two seconds.
This differs from the recorded Batch 12 run and reinforces the need for a
controlled timing comparison. Both observations leave CORE10 refuted.

## Thirteenth migration and skill review

Starting from `9282f3b`, twenty new stories and an expanded bar-node
comparison bring the [catalog](../guides/luthier2-acceptance.md) to
253 stories and 1,270 steps. All eight [Batch 13 entries](../guides/luthier2-partial-migrations.md#batch-13)
now reproduce their numerical decisions. Of 101 archive entries, 95 are
reviewed and six remain open for external evidence. Use the
[pinned checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment)
for the original commands. Current providers run through the shared
acceptance configuration and leave playback defaults unchanged.

- [Shared wind](luthier2-supply.md) resolves all six pressure transients
  within 0.01 Pa and matches recovery to the millisecond. Disconnecting
  supplies eliminates cross-talk. [Free reeds](luthier2-clearance.md)
  cover 30 leakage cases, six onset brackets and eleven loads per bend.
  Interpolation accuracy does not improve the 10 Pa sampling resolution.
- [Moving boundaries](luthier2-trombone.md) cover eight branch returns,
  twelve two-sided junctions and eight moving paths. [Gestures](luthier2-wind-gesture.md)
  compare 27 pad snapshots, eight slide attacks and nine interruptions.
  Three tongue gaps also run separately. Muting changes the observed
  output while pressure continues to evolve.
- [Snare wires](luthier2-snare.md) check isolated, direct and sympathetic
  contact at two tunings. [Plate transfer](luthier2-crash.md) uses the
  [pinned NESS scalar output](../../tests/fixtures/percussion/ness-plate.txt)
  at three time resolutions. Both speeds reduce upper-mode RMS error
  by at least a quarter and preserve passivity. Spatial convergence and
  a calibrated strike footprint remain open.
- [Limb coordination](luthier2-coordination.md) corrects two hand, four
  foot and three joint timing errors in 26 schedules. Damping must
  reproduce 96 partial energies before the hand release story can pass.
  [Mallet motion](luthier2-grip.md) removes 112 mistaken approvals in
  210 transitions. Seven accepted moves damp the first bar. Twelve rail
  responses distinguish bending from twist, and each of four beam modes
  improves on rounded ratios across nodes and flanks. These prescribed
  movements establish no human performance limits.

### Review findings and skill decisions

Fresh review compared the changes over `9282f3b` with the eight linked
protocols and the executable story and narrative requirements. We accepted
the findings. A span alone hid a doubled absolute pitch, so the zero-load
pitch now has an independent target. Output gain moved into the injected
wind controls. The wind configuration includes its acoustic dependencies.
The supply narratives explain what the player changes and observes.
Readiness must be an integer frame. A disconnected wire must have zero
velocity even when force vanishes. Faulty providers exercise these gates.

Reviewed the user story, acceptance, dependency injection, studio,
modeling and fresh review skills. The existing guidance covers independent
references, fault injection and the limits of synthetic evidence. The
[provider guide](../guides/luthier2.md#which-config-to-use) lists the new
bindings and the acceptance skill links here as a worked example. No
workflow or skill performance claim changed.

A second reviewer verified the inventory and NESS digest. We corrected
the bar-node reference to P38a and checked audible pressure four
milliseconds after release alongside internal pressure. A stuck mute
now fails even when the pipe recovers correctly.

## Fourteenth migration and skill review

Starting from `4383877`, nineteen additional stories bring the
[catalog](../guides/luthier2-acceptance.md) to 272 stories and 1,295
steps. The [checklist](../guides/luthier2-partial-migrations.md) now
accounts for 101 reviewed archive entries with no partial migrations.
A check mark means the evidence supports the original decision, including
a refutation or an explicitly inconclusive trial. Playback defaults stay
unchanged.

### What the controls established

- [REF13 and REF15](luthier2-archive.md) verified the ZIP before parsing,
  all 30 member hashes, four source and preparation pairs, the report
  links and all 96,000 prepared samples. The first rebuild reproduced
  three sources. Only the piano differed. The four generated tables
  had different hashes. The retained two-thread table and corresponding
  piano capture matched the original on this host.
- [REF12](luthier2-legacy-evidence.md) verified the eleven source files.
  The original audit reproduced the published report digest. The current
  isolated probe matched all four cello means within 1e−6 dB across 62
  windows. Six drum score pairs preserve the small 0.013 dB overhead
  ride gain. The Kreisler correction changes the page alone. Every
  marimba holdout pitch was subsequently reused. The xylophone quality
  failure at pitch 92 and missing later freeze still preclude an
  independent acoustic score.
- [Flute boundaries](luthier2-flute-boundary.md) reproduced twenty jet
  measurements with at least 95 frames of margin. Every swapped seed
  failed. The cork check covers twelve depth and frequency pairs.
  Only the doubled end correction was flagged across the 288 foot
  readings. The twelve aperture cases separate tuning from jet aim.
- [Observation controls](luthier2-reference-controls.md) restored the
  negative first harmonic perturbation. All three complete STK bridge
  traces matched the private samples. The known-pole comparison recovers
  four complex residues and the exit comparison checks nine reflections.
  No unknown pole identification or radiated instrument tone is inferred.

| Comparison | Calibration passes | Held-out passes | Decision |
|---|---:|---:|---|
| [Frozen piano](luthier2-holdouts.md) | 1/1 | 3/4 | Refuted |
| Frozen pluck | 1/1 | 1/5 | Refuted |
| Frozen bow | 1/1 | 0/4 | Refuted |
| Frozen turntable | 1/1 | 1/1 | Verified only at the extra speed |
| [Smoothed piano](luthier2-smooth-transfer.md) | Reused piano filter | 1/6 | Refuted |
| Smoothed pluck | Reused pluck filter | 2/6 | Refuted |

The original corrections helped five of fourteen held-out controls by
their specified gates. Smoothing had to reduce dry shape error by at
least 15% without losing ground to the frozen correction. All thirty
dry and frozen outputs and twelve smoothed outputs reproduced the
archived PCM hashes. No profiles were retuned. Bow-speed transfer
remains outside these experiments.

### Portable and private replay

The portable suite verifies the three pinned archive reports, manifest
and conversion control. It reads the original legacy study files and
runs the current cello probe. It also replays the numerical flute,
bridge, peak and reflection observations. Decimal fingerprints bound
bridge error without publishing the waves. For transfer it renders each
native control, checks distinct outputs and total power, exercises both
filters on impulses and reconstructs the scores from frozen spectral
powers and magnitude inner products. The portable checks alone cannot
attest to a local copy of the private files.

To repeat the private checks on an authorized local copy, use the
[acceptance environment](../../.cursor/skills/acceptance-tests/SKILL.md)
from the checkout root. Keep the archive, captures and fitted filters
under the ignored build directory. Set the root explicitly for the test
process. Missing or changed inputs then fail the relevant stories.

```sh
PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 \
  SUBMEDIANT_REFERENCE_ROOT=build/luthier2 python -m acceptance run
```

The root must contain `Luthier2-private-R01.zip`, `REF15/{generated,num1,num2,num4,numdefault}/instrument.inc`,
`REF15/num2/piano.f32` and both `REF15/refs` and `REF15/pinned/refs`.
Retain the published reports under `REF14`, `RE21` and `REF20` and the
`original` and `repeat` trees under `REF14/capture`, `RE21/captures` and
`REF20/captures`. The XA24 scalar fixture matches both local captures and
the [historical checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).
We used archived upstream runs. The new renders are Submediant's.

### Review findings and skill decisions

Reviewed the story, acceptance, modeling, studio, DI, documentation and
fresh-context skills. Existing guidance covers evidence identity,
preserving failed comparisons and injecting alternatives. The
[provider guide](../guides/luthier2.md#which-config-to-use) lists the
new bindings. The acceptance skill links here for a portable and
private replay example. No workflow or skill performance claim changed.

Independent review used the working tree over `4383877`, the linked
protocols and story requirements. We added the native dry checks to
portable transfer after review identified that upstream identity alone
could miss identical native unisons. An injected fixed guitar course
now fails. The modal story distinguishes supplied poles from estimated
residues. The archive checks read the published documents as UTF-8.

A second reviewer checked the inventory, source digests and narrative
scope. The cello description now identifies the fundamental among the
twelve harmonics and the doublet description names the supplied inputs.
The reviewer also reproduced a reversal of the synthetic harmonic
perturbations that left the RMS gates green. Both stationary stories
now check the sign and magnitude at each line center independently.
