# RE07 — Predicting a changing lag on unseen ramps

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[XA21](luthier2-residual.md) measured the missing interaction. [RE09](luthier2-hiss.md) tested the correction on independent attacks and retained the short-edge failure.

## Frozen after XA20 and before validation capture

Retain the [RE05 refutation](luthier2-curvature.md). Use the [XA20](luthier2-lag.md) first persistent crossing on the full hop-phase scan. Both clocks see the same five calibration ramps at 8, 18, 32, 46 and 60 ms for seeds 17 and 29. In each aim, edge and hiss condition, predict 5%, 10% and 20% output times separately. The comparator interpolates median output onset by ramp using shape-preserving piecewise cubic interpolation (PCHIP). The candidate interpolates median pressure onset and median simultaneous output-minus-pressure lag separately with the same method, then adds the two. This allows lag to vary through the attack and with commanded ramp duration. No measured validation pressure, onset or peak may enter a prediction.

Cross seeds 131, 167 and 211 with new 10, 16, 24, 34, 40, 48 and 56 ms ramps. Keep the RE05 48 kHz, 500 Pa geometry, both hiss and aim settings, and the fixed 1310 Hz register prediction. In every group the 10% median absolute error must improve over matched output by more than two samples at each edge, and be at most 2 ms at 6 mm and 1 ms at 10 mm. Signed lead is short minus long onset. Require median absolute lead error ≤2 ms, no additional wrong directions or half-octave misses, and no increase above two samples in pooled 5% and 20% median absolute error. Treat leads within two samples of zero as ties. Preserve all signs and magnitudes. Reject missing attacks and failed prerequisite controls as inconclusive. Stop after one candidate. These gates are on the new meter, so compare models on the new observations only.

## Decision

**Refuted.** [XA20](luthier2-lag.md) passed before capture and the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_lag_curve_study.py) rechecks it before every comparison. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_lag_curve_trial.py) uses separate interpolants for pressure and lag. With two training seeds their medians are arithmetic means, so at the knots their sum equals the output median. Between knots the nonlinear slope selection of PCHIP can produce different results. This tests interpolation on a fixed grid. It does not identify a physical propagation law.

Median absolute errors in ms are shown as matched output → changing lag. Each group contains 21 paired comparisons. Error in lead uses the signed near-minus-far difference before taking absolute error.

| Aim (µm) | Hiss | 6 mm | 10 mm | Signed lead | Group |
|---|---|---:|---:|---:|---|
| 0 | Off | 1.975 → 1.818 | 0.716 → 0.507 | 1.781 → 1.598 | Passed |
| 0 | On | 1.756 → 1.846 | 0.704 → 0.501 | 1.628 → 1.677 | Failed |
| 100 | Off | 1.871 → 1.860 | 0.755 → 0.512 | 1.547 → 1.599 | Failed |
| 100 | On | 1.607 → 1.730 | 0.835 → 0.597 | 1.599 → 1.623 | Failed |

All absolute timing, secondary and lead limits passed, as did all 10 mm improvement gates. At 6 mm with 100 µm aim and hiss off the improvement was only 0.010 ms against the required 0.0417 ms. Both hiss-on groups regressed at 6 mm. There were no ties, sign mistakes, missing attacks or register misses for either clock over 168 attacks. Reused seeds and geometries limit independence. Keep all cases as development data. Next isolate the time-varying direct residual at the short edge and test its effect on a fresh grid before considering adoption.

## Replay

Base `0a35645`. The [XA20 build and fixture description](luthier2-lag.md#reproduction) gives the upstream revision, license, host and units. To regenerate these separate validation observations after building the probe run

```sh
env -i build/luthier2/XA20/probe RE07 >build/luthier2/RE07/observations.json
cmp build/luthier2/RE07/observations.json src/submediant/data/luthier/re07-pajupilli.json
```

Routine replay uses both packaged fixtures and fresh output paths.

```sh
python scripts/instrument_study.py luthier lag-curve-study --output build/luthier2/RE07/before.json
python scripts/instrument_study.py luthier lag-curve-study --baseline build/luthier2/RE07/before.json --output build/luthier2/RE07/after.json
```

* Fixture `756a514311d58a51ab69514b822479419fd98c8eb040cb6d4f1273f9cdf76e65`
* Before `f33d5d15542bed019054a867308a0420095a913dbd6412be9b2604a38b22e7a2`
* After `5271a8bc8af58632a71fb799a45d4d978a814d1048c5eb26ebe5c6f7b2c92d9f`
