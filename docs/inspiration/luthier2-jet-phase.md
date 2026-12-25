# RE18 and RE19 — Does the measured jet mode improve onset forecasts?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen after XA24 verification, before new observations

Follow the [RE14 and RE15](luthier2-jet-forecast.md) dry 6 mm protocol on base f83f0a8 with the [XA24 meter](luthier2-flute-boundary.md). Keep the 500 Pa ceiling, 48 kHz sample rate, 300 ms support, open fingering, aims of 0 and 100 µm, 5%, 10% and 20% persistent RMS crossings and the same historical training sets and clocks. The predictor sees only ramp, aim-specific calibration and the first 288 internal jet samples. Freeze coefficients separately per study and aim with one fit on historical attacks only. Validate every prefix against independent direct integration within 1e−10 m/s. Require positive margin to all pressure, dry and hiss-on crossing brackets. Rotate one seed per ramp and aim and require the swapped component error to exceed 1e−6 m/s. Stop on invalid evidence.

**RE18** revisits RE14. Predict that log amplitude of the 1310 Hz component corrects seed-specific residuals of RE12 better than log RMS. Use the same within-ramp least squares and log ramp trend, replacing only the feature with log hypot(cosine, sine). Train on RE07, RE09 and XA22. Test seeds 1301–1364 at 18.25, 26.25, 34.25, 42.25 and 50.25 ms.

**RE19** revisits RE15. Predict that signed 1310 Hz cosine and sine coefficients divided by prefix RMS improve the XA22 dry forecast. Keep the same within-ramp centering, training-only mean, ridge penalty 1 and training grids XA20, RE07 and RE09. Test seeds 1401–1464 at 16.75, 24.75, 32.75, 40.75, 48.75 and 56.75 ms. Also score pooled results with XA22, RE12, RE13, RE14 and RE15. Exclude RE18.

Retain every RE14 gate for RE18 and every RE15 gate for RE19. At each aim and in each required pool the primary (10%) median absolute error must be within 2 ms, beat output interpolation by more than two frames and beat RE07. Combined secondary median error must stay within two frames of output. Require improvement over unchanged and shuffled at 10% (above two frames for RE18). RE18 also keeps the two-frame gain and secondary guard against equally centered output, and the secondary guard against unchanged. Additionally require strictly lower primary median than the respective original jet forecast (RE14 or RE15). RE11 requires RE19 success in every group. No fitted changes after capture.

## Paired evidence

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L706-L736) supplies the simulated jet under Apache-2.0. The [host](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_phase.cc) uses the same XA24 velocity observer and RE14/RE15 crossing procedure. The [fixture](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/re18-re19-pajupilli.json) preserves the scalar sums and wet direct target per attack. Only fresh attacks append pressure, dry and wet crossing brackets. Each capture was repeated in a fresh process. No microphone or player data were collected.

The [baseline](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_phase_study.py) recovers all 2,122 historical jet signatures exactly. It uses the original targets and replays the original fits. Among all 3,530 pairs the worst quadrature error was below 1.48e−17 m/s, the smallest switched-seed error exceeded 4.86e−5 m/s and the minimum cutoff margin was 76 frames. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_phase_trial.py) changes only the jet features. No observation after frame 287 enters its prediction. No seed index is a regressor.

Median absolute errors below are in ms. Each aim has 320 fresh RE18 rows and 384 fresh RE19 rows. The RE19 pool has 1,390 rows per aim including the 384 new attacks. The two fresh experiments each use 64 independent seed identities repeated over several ramp settings and both aims. Secondary combines the 5% and 20% crossings. The incumbent is the corresponding RE14 or RE15 forecast. The matched output column uses RE12 centering for RE18 only.

| Study | Aim µm | Pool | Level | Output | Matched output | RE07 | Unchanged | Incumbent | Shuffled | Trial |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| RE18 | 0 | fresh | 10% | 1.69042 | 1.51446 | 1.69525 | 1.48599 | 1.47538 | 1.37193 | 1.41881 |
| RE18 | 0 | fresh | Secondary | 1.76205 | 1.72648 | 1.79497 | 1.54887 | — | 1.61969 | 1.57829 |
| RE18 | 100 | fresh | 10% | 1.63613 | 1.43903 | 1.63759 | 1.50327 | 1.47251 | 1.42171 | 1.44724 |
| RE18 | 100 | fresh | Secondary | 1.75983 | 1.71607 | 1.83916 | 1.55706 | — | 1.66606 | 1.55010 |
| RE19 | 0 | fresh | 10% | 1.62128 | 1.62128 | 1.61132 | 1.86316 | 1.92281 | 1.89268 | 1.87366 |
| RE19 | 0 | fresh | Secondary | 1.73345 | 1.73345 | 1.73168 | 1.51458 | — | 1.54725 | 1.53500 |
| RE19 | 0 | pooled | 10% | 1.57881 | 1.57881 | 1.61910 | 1.70389 | 1.79142 | 1.75789 | 1.75726 |
| RE19 | 0 | pooled | Secondary | 1.65313 | 1.65313 | 1.67342 | 1.48320 | — | 1.51392 | 1.48916 |
| RE19 | 100 | fresh | 10% | 1.52510 | 1.52510 | 1.58197 | 1.78895 | 1.87355 | 1.84455 | 1.79640 |
| RE19 | 100 | fresh | Secondary | 1.59507 | 1.59507 | 1.64739 | 1.60042 | — | 1.59470 | 1.60610 |
| RE19 | 100 | pooled | 10% | 1.51018 | 1.51018 | 1.56882 | 1.64372 | 1.77339 | 1.70976 | 1.72939 |
| RE19 | 100 | pooled | Secondary | 1.58285 | 1.58285 | 1.63158 | 1.56441 | — | 1.58394 | 1.57567 |

## RE18 refuted

Log modal amplitude reduced the primary median versus RE14 and RE12 at both aims. The swapped-seed result was better still at both aims. At 100 µm the candidate also lost to equally centered output. The apparent improvement can reflect ramp structure or a distributional shift. The paired seed evidence fails. Secondary guards passed.

## RE19 refuted

Phase-sensitive input beat RE15 in all four primary comparisons but lost to output interpolation, RE07 and unchanged XA22 every time. The pooled 100 µm comparison also lost to shuffled excitation. All secondary guards passed. Every primary median remained below 2 ms. The stricter comparative gates prevent RE11.

A fixed component in internal jet noise need not equal the resonant motion returned by the air column. Before another forecast, test simultaneous prefix-only measurements of returned pressure and jet motion against silence, open-return and feedback-disabled controls. Require independent growth and phase checks without consulting a subsequent threshold. Keep shuffled-seed and ramp-only controls in the growth retest and fresh and pooled comparisons in the relative-phase retest.

## Replay

Run from the repository root with new output files. The packaged scalar observations suffice.

```sh
python scripts/instrument_study.py luthier jet-phase-study --help
python scripts/instrument_study.py luthier jet-phase-study --output build/luthier2/RE18/before.json
python scripts/instrument_study.py luthier jet-phase-study --baseline build/luthier2/RE18/before.json --output build/luthier2/RE18/after.json
```

Optional fresh capture with Linux g++ 14.2 requires the pinned checkout and the [XA24 source preparation](luthier2-flute-boundary.md#replay) before the phase script. Use new capture directories.

```sh
PJ=build/luthier2/REF15/pajupilli bash scripts/luthier2_jet_quadrature.sh
bash scripts/luthier2_jet_phase.sh
cmp build/luthier2/RE18/phase/observations.json src/submediant/data/luthier/re18-re19-pajupilli.json
```

Linux SHA-256

* Observations `d30e1bfadd0c0fe2b4f875553531cc83975daae3b7466962ca205a08a0e441c9`
* Baseline `e2f4602cdecea2bfa94e3fbfcacaf068ce00c342120004d7acf42486dbf3f473`
* Paired and repeat `1cf8d841c7f66fce9f4892cfb28a1a0ecccfccf18ab88ff9d88d301d34735ca6`
