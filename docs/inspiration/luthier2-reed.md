# AIR03 — Does progressive reed closure preserve the upper spectrum?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[Batch six retest](luthier2-reed-resolution.md) — RE02 met a separately frozen accuracy bound on new pressure and leakage cases. The original refutation stands.

## Prediction frozen before comparison

Against a distributed contact reference, progressively engaging the lay should reduce mean absolute error by more than 0.25 dB for the combined power in harmonics 6–10 relative to the fundamental. Compare with a single contact spring at the mean engagement position. Hold out normalized mouth pressures 0.55, 0.65, 0.75 and 0.85 on both sweep directions. No additional silent or squealing responses at any active reference plateau and no increase in absolute error of onset or extinction pressure are allowed. Missing a held-out spectrum that the target sustains refutes the prediction. Retain all failures. Require at least two sustained held-out pressures on each leg. Reference refinement must preserve activity and register labels everywhere and alter scored ratios by at most 0.25 dB. Otherwise the comparison is inconclusive.

Use a single bore resonance with Q 22, dimensionless reed flow gain 0.4 and bidirectional Bernoulli flow regularized near zero by 0.01. Scale pressure by the pressure to close a free reed (3 kPa), displacement by the resting opening and time by the inverse angular frequency of the bore. Start from rest and retain state across 40-period plateaus from 0.15 to 1.05 in 0.10 steps and back to 0.15. Count 1.05 on the up leg only. Observe the final 12 periods. Declare silence below 0.01 RMS pressure and flag a squeal if the strongest component exceeds 1.5 times the bore frequency. Onset is the first active up step. Extinction is the first silent step after activity on descent. Pressure resolution is 300 Pa.

The target distributes a total contact stiffness equal to the free reed stiffness over 128 equal springs with evenly spaced engagement depths in 0.70–1.00, at cell midpoints. Repeat with 256 springs. Solve the pressure feedback with adaptive LSODA at two tolerances and sample 128 points per period. Both tested laws use the same fourth-order Runge–Kutta bore at 128 steps per period. Only contact changes.

## Measurement and implementation

[Pajupilli's reed experiment](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/reed.cc#L469-L607) motivates checking stability alongside the spectrum. This study uses local equations and simulated measurements throughout. No external code, samples or data were imported. Submediant had no native reed instrument at `2298a7a`. The comparison is between two analytical controls and makes no claim of improved playback.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reed_study.py) advances bore pressure p and its integral q. With normalized pressure drop d equal to mouth pressure minus p and closure x, the feedback equations are

```
q' = p
p' = 0.4 max(0, 1 − x) d / (d² + 0.0001)^(1/4) − q − p / 22
```

At each pressure drop the reference counts the engaged springs by looking up the total load at each contact boundary, then solves the local linear balance. The two LSODA runs use absolute and relative tolerances 1e−8 and 1e−10 respectively. The control uses d = x + max(0, x − 0.85). Both this linear contact and the distributed reference close the slit fully at d = 1.15.

The meter finds the strongest peak with a Hann window and 32-fold zero padding. Sum squared magnitudes at six through ten times the peak bin and divide by squared magnitude at the peak. Express as 10 log10 with a ratio floor of 1e−16. Count misses across all 19 plateaus wherever the reference is active. [Tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_reed.py) include a known power ratio, a squeal, silence and an injected permanently closed slit.

After freezing the comparator, the [intervention](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reed_trial.py) integrates uniform engagement over the continuous lay. Between x = 0.70 and 1 the balance is d = x + (x − 0.70)² / 0.60. Above full engagement every spring acts, giving the same total load as the control. The reference and intervention share this physical hypothesis, with independent finite and continuous solutions.

## Outcome

**Direction supported. Predicted magnitude refuted.** The progressive law lowered error in all eight scored cases. Mean absolute error fell from 0.098804 to 0.000319 dB. Even a perfect candidate could not have cleared the frozen 0.25 dB improvement gate given the observed baseline. Only the 1950 Pa cases exceeded 0.25 dB individually. Retain the point contact as a control in follow-ups.

| Mouth pressure (Pa) | Error reduction on ascent (dB) | Error reduction on descent (dB) |
|---|---|---|
| 1650 | 0.01981 | 0.01844 |
| 1950 | 0.27011 | 0.27444 |
| 2250 | 0.07946 | 0.09180 |
| 2550 | 0.01590 | 0.01792 |

Refinement changed no labels and moved a scored ratio by at most 0.000053 dB. Both contact laws reproduced 13 active and six silent plateaus, with zero squeals. Both detected onset at 1350 Pa and extinction at 1050 Pa. These are discrete sweep observations. A single resonance and quasi-static reed cannot establish register stability for a fingered bore or capture inertial reed squeal. Staple loss and pressure wander remain separate questions.

## Replay

Run from the repository root with fresh output paths. The recorded environment used NumPy 2.5.5 and SciPy 1.18.1. Exact replay checks include the numerical reference.

```sh
python scripts/instrument_study.py luthier reed-study --output build/luthier2/AIR03/before.json
python scripts/instrument_study.py luthier reed-study --baseline build/luthier2/AIR03/before.json --output build/luthier2/AIR03/after.json
```

| Report | SHA-256 |
|---|---|
| Before | `62a563c634ccee3648d8e2d77f70378f03bb5f1f7736030640253bc17439029c` |
| Paired | `209ccb357eced7e691e0753ff6baea7a6b4a7074411b661e77e3ec5d4767e511` |
