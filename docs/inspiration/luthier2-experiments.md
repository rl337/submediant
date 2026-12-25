# Luthier2 feature inventory and experiment log

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

Use the [investigation plan](luthier2-plan.md) for open questions and parallel assignments. The [experiment archive](../requirements/stories/luthier2-experiments.md) links paired records with replay commands and verdicts.

Research on Submediant 2fd3380 following the [family proposal](luthier2-physical-modeling-families.md).
See [native components and upstream credits](../guides/luthier2.md) for the
opt-in paths. The results below establish bounded numerical properties.
Calibration and independent real-world evaluation remain separate work.

The [physical modeler studies](luthier2-modeler.md) trace the upstream
mechanisms through candidate export and playback. G01 tests dimensional
string modes and fixed pickups. G02 tests bridge power loss.

## What counts as an experiment

Follow [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments).
The six earlier mechanism studies below are exploratory probes. They did
not freeze a baseline and decision rule before implementing the intervention.

| Claim | Freeze before implementation | Decision |
|---|---|---|
| Behavior changes | Current implementation's measurements | Paired change crosses the declared threshold |
| Model matches an external target | Qualified real-world or third-party measurements | Absolute discrepancy falls within declared tolerances |
| Model gets closer to the target | Same external reference and current model's errors | Paired errors improve without violating regression limits |

For example, a measured bridge mobility curve can replace an old model sample
when testing agreement with a physical bridge. Record excitation, port, axis,
load, frequency grid, units, uncertainty, source, license and content hash.
For external recordings, use `luthier compare` on aligned, equal-support clips
with frozen controls. Keep dry and captured observables distinct. That command
reports metrics. The experiment protocol supplies the acceptance rule.

## L2-H01 — midpoint hammer contact

**Hypothesis.** At 96 kHz, explicit midpoint integration halves relative force
error in every case while keeping absolute relative impulse error ≤0.0001.
All eight cases must pass. The scope is the default unshifted, reflection-free
PianoHammer. This is a numerical improvement claim.

**Measurement.** Before implementing midpoint, the new `luthier hammer-study`
command measured the unchanged PianoHammer at 2fd3380. The independent
numerical reference integrates the same continuous equations with DOP853 and
differences accumulated impulse over 342 complete 24 kHz bins (14.25 ms).
Tightening the solver tolerance tenfold must change both metrics by less than
1e-7. Force error is the L2 norm of the difference divided by the reference
norm. Impulse error is the absolute relative difference of summed bin forces.
Both exclude the partial final bin. No recording or measured piano was used.

**Intervention.** An isolated candidate evaluates force and velocity at the
estimated midpoint of each substep. Rate, material law, initialization and
observation bins stay fixed. The candidate needs an additional force evaluation
per substep. Cost and audibility were outside this hypothesis.

**Decision.** Verified for all eight cases. The largest candidate impulse
error was below 0.000006%. Each row reports relative force error as a percentage.

| Hz | Velocity | Current | Midpoint | Reduction |
|---:|---:|---:|---:|---:|
| 130 | 0.3 | 0.59822% | 0.02059% | 96.56% |
| 130 | 0.8 | 0.74834% | 0.04215% | 94.37% |
| 330 | 0.3 | 0.64219% | 0.02296% | 96.42% |
| 330 | 0.8 | 0.80082% | 0.04701% | 94.13% |
| 880 | 0.3 | 0.70790% | 0.02646% | 96.26% |
| 880 | 0.8 | 0.87938% | 0.05410% | 93.85% |
| 1560 | 0.3 | 0.76145% | 0.02931% | 96.15% |
| 1560 | 0.8 | 0.94359% | 0.05981% | 93.66% |

The saved baseline SHA-256 is
`3384b9b6571247de40bc2ffc3309292623d17d25d87b726cc1045c577daa7793`.
The paired report is
`36a1ad69eeed33c739f18a3e7253a61ae5b5faca57d948da607c5055f679f277`.
The original reports live under build/luthier2/h01-{before,after}.json.
Replay in a fresh directory with NumPy 2.5.5 and SciPy 1.18.1.

```sh
python scripts/instrument_study.py luthier hammer-study --output build/h01-replay/native.json
python scripts/instrument_study.py luthier hammer-study --baseline build/h01-replay/native.json --output build/h01-replay/paired.json
```

The paired command checks exact native replay before comparing. A different
numerical environment can invalidate this check. Keep original evidence intact.
The production hammer is unchanged.

## L2-F01 — shared bridge, pickup placement and loss

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_measurement.py) and
unchanged comparator preceded the [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_family_trial.py).
The controls were six strings at frets 0, 5 and 12, seed 17, a 24 kHz clock,
and the earlier midpoint network with strings at 220 and 800 Hz. The baseline
contains the original compiler and measurement source hashes. The midpoint
comparison uses the earlier probe's equations. It is not a production piano.

| Hypothesis | Baseline | Injected result | Scoped verdict |
|---|---|---|---|
| Fixed hardware preserves open coefficients and gets fretted RMS error below 1e-10 | Worst fretted RMS 0.004572 | Worst fretted RMS 1.22e-18, open parity exact | Verified against 24-point aperture quadrature |
| Half loss wear reduces fundamental T60 on every string with mint parity | 2.5 s | 2.016–2.342 s | Verified for the declared seed and authored law |
| Exact linear transition retains reciprocity with pole error below 1e-7 Hz | Maximum shift 2.912111 Hz | 2.74e-11 Hz | Verified on the mixed-register fixture |

The initial reciprocity check examined the analytical network. An additional
check of the discrete input-to-velocity transfer at 220, 360 and 800 Hz gave
a maximum off-diagonal mismatch of 2.13e-17 m/s/N. This is a diagnostic
strengthening of the same comparison. The piano preview and bowed cavity
sweeps in the extended report are exploratory.

- Frozen baseline `build/luthier2/f01-before.json` SHA-256
  `6bcea15f4e8b4435d7844b81d96fd398fcc7ce57fffefa298b71abf6da11cdde`
- Initial paired report `build/luthier2/f01-after.json` SHA-256
  `97aa021972fe3cc8f63e6b3d7e95ae96d89f45d4f51d10bf33b58f867eaceb81`
- Extended diagnostic `build/luthier2/f01-ports.json` SHA-256
  `e78b66d816e26290cec002fa06012d1e07b90d1b56edb01dea3edb1783f7120a`
- Final replay `build/luthier2/f01-final.json` SHA-256
  `aee712a85327c4c9e53fb3ee43522d37a72d8eb7d830203c5ccc6cd8e8594e6e`

The v2 bridge projects changed stiffness onto one fixed basis for successive
frets. Compared with the first extended diagnostic, the exploratory eigenvalues
changed by less than 1e-10 Hz and the implementation identity changed. All
registered results matched exactly. Two v2 runs produced identical JSON.

## What the five implementations actually do

Source inspection only. Links pin the revisions examined. No upstream code was
executed or imported. Gaps apply to the named local paths.

### FrankenSim

[Bank assembly](https://github.com/Dicklesworthstone/frankensim/blob/f6740452b0c1927cbb09e7e4bc737a95286c3ca8/crates/fs-couple/src/bowed_string/runtime/reciprocal/bank.rs#L646)
ties material strings to shared bodies at interior stations. A bow selects one
string, while unplayed members remain in the mechanical system. The assembly
checks card, connection and bow alignment before building the friction system.
The [normal load solver interface](https://github.com/Dicklesworthstone/frankensim/blob/f6740452b0c1927cbb09e7e4bc737a95286c3ca8/crates/fs-couple/src/bowed_string/runtime/reciprocal/bank/multiple/contact_load.rs)
pairs normal stops with tangential contacts and permits a compliant ribbon across
several supports. One gesture can redistribute normal force when a contact lifts.

Locally, [CouplingCompiler](../../src/submediant/luthier_coupling.py) already builds
passive plate, post and air networks and measures mobility. Its compiled outputs
are observation filters. [Sympathetic receivers](../../src/submediant/sympathetic_resonance.py)
explicitly omit return force. Preserve that path as a control. Extend the mechanical
coordinates upstream of observation. Record attachment station, direction,
units, material assumptions and active contacts so a sign error is diagnosable.

### Resonant Grand

[Board exchange](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L183)
projects two neighboring pin velocities onto a bridge, computes an impulse,
updates the other ports immediately and returns displacement. The accumulated
plate update can then be batched. [Piano stepping](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L1139)
includes local compliance before hammer updates. Compact mode samples fewer
physical pins. The detailed build also selects a different coefficient include.
These are separate ways to control cost.

Our [hammer](../../src/submediant/piano_hammer.py) can include delayed string
returns and our [panel](../../src/submediant/piano_panel_radiation.py) models
radiation. A shared live bridge would allow one string's load to alter another
during contact. Test sparse ports separately from modal pruning. The experiment
below tests only pruning.

### Pajupilli

[The guitar loop](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407)
sums two components of string pull. Each body mode takes its own projection,
radiates through separate output weights and contributes to bridge velocity.
Differenced velocity drives two rotated polarizations per string. This keeps
radiation gain distinct from mechanical feedback. The same file specifies
pickup distances from the saddle and per-string gaps. Our [guitar compiler](../../src/submediant/guitar_candidate.py)
retains the normalized aperture in the original model. G01 adds a versioned
scale with fixed hardware, while the separate batch bass prior stays normalized.

[Band room](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bandroom.cc#L86)
blends room presets using performance clues. [Room propagation](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/room.cc#L236)
uses directional early reflections. This supports a separate capture experiment.
It does not establish room pressure feeding back into a string. Keep existing
room_capture_dsp.py outside mechanical fitting.

### PMS

[Wear](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/wear.rs)
separates tuning, excitation, loss, noise and structure. A seed and component
key localize a defect. [Organ mappings](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/organ.rs#L665)
apply different perturbations to wheels and individual notes. Zero wear parity
and smooth changes are upstream design goals. F01 tested static loss. W01 tests scheduled changes.
[The bowed engine](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L625)
uses force and torsional admittance to estimate slip, updates thermal memory
from frictional power and cools during lift. Our bowed_physics.py prescribes
drive and bowed_pressure.py supplies an effective response. A repeated stroke
after varying idle time can isolate history dependence from pressure.

### DustyTable

[Contact and filtering](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L69)
choose an integer factor targeting 352.8 kHz, capped at 16. Positive penetration
produces a three-halves power force. Within the high-rate loop, the stylus sees
interpolated support motion and surface events. Equalization and cascaded
low-pass sections run before output sampling. The transferable idea is local
rate control and explicit decimation. Piano felt already has its own exponent,
96 kHz integration and force averaging. Keep its law fixed for convergence tests.

## Integration and validation inventory

A working component and a verified hypothesis are separate milestones.
H01, F01, B01, C01, S02, RB01, P01, W01 and A01 have paired verdicts. The other entries describe
integration and regression coverage, with the broader hypotheses still open.

| Rank | Feature and source | Hypothesis and deciding measurement | State |
|---|---|---|---|
| 1 | Reciprocal bridge, FrankenSim and Pajupilli | Damping an idle string changes drive mobility. Compare disconnected and shared coordinates, reciprocity and passivity. | Cedar and candidate, F01 |
| 2 | Reduced preview, Resonant Grand inspiration | A small mode budget can preserve transfer across registers. Measure local and global error. | Shared preview, local errors still matter |
| 3 | Fixed pickup geometry, Pajupilli | Fretting shifts modal nulls. Check open parity and signed coefficients. | Cedar and candidate, F01 |
| 4 | Local contact rate, DustyTable | Higher rates reduce binned force error. Check impulse and release separately. | Piano equipment, H01 at 4× |
| 5 | Stable condition, PMS | A defect follows a component across event order. Check zero parity and T60. | Seeded guitar and bar parameters, F01 guitar loss |
| 6 | Shared time-domain bridge, FrankenSim | Energy returns after drive stops. Compare work, stored energy, loss and analytic mobility under identical forcing. | Exact shared step, F01 |
| 7 | Two bridge directions, Pajupilli | Rotated attachments change decay splitting. Compare both axes and zero rotation. | Cedar and mechanical adapter, cross-axis test |
| 8 | Sparse bridge pins, Resonant Grand | Interpolation preserves cross-port phase. Sweep held-out pins, simultaneous loads, processing time and peak memory. | B01 transfer and phase verified, timing and memory open |
| 9 | Anti-alias filtering, DustyTable | Filtering reduces folded force energy at equal latency. Check group delay, impulse and tail beyond the contact budget. | C01 rejection verified above 14 kHz, perceptual testing open |
| 10 | Bow surface memory, PMS | Rest duration changes slip onset. Ablate torsion and heat independently, measure work and recovery. | S02 onset and recovery verified on prescribed drive |
| 11 | Multi-contact ribbon, FrankenSim | Shared compliance redistributes force. Check nonnegative loads, lift and force balance. | RB01 static load and lift verified, double-stop playback tested |
| 12 | Panel, ribs and cavity, Resonant Grand | Changing rib stiffness moves bridge mobility peaks. Compare existing plate network with and without localized reinforcement. | P01 finite width and fixed-mass peak shifts verified |
| 13 | Component faults, PMS | Tuning, excitation, noise and structural changes remain independently controllable. Test seed replay and live transition discontinuities. | W01 scheduled fade refuted, seed replay verified |
| 14 | Room selection, Pajupilli | Varying capture changes early arrivals while dry mechanics remain identical. Check dry hashes and directional delays. | A01 grouped onsets and dry isolation verified |

## Reproduction and observed results

From the checkout with project dependencies installed, use the numerical versions
in ci/numerical-constraints.txt. Run the [probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_probe.py)
and [tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier2_probe.py) with the following commands.

```sh
mkdir -p build/luthier2
PYTHONPATH=src python scripts/luthier2_probe.py > build/luthier2/probe.json
PYTHONPATH=src:tests:. python -m unittest test_luthier2_probe test_luthier_coupling test_piano_hammer test_sympathetic_resonance test_guitar_candidate
```

Protocol luthier2-mechanics-v2 uses synthetic parameters, no corpus and no fit.
All errors below use the L2 norm of the difference divided by the reference
norm unless otherwise specified. These are exploratory comparisons. The added
register sweep followed inspection of the first results.

1. **Return force.** Two 3 g string coordinates at 220 Hz share a bridge with
   225, 360 and 800 Hz modes via 120 N/m springs. Solve the complex dynamic
   stiffness at 0.25 Hz spacing. Over 190–900 Hz, increasing receiver loss from
   6 to 120 per second changed drive mobility by 1.42%. Detuning the receiver to
   250 Hz changed it by 1.51%. Disconnecting both springs eliminated cross transfer
   and loss sensitivity. Reciprocity residual stayed below 1.4e-14 and the real
   mobility matrix was positive on the grid. This is a reduced mechanical example.
2. **Preview.** Keeping the lowest two modes gave 0.54% overall cross-transfer
   error, yet 100.21% around 780–820 Hz. That band peaked 133.46 dB below the
   maximum. Retuning both strings together made the omitted mode consequential.

   | String frequency | Lowest two modes | Nearest two modes |
   |---|---:|---:|
   | 220 Hz | 0.54% | 0.54% |
   | 360 Hz | 0.85% | 0.85% |
   | 800 Hz | 99.75% | 0.95% |

   Each row covers ±20 Hz. Test a shared basis over simultaneous strings next.
   Switching the retained modes mid-decay could destroy stored energy.
3. **Pickup.** Hold aperture and distance fixed relative to open length by
   multiplying both fractions by 2^(fret/12). Signed velocity coefficient changes
   were 0%, 41.67% and 91.58% at frets 0, 5 and 12 on the lowest string.
   This measures sensitivity. It cannot establish which model matches a recording.
4. **Hammer.** For 110, 440 and 1760 Hz at velocities 0.25 and 0.9, compare to
   64× integration averaged into 24 kHz bins. The 4× implementation agrees with
   native unshifted, reflection-free contact. Worst force errors at 1×, 4×, 8×,
   16× and 32× were 5.65%, 0.92%, 0.41%, 0.17% and 0.058%. Worst 4× impulse
   error was 0.0043%. Both lower frequencies reached the roughly 14 ms budget
   before release at every rate. Their final native bins retained up to 0.224%
   of peak force. Measure extended tails before changing rates. No alias or
   perceptual improvement has been established.
5. **Condition.** A deterministic loss multiplier keyed by seed 17 and string
   index at half strength shortened the 2.5 s nominal fundamental T60 to
   2.066–2.282 s. Compiler-derived decay constants reproduced across ordering.
   Zero bypasses the intervention. The law is authored and applies only to this
   baseline. No measured aging data supports the magnitudes.

6. **Shared bridge in time.** The implicit midpoint stepper applied two pairs
   of simultaneous forces at steps 0 and 32 over 100 ms at 24 kHz. It tracked
   external work, quadratic stored energy and integrated viscous loss at each
   step. The largest absolute balance residual was below 1.6e-19 J, including
   disconnected and lossless controls. Grouping steps in blocks of 37 or 64
   produced identical summaries. These are internal loops, not studio callbacks.

   The discrete transfer matrix computed from the update agreed with the
   bilinear frequency mapping to relative error below 7e-12. At actual
   frequencies, over ±20 Hz, full two-port errors were 8.54%, 36.04% and
   134.90% at 220, 360 and 800 Hz. Narrow resonances amplify small shifts.
   Dividing the mapped frequency by the center's warp ratio predicted errors
   of 0.18%, 0.31% and 0.85%. This last calculation is a diagnostic, not a
   corrected runtime. Energy conservation alone would have missed the error.

## Remaining numerical checks

F01 checked mixed-register poles. Next compare midpoint, substepping and
the exact transition on identical paired force histories. Measure
physical peak shifts, work balance, phase and cost per frame. Reject unexplained
energy gain, nonfinite state and block-dependent results. Keep both string
registers in one body basis throughout the decay. Measure directional coupling
with these frequency controls. No production change is implied.

## L2-B01 — sparse bridge transfer

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_pin_study.py) froze nine
uniformly weighted linear pins against 64 pins before implementation.
Two simultaneous forces in quadrature drive different strings. The receiver
is a third string observed on both axes. The grid spans 60–960 Hz in 2 Hz
steps. Phase error uses reference energy weights above a relative amplitude
floor of 1e-5. Complex relative L2 error includes the full grid.

The [candidate](../../src/submediant/luthier_sparse_bridge.py) combines
moment-matched masses and cubic interpolation. The hypothesis required both
errors to halve in every placement and phase RMS to stay below one degree.

| Stations | Current transfer error | Candidate transfer error | Current phase RMS | Candidate phase RMS |
|---|---:|---:|---:|---:|
| .07, .36, .91 | 8.700% | 0.155% | 3.582° | 0.048° |
| .18, .43, .72 | 16.476% | 0.205% | 6.547° | 0.092° |
| .09, .51, .84 | 10.554% | 0.116% | 4.443° | 0.049° |

Verified on three synthetic placements. The test does not separate the
two changes, establish a speedup or validate against a measured bridge.
The frozen baseline SHA-256 is
`eee348187894d791cef41ca5354a700c245e8abfffe2ee7f9b1ee4fb306e3934`.

## L2-C01 — high-rate contact rejection

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_contact_study.py) froze
the original windowed lowpass at each supported rate. The [candidate](../../src/submediant/luthier_decimation.py)
uses a 16-to-1 stopband weighting in a minimax design with the same tap
count. Measure the largest combined FIR and bin-average response from
14 kHz through internal Nyquist on a 10 Hz grid. The rule requires at
least 6 dB improvement, FIR deviation no greater than 0.30 dB through
8 kHz, eight output frames of FIR delay, sixteen extra bins and relative
impulse error no greater than 1e-12 at 110, 440 and 1760 Hz, velocity .8.

| Rate | Worst original response | Rejection improvement | Candidate passband deviation |
|---|---:|---:|---:|
| 2× | −60.19 dB | 27.49 dB | 0.019 dB |
| 4× | −61.93 dB | 26.82 dB | 0.012 dB |
| 8× | −61.61 dB | 26.66 dB | 0.020 dB |
| 16× | −61.37 dB | 26.79 dB | 0.020 dB |

Verified for all four rates and twelve force cases. This bounds linear
filter leakage on the measured grid. It does not quantify all folded
energy in a nonlinear render or establish audible improvement.
The frozen baseline SHA-256 is
`c827b64fa3255493baa1c1c22de8bce2f2e49e70149ddba8cec6a70dfea362d8`.

The [guide](../guides/luthier2.md) describes exact replay and opt-in
equipment integration. Tests inject unchanged controls to prove both
hypotheses are refuted when the intervention is absent.

## L2-S01 and S02 — rosin memory and slip onset

[CORE04](luthier2-cold.md) revisits S01 at subframe resolution with matched thermal states. The original timing comparison remains inconclusive.

S01 froze the [native contact measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_rosin_study.py)
at reverse speeds of .09 and .14 m/s. All eight cases with torsional
admittance already hit the reference frame. The reduction hypothesis was
inconclusive at that resolution. The zero-admittance .14 m/s cold case
also landed on a frame boundary. We kept S01 separate and froze a
[wider grid](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_rosin_grid.py) before writing
the candidate. Both grids are development data.

S02 required halving summed absolute onset error in frames with torsional
admittance .08, preserving onset with zero admittance, and keeping each
error within one frame. Drive work could change by at most 2% per case.
Cooling error had to stay within 1e-10 normalized units. The longer rest
had to delay onset by at least one frame with heat and leave it unchanged
with heating disabled.

At 24 kHz, drive at .6 m/s for 400 ms under 1 N, lift for 10 or 480 ms,
then reverse for 20 ms at .061, .067, .073, .081, .097 or .123 m/s.
Integrate force times prescribed speed over the reverse stroke for work
in joules. Each model starts its reference from its own recovered heat.
Solve for the crossing of the continuous sticking force and cooling
friction cap, then round up to a frame end. This isolates integration
error from differences in warmup. The nearest crossing was more than
.01 frame from an edge, well beyond the 1e-12 s solver allowance.

The [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_rosin_trial.py) advances
sticking force exponentially under constant velocity. It retains a
frame-based sliding and heating estimate. Results cover 12 cases per row.

| Admittance | Heating gain | Total error before → after (frames) | Extra frames after long rest |
|---:|---:|---:|---:|
| 0 | 0 | 0 → 0 | 0 |
| 0 | 6 | 0 → 0 | 2–4 |
| .08 | 0 | 10 → 0 | 0 |
| .08 | 6 | 8 → 0 | 3–29 |

Verified for S02. Maximum absolute work change was 0.086% and maximum
cooling error was below 3e-15. Thermal memory already existed. This checks
numerical timing under prescribed motion. It cannot establish real rosin
parameters, string feedback, or acoustic fidelity.

Frozen baseline SHA-256 values

- S01 `3d3161ca50534abf29a9d68db05873d01b193c1bbe34f4d82bc05c8ad694403b`
- S02 `083a6e9005a1db32f02ac0ac9bf3fe7c69dd8af4e4300c39676e1ef14d847a89`

## L2-RB01 — shared ribbon compliance

**Hypothesis.** Adding local and neighboring ribbon springs should reduce the
sum of per-case maximum force errors by at least 90% against the discrete
flexible-ribbon equilibrium. Every case must match the loaded contacts
(above 1e-9 N), keep force error within 1e-9 N, avoid negative forces
and conserve the applied load within 1e-11 N.

**Frozen comparison.** The [study](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_ribbon_study.py)
measured the rigid head over compliant supports at 0, .15, .45, 1 and 2 N.
Four ordered layouts cover equal gaps, tilted contact and uneven groups of
three and four strings. The reference enumerates loaded subsets, solves
head travel and local deflections, then checks compression and clearance.
It uses 2000 N/m local springs and 750 N/m between adjacent sections.
Baseline SHA-256 `e45d5436f0141c34c2593f3d147e453cf78ab6ab021e79868344cc2682ac849b`.

**Intervention and result.** [FlexibleRibbon](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_ribbon_trial.py)
eliminates local deflections and solves for contact forces, removing
tensile contacts and checking lifted supports. Across 20 cases the maximum
force error fell from .28543 N to 3.34e-16 N or less. Four incorrect
contact decisions fell to zero. Maximum load imbalance was 4.45e-16 N
or less. For example, with .25 mm clearance at .45 N the second string
carried .06591 N instead of remaining unloaded.

Verified for the specified static spring model. This is a numerical
comparison with an independent solution of the same equations. It does
not measure real hair stiffness, bow dynamics or tone.

## L2-P01 — finite-width panel reinforcement

**Hypothesis.** Integrating rib mass and bending stiffness over their
footprint should halve relative complex mobility error on each reinforced
panel. Require strongest-peak error ≤.25 Hz and bare-panel error ≤1e-12.
At fixed mass, bending stiffness must shift the strongest peak by at least
1 Hz for at least two reinforced panels.

**Frozen comparison.** The [study](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_panel_study.py)
measured a normal point force and collocated velocity at bridge pin three
of nine, with two attached strings and a vented cavity. The grid runs
from 60 to 900 Hz in .25 Hz steps. The reference averages the existing
line-rib mass and stiffness matrices at 24 Gauss–Legendre stations
across the width before solving the frequency response. Repeating with
12 stations changed the complex response by less than 2.4e-14 relative
L2 and selected the same peak. Baseline SHA-256
`4407c3d1b5e286330a0d641d6af902fdff2ac8a9d5982e0bd7bdc7644302e591`.

**Intervention.** [FiniteWidthBridge](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_panel_trial.py)
integrates products of transverse sine modes analytically. The original
centerline approximation misses contributions from modes with a node at
the rib center. For the stiffness control, retain the candidate mass,
damping and ports and substitute the bare stiffness matrix.

| Rib width × height (mm) | Centerline error | Integrated error | Mass-only peak | Reinforced peak |
|---|---:|---:|---:|---:|
| Bare | 2.48e-15 | 2.48e-15 | 74.75 Hz | 74.75 Hz |
| 9 × 7 | .00282 | 1.93e-15 | 72.50 Hz | 74.50 Hz |
| 30 × 14 | .312 | 8.70e-15 | 85.75 Hz | 104 Hz |
| 50 × 18 | 1.219 | 1.28e-14 | 67.75 Hz | 165 Hz |

Verified on this six-mode plate. Errors are dimensionless L2 ratios.
The strongest peak can switch between modes. These shifts do not track
an individual mode. Layouts also vary in station and height, so the rows
do not isolate width alone. Agreement with quadrature establishes the
integral within this model. Validation against a measured soundboard is open.

## L2-W01 — switching component faults

[CORE05](luthier2-fade.md) measures an absolute limit at multiple phases. The original relative rule remains refuted.

**Hypothesis.** A 480-frame transition must reduce the maximum switch-induced
step by 90% in every trial, with monotone weights, exact endpoints, seed
replay and mint parity. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fault_study.py)
froze the existing static family guitar renders. The baseline splices them
at frame 601 because the bank had no live switch. Each isolated open-string
probe uses one fault at severity .8 and all others at zero. Baseline SHA-256
`7ebf8152c8f03a413dfd305c7a243f6d59e7ed6c6f61d81511f89a64959b0feb`.

For endpoint signals A and B, score the peak absolute value of
`(w[t]-w[t-1]) * (B[t]-A[t])` in full-scale units. This isolates the
weight change from the underlying waveform motion. The [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fault_trial.py)
runs both banks from frame zero and uses a 20 ms raised cosine after
pickup filtering. Tests reproduce the measured hashes through actual
candidate playback and verify partition independence.

| Fault | Step reduction, string 1 seed 17 | Step reduction, string 4 seed 41 |
|---|---:|---:|
| Tuning | 64.18% | −1084.12% |
| Loss | 99.29% | 99.31% |
| Exciter | 88.87% | 88.40% |
| Noise | 99.14% | 97.99% |
| Structure | 98.29% | 99.46% |

**Refuted.** Six of ten passed. All replay and endpoint checks passed.
On string 4 the two tuning renders nearly coincided at the splice.
The switch contribution peaked at 3.90e-6 for the splice and 4.61e-5 for
the fade. Noise and structure splice peaks were below 1e-9. Ratios on
such small signals do not establish audibility. A follow-up should
preregister multiple switch phases and an absolute threshold. Keep this
candidate experimental.

## L2-A01 — room selection with spread attacks

**Hypothesis.** For repeated groups of attacks lasting at most 28 ms,
recover the early response selected from one onset per group. Reduce
every nonzero relative error by at least 90%, stay within 1e-10 relative
L2, preserve exact matches, retain directivity and dry hashes, and keep
delay changes within 1e-10 frame. The fastest and slowest groups must
still produce distinct treatments.

**Baseline.** The [study](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_room_study.py)
froze the existing median-onset selector against its own single-onset
controls. Five groups use offsets of [0], [0,6,16] or [0,12,28] ms on
distinct voices. Selection metadata stays separate from a unit impulse.
Compare the first 40 ms of two co-located, oppositely oriented cardioid
responses in an 8 × 12 × 6 m scene. Include source directivity and all
first-order image delays. One image falls beyond the waveform window.
Baseline SHA-256 `20b9f63fee8ef5943a24fd9a28365b4a74476b97058964791b0b636689eb917b`.

**Intervention.** [GroupedRoom](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_room_trial.py)
counts distinct voices within 30 ms of the first attack as one onset.
It starts a new group for a repeated voice. The two spread patterns
gave the same error at each spacing.

| Group spacing | Original early response error | Grouped error |
|---:|---:|---:|
| 100 ms | 0% | 0% |
| 280 ms | 2.28% | 0% |
| 550 ms | 4.96% | 0% |
| 1000 ms | 8.47% | 0% |

Verified in all twelve cases. All delays and directional controls stayed
fixed. A separate recording-session regression checks that changing
capture leaves dry device samples identical and changes stereo output.
This is a robustness check against a specified grouping convention.
It does not infer artistic intent or rank the sound of different rooms.
