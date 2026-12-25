# MOVE09 — Kick recovery and post-impact restraint

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for prescribed trajectories.** At the same first speed, a 16 ms hold delayed the second contact and increased the head energy still present at 24 ms. A faster recovery shortened the interval independently. Heel names label the synthetic footboard schedules below. Human technique and acoustic realism remain uncalibrated.

[Pajupilli kick](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/kick.h) suggested separating buried and rebounding beaters. All fixtures, equations and samples here are local. The [Rock kit](luthier2-review-struck.md) supplies prepared hits without pedal trajectories. A fixed heel-down release supplies the numerical comparator. The kit has no playback changes.

## Frozen controls

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_kick_study.py) on base `58ee04c` crosses two recovery durations with two holds. Use a 3:1 tip-to-footboard displacement ratio. From the first impact at 2 m/s the tip advances to +2 mm with constant deceleration over 2 ms. Hold for 0 or 16 ms. Recover to −24 mm on a cubic smoothstep in 26 ms for heel-up or 40 ms for heel-down, with zero speed at both endpoints. Begin the next forward stroke from rest with constant acceleration to reach the undeflected head in 24 ms. Measure actual contact against the moving head. Prescribing the board omits pedal inertia and reaction on the foot.

The initially still head has a 60 g mode at 65 Hz with amplitude decay rate 6 per second. Apply 2000 N/m times positive penetration. There is no tensile force on separation. The adaptive DOP853 reference resolves separation and recontact by zero crossings with relative tolerance 1e−10, absolute tolerance 1e−12 and steps bounded by 1/12000 second. Reject unexpected extra contacts. Freeze one released heel-down result against all four targets before introducing the [fixed-rate candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_kick_trial.py).

At 24 and 48 kHz, evaluate unilateral force at each RK4 stage and report the first sampled separation, board return and second contact. Each must fall within two frames of its target. Preserve first speed within 1e−10 m/s. At 24 ms require head velocity within 0.0001 m/s and total head kinetic plus elastic energy within 1 µJ. Require smaller summed absolute latency error, earlier return and second strike for both heel-up pairs, longer contact and latency and greater residual energy for both buried pairs.

## Results

| Heel | Hold (ms) | Reference contact (ms) | Board return (ms) | Second contact (ms) | Head velocity at 24 ms (m/s) | Energy (mJ) |
|---|---:|---:|---:|---:|---:|---:|
| Down | 0 | 7.769 | 42 | 66.106 | −0.1283 | 1.309 |
| Down | 16 | 24.195 | 58 | 82.175 | −0.1808 | 1.624 |
| Up | 0 | 5.816 | 28 | 52.186 | −0.1436 | 1.021 |
| Up | 16 | 21.702 | 44 | 68.206 | −0.2134 | 1.657 |

Summed latency error fell from 32.089 ms to 0.0772 ms at 24 kHz and 0.0355 ms at 48 kHz. Maximum velocity error was below 5.2e−7 m/s and energy error below 2.2e−9 J. [Injecting a release-only solver](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_kick.py) preserved heel ordering and refuted the hold gate. The energy snapshot includes one still-loaded case. It cannot establish free decay or a general benefit of burial. XK19 still needs the second head, air coupling, vent and pillow controls.

## Replay

Run in a fresh directory for each pair. These digests identify the original Linux evidence.

```sh
python scripts/instrument_study.py luthier kick-study --output build/luthier2/MOVE09/before.json
python scripts/instrument_study.py luthier kick-study --baseline build/luthier2/MOVE09/before.json --output build/luthier2/MOVE09/after.json
```

* Baseline `c17b2aa4720aa56b80c847651e483016c29a42f3963bb279bda1051e4518fde9`
* Paired `04bf18201f8734f0c30043c9304fd58368b305f9987213792a1105a7a25e49b5`
