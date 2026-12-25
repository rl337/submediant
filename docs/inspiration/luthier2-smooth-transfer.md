# RE21 and RE22 — Smooth observation transfer

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen before new controls

[REF20](luthier2-reference-controls.md) qualified a stationary estimator on synthetic spectra. Predict that applying it to each frozen R01 correction transfers to every fresh control. Keep the [REF14 protocol](luthier2-holdouts.md) including its 15% relative reduction in normalized shape error against dry per event. Additionally require no increase against the unchanged filtered error per event. Report full magnitude separately. No tuning, selection, timing change or excluded events. Compare to both dry and the previous filter before implementing the replacement. Evaluate at 5 Hz spacing using a 4800-point FFT of the archived impulse response, floor magnitude at 1e−8 before dB conversion, retain REF20's median and Gaussian settings, reconstruct symmetric zero-phase taps at lags −1024 through 1024 and compensate delay as in REF14.

* RE21 — Hold strike velocity at 76 for keys 48, 57, 63 and 72. Separately hold key 60 for velocities 32 and 116.
* RE22 — Stop courses 1, 2 and 3 at MIDI 52. Separately stop course 2 at MIDI 47, 49 and 54. Hold the Pajupilli pluck position at 13 cm from the bridge and use the same R01 native pluck fraction 0.2 throughout. Check the initial assumption that equal pitches share modes across courses. Retain the R01 instrument in either case.
* RE23 needs independent bow speed in both renderers. The native BowTechnique exposes pressure and amplitude shape. Neither establishes a matched speed in m/s. Keep this retest open.

## RE21 and RE22 refuted

Only one of six piano controls and two of six guitar controls passed both gates. Shape and full magnitude errors are percentages. The first pluck number is the course, the second is the fret.

| Control | Dry shape | R01 shape | Smooth shape | Dry magnitude | R01 magnitude | Smooth magnitude | Gate |
|---|---:|---:|---:|---:|---:|---:|---|
| piano-48-76 | 44.213 | 35.043 | 31.162 | 63.232 | 53.641 | 51.002 | Pass |
| piano-57-76 | 69.555 | 62.008 | 61.213 | 85.735 | 79.999 | 78.379 | Fail |
| piano-63-76 | 36.180 | 15.269 | 48.746 | 49.621 | 22.061 | 64.993 | Fail |
| piano-72-76 | 24.580 | 63.544 | 63.818 | 34.865 | 81.321 | 81.817 | Fail |
| piano-60-32 | 30.083 | 9.100 | 18.172 | 48.896 | 32.130 | 31.398 | Fail |
| piano-60-116 | 38.318 | 14.289 | 29.137 | 52.168 | 24.681 | 40.378 | Fail |
| pluck-1-12 | 34.587 | 16.009 | 20.011 | 51.556 | 28.637 | 28.061 | Fail |
| pluck-2-7 | 36.804 | 17.850 | 16.641 | 62.860 | 25.256 | 29.788 | Pass |
| pluck-3-2 | 40.565 | 25.695 | 23.443 | 68.556 | 38.675 | 35.349 | Pass |
| pluck-2-2 | 46.241 | 27.311 | 38.199 | 81.095 | 41.851 | 65.218 | Fail |
| pluck-2-4 | 38.937 | 40.150 | 33.776 | 90.584 | 69.118 | 76.009 | Fail |
| pluck-2-9 | 50.312 | 9.465 | 23.292 | 68.501 | 18.846 | 32.840 | Fail |

Both velocity changes improved against dry and lost against R01. MIDI 72 worsened by 39.24 percentage points against dry. Smoothing an existing correction does not establish that its broad envelope is stationary. Separate key-dependent motion and radiation with independent observations before revisiting RE21.

All guitar controls improved against dry but course 2 fret 4 missed 15%, and three others regressed against R01. The initial shared-mode assumption was wrong. The generic compiler starts with common modes but [FamilyGuitarBank](../../src/submediant/luthier_strings.py#L164-L199) resolves hardware by voice and pitch. All three native dry hashes at MIDI 52 differed. A physical pluck position in metres on Pajupilli and a speaking-length fraction here diverge with fret. Isolate this difference before attributing the error to the observation filter.

## Replay

Use the same pinned checkouts and table as [REF14](luthier2-holdouts.md). [The host](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_holdout.cc) calls Pajupilli's fret API only for a nonzero fret. The [capture script](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_transfer.sh) repeats in fresh processes. [Measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_smooth_transfer_study.py) checks the archive, paired captures and pinned digests. [The trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_smooth_transfer_trial.py) freezes one envelope per family. Keep captures and R01 private.

```sh
d=build/luthier2/RE21
mkdir -p "$d"
GRAND_TABLE=build/luthier2/REF15/num2 bash scripts/luthier2_transfer.sh build/luthier2/REF15 "$d/captures"
set -- --archive build/luthier2/Luthier2-private-R01.zip --captures "$d/captures"
python scripts/instrument_study.py luthier smooth-transfer-study --help
python scripts/instrument_study.py luthier smooth-transfer-study "$@" --output "$d/before.json"
python scripts/instrument_study.py luthier smooth-transfer-study "$@" --baseline "$d/before.json" --output "$d/after.json"
```

Dry and R01 SHA-256 `5e7edba7c5e5b84a7350534ccc5ab7316ac57973fbf4bdeb865a99107f59795a`. Paired SHA-256 `e047bac7d83f7716dc46eb82052c62de19c4f98790b95035a6000a46f13987c7`.
