# RE14 and RE15 — Can a six-millisecond jet prefix predict onset?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen protocols on 97972f5

[XA23](luthier2-turbulence.md) enabled a fixed 288-frame observation. Use the same Pajupilli 6 mm flute and both aims, 500 Pa, 48 kHz, 300 ms, three persistent windows and the full phase scan for 5%, 10% and 20% RMS. Stop the predictor input after frame 287. The reference run with direct hiss enabled must reproduce the velocity signature to 1e−10 m/s. Rotate the dry prefixes by one seed within each ramp and aim for the shuffled control, requiring a mismatch above 1e−6 m/s in at least one component per row. Require a strictly positive margin between frame 288 and the left side of every first crossing bracket, including pressure and wet. Treat any failure as incompatible evidence, never drop a row. Keep both retests independent. No new observations influence training or design. One fit per declared group and no tuning.

**RE14.** Revisit [RE12](luthier2-dry-onset.md#re12-frozen-follow-up) on seeds 1101–1164 and ramps 18.5, 26.5, 34.5, 42.5 and 50.5 ms. Hypothesis — variation in the strength of the initial disturbance predicts dry timing error after seed-balanced centering. Starting with unchanged RE12 predictions, add a correction per level from log RMS velocity over the six bins. Fit slopes by least squares within historical ramps, subtracting per-ramp means from both log RMS and timing residuals. At prediction time center log RMS with a training-only affine fit against log ramp duration. Train on RE07, RE09 and XA22 as in RE12. At each aim keep every RE12 gate against output, equally centered output and RE07. Additionally require a primary median absolute error reduction above two frames over both unchanged RE12 and shuffled predictions, and no regression above two frames on pooled secondary error relative to RE12.

**RE15.** Revisit [RE13](luthier2-dry-onset.md#re13-frozen-replication) on seeds 1201–1264 and ramps 16.5, 24.5, 32.5, 40.5, 48.5 and 56.5 ms. Hypothesis — early signed jet motion adds seed-specific information to the affine dry forecast. Use the six signed millisecond means divided by the six-millisecond RMS. Fit a linear ridge correction per level to the XA22 affine prediction using only XA20, RE07 and RE09. Subtract the training mean of each input and of each residual within ramp before fitting. Penalize the sum of squared slopes by 1 in the unaveraged sum of squared errors. At prediction center the six inputs using column means over training rows. Do not add an intercept. Keep the original RE13 gates on both fresh and pooled rows (fresh plus XA22, RE12 and RE13). Additionally require primary median absolute error lower than both unchanged XA22 and shuffled forecasts in each sample at each aim. Qualify for RE11 only if all gates pass.

For both trials the primary median absolute error at 10% must improve over matched output by more than two frames, stay within 2 ms, beat RE07, and keep pooled secondary median absolute error within two frames of matched output. Apply both the primary gain and secondary guard to the extra equally centered comparator in RE14. All seed numbers serve pairing and exclusion only. Predictors receive neither target crossings nor pressure, wet observations or validation errors.

## Capture and baseline

Credit to the [Pajupilli flute](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L719-L736) under Apache-2.0. The [probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_forecast.cc) captures internal velocity from the same temporary observation point as XA23. It retains only the first 288 callback values during the full 300 ms trace. [Submediant's onset meter](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_lag_reference.cc) then checks the three channels separately. The [packaged scalar fixture](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/re14-re15-pajupilli.json) gives aim in µm, seed, ramp duration in ms, six XA23 bins and XA20 phase brackets in pressure, dry and hiss order. A bin holds dry velocity sum, sum of squares, wet mean and wet RMS. Velocity units are m/s. A second full capture was byte-identical. All 1,408 pairs had identical internal pressures with direct hiss off and on. The smallest fresh margin before a crossing bracket was 198 frames.

The [baseline](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_forecast_study.py) requires the XA23 comparisons and fresh controls to pass. It stores unchanged dry predictions in frames alongside the measured targets and paired and shuffled prefixes. All validation seeds, ramps and pooled exclusions are checked before publication. A paired report measures changes against the same archived rows and never replaces the old forecasts.

## Replay

The normal command uses the packaged data. Use a fresh report directory.

```sh
python scripts/instrument_study.py luthier jet-forecast-study --help
python scripts/instrument_study.py luthier jet-forecast-study --output build/luthier2/RE14/before.json
python scripts/instrument_study.py luthier jet-forecast-study --baseline build/luthier2/RE14/before.json --output build/luthier2/RE14/after.json
```

Optional recapture from a clean pinned checkout on Linux with GCC 14.2 and an empty capture directory

```sh
PJ=/path/to/pajupilli bash scripts/luthier2_jet_forecast.sh
cmp build/luthier2/RE14/observations.json src/submediant/data/luthier/re14-re15-pajupilli.json
```

Linux SHA-256

* Observations `d3b8a8063a398fde0d3a7ff08c66f5032235da9f4eb0416312706b7b3a55ca50`
* Baseline `3e2de2d9dbd9de64e484b8a9d56795c787e6eeb5ce07f03e6849e50b4c263533`
* Paired `c3f342fc7cca5dd0ffe4cdd5f8e8b6b34bd0de7e76254878692270a3fda802a2`

## RE14 refuted

The [injected solver](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_forecast_trial.py) fit 99 development attacks per aim. Each primary cell is the median absolute error in ms for 320 independent validation rows per aim. Secondary cells pool the 640 absolute errors at 5% and 20%. The matched column adds the historical seed-balanced offset to output PCHIP. The unchanged column is RE12.

| Aim µm | Level | Output | Matched | RE07 | Unchanged | Shuffled | Candidate |
|---|---|---|---|---|---|---|---|
| 0 | 10% | 1.5989 | 1.5923 | 1.6528 | 1.3071 | 1.2760 | 1.3017 |
| 100 | 10% | 1.5709 | 1.6106 | 1.5630 | 1.3213 | 1.2851 | 1.3135 |
| 0 | Secondary | 1.6392 | 1.5827 | 1.6681 | 1.5008 | 1.4537 | 1.5105 |
| 100 | Secondary | 1.6210 | 1.5177 | 1.6646 | 1.5172 | 1.4487 | 1.5709 |

The candidate improved over unchanged by about 0.26 and 0.37 frames at the two aims, below two frames. Swapping in another seed's prefix did better at both aims. Secondary error exceeded the allowed regression against both matched and unchanged at 100 µm. The original RE12 failure remains. This sample does not establish a seed-specific timing benefit from total jet strength.

## RE15 refuted

A separate fit used 55 development attacks per aim. The pooled rows combine 384 fresh attacks and 302 earlier held-out attacks per aim. None of those earlier attacks entered this fit. The unchanged column is the XA22 fit without jet information.

| Sample | Aim µm | Level | Output | RE07 | Unchanged | Shuffled | Candidate |
|---|---|---|---|---|---|---|---|
| Fresh | 0 | 10% | 1.6999 | 1.7283 | 1.6873 | 1.7884 | 1.8354 |
| Fresh | 100 | 10% | 1.5621 | 1.6805 | 1.6117 | 1.7242 | 1.8330 |
| Pool | 0 | 10% | 1.5433 | 1.6130 | 1.5985 | 1.7331 | 1.7231 |
| Pool | 100 | 10% | 1.4750 | 1.5657 | 1.5712 | 1.7026 | 1.7239 |
| Fresh | 0 | Secondary | 1.6584 | 1.6803 | 1.4437 | 1.5066 | 1.4531 |
| Fresh | 100 | Secondary | 1.5944 | 1.6512 | 1.5331 | 1.6206 | 1.5514 |
| Pool | 0 | Secondary | 1.6154 | 1.6577 | 1.4370 | 1.5021 | 1.4448 |
| Pool | 100 | Secondary | 1.5508 | 1.6221 | 1.5216 | 1.5672 | 1.5292 |

Every primary median was under the 2 ms ceiling. Every combination lost to output PCHIP, RE07 and unchanged. Only the pooled zero-aim result beat the shuffled input. Secondary regressions stayed within limit. These are repeated ramps per excitation. The number of independent seeds is 64 per fresh experiment. No confidence claim is inferred from the row count.

**RE11 remains blocked.** A 1 ms bin averages over more than a cycle at 1310 Hz. XA24 should test whether prefix projections onto sine and cosine preserve mode-specific information against direct integration and phase controls. Revisit RE14 using modal magnitude in RE18. Revisit RE15 with phase-sensitive prediction in RE19. Freeze new seeds and ramps before validation and preserve fresh and pooled gates. These are future tests. Neither the prefix's excitation role nor the new models' accuracy is established here.
