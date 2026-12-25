# MOVE16 and XS05 — Finger actions and geometric stretching

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Both verified on local synthetic fixtures.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_legato_study.py) freezes matched Cedar trajectories, static G01 frequencies, independent targets and acceptance rules. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_legato_trial.py) adds a post-transition string solver and an initial frequency estimate. Cedar playback is unchanged.

## MOVE16 — What can change at the same pitch endpoints?

The hypothesis predicts that distinguishing finger actions will reduce errors in fret events and energy relative to a linked-slide proxy, and that moving a mute will alter remaining energy. Use [P30](luthier2-slide.md) and its [GuitarPhys](luthier2-sources.md#guitarphys) crossing method on string 1 from MIDI 45 to 50 and back. Compare slide and bend in each direction, a hammer-on going up and a pull-off going down. The baseline uses Cedar's slide trajectory for both missing finger actions. Its energy control holds 100 µJ constant without additional work or loss. This is an assumed control, separate from the native trajectory measurement.

Start four G01 modes at the final nominal fret with all 100 µJ in positive fundamental velocity. Prepositioned fingers land or lift without travelling along the string. A hammer adds a 60 µN·s impulse at 40% of speaking length. A pull adds a triangular displacement peaking there at 0.15 mm. No action adds a pick. Run each case free, then with 0.08 N·s/m point drag at one eighth and one quarter of speaking length. The reference uses STR01 triangle quadrature and a matrix exponential. The trial uses closed-form triangle coefficients and fourth-order Runge–Kutta over 480 frames at 24 kHz. Each damper acts on the sum of local modal velocities.

| Remaining energy after 20 ms (µJ) | Free | 1/8 | 1/4 |
|---|---:|---:|---:|
| Slide or bend up | 100.000 | 83.077 | 53.067 |
| Hammer-on | 126.589 | 103.880 | 67.696 |
| Slide or bend down | 100.000 | 86.574 | 61.164 |
| Pull-off | 106.869 | 92.456 | 66.517 |

Require exact crossing frames and actions, travel within 1e-10 m, launch and remaining energy within 1 nJ, and smaller summed event and energy errors. Both mutes must reduce energy and differ by over 0.1 µJ. All 18 rows passed. Only slides moved 121.774 mm and crossed at frames 75, 225, 375, 525 and 675. Event mismatches fell from 18 to zero. Summing the larger energy error per row gave a reduction of 365.614 µJ with a maximum final error below 0.130 nJ. Removing damping through injection refuted MOVE16 alone.

Matching final modes deliberately gives slides and bends identical energy. Contact labels are prescribed. Motion during the transition, actual bend tension, pickup response, handling and natural decay need separate measurements before drawing performance conclusions.

## XS05 — Does doubling displacement quadruple pitch excursion?

Following [Pajupilli](luthier2-sources.md#pajupilli), estimate additional tension from geometric extension. The fixed-tension G01 baseline predicts zero shift. Numerically integrate arc length for a sinusoid of amplitude A over length L and multiply fractional extension by Young's modulus and core area. The trial substitutes leading strain `(πA/L)²/4` and retains bending stiffness in the fundamental frequency calculation.

| Fret | Static Hz | Trial cents at 0.1 mm | Trial cents at 0.2 mm | Ratio |
|---|---:|---:|---:|---:|
| 5 | 110.00679 | 0.042283 | 0.169120 | 3.99971 |
| 10 | 146.85760 | 0.075322 | 0.301248 | 3.99948 |

Require positive shifts within 1e-5 cent of quadrature, smaller summed absolute error and both ratios within 0.01 of four. Maximum error was 1.69e-7 cent. Injecting fixed tension refuted XS05 alone. These are instantaneous modal frequency estimates. A time-varying decay trace and perceptual pitch remain open.

## Replay

Base `494185c`. Only ideas were borrowed. No external recordings, source code or fitted coefficients entered these synthetic controls. Use fresh output paths.

```sh
python scripts/instrument_study.py luthier legato-study --output build/luthier2/MOVE16/before.json
python scripts/instrument_study.py luthier legato-study --baseline build/luthier2/MOVE16/before.json --output build/luthier2/MOVE16/after.json
```

The baseline was frozen before implementing the solver. Linux CLI replay reproduced both reports byte for byte.

| Report | SHA-256 |
|---|---|
| Before | `738ea8b3d55ab7881d0216403dccd6d9d4dd64b932661d819268f2beaeda9dcc` |
| After | `83ae1dac8a894103bbd54a39c923587ffb0eac9808199a04a7636f434507aa13` |
