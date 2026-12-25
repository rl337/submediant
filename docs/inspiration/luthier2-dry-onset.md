# XA22 — Can smoother pressure and lag estimates predict dry attacks?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen design on 134cd57

[RE09](luthier2-hiss.md) lost even with direct hiss disabled. Across the five XA20 ramp knots, seed jitter can force bends in both interpolants. Hypothesis — projecting each of the pressure and lag curves onto an affine ramp trend suppresses that jitter and improves 6 mm dry onset against output-only PCHIP at each aim. Fit by ordinary least squares to the five existing two-seed medians per level, separately at 0 and 100 µm. No extra training, input from validation or tuning. Affine projection is linear, so summing these fits is equivalent to smoothing output itself. This tests smoothing and makes no claim of a unique pressure mechanism.

Freeze the [XA20 acquisition](luthier2-lag.md) at 500 Pa and 48 kHz. Validate on seeds 401, 443, 487, 523, 569 and 607 and ramps 11, 15, 21, 25, 31, 37, 43, 49 and 55 ms. Only the 6 mm dry output enters this test. Preserve the 10 mm and wet channels in the fixture. Report signed pressure and lag prediction errors separately and substitute observed pressure as a diagnostic only. Keep the unchanged RE07 predictions and matched output comparator for every row.

At each aim require a reduction over matched output of more than two frames in median absolute error at 10% RMS, a lower median than RE07, an absolute limit of 2 ms, and no increase above two frames over matched output in pooled 5% and 20% median absolute error. Require both aims to pass before RE11. Retain the full phase scan and three-window persistence. Stop after one fit. Reject incomplete grids or changed inputs.

## XA22 refuted

Each cell is median absolute timing error in ms. Primary uses 54 attacks, secondary pools 108 level observations. The final column uses observed pressure and the estimated lag.

| Aim µm | Level | Matched output | RE07 | Affine | Diagnostic |
|---|---|---|---|---|---|
| 0 | 10% | 1.4912 | 1.4978 | 1.4425 | 0.8965 |
| 100 | 10% | 1.4879 | 1.4469 | 1.4596 | 0.9282 |
| 0 | 5% and 20% | 1.4860 | 1.5686 | 1.1995 | 1.0212 |
| 100 | 5% and 20% | 1.4602 | 1.5041 | 1.1415 | 0.9988 |

The primary gain cleared two frames at zero aim only. At 100 µm the gain was 1.36 frames and the smoother estimate also lost to RE07. At zero aim, separate pressure and lag median absolute errors changed from 2.574 and 0.935 to 1.515 and 0.897 ms. At 100 µm they went from 2.729 and 1.216 to 1.874 and 0.928 ms. Errors can cancel within an attack. At both aims all six seed medians of signed output error were early. Seed 487 was roughly 3 ms early against less than 0.5 ms for 607.

## RE12 frozen follow-up

Revisit XA22 with calibration across independent excitations. Hypothesis — the two XA20 seeds give an early offset. For each aim and level use all twelve prior development seeds from RE07, RE09 and XA22. Take the median observed minus predicted dry time over ramps within each seed and the median of those offsets over seeds. Add that single offset to the affine output. Apply exactly the same training and centering procedure separately to matched output PCHIP. Keep the original XA22 comparisons and gates and additionally require the same primary improvement and secondary guard against this equally calibrated control. No observed pressure in either forecast.

Freeze the same external instrument and measurement with fresh seeds 641, 683, 727, 773, 811, 853, 907, 953 and ramps 9, 13, 17, 23, 27, 33, 39, 45, 51, 57 ms. One trial. Keep RE11 blocked unless both aims pass.

## RE12 refuted

| Aim µm | Level | Output | RE07 | Unchanged XA22 | Centered output | Centered XA22 |
|---|---|---|---|---|---|---|
| 0 | 10% | 1.4832 | 1.4373 | 1.1434 | 1.5500 | 1.4499 |
| 100 | 10% | 1.5286 | 1.4956 | 1.1241 | 1.3401 | 1.4030 |
| 0 | Secondary | 1.6302 | 1.6925 | 1.4035 | 1.6353 | 1.5358 |
| 100 | Secondary | 1.5049 | 1.4539 | 1.4688 | 1.6554 | 1.6597 |

Adding 54.15 and 45.55 frames of primary offset respectively worsened the unchanged affine medians on both new grids. At zero aim the candidate missed RE07 and the margin over output. At 100 µm it lost to centered output and exceeded the secondary guard against original output. The uncorrected XA22 comparison looks better here, but this observation was made while testing a different hypothesis.

## RE13 frozen replication

Test whether the original XA22 result depends on which seeds were sampled. Keep the original solver, calibration and every XA22 gate unchanged. Require both aims to pass independently on a larger untouched grid AND on the union of all three grids (XA22, RE12, RE13). No centering, refitting, dropping seeds or observed-pressure input. Report each historical result separately. Test 24 new seeds 1001 through 1024 inclusive at ramps 14, 19, 28, 35, 41, 50 and 54 ms, 168 attacks per aim. This is the last dry replication this batch regardless of outcome. Only an independent and pooled pass qualifies the unmodified solver for RE11.

## RE13 refuted

Median absolute errors in ms at each aim. The new sample has 168 dry attacks per aim and the pool has 302 per aim. Each arrow compares output PCHIP with the unchanged affine fit. RE07 and the observed-pressure control are shown for the primary level.

| Sample | Aim µm | Primary | RE07 | Diagnostic | Secondary |
|---|---|---|---|---|---|
| Fresh | 0 | 1.4408 → 1.7555 | 1.5429 | 1.1281 | 1.5552 → 1.5302 |
| Fresh | 100 | 1.3221 → 1.6747 | 1.4340 | 1.1970 | 1.5802 → 1.6005 |
| Pool | 0 | 1.4808 → 1.5354 | 1.4863 | 0.9937 | 1.5552 → 1.4354 |
| Pool | 100 | 1.3548 → 1.4793 | 1.4823 | 1.0576 | 1.5197 → 1.5125 |

The candidate missed the primary improvement rule at both aims on both samples. The secondary guards held. Supplying the observed pressure crossing gives a smaller error but uses information unavailable to a predictor. The grid changes both ramps and seeds, so these results cannot assign the difference to seeds alone.

**RE11 remains blocked.** [RE09](luthier2-hiss.md) needs a qualified dry predictor before adding direct and cross terms. For XA23, record only turbulence before a common fixed cutoff and verify that the cutoff precedes all crossings. Compare a correctly paired seed with a shuffled one. Keep the crossing measurements out of the prediction inputs. Test any replacement on an untouched grid before reconsidering the wet forecast.

## Evidence and replay

Credit to [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) (Apache-2.0) for the concert flute, internal pressure and paired direct hiss control. The [probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_lag_reference.cc) records scalar measurements only. Use [the XA21 build instructions](luthier2-residual.md#replay) with the updated probe and substitute XA22, RE12 and RE13 for the loop IDs. Create their output directories first. On Linux two captures per grid matched byte for byte. As in RE09, each row includes phase brackets for pressure, dry and wet plus two output peaks. These numerical observations concern a single simulated fingering. They provide no claim about human attack variability.

The [XA22 meter](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_dry_onset_study.py) verifies the original calibration and saves pressure and lag residuals in frames. The [solver](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_dry_onset_trial.py) receives only calibration and ramp duration. [RE12](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_seed_clock_trial.py) balances development seeds independently for both controls. [RE13](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_dry_replication_trial.py) reuses XA22 unchanged. To replay from packaged data in Bash use fresh output paths.

```sh
for study in 'XA22 dry-onset' 'RE12 seed-clock' 'RE13 dry-replication'
do
  read -r id name <<< "$study"
  out=build/luthier2/$id
  python scripts/instrument_study.py luthier "$name-study" --output "$out/before.json"
  python scripts/instrument_study.py luthier "$name-study" --baseline "$out/before.json" --output "$out/after.json"
done
```

Linux SHA-256 after whitespace cleanup. For XA22 and RE12 the original and replayed JSON agreed field for field except for the measurement source and baseline hashes.

**XA22**

* Observations `f7a4ce6091c9213db652608c39a6a85634d6689480eb1b663e7dd5dc0ea6a48c`
* Baseline `5646c072b4d9b657733636779d441292a0ae2b1a5818725d411e2ba6799c8f6a`
* Paired `a892ad4b8b0915b0817c86486c15f98b1a4e0dd887324902e905aab9ef24b17b`

**RE12**

* Observations `f9c1f78293f81ec15eb3f4eada57183b2c8c2589ebc1e42e5c8b8f79618d126c`
* Baseline `7e538d7e266f046a4aab83eac15cce178a1e640f6d79fd45b36aa5a0d1d66cf9`
* Paired `fbdaae95b5637b9657966c75a09d015209b9d1a81fed7a773ecf203830326709`

**RE13**

* Observations `1bc5684922373917f56b0e37fe664cb5bafa61007ccdf2fcad570c87df61f034`
* Baseline `512a1f06686eac9ba25580a646db09c4ea3ab4dd10c831efdd9a83ed7fec8f0e`
* Paired `b547a5679584fe8e3395ee143d55fd14432d637d592f64a81979202d2863bbae`
