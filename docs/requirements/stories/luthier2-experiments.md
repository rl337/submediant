# Luthier2 experiment stories

Each story describes a decision a player, builder or researcher needs to make. The linked record owns its hypothesis, fixture, tolerances, paired observations, verdict and limitations. A failed hypothesis is a valid outcome. A missing reference leaves the question open. The [investigation plan](../../inspiration/luthier2-plan.md) tracks dependencies and retests.

See [executable acceptance stories](../../guides/luthier2-acceptance.md) for current behavior, independent checks and scope limits.

### Current investigations

[XA25 — Separate the flute jet from returning bore pressure](../../../tests/fixtures/acceptance/junction/bore_contribution.json)
links to LUT-10 as a new claim. The [protocol, paired controls and evidence](../../inspiration/luthier2-bore-return.md)
record the pre-onset limit and diagnostic exclusions. Replay the
[story at f8cb3f7](https://github.com/rl337/submediant/blob/f8cb3f7f397dc2bcc3136c92af64bb8f7e71fe5e/tests/fixtures/acceptance/junction/bore_contribution.json)
without adding an entry to the 101 retired investigations.

[RE25 — Pressure growth](../../../tests/fixtures/acceptance/forecast/pressure_growth.json)
and [RE26 — Relative phase](../../../tests/fixtures/acceptance/forecast/pressure_phase.json)
test whether an individual flute attack can be timed from pressure
before the note sounds. The [report](../../inspiration/luthier2-joint-forecast.md)
links the frozen controls. Replay both [stories at 872af78](https://github.com/rl337/submediant/tree/872af78a589814a0e584dd7bf58e907b1e18dc44/tests/fixtures/acceptance)
to reproduce both refutations.

The [batch 15 executable revision](https://github.com/rl337/submediant/tree/89f5dbbd7be74da24d426781c7a6ec664f8def65/tests/fixtures/acceptance)
adds 23 LUT-10 stages. Run `PYTHONPATH=src:tests python -m acceptance run`
there or append one exact story ID from the generated guide. The following
reports link each original host, controls and numerical evidence.

| Story directory | Evidence |
|---|---|
| [Ports](../../../tests/fixtures/acceptance/ports) | [Support density, time stepping, contact gradients and decay](../../inspiration/luthier2-ports.md) |
| [Bandwidth](../../../tests/fixtures/acceptance/bandwidth) | [Hammer tail, high bar modes and quiet spectral differences](../../inspiration/luthier2-bandwidth.md) |
| [Circuits](../../../tests/fixtures/acceptance/circuits) | [Impedance edits, channel taps and capacitor history](../../inspiration/luthier2-circuits.md) |
| [Dispersion](../../../tests/fixtures/acceptance/dispersion) | [Frequency-dependent delay at matched magnitudes](../../inspiration/luthier2-dispersion.md) |
| [Guitar position](../../../tests/fixtures/acceptance/saddle) | [Fixed saddle distance and held-out courses](../../inspiration/luthier2-saddle-distance.md) |
| [History](../../../tests/fixtures/acceptance/history) | [Wear, replay, muting and balanced timing](../../inspiration/luthier2-history.md) and [flute wave separation](../../inspiration/luthier2-bore-waves.md) |

The [batch 16 executable revision](https://github.com/rl337/submediant/tree/1e1df5a6f0ca940e70c82585f9fa9d570904b268/tests/fixtures/acceptance)
adds 16 LUT-10 stages. At that revision use `PYTHONPATH=src:tests python -m acceptance run`
with an exact stage ID from the [guide](../../guides/luthier2-acceptance.md).
A successful replay includes reproducing the three recorded failures.

| Directory | Investigations and controls |
|---|---|
| [bores](../../../tests/fixtures/acceptance/bores) | [REF01 REF02 P60a NF57 NF58 P57a](../../inspiration/luthier2-bore-controls.md) including the separate file qualifications |
| [pressure](../../../tests/fixtures/acceptance/pressure) | [XA07 P55a P56a P77a](../../inspiration/luthier2-pressure-controls.md) with analytical targets only |
| [starts](../../../tests/fixtures/acceptance/starts) | [IR41 IR59 P59a](../../inspiration/luthier2-brass-starts.md) including the brightness miss |
| [vents](../../../tests/fixtures/acceptance/vents) | [IR54 IR65 P12a P65a](../../inspiration/luthier2-vent-controls.md) including the missed transition |
| [returnflow](../../../tests/fixtures/acceptance/returnflow) | [RE32](../../inspiration/luthier2-wave-retry.md) including intact phase failures |

The [batch 17 executable revision](https://github.com/rl337/submediant/tree/edc3e1eca3a1a4618582ae458a8704957df59316/tests/fixtures/acceptance)
adds 20 LUT-10 stages. Run `PYTHONPATH=src:tests python -m acceptance run`
with a story ID from the [guide](../../guides/luthier2-acceptance.md).
The stages preserve five refutations alongside the successful checks.

| Directory | Investigations and controls |
|---|---|
| [holes](../../../tests/fixtures/acceptance/holes) | [REF04 XA01 XA04 P70a P70b](../../inspiration/luthier2-hole-network.md) including the 120 mm tie |
| [reeds](../../../tests/fixtures/acceptance/reeds) | [REF05 XA05 P71a XA19](../../inspiration/luthier2-reed-motion.md) including matched level and leak controls |
| [duct](../../../tests/fixtures/acceptance/duct) | [NF76 P76a P42a P42b P25a P40a P40b](../../inspiration/luthier2-duct-studies.md) including separate startup and steady measurements |
| [tracks](../../../tests/fixtures/acceptance/tracks) | [XA28 RE38](../../inspiration/luthier2-register-tracks.md) separating decay and sustained notes |
| [face_clock](../../../tests/fixtures/acceptance/face_clock) | [XA29 RE39](../../inspiration/luthier2-face-clock.md) using old and fresh attacks |
| [incoming](../../../tests/fixtures/acceptance/incoming) | [RE29 RE30](../../inspiration/luthier2-incoming-forecast.md) comparing net and directional pressure |

The [batch 18 executable revision](https://github.com/rl337/submediant/tree/fc3f3120eda08422f25fd2a9773df0204cb66ed9/tests/fixtures/acceptance)
adds 15 LUT-10 stages. Use `PYTHONPATH=src:tests python -m acceptance run`
followed by an exact story ID in the [guide](../../guides/luthier2-acceptance.md).
The hammer width and treble decay stages retain the missed limits.
No earlier failure was reopened in this batch.

| Directory | Investigations and controls |
|---|---|
| [unison](../../../tests/fixtures/acceptance/unison) | [XK01 P02a XK03](../../inspiration/luthier2-unison-work.md) for direct impulse, moving wires and bridge work, and [IR78 IR79](../../inspiration/luthier2-winding-probes.md) for the winding break and two end setbacks |
| [felt](../../../tests/fixtures/acceptance/felt) | [XK02 P34a P34b P44b IR34](../../inspiration/luthier2-felt-contact.md) for matched work, escape, felt memory and contact counts |
| [support](../../../tests/fixtures/acceptance/support) | [P35a NF35 XK07](../../inspiration/luthier2-piano-support.md) for mass location, grain orientation and stop impulses |
| [partials](../../../tests/fixtures/acceptance/partials) | [XK10 P10a IR10 P80b](../../inspiration/luthier2-piano-partials.md) for stiffness, pitch drift, decay, residual noise and directional force |

The [batch 19 executable revision](https://github.com/rl337/submediant/tree/40814d46141e990ecf72112da1552f01a5fd314f/tests/fixtures/acceptance)
adds 15 LUT-10 stages. Run `PYTHONPATH=src:tests python -m acceptance run`
with an ID from the [guide](../../guides/luthier2-acceptance.md).
The release story requires the XS04 counterexamples. The XS02 course fit
only demonstrates numerical feasibility. No earlier failure was retried.

| Directory | Investigations and controls |
|---|---|
| [tines](../../../tests/fixtures/acceptance/tines) | [XK08 P36a P36b P37a](../../inspiration/luthier2-tine-response.md) for tonebar motion, geometry, strike dynamics and loop phase |
| [pickups](../../../tests/fixtures/acceptance/pickups) | [XK09 P80a P23a XS02](../../inspiration/luthier2-pickup-observations.md) for electrical response, scanner channels and simulated string identification |
| [transfers](../../../tests/fixtures/acceptance/transfers) | [XS03 P04a IR31](../../inspiration/luthier2-pluck-transfer.md) for contact coloration, loading and movable bridge |
| [releases](../../../tests/fixtures/acceptance/releases) | [XS04 P03c P09a IR30](../../inspiration/luthier2-string-release.md) for centroid changes, landing, pick reaction and fret release commands |

The [batch 20 executable revision](https://github.com/rl337/submediant/tree/61babd244a86ac4fcb4da6bfd6b907647b3546a6/tests/fixtures/acceptance)
adds 14 LUT-10 stages. Run `PYTHONPATH=src:tests python -m acceptance run`
with an ID from the [guide](../../guides/luthier2-acceptance.md).
The cello burst story requires the XS14 counterexample. The [REF10
source review](../../inspiration/luthier2-bow-recovery.md) remains open.
No earlier failures were revisited.

| Directory | Investigations and controls |
|---|---|
| [recovery](../../../tests/fixtures/acceptance/recovery) | [P07a XS11](../../inspiration/luthier2-bow-recovery.md) for root choice and rosin cooling |
| [returns](../../../tests/fixtures/acceptance/returns) | [P03a XS12 P29b IR29](../../inspiration/luthier2-bow-return.md) for transverse and torsional returns and the violino pressure sweep |
| [spatial](../../../tests/fixtures/acceptance/spatial) | [XS13 P08a P29a IR08](../../inspiration/luthier2-bow-spatial.md) for crossing inertia, NESS moving contact, grid comparisons and delay floors |
| [cellos](../../../tests/fixtures/acceptance/cellos) | [XS14 XS15 P33a P33b](../../inspiration/luthier2-cello-motion.md) for wolf instability, compliant stops, vibrato and lift |

The [batch 21 executable revision](https://github.com/rl337/submediant/tree/7c62b69d83bd7aab77ef8ce5cf7ab8d6c297609c/tests/fixtures/acceptance)
adds 16 LUT-10 stages. Run `PYTHONPATH=src:tests python -m acceptance run`
with a story ID from the [guide](../../guides/luthier2-acceptance.md).
IR52 follows the oscillator in the original source. The separate P52a
hysteresis result applies to its normalized model. No prior failure was retried.

| Directory | Investigations and controls |
|---|---|
| [loading](../../../tests/fixtures/acceptance/loading) | [XS08 P01a P32a IR51](../../inspiration/luthier2-bridge-loading.md) for pole splitting, receiver damping, symmetry and bank activity |
| [loops](../../../tests/fixtures/acceptance/loops) | [XS21 P06a P31b P32b](../../inspiration/luthier2-loop-phase.md) for phase, pickup cancellation, mesh dispersion, decay and spring returns |
| [courses](../../../tests/fixtures/acceptance/courses) | [XS16 XS17 XS18 P31a](../../inspiration/luthier2-course-motion.md) for disc contact, paired notes, afterlengths and individual bridges |
| [grazing](../../../tests/fixtures/acceptance/grazing) | [XS19 XS20 P52a IR52](../../inspiration/luthier2-string-feedback.md) for membrane loading, contact, hysteresis and the GutterSynth oscillator |

The [batch 22 executable revision](https://github.com/rl337/submediant/tree/a605de4ed0c46a1d9492bfc78c29ca359559f493/tests/fixtures/acceptance)
adds 15 LUT-10 stages. Run `PYTHONPATH=src:tests python -m acceptance run`
with an ID from the [guide](../../guides/luthier2-acceptance.md).
The tube spacing stage checks a numerical estimate only. XK16 and the
[REF11 literature review](../../inspiration/luthier2-bar-bending.md)
remain open. No prior failure was retried.

| Directory | Investigations and controls |
|---|---|
| [bending](../../../tests/fixtures/acceptance/bending) | [XK11 NF19 NF20 P20a](../../inspiration/luthier2-bar-bending.md) for thick bars, aligned shapes, material and support transfer |
| [impacts](../../../tests/fixtures/acceptance/impacts) | [XK13 P04c IR49 P49a](../../inspiration/luthier2-bar-impact.md) for restrike, axes, tubes and material gains |
| [boxes](../../../tests/fixtures/acceptance/boxes) | [XK14 XK15 XK16 P47a](../../inspiration/luthier2-box-response.md) for shutters, chambers, tube pitch and beating |
| [gongs](../../../tests/fixtures/acceptance/gongs) | [XK17 P21a NF21](../../inspiration/luthier2-gong-motion.md) for steelpan energy, stress transfer and gong launch |

The [batch 23 executable revision](https://github.com/rl337/submediant/tree/473d5e469e431c63b06a4ebd011ec2919da86d1f/tests/fixtures/acceptance)
adds 17 LUT-10 stages. Use `PYTHONPATH=src:tests python -m acceptance run`
with the exact ID from the [guide](../../guides/luthier2-acceptance.md).
The rim budget stage requires the P03d counterexample. The sheet cutoff
stage preserves the original reference truncation. No earlier failure
was revisited.

| Directory | Investigations and controls |
|---|---|
| [headwaves](../../../tests/fixtures/acceptance/headwaves) | [XK18 XK24 XK29 P50a](../../inspiration/luthier2-head-waves.md) for head splitting, pitch motion, dispersion, air loading and mode counts |
| [drives](../../../tests/fixtures/acceptance/drives) | [XK19 XK20 P22a IR22 P03d](../../inspiration/luthier2-drum-drive.md) for kick pulse, beater restraint, snare tension and rim work |
| [cymbals](../../../tests/fixtures/acceptance/cymbals) | [XK21 XK22 P05a IR46](../../inspiration/luthier2-cymbal-motion.md) for moving choke, hat motion, impact convergence and crash damping |
| [palms](../../../tests/fixtures/acceptance/palms) | [XK23 P45b P44a IR44](../../inspiration/luthier2-palm-motion.md) for hand orientation, filter isolation and grid contact |

The [batch 24 executable revision](https://github.com/rl337/submediant/tree/3b19f28c6d0a48343c6d2ae67745566e2c617c42/tests/fixtures/acceptance)
adds ten LUT-10 stages. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and the ID in the [guide](../../guides/luthier2-acceptance.md). IR48 uses
saved measurements of the upstream body. The other nine stages use
synthetic controls. No earlier verdict changed.

| Directory | Investigations and controls |
|---|---|
| [gripcavity](../../../tests/fixtures/acceptance/gripcavity) | [XK25 XK26 P48a IR48](../../inspiration/luthier2-grip-cavity.md) for moving grip, block volume, aperture and covered tine |
| [grains](../../../tests/fixtures/acceptance/grains) | [XK27 XK28](../../inspiration/luthier2-grain-motion.md) for shaker bursts and scraper contact |
| [carriers](../../../tests/fixtures/acceptance/carriers) | [P53a](../../inspiration/luthier2-carrier.md) for modulation versus carrier glide |
| [reedports](../../../tests/fixtures/acceptance/reedports) | [P11a P72b XA09](../../inspiration/luthier2-reed-ports.md) for pickup conversion, pipe loading and onset |

The [batch 25 executable revision](https://github.com/rl337/submediant/tree/4110670f684ccdd009e0ba3456b924cbe65745e2/tests/fixtures/acceptance)
adds fifteen LUT-10 stages. Use `PYTHONPATH=src:tests python -m acceptance run`
with an ID from the [guide](../../guides/luthier2-acceptance.md).
Four stages use upstream summaries. The eleven remaining comparisons
use synthetic controls. No historical failure was retried.

| Directory | Investigations and controls |
|---|---|
| [airpaths](../../../tests/fixtures/acceptance/airpaths) | [XA06 XA10 P03e](../../inspiration/luthier2-wind-paths.md) for chanter phase, bellows direction and feedback |
| [ranks](../../../tests/fixtures/acceptance/ranks) | [XA11 XA12 P04d IR26](../../inspiration/luthier2-pipe-ranks.md) for attack noise, chimney area, isolated motion and manual routing |
| [tracts](../../../tests/fixtures/acceptance/tracts) | [XA13 P39a P39b IR39](../../inspiration/luthier2-tract-motion.md) for moving delay, closure history, release pressure and Voc timing |
| [choirs](../../../tests/fixtures/acceptance/choirs) | [XA14 XA15 IR27 IR28](../../inspiration/luthier2-choir-source.md) for cycle variation, section tuning, feedback and carrier attack |

The [batch 26 executable revision](https://github.com/rl337/submediant/tree/877924677fd89d67025a4439b79537496027af98/tests/fixtures/acceptance)
adds eight LUT-10 stages. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and the ID from the [guide](../../guides/luthier2-acceptance.md). The
OpenWInD stage requires the original tie. A passing replay preserves
that counterexample. No previous failures were retried.

| Directory | Investigations and controls |
|---|---|
| [ventsweep](../../../tests/fixtures/acceptance/ventsweep) | [NF14](../../inspiration/luthier2-vent-sweep.md) for pressure extrema and the closed-fingering tie |
| [fluteloops](../../../tests/fixtures/acceptance/fluteloops) | [P85a IR66 IR67](../../inspiration/luthier2-flute-loop.md) for passive period, jet delay and return gain |
| [apices](../../../tests/fixtures/acceptance/apices) | [P86a IR86](../../inspiration/luthier2-apex-motion.md) for upper modes, register vent and apex pressure |
| [bowupdates](../../../tests/fixtures/acceptance/bowupdates) | [P88a IR88](../../inspiration/luthier2-bow-update.md) for implicit friction and bow position |

The [batch 27 executable revision](https://github.com/rl337/submediant/tree/aec73b639c7d2442d17fcb4463c903875b833d20/tests/fixtures/acceptance)
adds four LUT-10 stages. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and the ID in the [guide](../../guides/luthier2-acceptance.md).
The independent grid study uses no previous fingering observations.
All retries remain behind ARCH01.

| Directory | Investigation and control |
|---|---|
| [extrema](../../../tests/fixtures/acceptance/extrema) | [XA34](../../inspiration/luthier2-extrema.md) compares local power and magnitude interpolation |
| [reentry](../../../tests/fixtures/acceptance/reentry) | [IR43](../../inspiration/luthier2-pipe-reentry.md) distinguishes pipe memory from restarting the fade |
| [staples](../../../tests/fixtures/acceptance/staples) | [IR74](../../inspiration/luthier2-staple-motion.md) isolates pressure loss during an oboe attack |
| [bassoons](../../../tests/fixtures/acceptance/bassoons) | [IR75](../../inspiration/luthier2-bassoon-bell.md) changes output resonance while preserving return pressure |

The [batch 28 executable revision](https://github.com/rl337/submediant/tree/929280866ec4fcc551372949daf8033933433711/tests/fixtures/acceptance)
adds three stages. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and the ID in the [guide](../../guides/luthier2-acceptance.md).
Only the flute study uses development traces. Forecast holdouts remain sealed.

| Directory | Investigation and control |
|---|---|
| [jettiming](../../../tests/fixtures/acceptance/jettiming) | [XA33](../../inspiration/luthier2-jet-timing.md) checks delay and carrier estimates on known sweeps and attack prefixes |
| [drift](../../../tests/fixtures/acceptance/drift) | [XK32](../../inspiration/luthier2-partial-drift.md) separates amplitude decay from a changing frequency |
| [bowmaterial](../../../tests/fixtures/acceptance/bowmaterial) | [XS24](../../inspiration/luthier2-bow-material.md) separates bending stiffness and drag during release |

The [batch 29 executable revision](https://github.com/rl337/submediant/tree/0985ad1543b0bb5e16c52ffd13d09135f85d0506/tests/fixtures/acceptance)
adds three stages. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and the ID in the [guide](../../guides/luthier2-acceptance.md).
These measurements leave all earlier verdicts intact.

| Directory | Investigation and control |
|---|---|
| [jetquality](../../../tests/fixtures/acceptance/jetquality) | [XA36](../../inspiration/luthier2-jet-quality.md) checks which delay and pitch estimates survive ambiguity tests |
| [jetgrowth](../../../tests/fixtures/acceptance/jetgrowth) | [XA35](../../inspiration/luthier2-loop-stability.md) compares attack growth, overload and numerical failure with the pinned notebook |
| [holesweeps](../../../tests/fixtures/acceptance/holesweeps) | [XA32](../../inspiration/luthier2-hole-sweeps.md) bounds peak errors against finer complex impedance solves |

The [batch 30 executable revision](https://github.com/rl337/submediant/tree/f41bd9001ec812991b69f9ba2ff0d1725fae30ee/tests/fixtures/acceptance)
adds seven stages. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and the ID in the [guide](../../guides/luthier2-acceptance.md).
Successful replay includes detecting confounds and reproducing negative
results. No earlier comparison was retried.

| Directory | Investigation and control |
|---|---|
| [jetsearch](../../../tests/fixtures/acceptance/jetsearch) | [XA37](../../inspiration/luthier2-jet-search.md) scores three timing alternatives with the same ambiguity safeguards |
| [branches](../../../tests/fixtures/acceptance/branches) | [XA30](../../inspiration/luthier2-branch-map.md) excludes decay and dominant harmonics before counting register pairs |
| [bladeflow](../../../tests/fixtures/acceptance/bladeflow) | [XA31](../../inspiration/luthier2-blade-area.md) recovers synthetic gap and area independently |
| [brasscolor](../../../tests/fixtures/acceptance/brasscolor) | [XA27](../../inspiration/luthier2-brass-color.md) isolates bell and diode paths at fixed input |
| [pianoports](../../../tests/fixtures/acceptance/pianoports) | [XK31 and REF22](../../inspiration/luthier2-piano-ports.md) use separate stories for prescribed force and synchronized receiver measurements |
| [bowspeed](../../../tests/fixtures/acceptance/bowspeed) | [REF21](../../inspiration/luthier2-bow-speed.md) detects the change in contact load at fixed pressure settings |

The [batch 31 executable revision](https://github.com/rl337/submediant/tree/1f03f40bdbcede9cab9f63ec5f005f3abeef34b1/tests/fixtures/acceptance)
adds eight stages. Use `PYTHONPATH=src:tests python -m acceptance run`
and the corresponding ID in the [guide](../../guides/luthier2-acceptance.md).
The [listening kit](../../inspiration/luthier2-control-audit.md#results)
is reproducible at this revision. Running its preparation stage supplies
no listener result.

| Directory | Investigations and controls |
|---|---|
| [arrayports](../../../tests/fixtures/acceptance/arrayports) | [P83a and P87a](../../inspiration/luthier2-array-ports.md) check angular recovery and strike timing on synthetic signals |
| [stringports](../../../tests/fixtures/acceptance/stringports) | [XS22 and REF24](../../inspiration/luthier2-string-ports.md) separate release clocks and guitar observation points |
| [probeloads](../../../tests/fixtures/acceptance/probeloads) | [REF07](../../inspiration/luthier2-probe-loads.md) checks three known calibration standards |
| [portenergy](../../../tests/fixtures/acceptance/portenergy) | [CORE12, CORE14 and XK33](../../inspiration/luthier2-control-audit.md) check export parity, listening levels and signed contact work |

## Replay a historical experiment

The implementation links below open immutable source files in Git. Use the linked revision in a separate checkout. The last [integrated research tree](https://github.com/rl337/submediant/tree/dec7828bb17822aa3d16089fbd4f3302c4fe4e70) contains all the retired commands, adapters, test fixtures and original scripts. Where the initial implementation changed, consult the linked record for its generating revision and environment. Original private audio, generated tables and external checkouts are still required where specified. A Git checkout alone cannot reproduce machine timings or recover private samples.

```sh
git worktree add --detach ../submediant-replay dec7828bb17822aa3d16089fbd4f3302c4fe4e70
cd ../submediant-replay
# Use the dependencies and numerical constraints at this revision.
PYTHONPATH=src python scripts/instrument_study.py luthier list --json
```

Run the record’s commands there with fresh destinations. For the early studies from H01 through A01, the [archived guide](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/docs/guides/luthier2.md) gives the baseline and comparison commands. For an earlier implementation use the commit in its source link instead. Never pair a saved baseline with different source or controls. Keep hashes, source credits, rights and negative results. For new work follow [LUT-10](../luthier.md#lut-10--luthier2-experiments) and use [the current component guide](../../guides/luthier2.md). Design the measurement first, freeze the comparison, implement one intervention and score every case. The stories describe research scope and do not enable equipment by default.

**Correction to CORE10.** The archived kit run requested a smaller plate block but the resolved component used the default block. The reported timing and PCM match cannot validate that reduction. See the [corrected record](../../inspiration/luthier2-playback-fidelity.md) and RE24.

## H01 — Keep a short hammer impact stable

As a piano builder, I need a virtual hammer to deliver the right push to a piano string during an impact that lasts only a fraction of a note. Even at 96,000 calculations per second, measuring force at the start of each step can miss its rapid rise and fall. I compare a halfway measurement with a much finer calculation across eight strikes. I can adopt the change only if it improves the force curve while preserving the total push.

**Acceptance** — Across all eight impacts, require midpoint integration to halve relative L2 error in binned force and keep relative impulse error at or below 0.0001 against the refined reference. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_hammer` · [Implementation at efa5716](https://github.com/rl337/submediant/blob/efa57165f5cc068562324bd8be572eebd25aa479/src/submediant/luthier_commands/hammer_study.py) · [Replay `hammer-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hammer_study.py)

## F01 — Trace a construction change through the instrument

As an instrument designer, I need to know what to change when a tone goes weak in a virtual stringed instrument. Energy can flow into another string through the bridge, a pickup can sit where the string barely moves, or the vibration itself can die away. I swap the driving and receiving points, move the pickup and measure decay separately so I can tell which part of the design deserves attention.

**Acceptance** — Check reciprocal bridge response, signed pickup nulls and decay separately across all cases. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_family` · [Implementation at efa5716](https://github.com/rl337/submediant/blob/efa57165f5cc068562324bd8be572eebd25aa479/src/submediant/luthier_commands/family_study.py) · [Replay `family-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/family_study.py)

## B01 — Reduce bridge attachment cost

As a piano builder, I need a practical way to calculate how vibration travels through a piano bridge from one string to another. Representing every attachment in detail takes time, but leaving too many out could change how the receiving string moves. I compare fewer attachment points with a closely spaced set at the same total mass, checking both the size and timing of the response before deciding whether to use the simpler model.

**Acceptance** — Compare complex mobility against dense pins at the same total mass and retain phase errors. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_pin` · [Implementation at dfa08d9](https://github.com/rl337/submediant/blob/dfa08d975f306c1d8c44d6edb721310508997870/src/submediant/luthier_commands/pin_study.py) · [Replay `pin-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/pin_study.py)

## C01 — Reject contact aliasing

As a piano builder, I need to turn a finely sampled hammer impact into playable piano audio. Vibrations too fast for the playback rate can reappear as false lower tones, and a filter that delays the impact can change the timing of the note. I compare filters with equal delay at each supported rate, checking how much unwanted energy gets through and how evenly the wanted tones survive before choosing a filter.

**Acceptance** — Match delay and compare passband ripple and stopband attenuation at each rate. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_contact` · [Implementation at dfa08d9](https://github.com/rl337/submediant/blob/dfa08d975f306c1d8c44d6edb721310508997870/src/submediant/luthier_commands/contact_study.py) · [Replay `contact-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/contact_study.py)

## S01/S02 — Repeat a stroke after lifting the bow

As a string player, I want a virtual bow to reflect the difference between reversing immediately and pausing before the next stroke. The coating on the hair warms as I play and cools when I lift, which can change how long the hair grips the string. I vary the pause and return speed, measure the heat left at the contact and check when slipping begins. If the recording cannot separate two slip times, I leave that difference unresolved when judging the next attack.

**Acceptance** — Measure slip onset and residual heat separately. Preserve unresolved timing differences. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_rosin` · [Implementation at ea0cbb1](https://github.com/rl337/submediant/blob/ea0cbb108c4b770be8a7b2f93217563a2ce15e73/src/submediant/luthier_commands/rosin_study.py) · [Replay `rosin-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/rosin_study.py)

## RB01 — Share bow load during a double stop

As a string player, I want to bring a second string into a bowed chord by changing the angle and pressure of my hand. If a virtual bow gives each string my entire push, the two notes can receive more force than I applied. I vary the gaps under the hair, compare the force on each string with an independent spring calculation and lift away from one string to check that the remaining string takes the load.

**Acceptance** — Check equilibrium, lifted contacts and the single-string limit against an independent spring balance. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_ribbon` · [Implementation at 24f46aa](https://github.com/rl337/submediant/blob/24f46aa1913632eaa11bcd166f326e8e36f0c3b6/src/submediant/luthier_commands/ribbon_study.py) · [Replay `ribbon-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/ribbon_study.py)

## P01 — Model the full width of a rib

As a piano builder, I need to decide how wide to make a wooden rib that reinforces a piano soundboard. A wider rib adds weight and resists bending, and either effect can move the pitch where the board responds most strongly. I compare a narrow line representation with one that covers the full width, check both against a detailed calculation and hold mass fixed to see which shifts I can attribute to stiffness.

**Acceptance** — Compare centerline and finite-width bridge mobility with numerical quadrature. Check the bare panel and measure the strongest peak shift at fixed mass. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_panel` · [Implementation at a9cdff5](https://github.com/rl337/submediant/blob/a9cdff5b8e33958966430265b0407291528d6e94/src/submediant/luthier_commands/panel_study.py) · [Replay `panel-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/panel_study.py)

## W01 — Change a component mid-note

As an instrument designer, I want to hear how a fault such as tuning drift changes a guitar note while it rings. An abrupt change in the simulated component can add a click of its own and make the fault seem worse. I compare an immediate switch with a gradual blend, measure the largest jump and check the rest of the ringing note. That tells me whether the blend reduces the disturbance enough to trust this comparison.

**Acceptance** — Measure the worst step over the transition and retain ringing tails and the abrupt control. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_fault` · [Implementation at 407e335](https://github.com/rl337/submediant/blob/407e33583517643908b31b0ef413464823bc4116/src/submediant/luthier_commands/fault_study.py) · [Replay `fault-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/fault_study.py)

## A01 — Choose a room for a spread chord

As a recording engineer, I need a virtual room to suit the pace of a performance. A player can roll a chord by sounding its notes a few milliseconds apart, and counting each note as a new beat could make the room selection change just because of that gesture. I compare rolled and simultaneous chords with nearby starts grouped together, checking the early echoes, the original sound and its arrival at each microphone before trusting the room choice.

**Acceptance** — Compare grouped and simultaneous attacks, preserve dry samples and check microphone arrivals. [Protocol and evidence](../../inspiration/luthier2-experiments.md)

**Story** `luthier2_room` · [Implementation at d2b5503](https://github.com/rl337/submediant/blob/d2b5503d10b7cd541a337999b67d1365d28841e6/src/submediant/luthier_commands/room_study.py) · [Replay `room-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/room_study.py)

## G01 — Distinguish strings playing the same pitch

As a guitar builder, I want to compare how the same guitar note sounds on wires of different thickness and stiffness. Pressing a lower string at a fret can give the same main pitch as an open string while shifting the higher tones. I check the open tuning of all six strings, measure those higher tones and what the pickup senses across its width, then replay the saved instrument to see whether I can rely on the comparison after export.

**Acceptance** — Verify open tuning, partial stretch, aperture and export replay for every course. [Protocol and evidence](../../inspiration/luthier2-modeler.md)

**Story** `luthier2_scale` · [Implementation at 30d8696](https://github.com/rl337/submediant/blob/30d869624ca1e484594899a261093285f651d492/src/submediant/luthier_commands/scale_study.py) · [Replay `scale-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/scale_study.py)

## G02 — Hear saddle losses near a resonance

As a guitar builder, I want to understand why one part of a guitar note fades faster when its vibration matches a resonance of the bridge. The saddle supports the string and can carry energy into the body, but a change in pitch would complicate that comparison. I connect and disconnect the bridge in the model, measure how long each tone lasts and check that no tone gains energy or changes frequency before attributing the shorter ring to the saddle.

**Acceptance** — Compare partial lifetimes with zero coupling and check nonnegative loss and frequency invariance. [Protocol and evidence](../../inspiration/luthier2-modeler.md)

**Story** `luthier2_loading` · [Implementation at 30d8696](https://github.com/rl337/submediant/blob/30d869624ca1e484594899a261093285f651d492/src/submediant/luthier_commands/loading_study.py) · [Replay `loading-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/loading_study.py)

## STR01 — Keep the picking hand near the saddle

As a guitarist, I often keep my picking hand near the saddle, where the string rests on the bridge, while my other hand moves up the neck. Fretting shortens the vibrating length, so the same picking spot can silence an overtone on one note and bring it back on another. I compare a fixed hand position with one that follows the changing length across six strings and four frets, checking which overtones vanish or reverse direction before the pickup senses them.

**Acceptance** — Check the signed harmonic nulls on six courses and four frets before pickup weighting. [Protocol and evidence](../../inspiration/luthier2-hand.md)

**Story** `luthier2_hand` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/hand_study.py) · [Replay `hand-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hand_study.py)

## STR03 — Trace vibration into a silent string

As a guitar builder, I want to know whether an unplayed guitar string actually draws energy through the bridge when I pluck its neighbour. Adding a little of the first string's sound to the second could imitate ringing without changing the note I played. I measure both strings, reverse which one I pluck and disconnect the shared path. I look for a change in the plucked string as well as motion in the other before treating the response as a two-way interaction.

**Acceptance** — Measure signed transfer, donor loading and reversal with disconnected and isolated controls. [Protocol and evidence](../../inspiration/luthier2-transfer.md)

**Story** `luthier2_transfer` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/transfer_study.py) · [Replay `transfer-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/transfer_study.py)

## HIT01 — Strike a moving wire again

As a pianist, I want repeated notes on a virtual piano to reflect how the wire is moving when the hammer returns. A wire moving toward the hammer can receive a different push from one moving away, even when I play equally hard. I repeat the same strike with opposite wire motions and follow the hammer and wire until they part. I compare the total push to decide when the previous note's motion matters to the next attack.

**Acceptance** — Compare motion and impulse through first separation for opposite wire velocities. [Protocol and evidence](../../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse)

**Story** `luthier2_restrike` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/restrike_study.py) · [Replay `restrike-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/restrike_study.py)

## HIT03 — Vary the footprint of a strike

As a drummer, I want to know whether a broad strike on a virtual tom excites a different mix of tones from a strike concentrated at one point. A wide tip can span parts of the drumhead moving in opposite directions, weakening some vibrations. I vary the size and position of the strike and compare the predicted motion with an independent calculation across the whole contact patch. I check the point limit too, so I can judge when tip width matters.

**Acceptance** — Compare circular patch averages with an independent membrane integral and the point limit. [Protocol and evidence](../../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike)

**Story** `luthier2_head` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/head_study.py) · [Replay `head-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/head_study.py)

## MOVE01 — Assign four limbs to simultaneous hits

As a drummer, I need to know whether I can play a drum arrangement that asks for several hits at once. A score can sound convincing in playback even when the same foot would have to work two pedals. I list which hands and feet can reach each part and compare the suggested assignments with every possible combination. If none keeps each limb free for its own job, I know which passage needs rearranging.

**Acceptance** — Compare assignments to exhaustive feasible layouts, including impossible combinations. [Protocol and evidence](../../inspiration/luthier2-limb.md)

**Story** `luthier2_limb` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/limb_study.py) · [Replay `limb-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/limb_study.py)

## MOVE02 — Allow time to reach the next drum

As a drummer, I need to decide when to alternate hands in a fast drum fill. A hand that just struck one drum needs time to recover and travel to the next, even when the notes occupy different beats. I vary the distance and the gap between hits, check the earliest repeat each hand can manage and try having the other hand ready. I use the feasible assignments to choose a sticking pattern or allow more time.

**Acceptance** — Sweep distances and frame gaps for both hands. Check the earliest same-hand strike and all feasible assignments with and without a prepared alternate. [Protocol and evidence](../../inspiration/luthier2-reach.md)

**Story** `luthier2_reach` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/reach_study.py) · [Replay `reach-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reach_study.py)

## WIND01 — Validate a passive tube

As a wind instrument maker, I need to trust a tube measurement before using it to change a wind instrument's dimensions. The relationship between pressure and airflow depends on the bore area and on how far the pressure leads or lags the flow. I compare that relationship and its resonance peaks with a known tube, change the area and try data with unrecognized units. I use the results to decide which measurements are safe to compare.

**Acceptance** — Compare real and imaginary components, area scaling, peaks and rejection of unknown units. [Protocol and evidence](../../inspiration/luthier2-bore.md)

**Story** `luthier2_bore` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/bore_study.py) · [Replay `bore-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bore_study.py)

## AIR01 — Change fingering without rescaling the tube

As a woodwind maker, I want to choose a tone-hole layout for a woodwind without changing the length of the main tube to fit every fingering. Opening a side hole gives air another route and shifts the frequencies that resonate. I compare closed and open holes with an independent calculation of the connected tubes, including resonances I kept aside. Their shifts tell me whether the model can guide changes to the hole itself.

**Acceptance** — Withhold resonances and compare closed and open branches against independent networks. [Protocol and evidence](../../inspiration/luthier2-holes.md)

**Story** `luthier2_holes` · [Implementation at 3b7a251](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/luthier_commands/holes_study.py) · [Replay `holes-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/holes_study.py)

## STR02 — Land a finger on a ringing string

As a guitarist, I want a virtual guitar to capture what happens when my finger lands on a string that is already ringing and then pulls it again. The touch can quiet the old note while the pull adds energy for the next one. I vary where and when I touch the string, measure the motion lost and the work done during contact, and compare release with a string that started at rest. That helps me judge the muting and the new attack separately.

**Acceptance** — Measure removed motion, contact work and release against a string starting at rest. [Protocol and evidence](../../inspiration/luthier2-landing.md)

**Story** `luthier2_landing` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/landing_study.py) · [Replay `landing-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/landing_study.py)

## STR04 — Feel the string return under the bow

As a string player, I want to know why a steady bow stroke can stop producing a regular tone. A wave travels down the string and back, changing whether the hair grips the string or slides across it. I vary bow speed, pressure and position on an ideal string that loses no energy, then compare the direction and speed of the hair and string with the force between them. I use the pattern of releases to identify strokes that sustain a regular cycle.

**Acceptance** — Check differential velocity, direction and contact force on a lossless string. [Protocol and evidence](../../inspiration/luthier2-slip.md)

**Story** `luthier2_slip` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/slip_study.py) · [Replay `slip-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/slip_study.py)

## HIT02 — Change the hardness of a mallet

As a percussionist, I want to choose a mallet for a virtual percussion bar based on how it changes the balance of bright and low tones. A soft tip may stay against the moving bar longer than a hard one, and a preset burst of force can miss that interaction. I compare strikes with different tip hardness against a finer calculation of four bar vibrations. I check when the tip leaves, the total push and the energy in each vibration before judging the change in tone.

**Acceptance** — Score separation, impulse and modal work against a refined four-mode bar. [Protocol and evidence](../../inspiration/luthier2-mallet.md)

**Story** `luthier2_mallet` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/mallet_study.py) · [Replay `mallet-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/mallet_study.py)

## AIR02 — Predict the first sound after a breath

As a flutist, I need a virtual flute to enter on time when I start a phrase with a quick or gradual breath. Air takes time to reach the blowing edge, but the note may take longer to build or fail to start. I vary the distance to the edge and how quickly I raise pressure, then compare the predicted travel delay with the first sustained sound. I keep failed starts in the comparison to decide whether travel time alone can guide my entry.

**Acceptance** — Retain both edge lengths, pressure ramps and failed starts when comparing timing. [Protocol and evidence](../../inspiration/luthier2-jet.md)

**Story** `luthier2_jet` · [Implementation at 1cc8650](https://github.com/rl337/submediant/blob/1cc86501a13a4071a5187a5c1988e7c981b0150f/src/submediant/luthier_commands/jet_study.py) · [Replay `jet-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_study.py)

## AIR03 — Separate reed closure from leakage

As a woodwind maker, I need to decide how much detail a virtual woodwind needs when its reed presses against the mouthpiece. A reed that closes gradually and a small leak that remains open can both affect the higher tones. I vary leakage and pressure, check when the reed makes contact and compare abrupt and gradual closure against the same reference. I use the improvement in the higher tones to decide whether the extra detail is worthwhile.

**Acceptance** — Compare contact activity and harmonic error against the predeclared improvement threshold. [Protocol and evidence](../../inspiration/luthier2-reed.md)

**Story** `luthier2_reed` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/reed_study.py) · [Replay `reed-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reed_study.py)

## WIND02 — Recognize a failed attack

As a wind player, I need to tell why a virtual wind instrument misses the opening note of a phrase. A note that starts late may need an earlier breath, while silence or a stable note in the wrong pitch range calls for a different adjustment. I vary the starting conditions around the point where a small vibration can grow, then check when a tone appears and where its pitch settles before deciding which starts succeeded.

**Acceptance** — Check the stability boundary and classify all starts, including wrong-register locks. [Protocol and evidence](../../inspiration/luthier2-onset.md)

**Story** `luthier2_onset` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/onset_study.py) · [Replay `onset-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/onset_study.py)

## AIR04 — Follow a valve through a transition

As a brass player, I want to know whether a virtual brass valve can move between its short and long air paths without adding a false surge to the note. While the valve is partly open, returning waves from the two routes can reinforce or oppose each other. I compare the energy entering and leaving each junction at different valve positions and check both end positions for resonances, including peaks split evenly between two readings. These checks tell me which parts of the transition I can trust.

**Acceptance** — Check signed power at junctions and preserve peak ties at both endpoints. [Protocol and evidence](../../inspiration/luthier2-valve.md)

**Story** `luthier2_valve` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/valve_study.py) · [Replay `valve-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/valve_study.py)

## STR07 — Retune one ringing string

As a harpist, I want a virtual harp to let me retune one ringing string while nearby notes continue through a chord. Restarting the other strings could interrupt the gentle pulsing that occurs when two pitches are close together. I track where each string is in its vibration, how much energy it carries and how quickly the pair pulses before and after the pitch change. That tells me whether the pedal gesture preserves the untouched notes.

**Acceptance** — Measure phase, beating and energy for changed and untouched strings. [Protocol and evidence](../../inspiration/luthier2-harp.md)

**Story** `luthier2_harp` · [Implementation at fff5e98](https://github.com/rl337/submediant/blob/fff5e989e01d655fbd3f7a0178a896b6f2f94cec/src/submediant/luthier_commands/harp_study.py) · [Replay `harp-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/harp_study.py)

## CORE07 — Know which model reached playback

As an instrument designer, I need to know which version of a virtual ukulele I am hearing when I compare design changes. Several versions can occupy the same studio slot, and a description edit can leave the sound unchanged, so the slot name and recording alone can hide an outdated selection. I trace three requests through the saved instruments, the settings selected for playback and the resulting recordings. I use those links to decide whether each result belongs to the intended design.

**Acceptance** — Trace request, selected parameters and rendered identity through three ukulele assemblies. [Protocol and evidence](../../inspiration/luthier2-lineage.md)

**Story** `luthier2_lineage` · [Implementation at 0292081](https://github.com/rl337/submediant/blob/0292081c40d14ac826b824c84ea8f67ff2611b82/src/submediant/luthier_commands/lineage_study.py) · [Replay `lineage-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/lineage_study.py)

## AIR07 — Separate duct coupling from a pitch change

As a wind player, I want to understand why a narrow band of sound weakens when I change the shape of my vocal tract while playing. A side passage into the nose can cancel some frequencies and make a tone sound different even if the played pitch stays steady. I compare three ideal air passages with the side connection present and removed. I check where the dip occurs and how deep it is before attributing the change to that connection.

**Acceptance** — Compare notch frequency and depth across three ideal ducts and disconnected controls. [Protocol and evidence](../../inspiration/luthier2-tract.md)

**Story** `luthier2_tract` · [Implementation at 0292081](https://github.com/rl337/submediant/blob/0292081c40d14ac826b824c84ea8f67ff2611b82/src/submediant/luthier_commands/tract_study.py) · [Replay `tract-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/tract_study.py)

## AIR08 — Share rotating tone sources

As an organist, I want a virtual organ to sound as though its tone wheels keep turning while I lift and press keys. Several keys can draw from one wheel, so restarting it for each note would disturb notes already sounding. I stagger the keys, check reused high notes, faint leakage and release against a shared rotation clock, then compare speed changes affecting a whole shaft with changes on one wheel. I use the timing relationships to decide which notes should move together.

**Acceptance** — Check staggered gates, foldback, leakage and release against a common wheel clock. With leakage off, compare phase-error correlation for shaft-wide and wheel-local speed variations. [Protocol and evidence](../../inspiration/luthier2-wheel.md)

**Story** `luthier2_wheel` · [Implementation at 0292081](https://github.com/rl337/submediant/blob/0292081c40d14ac826b824c84ea8f67ff2611b82/src/submediant/luthier_commands/wheel_study.py) · [Replay `wheel-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/wheel_study.py)

## MOVE10 — Control hi-hat closure and release

As a drummer, I want to control how long a pair of hi-hat cymbals rings when I press and release the pedal. Small fluctuations in foot pressure near closure could make a virtual pedal chatter and create extra attacks. I vary closing speed, pressure and reopening time, listen for the sharp strike and the longer wash of sound, and check how much vibration remains. I also try uneven pressure and silent movement to see whether each deliberate close and release registers only once.

**Acceptance** — Vary closure speed, grip and reopening time. Check impulse, wash and ping decay, residual energy and silent motion. Verify one switch each way on noisy grip ramps with separate closing and opening thresholds. [Protocol and evidence](../../inspiration/luthier2-pedal.md)

**Story** `luthier2_pedal` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/pedal_study.py) · [Replay `pedal-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/pedal_study.py)

## HIT08 — Let two cymbal rims collide

As a drummer, I need a virtual hi-hat to sound a pedal strike only when the two cymbal rims meet. The lower cymbal can also be moving, so using the upper cymbal's position alone could trigger a hit too early or during a silent gesture. I compare five closing impacts and two motions that should stay silent, checking the time and total push of each collision before trusting the pedal response.

**Acceptance** — Check five impact events and two silent controls for timing and impulse. [Protocol and evidence](../../inspiration/luthier2-hats.md)

**Story** `luthier2_hats` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/hats_study.py) · [Replay `hats-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hats_study.py)

## AIR06 — Account for flow around a reed

As a free-reed maker, I need to choose the clearance around a vibrating metal tongue in a free-reed instrument. Air can pass along the sides as well as around the tip, changing the breath pressure needed to start a note and how far the player can bend its pitch. I vary the gaps and test airflow in both directions, comparing the starting pressure and pitch range with a tip-only calculation to decide when side flow matters.

**Acceptance** — Vary clearance in both directions and measure threshold and bend limits. [Protocol and evidence](../../inspiration/luthier2-clearance.md)

**Story** `luthier2_clearance` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/clearance_study.py) · [Replay `clearance-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/clearance_study.py)

## AIR09 — Keep feedback stable across audio blocks

As a keyboard player, I want a virtual keyboard note to start the same way on playback systems that process different numbers of samples at once. When two tone generators feed sound back into the calculation, losing the previous signal at a block boundary can change the attack. I compare their internal signals and output across block sizes, check gradual level changes and repeat after unequal rests with the generators running or restarting. That helps me separate deliberate changes in the starting wave from playback errors.

**Acceptance** — Compare two-operator feedback histories and output across block partitions. Isolate gain interpolation and check free-running and reset phases after unequal silent intervals. [Protocol and evidence](../../inspiration/luthier2-feedback.md)

**Story** `luthier2_feedback` · [Implementation at 57cdd04](https://github.com/rl337/submediant/blob/57cdd04e48e3acc86dd2b78bfa878d8c18c5d854/src/submediant/luthier_commands/feedback_study.py) · [Replay `feedback-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/feedback_study.py)

## BODY01 — Follow the same vibration mode after an edit

As an instrument designer, I adjust the reinforcing ribs on a soundboard to shape its tone. Two patterns of vibration can trade places in pitch as I change a rib, so a list sorted by frequency can make a gradual change look sudden. I follow the shape of each vibration through two series of rib adjustments and flag uncertain matches before deciding whether to redesign the board.

**Acceptance** — Track mass-weighted shapes through two rib sweeps and report ambiguous matches. [Protocol and evidence](../../inspiration/luthier2-tracking.md)

**Story** `luthier2_tracking` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/tracking_study.py) · [Replay `tracking-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/tracking_study.py)

## BODY02 — Tune a cavity by changing neck length

As an instrument maker, I want to tune a hollow body without enlarging its opening. The air in the short passage through the opening moves against the air inside, and the surrounding plate can vibrate with it. I vary the passage length while keeping the opening area and cavity volume fixed. Tracking both resonances tells me whether I can lower the air resonance without moving the plate resonance too far.

**Acceptance** — Hold area and volume fixed and compare both poles against an independent solution. [Protocol and evidence](../../inspiration/luthier2-aperture.md)

**Story** `luthier2_aperture` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/aperture_study.py) · [Replay `aperture-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/aperture_study.py)

## BODY03 — Tie surface defects to distance

As a turntable designer, I need a virtual stylus to click when it actually crosses a mark on a record. A click that repeats on a timer would continue when a performer stops the platter and lose its place when the record turns backward. I follow the marks as the surface speeds up, stops and reverses, checking that each click belongs to a crossing before trusting the model for scratching.

**Acceptance** — Compare event positions during motion, rest and direction reversal. [Protocol and evidence](../../inspiration/luthier2-defect.md)

**Story** `luthier2_defect` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/defect_study.py) · [Replay `defect-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/defect_study.py)

## BODY04 — Identify directional cancellation

As a recording engineer, I want to avoid placing a microphone where vibrations from different parts of an instrument cancel each other. Two areas can push air in opposite directions, and the farther one takes longer to reach the microphone. I compare their combined signal at different distances, including a pair moving in opposite directions at equal distance. That tells me when I need to represent the areas separately to predict a weak recording.

**Acceptance** — Compare phase and arrival delays against co-located and opposite-sign controls. [Protocol and evidence](../../inspiration/luthier2-direction.md)

**Story** `luthier2_direction` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/direction_study.py) · [Replay `direction-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/direction_study.py)

## AIR05 — Share a finite air supply

As a wind instrument maker, I need to know whether a sustained voice will lose air when another voice starts. A shared air supply can fall in pressure as the demand rises, making a chord behave differently from isolated notes. I compare how far pressure drops and how quickly it recovers for an air chest, a bag and bellows against a supply held at constant pressure. This helps me decide when the shared supply needs to be part of the instrument model.

**Acceptance** — Compare loading and recovery for chest, bag and bellows against fixed pressure. [Protocol and evidence](../../inspiration/luthier2-supply.md)

**Story** `luthier2_supply` · [Implementation at b4f5332](https://github.com/rl337/submediant/blob/b4f533217e9d13444a2e38293abd039ddb8ff728/src/submediant/luthier_commands/supply_study.py) · [Replay `supply-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/supply_study.py)

## RE03 — Resolve equal-height peaks

As a brass maker, I use the resonances of the short and long air paths to check whether a valve gives the intended tuning at both ends of its travel. A resonance halfway between two measured frequencies can give two equally strong readings and make a good valve appear mistuned. I estimate one peak from each pair and deliberately shift the readings to check that the test still catches a real tuning error.

**Acceptance** — Apply a plateau-aware estimate to endpoint frequencies and retain an injected bias control. [Protocol and evidence](../../inspiration/luthier2-peak.md)

**Story** `luthier2_peak` · [Implementation at bddc2e6](https://github.com/rl337/submediant/blob/bddc2e609cbe7a02046f1841b517a7b75f2a015d/src/submediant/luthier_commands/peak_study.py) · [Replay `peak-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/peak_study.py)

## STR05 — Control fretboard contact

As a bass player, I want to control the brief rattle and loss of sustain when a released string strikes the fingerboard. A small gap and a slow withdrawal of my finger can both bring the string into contact. I change the clearance and the retreat speed separately and compare when the string first hits and how quickly its vibration fades. That helps me decide whether to adjust my release or the setup of the instrument.

**Acceptance** — Measure first contact and decay while varying each factor independently. [Protocol and evidence](../../inspiration/luthier2-collision.md)

**Story** `luthier2_collision` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/collision_study.py) · [Replay `collision-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/collision_study.py)

## STR06 — Distinguish slip along the bow ribbon

As a string player, I want to understand why a bow stroke can begin slipping at one edge while other hairs still grip the string. During a stroke, one side of the ribbon of hair can travel faster than the other. I keep the total pressure steady, vary the speed across the hairs and compare the order in which they let go with a model that treats the whole bow as one contact. This tells me whether that simplification hides a part of the stroke I can control.

**Acceptance** — Hold total load fixed and compare distributed and point contact. [Protocol and evidence](../../inspiration/luthier2-shear.md)

**Story** `luthier2_shear` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/shear_study.py) · [Replay `shear-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/shear_study.py)

## HIT06 — Hear a tube feed energy back into the bar

As a marimba builder, I tune the tube beneath a bar to reinforce its sound. If the vibrating air pushes back on the bar, changing the tube can alter the vibration of the bar itself. I tune the tube through the bar’s pitch and look for a single peak splitting into two, then repeat with the returning force disabled. The comparison tells me whether shaping the outgoing sound alone can represent the effect of the tube.

**Acceptance** — Measure peak splitting around tuning and repeat without returning force. [Protocol and evidence](../../inspiration/luthier2-resonator.md)

**Story** `luthier2_resonator` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/resonator_study.py) · [Replay `resonator-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/resonator_study.py)

## CORE01 — Preview overlapping bridge responses

As an instrument designer, I use a simplified preview to judge soundboard edits before calculating every vibration in detail. When a low string and a high string ring together, a preview tuned to the stronger one can miss the motion reaching the quieter one through the bridge. I compare two ways of choosing the same number of vibration patterns and check the response at both string connections. I need the preview to preserve their interaction before I rely on it for chords.

**Acceptance** — Compare overlap transfer and port error at the same retained mode count. [Protocol and evidence](../../inspiration/luthier2-preview.md)

**Story** `luthier2_preview` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/preview_study.py) · [Replay `preview-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/preview_study.py)

## MOVE03 — Prepare for an accent

As a drummer, I need one hand free early enough to lift the stick for a strong accent in a fast pattern. Choosing whichever hand is nearest for each tap can leave the wrong hand busy just before the loud note. I try different assignments of left and right hands at the same tempo and count where the preparation time runs short. That tells me which sequence lets me play the accent on time.

**Acceptance** — Compare preparation conflicts with a local assignment at identical tempo. [Protocol and evidence](../../inspiration/luthier2-sticking.md)

**Story** `luthier2_sticking` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/sticking_study.py) · [Replay `sticking-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/sticking_study.py)

## HIT04 — Trace energy between paired wires

As a piano builder, I need to know whether two wires for the same note exchange energy through their shared bridge. A pulsing sound alone is inconclusive because slightly different pitches can create that effect even when the wires vibrate independently. I start only one wire moving and measure the energy reaching the other with the bridge connection present and absent, both in tune and slightly apart. That tells me whether the model needs to let one wire set another in motion.

**Acceptance** — Measure transfer through a shared loss port with matched and detuned wires. [Protocol and evidence](../../inspiration/luthier2-unison.md)

**Story** `luthier2_unison` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/unison_study.py) · [Replay `unison-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/unison_study.py)

## HIT05 — Control which partials survive damping

As a pianist, I use a partly lifted damper to let some of a note’s overtones ring after I release the key. The felt can also touch a part of the string that barely moves for a particular overtone, letting it survive even under pressure. I vary the contact position and the pressure separately and compare how much of each overtone remains. I can then judge which changes in tone I can achieve with the pedal alone.

**Acceptance** — Cross pad position and pressure and measure each partial’s remaining energy. [Protocol and evidence](../../inspiration/luthier2-damper.md)

**Story** `luthier2_damper` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/damper_study.py) · [Replay `damper-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/damper_study.py)

## MOVE05 — Check the stick after the first hit

As a drummer, I want the second tap of a double stroke to land at the right time and strength. Letting the stick bounce freely and checking its rise with my hand can produce different returns even when the first hit is identical. I compare how long the stick takes to come back and how much momentum it delivers on the next contact. This tells me how changing my grip after the first hit can shape the second.

**Acceptance** — Measure return time and second impulse against free rebound. [Protocol and evidence](../../inspiration/luthier2-rebound.md)

**Story** `luthier2_rebound` · [Implementation at b65432c](https://github.com/rl337/submediant/blob/b65432cda4a4f8f42b0327d58b47cad7609506e5/src/submediant/luthier_commands/rebound_study.py) · [Replay `rebound-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/rebound_study.py)

## HIT09 — Distinguish delayed modal transfer from numerical drift

As a cymbal maker, I want to know whether the delayed rise of high vibrations after a crash reflects energy moving through the metal. A simulation that accumulates small calculation errors can also make a vibration grow. I follow the energy in three vibration patterns after a strike and repeat the calculation in smaller time steps. I look for the same timing and exchange of energy before treating the rise as a feature of the cymbal.

**Acceptance** — Refine the integration step and compare energy exchange among three modes. [Protocol and evidence](../../inspiration/luthier2-crash.md)

**Story** `luthier2_crash` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/crash_study.py) · [Replay `crash-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/crash_study.py)

## HIT07 — Hear a snare respond to a nearby tom

As a drummer, I need to know why the wires under my snare buzz when I hit a nearby tom. If a virtual kit adds the same buzz to every tom strike, adjusting how strongly the drums interact will have no effect. I strike the tom with the path carrying its vibration to the snare connected and disconnected, then compare the wire motion. That shows whether changing the connection can control the unwanted buzz.

**Acceptance** — Compare wire response with the transfer path connected and disconnected. [Protocol and evidence](../../inspiration/luthier2-snare.md)

**Story** `luthier2_snare` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/snare_study.py) · [Replay `snare-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/snare_study.py)

## MOVE15 — Spot unplayable fingerings

As a guitarist, I need a sequence of chord shapes that my hand can actually play at the written tempo. Each chord may fit on the strings by itself while the change between chords asks a finger to hold one note and move to another too soon. I compare eleven fingering schedules for stretch, occupied fingers and travel time so I can choose a playable sequence or change the arrangement.

**Acceptance** — Check span, occupancy and travel across all eleven schedules. [Protocol and evidence](../../inspiration/luthier2-fretting.md)

**Story** `luthier2_fretting` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/fretting_study.py) · [Replay `fretting-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/fretting_study.py)

## CORE04 — Separate frictional heating from torsion

As a string player, I want to understand why the bow takes slightly longer to slip at the start of a cold stroke. Rubbing warms the contact, and the string can also twist under the bow. I compare strokes at the same temperature while changing how freely the string twists, measuring the instant of release even when it falls between recorded samples. This lets me judge how much of the delay I can attribute to twisting before changing my bow technique.

**Acceptance** — Resolve subframe onset at matched thermal state and vary torsion independently. [Protocol and evidence](../../inspiration/luthier2-cold.md)

**Story** `luthier2_cold` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/cold_study.py) · [Replay `cold-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/cold_study.py)

## CORE05 — Identify clicks hidden by a single switch time

As an instrument designer, I want to switch between two versions of a guitar sound without introducing a click. A fade that seems smooth when the wave passes through zero might still jump near a crest. I try the switch at many points in the wave and measure both the jump itself and its size relative to an abrupt switch. I use the worst cases to decide whether the fade is dependable throughout a note.

**Acceptance** — Measure absolute and relative discontinuity across the full phase grid. [Protocol and evidence](../../inspiration/luthier2-fade.md)

**Story** `luthier2_fade` · [Implementation at 90984fc](https://github.com/rl337/submediant/blob/90984fcb239674c2ee8976169c214e500c15ffe4/src/submediant/luthier_commands/fade_study.py) · [Replay `fade-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/fade_study.py)

## WIND04, P14a, P66a/b — Separate register vents from reed and taper effects

As a woodwind maker, I need to decide why one of the resonances that helps a note speak has weakened. A small vent used to reach higher notes, a widening tube and a flexible reed can all change the pressure response. I keep the air path the same length and vary each feature separately, comparing which peaks weaken or move. This helps me choose which part to adjust before altering the fingering or the length of the instrument.

**Acceptance** — Hold path length fixed and vary vent, taper and compliance separately. [Protocol and evidence](../../inspiration/luthier2-vent.md)

**Story** `luthier2_vent` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/vent_study.py) · [Replay `vent-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/vent_study.py)

## WIND05, P67a/b, RE01 — Estimate the growth time of an attack

As a flutist, I need to know how early to start blowing for a note to arrive on the beat. After the air reaches the blowing edge, returning sound waves may need several trips to build a steady tone. I compare predictions that allow for this buildup with fresh breaths that rise at different speeds over two distances to the edge. I include silent attempts and notes that speak in the wrong register so I can see when a timing prediction would mislead me.

**Acceptance** — Compare fresh ramps on both edges, including silence and incorrect registers. [Protocol and evidence](../../inspiration/luthier2-jet-growth.md)

**Story** `luthier2_jet_growth` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/jet_growth_study.py) · [Replay `jet-growth-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_growth_study.py)

## P71b, P74b, RE02 — Resolve progressive reed contact

As a woodwind maker, I want to tell whether a gradual closing of the reed against the mouthpiece changes the brightness of a note. A calculation that skips over brief contacts could create a similar change in the upper tones. I shorten the time between calculations and compare contact and overtones at two levels of leakage, including a reed that barely touches. I need the effect to persist before changing the shape of the mouthpiece.

**Acceptance** — Check contact and harmonics under refinement at two leakage levels and grazing closure. [Protocol and evidence](../../inspiration/luthier2-reed-resolution.md)

**Story** `luthier2_reed_resolution` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/reed_resolution_study.py) · [Replay `reed-resolution-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reed_resolution_study.py)

## P30a/b — Hear each crossed fret once

As a guitarist, I want a finger sliding along a string to make one brief sound as it passes each fret, even when the score divides the gesture between phrases. Restarting the motion at the join could add a second scrape or skip one. I compare the same slide written in one piece and in sections, then bend the pitch without crossing a fret. That lets me check whether I can edit phrase boundaries without changing the performance.

**Acceptance** — Compare split and unsplit travel and exclude pitch bends from fret events. [Protocol and evidence](../../inspiration/luthier2-slide.md)

**Story** `luthier2_slide` · [Implementation at 58ee04c](https://github.com/rl337/submediant/blob/58ee04c1739410725c9dede4a9901c536406e87e/src/submediant/luthier_commands/slide_study.py) · [Replay `slide-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/slide_study.py)

## P68a/b — Identify what selects the sounding pitch

As a flutist, I want to know whether the pitch of a simulated note follows the pipe or simply repeats a frequency supplied by the test. If the test dictates the pitch, I cannot use it to judge a change in the tube. I vary the tube independently of the sound exciting it, using the same noise and then controlled tones. I compare which pitches follow the tube’s resonances and which follow the imposed tone.

**Acceptance** — Cross fixed noise and forced frequency with independent bore changes. [Protocol and evidence](../../inspiration/luthier2-excitation.md)

**Story** `luthier2_excitation` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/excitation_study.py) · [Replay `excitation-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/excitation_study.py)

## P69a/b — Measure jet aim independently

As a flutist, I want to tell whether I am aiming my breath above or below the blowing edge. Unequal responses to opposite nudges can come from the shape of the airflow response or from the way earlier signals affect the measurement. I test known aim positions with equal nudges in both directions, then change the delay and the filter that removes a steady offset separately. I check whether the reading still tells me which way to adjust my breath.

**Acceptance** — Recover signed offset at known scale and vary the delay and blocker independently. [Protocol and evidence](../../inspiration/luthier2-offset.md)

**Story** `luthier2_offset` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/offset_study.py) · [Replay `offset-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/offset_study.py)

## RE04 — Use early pressure to forecast onset

As a flutist, I want to know whether measuring the first pressure changes near the blowing edge helps predict when a note will sound. An improvement averaged over several setups could hide worse timing when my lips are close to the edge. I compare the prediction errors at short and long distances separately as well as together. I need to see the short-distance result before relying on that cue to time an entrance.

**Acceptance** — Compare both edge lengths and retain per-edge regressions alongside pooled medians. [Protocol and evidence](../../inspiration/luthier2-envelope.md)

**Story** `luthier2_envelope` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/envelope_study.py) · [Replay `envelope-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/envelope_study.py)

## WIND03, P13a, P54b, XA08 — Move a slide through a pressure transient

As a brass player, I want a virtual slide to respond naturally when I reverse direction while a pressure wave is still traveling through the instrument. The moving slide can store or release compressed air and exchange energy with my hand. I track airflow and the direction of energy transfer through changes in tube width and at the moving end. I check that the energy balances before treating a surge at the turn as a real playing effect.

**Acceptance** — Check flow, signed power and storage at area steps and moving boundaries. [Protocol and evidence](../../inspiration/luthier2-trombone.md)

**Story** `luthier2_trombone` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/trombone_study.py) · [Replay `trombone-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/trombone_study.py)

## P63a, P64a — Find the source of pitch locking

As a brass player, I want to know whether the pressure wave returning from the instrument helps my lips settle on a steady pitch. A test that forces the lips to vibrate at a chosen rate can make a note appear stable even without that interaction. I repeat the same imposed lip motion with the returning pressure enabled and disabled. Comparing the pitches tells me whether the simulation can show how the instrument helps me hold a note.

**Acceptance** — Compare pressure return enabled and disabled at the same imposed drive. [Protocol and evidence](../../inspiration/luthier2-locking.md)

**Story** `luthier2_locking` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/locking_study.py) · [Replay `locking-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/locking_study.py)

## MOVE09 — Control a second bass drum hit

As a drummer, I want to play a quick second bass drum hit without losing power. Holding the beater against the head after the first hit and waiting for the pedal to come back can each delay the next stroke. I vary those constraints independently and compare when the beater hits again and how much momentum it delivers. That helps me decide whether to change my foot technique or the pedal return.

**Acceptance** — Measure second contact timing and impulse with each constraint varied independently. [Protocol and evidence](../../inspiration/luthier2-kick.md)

**Story** `luthier2_kick` · [Implementation at e5f0fa7](https://github.com/rl337/submediant/blob/e5f0fa72366b534ab72f497da3f9fb2f131f18bd/src/submediant/luthier_commands/kick_study.py) · [Replay `kick-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/kick_study.py)

## MOVE08 MOVE11 MOVE25 P45a — Damp one drum while playing another

As a drummer, I want to stop one drum ringing with my hand while keeping the rest of the pattern going. A plan that gives that hand another hit too soon, or asks a foot to reach two pedals at once, can sound convincing on playback but be impossible to perform. I compare assignments for both hands and feet, allowing for the damping hold, pedal changes and the intended timing between hits. I use the conflicts to choose which limb to free in advance.

**Acceptance** — Compare four-limb schedules with damping, pedal transfers and fixed offsets. [Protocol and evidence](../../inspiration/luthier2-coordination.md)

**Story** `luthier2_coordination` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/coordination_study.py) · [Replay `coordination-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/coordination_study.py)

## MOVE17 MOVE18 MOVE19 — Plan a bow change before plucking

As a string player, I want to move from a bowed phrase to a plucked note without cutting the phrase short or arriving late. I can run out of bow before the last note, and both hands need time to leave their previous positions. I track where the bow touches the string, how much hair remains in the stroke and when each hand is free before the pluck. That helps me decide where to reverse the bow or release a note earlier.

**Acceptance** — Track contact position, remaining hair and release before each pluck. [Protocol and evidence](../../inspiration/luthier2-bow-travel.md)

**Story** `luthier2_bow_travel` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/bow_travel_study.py) · [Replay `bow-travel-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bow_travel_study.py)

## MOVE13 MOVE14 — Separate pick position from pick recovery

As a guitarist, I want to control the color of a strum and the strength of the second note. Picking at certain points can silence an overtone, while a pick still bent from the first string can change how hard it strikes the next. I compare four picking positions with the same energy put in, then change the first string’s tension and let the pick keep or lose its bend. I use the differences to decide whether moving my hand or allowing more recovery time will help.

**Acceptance** — Check harmonic nulls at four hand positions with equal work. Separately, change the first course’s tension and compare the second impulse with pick bend retained or reset. [Protocol and evidence](../../inspiration/luthier2-strum.md)

**Story** `luthier2_strum` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/strum_study.py) · [Replay `strum-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/strum_study.py)

## RE05 — Predict onset on an unseen breath ramp

As a flutist, I need a timing prediction that works when I build up my breath at a speed I have never tried before. A rule fitted to one distance between my lips and the blowing edge could put my entrance late at another distance. I try new breath patterns and fresh samples of breath noise at both distances, comparing the predicted start with the first measured sound and a prediction based on earlier recordings. This shows whether I can trust the rule when I change my playing position.

**Acceptance** — Test fresh seeds and ramps against matched output timing at each edge. [Protocol and evidence](../../inspiration/luthier2-curvature.md)

**Story** `luthier2_curvature` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/curvature_study.py) · [Replay `curvature-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/curvature_study.py)

## RE06 — Bound the largest switch artifact offline

As an instrument designer, I want to remove clicks when switching guitar sounds in a prepared recording. A smoother transition can use upcoming samples to find a gentler path, but waiting for those samples adds delay. I try switches at different points in the wave and compare the largest jump introduced by the changing mix with the jump from an abrupt switch at the same point. I use the smallest reduction and the delay together to decide how much advance audio the transition needs.

**Acceptance** — Retain every switch phase and report latency and the relative step bound. [Protocol and evidence](../../inspiration/luthier2-minimax.md)

**Story** `luthier2_minimax` · [Implementation at 0a35645](https://github.com/rl337/submediant/blob/0a356450f95f4b936354548728c5c5dae3daf69a/src/submediant/luthier_commands/minimax_study.py) · [Replay `minimax-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/minimax_study.py)

## MOVE04 MOVE06 MOVE07 — Check clearance along an entire stroke

As a drummer, I need to know whether two sticks can actually follow the paths a simulated passage asks me to play. The tips might reach the right drums on time while the sticks knock together or scrape a rim on the way. I follow both sticks through each stroke and count every contact, including repeated touches, so I can tell which strokes need a different approach.

**Acceptance** — Track the full path and retain repeated contacts as separate events. [Protocol and evidence](../../inspiration/luthier2-stroke.md)

**Story** `luthier2_stroke` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/stroke_study.py) · [Replay `stroke-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/stroke_study.py)

## MOVE20 MOVE21 XK06 — Coordinate hand movement with pedal release

As a pianist, I use the pedals to let selected strings keep ringing while my hands move to new notes. Other strings can pick up some of that vibration through the soundboard, but the instrument should never create extra energy. I check that my hands can reach the notes and track where the energy goes as the dampers return. Repeating the calculation in smaller steps helps me decide whether to trust the simulated ringing.

**Acceptance** — Check hand schedules, pad work and board energy before and after step refinement. [Protocol and evidence](../../inspiration/luthier2-keyboard.md)

**Story** `luthier2_keyboard` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/keyboard_study.py) · [Replay `keyboard-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/keyboard_study.py)

## MOVE23 MOVE24 P43a P43b — Coordinate fingers and breath

As a wind player, I need to know why I hear an extra pitch or a gap between notes. My fingers may briefly leave a different set of holes open, a slide may arrive late, or the air column may have to start vibrating again. I keep the destination pitch fixed and vary the order of my fingers, the slide timing and the return of air to the pipe. The differences tell me whether to adjust the movement or the breath.

**Acceptance** — Vary finger order, slide timing and pipe re-entry at fixed destination pitch. [Protocol and evidence](../../inspiration/luthier2-wind-gesture.md)

**Story** `luthier2_wind_gesture` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/wind_gesture_study.py) · [Replay `wind-gesture-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/wind_gesture_study.py)

## XA20 — Measure the lag between pressure and output crossings

As a flutist, I want to know whether pressure inside the flute tells me when its sound will begin. Air passing the edge can make a hiss before the note settles, so the first recorded sound may have a different source. I compare when internal pressure and recorded sound reach three chosen levels, with and without the hiss, and shift the measuring intervals to see how precisely I can judge that delay.

**Acceptance** — Compare pressure and output crossing brackets at three RMS thresholds across all window phases, with and without direct hiss. [Protocol and evidence](../../inspiration/luthier2-lag.md)

**Story** `luthier2_lag` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/lag_study.py) · [Replay `lag-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/lag_study.py)

## RE07 — Allow the pressure-to-sound lag to vary

As a flutist, I need the start of a short note to line up with the beat. A fixed delay between pressure rising inside the flute and sound emerging might work for a slow breath but miss a quick one. I compare a changing delay with a simpler prediction on fresh attacks near both ends of the breath range. I keep how early or late each prediction was so I know which entrances still need a timing correction.

**Acceptance** — Compare new matched pairs at each edge and keep sign and size of misses. [Protocol and evidence](../../inspiration/luthier2-lag-curve.md)

**Story** `luthier2_lag_curve` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/lag_curve_study.py) · [Replay `lag-curve-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/lag_curve_study.py)

## MOVE12 MOVE26 — Recover between repeated strokes

As a drummer, I need to understand why a fast passage sounds uneven before I change how I play it. A hi-hat keeps ringing until the cymbals meet, while repeated strokes can tire one hand more than the other. I check when the pedal actually silences its cymbals and whether another pair keeps ringing. I then compare each hand’s reach, timing, rebound and strength before and after rests to decide whether pedal timing or hand recovery deserves attention.

**Acceptance** — Check that physical contact sets the hi-hat choke time and leaves the other hat unchanged. Compare reach, lateness, rebound and impulse before and after rests with separate effort histories for each hand. [Protocol and evidence](../../inspiration/luthier2-recovery.md)

**Story** `luthier2_recovery` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/recovery_study.py) · [Replay `recovery-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/recovery_study.py)

## MOVE16 XS05 — Join notes without repicking

As a guitarist, I want to join notes on one string without striking it a second time. Lifting a finger can let the string ring or stop it, and a wide vibration can briefly pull the pitch sharp by stretching the string. I compare contact with the frets and the vibration left after different releases and touches. I also double the starting displacement to see how the pitch changes, so I can distinguish a muting problem from a tuning effect.

**Acceptance** — Compare fret events and remaining energy across finger actions and mute locations. Separately, test whether doubling displacement nearly quadruples the initial pitch shift. [Protocol and evidence](../../inspiration/luthier2-legato.md)

**Story** `luthier2_legato` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/legato_study.py) · [Replay `legato-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/legato_study.py)

## WIND08 P58a P62a P75a — Separate a bell load from microphone placement

As a wind instrument maker, I need to know whether a change in recorded tone means the instrument itself needs work. Changing how air leaves the bell can affect the air vibrating inside the tube, while moving the microphone can change what I record from the same instrument. I compare three conditions at the open end, then move the microphone separately. A simple case with a known response helps me decide which changes really reach back into the tube.

**Acceptance** — Compare three terminations, move the receiver separately and retain the analytic zero-reactance check. [Protocol and evidence](../../inspiration/luthier2-bell-load.md)

**Story** `luthier2_bell_load` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/bell_load_study.py) · [Replay `bell-load-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bell_load_study.py)

## XA21 — Explain a noisy onset

As a flutist, I want to explain why a breathy note seems to start earlier or later than its tone alone would suggest. The hiss and tone can reinforce or cancel each other when they overlap. I combine the two sound waves with their original directions of motion and compare the result with adding their strengths separately. I check where the methods disagree about the start of the note to decide whether a simpler loudness estimate is trustworthy.

**Acceptance** — Recombine signed contributions and report windows misclassified by separate powers. [Protocol and evidence](../../inspiration/luthier2-residual.md)

**Story** `luthier2_residual` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/residual_study.py) · [Replay `residual-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/residual_study.py)

## RE09 — Forecast hiss on new attacks

As a flutist, I need to predict whether breath noise will shift the start of a quick note enough to affect my timing. Hiss can add to the flute tone or partly cancel it. I try a forecast that accounts for this interaction alongside one that adds their strengths separately, using the same loudness levels on fresh attacks. I keep every miss at the shorter distance from my lips to the blowing edge so I can judge whether the added detail earns a place in the forecast.

**Acceptance** — Keep matched thresholds, the separate-power control and all fresh short-edge misses. [Protocol and evidence](../../inspiration/luthier2-hiss.md)

**Story** `luthier2_hiss` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/hiss_study.py) · [Replay `hiss-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/hiss_study.py)

## REF09 XK04 XK05 P02c — Explain a change in piano decay

As a piano builder, I need to know why one note fades differently from its neighbours before I change the wire or the damper. A thicker steel core resists bending, a string can also vibrate along its length, and a felt pad can miss parts of the vibration. I check the evidence behind each explanation and vary those three features separately to see which can account for the change in ringing.

**Acceptance** — Check the five source leads and vary core diameter, longitudinal work and pad location separately. [Protocol and evidence](../../inspiration/luthier2-piano-evidence.md)

**Story** `luthier2_piano_scale` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/piano_scale_study.py) · [Replay `piano-scale-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/piano_scale_study.py)

## MOVE22 XK12 P38a — Play several mallets without impossible hand motion

As a percussionist, I need to know whether a missing tone in a multi-mallet passage means I cannot reach the strike or the bar barely responds at that spot. I check how far my hands must travel and how widely I must open each grip. Then I move the strike and the sensor around points where a particular vibration stays still. That tells me whether to change the grip, the striking position or where I measure the sound.

**Acceptance** — Check span and travel, then vary lateral impact and sensor position at known nodes. [Protocol and evidence](../../inspiration/luthier2-grip.md)

**Story** `luthier2_grip` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/grip_study.py) · [Replay `grip-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/grip_study.py)

## XS06 XS07 XS10 — Explain why a partial disappears

As a string player, I want to know why a particular overtone disappears from the amplified sound. A pickup can combine opposite movements of the string so they cancel even while the string is still vibrating. I put the same energy into each stroke and compare the string’s motion with the direction and strength of the pickup signal. That helps me decide whether to change the way I excite the string or how I capture it.

**Acceptance** — Hold launch work fixed and compare mechanical motion with signed receiver output. [Protocol and evidence](../../inspiration/luthier2-polarization.md)

**Story** `luthier2_polarization` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/polarization_study.py) · [Replay `polarization-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/polarization_study.py)

## XA22 — Forecast a clean onset before adding hiss

As a flutist, I need a reliable prediction of when the flute tone begins before I can tell how much breath noise changes the timing. I leave out direct hiss and aim the air stream first at the edge and then slightly to one side. For each aim I compare a prediction based on pressure and delay with the start measured in the sound itself. Keeping the off-centre misses visible tells me where the prediction breaks down.

**Acceptance** — Compare pressure and lag predictions against direct output and retain the displaced-aim failure. [Protocol and evidence](../../inspiration/luthier2-dry-onset.md)

**Story** `luthier2_dry_onset` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/dry_onset_study.py) · [Replay `dry-onset-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/dry_onset_study.py)

## RE12 — Avoid fitting the noise seed

As a flutist, I want to know how long after I start blowing the note will sound, so I can enter on the beat even when my breath varies. A correction learned from one set of disturbances could simply repeat their quirks. I balance the timing corrections across several training takes and test them on new attacks with the air stream centred and slightly off-centre. I use the errors for each aim to decide whether to keep the correction.

**Acceptance** — Fit offsets on training seeds and compare both aims on disjoint attacks. [Protocol and evidence](../../inspiration/luthier2-dry-onset.md)

**Story** `luthier2_seed_clock` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/seed_clock_study.py) · [Replay `seed-clock-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/seed_clock_study.py)

## RE13 — Check whether an onset result repeats

As a flutist, I need to start blowing early enough for the note to sound on the beat. A prediction that works for one familiar breath could leave me late when I build pressure more slowly. I compare the predicted and measured starts of the flute tone with fresh patterns of air disturbance and different rates of pressure rise. I check those attempts alone and then together with the earlier ones to see whether the improvement holds for new entrances.

**Acceptance** — Repeat with new seeds and ramps and report fresh and pooled gates separately. [Protocol and evidence](../../inspiration/luthier2-dry-onset.md)

**Story** `luthier2_dry_replication` · [Implementation at af8e8c6](https://github.com/rl337/submediant/blob/af8e8c60dec8a060c51c12b66af1a7397b12ba1a/src/submediant/luthier_commands/dry_replication_study.py) · [Replay `dry-replication-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/dry_replication_study.py)

## REF13 and REF15 — Establish the identity of a reference

As a researcher, I need to know whether I can reproduce an instrument comparison with the original reference material. A replacement recording can have the same name, and rebuilding a piano sound can change the numerical tables used to produce it. I check every archived file against its recorded fingerprint, repeat the preparation and record any table differences separately. This tells me which comparisons qualify as exact replays and which depend on changed inputs.

**Acceptance** — Verify archive members, preparation and hashes. Record generated piano table differences separately. [Protocol and evidence](../../inspiration/luthier2-archive.md)

**Story** `luthier2_reference_audit` · [Implementation at 97972f5](https://github.com/rl337/submediant/blob/97972f5d18e5a7bf96182a05f21022011de1e838/src/submediant/luthier_commands/reference_audit.py) · [Replay `reference-audit` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_audit.py)

## XA23 — Observe turbulence before onset

As a flutist, I want to predict when a note will start while I am still beginning the breath. A forecast that uses air motion from later in the note could appear accurate by reading the answer. I measure only the first six milliseconds of turbulent air, check the result against a direct calculation and swap the measurements between takes. I can then tell whether the early signal contains information specific to the breath I am trying to predict.

**Acceptance** — Check a fixed six-millisecond prefix against direct integration and shuffled seeds. [Protocol and evidence](../../inspiration/luthier2-turbulence.md)

**Story** `luthier2_turbulence` · [Implementation at 97972f5](https://github.com/rl337/submediant/blob/97972f5d18e5a7bf96182a05f21022011de1e838/src/submediant/luthier_commands/turbulence_study.py) · [Replay `turbulence-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/turbulence_study.py)

## XS01 XK30 CORE12 RE16 RE17 — Trust an exported instrument

As an instrument designer, I need a saved instrument to reproduce the change I made when I load it in another session. Leftover vibration from a previous note or a difference in how the player processes chunks of sound could imitate or hide the edit. I reload both versions into fresh players and compare complete notes at two chunk sizes. I check fine numerical differences separately from the rounded audio samples to decide whether the edit survives export.

**Acceptance** — Check fresh state, two block sizes, completion, numerical error and exact PCM separately. [Protocol and evidence](../../inspiration/luthier2-playback-coverage.md)

**Story** `luthier2_playback_coverage` · [Implementation at 97972f5](https://github.com/rl337/submediant/blob/97972f5d18e5a7bf96182a05f21022011de1e838/src/submediant/luthier_commands/playback_coverage_study.py) · [Replay `playback-coverage-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_coverage_study.py)

## REF14 REF16 — Test a correction away from its calibration note

As an instrument designer, I want to know whether a correction that makes a simulated instrument sound closer to a recording works beyond the note used to set it up. It might simply copy the distinctive colouring of that one take. I first reproduce four known examples, then compare fourteen new changes of pitch, playing strength, string choice or speed separately. The failures show me where I can safely reuse the correction and where I need new evidence.

**Acceptance** — Reproduce four anchors first. Score all fourteen unseen pitch, velocity, course and speed controls separately. [Protocol and evidence](../../inspiration/luthier2-holdouts.md)

**Story** `luthier2_reference_holdout` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/reference_holdout.py) · [Replay `reference-holdout` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_holdout.py)

## RE14 RE15 — Predict onset from early air motion

As a flutist, I want to know why two breaths with the same rise in pressure can start notes at different times. The strength and changing shape of the first air disturbance might explain the difference. I test both clues with the air stream aimed at the edge and slightly to one side. I compare predictions with simpler estimates and with the wrong take’s air history to decide whether observing the actual breath helps.

**Acceptance** — Compare strength and contour against unchanged, interpolated and shuffled predictions at both aims. [Protocol and evidence](../../inspiration/luthier2-jet-forecast.md)

**Story** `luthier2_jet_forecast` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/jet_forecast_study.py) · [Replay `jet-forecast-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_forecast_study.py)

## CORE08 CORE09 — Preview a construction edit quickly

As an instrument designer, I want to try construction changes quickly without losing the small difference I am listening for. A simplified preview can sound very close to the detailed version while hiding the effect of a new guitar brace or a retuned cello body. I time fresh previews and detailed renders, then compare both the complete sounds and the changes caused by each edit. That tells me which previews I can trust for design decisions.

**Acceptance** — Time fresh guitar and cello sessions and score both the full signal and the edit vector. [Protocol and evidence](../../inspiration/luthier2-playback-budget.md)

**Story** `luthier2_playback_budget` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/playback_budget_study.py) · [Replay `playback-budget-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_budget_study.py)

## P74a P75b P84a — Separate reed motion from bore geometry

As a double-reed maker, I need to know whether an unexpected response comes from the flexibility of the two reed blades, an omitted air space in the instrument or the place where I measure pressure. Air slowing down past a narrow opening can raise the local pressure again. I compare upper resonances, flow in both directions and pressure at several locations against cases with known answers so I can decide which part of the model needs correction.

**Acceptance** — Check upper resonances, signed flow and total pressure across tap locations with independent synthetic controls. [Protocol and evidence](../../inspiration/luthier2-reed-geometry.md)

**Story** `luthier2_reed_geometry` · [Implementation at f83f0a8](https://github.com/rl337/submediant/blob/f83f0a84bfe3eb5dda21a3049aeca7760b359f90/src/submediant/luthier_commands/reed_geometry_study.py) · [Replay `reed-geometry-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reed_geometry_study.py)

## REF20 IR06 NF56 NF62 — Check each reference at its physical observation point

As an acoustics researcher, I need to know whether a mismatch with a published result comes from the instrument or from observing a different part of it. A measurement at the bridge can differ from one taken farther along a string or pipe. I match each reference’s observation point and check bridge motion, the contributions of nearby resonances, returning waves and steady changes in level separately. This guides whether I revise the mechanics or the measurement.

**Acceptance** — Check three bridge traces, doublet residues, nine reflections and stationary gain against their independent limits. [Protocol and evidence](../../inspiration/luthier2-reference-controls.md)

**Story** `luthier2_reference_control` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_control_study.py) · [Replay `reference-control-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/reference_control_study.py)

## RE21 RE22 — Remove note-specific peaks from a correction

As an instrument designer, I want to reuse a sound correction across piano keys and string groups. A filter learned from one note can imprint that note’s strongest frequencies on others. I smooth those narrow peaks and compare the result on fresh notes with both the uncorrected instrument and the original filter. I keep the smoother correction only if it brings every tested sound closer to its reference without losing ground to the original.

**Acceptance** — Require at least 15% less shape error than dry and no regression against the original filter on every control. [Protocol and evidence](../../inspiration/luthier2-smooth-transfer.md)

**Story** `luthier2_smooth_transfer` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/smooth_transfer_study.py) · [Replay `smooth-transfer-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/smooth_transfer_study.py)

## RE20 CORE10 CORE11 — See edits hidden by sample rounding

As an instrument designer, I need to know why a small construction edit vanishes from a preview before I spend time making the model more detailed. Rounding to a limited set of sample values can hide a real change. I trace the change from the bridge to the sound output before rounding and compare several recording precisions. I also time playback and reload the equipment so I can distinguish a missing physical response from a storage or performance problem. The drum kit kept its usual processing block size even when I requested smaller blocks, so that timing comparison cannot tell me what the smaller blocks would change.

**Acceptance** — Trace floating bridge and output changes, sweep bit depth, time each family and replay decoded equipment. [Protocol and evidence](../../inspiration/luthier2-playback-fidelity.md)

**Story** `luthier2_playback_fidelity` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_fidelity_study.py) · [Replay `playback-fidelity-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/playback_fidelity_study.py)

## P78a P79a P82a — Validate a wound string design

As a piano builder, I need to know whether the dimensions of a wound bass string give sensible tuning and force at the bridge. A unit error can look plausible, and the places where the outer winding starts and stops change how the string bends. I check mass and tension independently, set aside keys near the change from wound to plain strings, and compare the two winding ends and bridge force at fixed pitch. I use those checks to judge whether the design is consistent.

**Acceptance** — Check mass and tension, withhold scale-break keys and measure both joins and bridge force at fixed pitch. [Protocol and evidence](../../inspiration/luthier2-piano-wire.md)

**Story** `luthier2_piano_wire` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/piano_wire_study.py) · [Replay `piano-wire-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/piano_wire_study.py)

## XA24 XA02 XA03 — Separate flute tuning from articulation

As a flutist, I need to tell a change in tuning from a change in how I begin a note. The size of the opening, the aim of the air stream and air trapped in a cavity can affect the response in different ways. I check the timing of the first air vibrations, test whether the effective length at the far end was adjusted twice and compare the direction of the even overtones. This helps me decide whether to revisit the air stream or the tube model.

**Acceptance** — Verify prefix phase, recover the foot correction, detect duplicate correction and compare signed even harmonics. [Protocol and evidence](../../inspiration/luthier2-flute-boundary.md)

**Story** `luthier2_flute_boundary` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/flute_boundary_study.py) · [Replay `flute-boundary-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/flute_boundary_study.py)

## RE18 RE19 — Use jet phase to forecast an attack

As a flutist, I want to know whether the exact point in an air vibration’s cycle helps predict when a note starts. Two breaths can have similar strength but move in opposite directions at the same instant. I compare forecasts using that early motion with a simpler timing estimate and with measurements swapped between breaths. I check both air-stream aims on new attacks and on all attacks together to decide whether the extra measurement is useful.

**Acceptance** — Preserve fresh and pooled thresholds at both aims, shuffled controls and the incumbent forecast. [Protocol and evidence](../../inspiration/luthier2-jet-phase.md)

**Story** `luthier2_jet_phase` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_phase_study.py) · [Replay `jet-phase-study` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/jet_phase_study.py)

## RE08 — Check energy at a finer clock

As a pianist, I need to know whether a change in ringing as I release the pedal comes from the dampers touching the strings or from the simulation taking steps that are too large. I repeat the same pedal movements from the original comparison using several smaller calculation steps in place of each old one. I keep the energy limits fixed so I can see whether the apparent change survives finer timing.

**Acceptance** — Start from the original paired report. Keep pedal timing and every energy limit fixed while subdividing each step. [Protocol and evidence](../../inspiration/luthier2-keyboard.md#replay)

**Story** `luthier2_keyboard_study_refine` · [Implementation at 494185c](https://github.com/rl337/submediant/blob/494185c96089573cddbd60ebe5f62a9f8ea47e1e/src/submediant/luthier_commands/keyboard_study.py) · [Replay `keyboard-study --refine` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/keyboard_study.py)

## RE10 — Resolve a near-zero load

As a brass maker, I need to know whether the bell model adds a real effect or just a tiny numerical error. For an ideal opening, the part of the air resistance that stores and returns energy should be zero, making ratios of tiny errors misleading. I repeat the original comparison against that known limit and measure the smallest difference the calculation can resolve. That tells me whether there is enough evidence to change the bell model.

**Acceptance** — Carry the original paired report forward. Check the analytical zero-reactance limit against the numerical floor. [Protocol and evidence](../../inspiration/luthier2-bell-load.md#replay)

**Story** `luthier2_bell_load_study_refine` · [Implementation at 134cd57](https://github.com/rl337/submediant/blob/134cd57ce78d27d5b33420424c002944a0abe897/src/submediant/luthier_commands/bell_load_study.py) · [Replay `bell-load-study --refine` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_commands/bell_load_study.py)

## REF12 — Qualify an older comparison

As a researcher, I need to know whether an older instrument comparison used genuinely unfamiliar recordings. A second microphone or a different excerpt can disguise a performance already used to tune the model. I verify file fingerprints and the original training and test groups, rescore the cello excerpts, pair the drum microphones, check corrections to the violin records and trace reused bar strikes. I use that history to decide which results can count as independent evidence.

**Acceptance** — Verify source hashes and original splits. Rescore cello windows, pair drum microphones, check violin errata and trace bar reuse. [Protocol and evidence](../../inspiration/luthier2-legacy-evidence.md)

**Story** `luthier2_legacy_evidence` · [Implementation at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_legacy_evidence.py) · [Replay `scripts/luthier2_legacy_evidence.py` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_legacy_evidence.py)

## Exploratory mechanics — Find mechanical effects worth testing

As an instrument designer, I want to know which physical effects deserve a controlled test before deciding how to judge a model. I check whether vibration passes equally well both ways, how much a preview changes the response, and what happens when I move a pickup or change how often hammer motion is calculated. I also repeat losses with the same random inputs and follow energy over time. These observations help me choose future comparisons without treating exploratory results as proof.

**Acceptance** — Check reciprocity, preview error, pickup location, hammer rate, seeded loss and time-domain energy. Label these six checks exploratory. [Protocol and evidence](../../inspiration/luthier2-experiments.md#reproduction-and-observed-results)

**Story** `luthier2_probe` · [Implementation at efa5716](https://github.com/rl337/submediant/blob/efa57165f5cc068562324bd8be572eebd25aa479/scripts/luthier2_probe.py) · [Replay `scripts/luthier2_probe.py` at dec7828](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_probe.py)
