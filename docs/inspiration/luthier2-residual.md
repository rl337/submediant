# XA21 — How does direct hiss change local onset energy?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen before capture

Replay XA20's 20 short-edge pairs at 6 mm, seeds 17 and 29, aim 0 and 100 µm, ramps 8, 18, 32, 46 and 60 ms. Keep the pinned Pajupilli geometry, 500 Pa, 48 kHz, 300 ms trace and paired pressure identity. For each pair center a five-window grid on the first dry 10% crossing rounded up to a frame on the full phase scan. Use 48-frame windows at offsets −96, −48, 0, 48 and 96 and repeat with a 24-frame shift. Measure mean square dry, residual, twice the mean dry-residual product and wet reference, normalized by the last 100 ms of wet energy. Dry means direct edge hiss disabled. Other turbulence stays active.

Hypothesis — adding the signed cross term to the sum of separate powers restores every wet energy and 10% RMS classification within 1e−10 normalized energy, with strictly lower total absolute error on both grids and both signs observed per grid. Compare separate-power crossing estimates with full XA20 crossings for 5%, 10% and 20% using each signal's own late normalization. Require at least one 10% crossing to shift by more than two frames when the cross term is restored. This is a measurement diagnostic on known traces. Forecasting needs fresh data.

## Verified on the paired traces

[Submediant's meter](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_residual_study.py) requires the XA20 comparison to pass and matches every dry anchor. The [injected mixer](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_residual_trial.py) adds twice the mean product of dry output and the wet-minus-dry residual. The baseline adds their mean squares alone.

| Grid shift (frames) | Positive / negative products | Total absolute error before → after | Wrong labels before → after |
|---|---|---|---|
| 0 | 58 / 42 | 0.06650149 → 3.68e−16 | 11 → 0 |
| 24 | 54 / 46 | 0.08191238 → 3.31e−16 | 2 → 0 |

The largest 10% crossing difference was 48.559 frames (1.012 ms). This comparison uses the full separate-power scan against XA20 wet onset, each with its own late normalization. The five local windows alone cannot establish persistence. The energy identity explains an observed trace by construction. [RE09](luthier2-hiss.md) tests whether the measured timing shifts transfer.

## Replay

Credit to [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) (Apache-2.0) for the concert flute and direct hiss control. The [local probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_lag_reference.cc) records scalar measurements. Each XA21 row holds aim, seed, ramp, anchor, separate-power brackets and two grids of dry power, residual power, signed term and wet power. Two Linux captures with GCC 14.2 agreed byte for byte for both new fixtures. XA20 and RE07 also reproduced their existing fixtures.

Use the packaged observations for normal replay. For optional recapture set PJ to the pinned checkout and run from the repository root in Bash.

```sh
mkdir -p build/luthier2/{XA21,RE09}
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" scripts/luthier2_lag_reference.cc "$PJ"/src/{flute,tube,bore,designs,instruments}.cc -Wl,--gc-sections -o build/luthier2/XA21/probe
for id in XA21 RE09
do
  env -i build/luthier2/XA21/probe "$id" >"build/luthier2/$id/observations.json"
  cmp "build/luthier2/$id/observations.json" "src/submediant/data/luthier/${id,,}-pajupilli.json"
done
```

Use fresh output paths for the paired reports.

```sh
python scripts/instrument_study.py luthier residual-study --output build/luthier2/XA21/before.json
python scripts/instrument_study.py luthier residual-study --baseline build/luthier2/XA21/before.json --output build/luthier2/XA21/after.json
```

Linux SHA-256

* Observations `4380f8b2102cb2d03cb4abca195e97d495a6ad14d59d299a7b52894daa440301`
* Baseline `fbbd825be9c439231ee34770a182e31abb629ae6d1471fb0a4d4c924d49696b2`
* Paired `e998956a4ae30b02e7e3b1a410f35e3a9f82fdaf64836f0edcbb85d5d610e6b4`
