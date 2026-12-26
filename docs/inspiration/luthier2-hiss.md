# RE09 — Does the measured direct residual transfer to new attacks?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[XA22, RE12 and RE13](luthier2-dry-onset.md) tested dry timing across 604 attacks. The predictor failed the independent and pooled checks. RE11 awaits a qualified dry forecast.

## Frozen after XA21, before fresh capture

Retain the [RE07 failure](luthier2-lag-curve.md). Reuse its XA20 calibration, matched output PCHIP comparator, changing-lag clock and every gate. Require the [XA21 diagnostic](luthier2-residual.md) to pass before prediction. Use fresh seeds 251, 307 and 379 crossed with 12, 20, 26, 30, 36, 44, 52 and 58 ms ramps, 6 and 10 mm edges, 0 and 100 µm aim and paired 0 and 4 edge hiss. Preserve the 500 Pa, 48 kHz protocol and full phase scan at 5%, 10% and 20% RMS.

Change only the 6 mm hiss-on forecast. Start from the RE07 dry prediction, interpolate the separate-power minus dry and wet minus separate-power timing differences independently, then add both to dry. Use PCHIP across the five training ramps on the median of seeds 17 and 29 at each level. Retain the first addition alone as a control. Use no new attack observation to make a prediction. Leave dry and 10 mm predictions untouched.

At each aim and hiss, require primary median absolute error improvement over matched output above two samples independently for each edge and absolute limits 2 ms at 6 mm and 1 ms at 10 mm. Require no increase above two frames in pooled secondary median error per edge. Require median absolute signed lead error ≤2 ms, no added sign mistakes outside two-frame ties or half-octave misses, holding the shared 1310 Hz forecast. Additionally require lower primary median absolute error than unchanged RE07 on the affected edge at both aims. Stop after one candidate. Missing evidence invalidates the comparison.

## Refuted on 96 fresh pairs

The [baseline](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_hiss_study.py) saves 192 attack measurements and unchanged forecasts. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_hiss_trial.py) uses only training shifts and predicted dry timing. All numbers below are median absolute errors in ms over 24 ramp and seed combinations per row. Each arrow compares matched output interpolation with the candidate. Secondary errors pool both secondary levels.

| Aim µm | Hiss | Primary 6 mm | Primary 10 mm | Secondary 6 mm | Secondary 10 mm | Signed lead |
|---|---|---|---|---|---|---|
| 0 | off | 1.298 → 1.401 | 0.520 → 0.431 | 1.490 → 1.542 | 0.586 → 0.585 | 1.585 → 1.686 |
| 0 | on | 1.136 → 1.329 | 0.490 → 0.436 | 1.111 → 1.302 | 0.504 → 0.511 | 1.410 → 1.411 |
| 100 | off | 1.064 → 1.342 | 0.468 → 0.429 | 1.272 → 1.418 | 0.591 → 0.605 | 1.405 → 1.475 |
| 100 | on | 1.128 → 1.450 | 0.554 → 0.512 | 1.236 → 1.397 | 0.595 → 0.609 | 1.478 → 1.457 |

Replay note — For the 100 µm dry row, the archived solver gives
1.2714943226 ms for the 6 mm secondary comparator. The executable check
uses 1.271 ms to the nearest microsecond. The original table above retains
1.272 ms. Either value gives the same decision.

For 6 mm with hiss, RE07 → direct alone → both terms gave 1.387 → 1.453 → 1.329 ms at zero aim and 1.345 → 1.514 → 1.450 ms at 100 µm. The signed term helped relative to direct alone at both aims. Only zero aim improved over RE07. Every short-edge group lost to matched output and exceeded the permitted secondary regression. At 10 mm the dry 100 µm improvement fell below two frames. All absolute limits held with zero ties, sign errors or register misses.

The unchanged short dry forecast already loses at both aims. XA22 should separate pressure and lag errors by ramp and seed, using observed pressure only as a diagnostic control. Require a dry predictor that beats matched output on independent attacks before retrying RE09. Keep these held-out rows out of the next validation set.

## Replay

Use [XA21's pinned Pajupilli build and recapture instructions](luthier2-residual.md#replay). RE09 stores XA20 channel brackets plus late peak frequencies for both outputs. The installed package reproduced the paired report byte for byte on Linux.

```sh
python scripts/instrument_study.py luthier hiss-study --output build/luthier2/RE09/before.json
python scripts/instrument_study.py luthier hiss-study --baseline build/luthier2/RE09/before.json --output build/luthier2/RE09/after.json
```

Linux SHA-256

* Observations `86210e50f6cdc2431876ce93f5967e58170a4f74a4f108a49b94ce793b07cd4f`
* Baseline `a452c04e1d50a2952bb6e5183f2ba51589b66e4097bcec8a3a83bd5608197954`
* Paired `68a417638cdcd01212045971e494dd4b2b6daa7d1553de920de5c5651c14533f`
