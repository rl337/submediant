# STR02 — Finger landing and finite pick release

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for one guitar partial.** Three milliseconds of finger contact removed an extra 64.25–66.20% of the incoming energy at the antinode relative to free decay. The same contact at the node left the energy effectively unchanged. In a separate experiment from rest, allowing the string to move with the pick delayed separation and increased the work delivered to the string.

[Strings trial 2](luthier2-review-strings.md#ranked-experiments) follows [PMS's distinction between touch, pull and release](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L978-L1155) and [Pajupilli's pick compliance](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1096-L1127). All controls, solutions and data are local. No upstream code, recordings or player measurements were imported.

## Landing on a ringing string

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_landing_study.py) froze the [unchanged compiler's](https://github.com/rl337/submediant/blob/3b7a2512771b52bef8c6e315a76e00870a589e01/src/submediant/guitar_candidate.py#L169-L197) free second partial on G01 open string 1 before implementing the [intervention](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_landing_trial.py). It reconstructs the physical coordinate behind the native velocity observation. The [parity test](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_landing.py) reapplies the pluck shape and pickup aperture and checks the four incoming velocities against the native formula.

* Start with 0.1 mm displacement, zero speed, modal mass 2.2032 g, damped frequency 164.852818 Hz and loss rate 2.830071/s. Stiffness equals modal mass times the sum of squared damped angular frequency and squared loss rate.
* At each age apply 0.8 N s/m at 25% or 50% of the speaking length from the saddle for 72 frames at 24 kHz. Freeze an exact damped oscillator solution with added modal resistance equal to the point resistance times the squared mode shape.
* Predict less final energy error than free decay for all antinode landings. Require at most 1% error against each target, node change within 1e−8 of incoming energy relative to free decay and no substep rise above 1e−12 of incoming energy. The candidate projects local velocity to force and force back to the mode, advancing with fourth-order Runge–Kutta at 96 kHz.

| Landing age (frames) | Incoming (µJ) | Free final (µJ) | Antinode final (µJ) | Change from free (µJ) |
|---:|---:|---:|---:|---:|
| 0 | 11.8190 | 11.6178 | 3.7933 | −7.8245 |
| 18 | 11.8011 | 11.6023 | 3.8930 | −7.7094 |
| 36 | 11.7203 | 11.5251 | 3.9951 | −7.5300 |
| 54 | 11.6377 | 11.4419 | 3.8675 | −7.5745 |

Across all eight cases the largest relative energy error was 6.24e−10 or less. Node deviation stayed below 5.1e−12 of incoming energy. No step gained energy. Injecting a uniform damper failed all four node checks.

## Pull from rest

This second comparison tests absolute agreement. At the antinode drive a 300 N/m spring to 0.25 mm extension. First prescribe extension as speed times time. Then subtract modal displacement to let the string affect separation. Stop the force at the first threshold crossing. Work integrates force times **string** velocity, excluding any energy still in the spring.

Freeze DOP853 solutions using maximum steps of 1/192000 and 1/384000 second. Require relative changes below 1e−7 for time and work. The largest was 1.11e−12 or less. Require both candidate observables within 1% of the finer solution in every case. The 96 kHz solver bisects the final step. Its worst relative error was below 1.12e−9.

| Speed (m/s) | Prescribed release (µs) | Coupled release (µs) | Prescribed work (nJ) | Coupled work (nJ) |
|---:|---:|---:|---:|---:|
| 0.35 | 714.29 | 722.57 | 157.77 | 163.19 |
| 0.65 | 384.62 | 385.91 | 46.77 | 47.24 |

These two isolated checks leave a continuous landing-to-release gesture, multi-mode contact, body unloading, pick noise and human validation open. Playback is unchanged.

## Replay

Use an empty destination. The paired command rechecks the complete baseline before running the contact candidate.

```sh
python scripts/instrument_study.py luthier landing-study --output build/luthier2/STR02/before.json
python scripts/instrument_study.py luthier landing-study --baseline build/luthier2/STR02/before.json --output build/luthier2/STR02/after.json
```

| Report | SHA-256 |
|---|---|
| Baseline | `33079eee71096a1212b3de9dec25c0aa20a11878d73bd1f8f8d6b343a2868e23` |
| Paired | `b148f1bbe89b496cae88bac792e9991fbc9f2244501387597e72e0ffdf36c588` |
