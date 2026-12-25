# XA20 — Resolving flute pressure and output lag

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen question

At the [RE04](luthier2-envelope.md) calibration settings, fix seeds 17 and 29 across direct edge hiss 0 and 4. Cross both aim settings with 6 and 10 mm edges and ramps of 8, 18, 32, 46 and 60 ms. Use the same 48 kHz, 500 Pa, 300 ms capture, pressure mean removal, uncentered output and last 100 ms normalization. Keep the 1 ms window and three-window persistence rule. Observe 5%, 10% and 20% RMS crossings.

Compare start times on the original 48-frame hop to the earliest crossing across all 48 hop phases. Interpolate the minimum normalized energy of three adjacent windows between the last failing and first passing sample. Require every estimate inside its one-frame bracket, error within 0.01 frame on exponential energy controls of slope 0.02 per frame at quarter, half and three-quarter offsets, and strictly lower summed distance to the brackets than the original hop. Keep the full hop-phase spread separate from sampling uncertainty. Require identical pressure traces under paired hiss, a nonzero output difference for each pair and at least one output crossing shift above two frames. Require a change in output minus pressure lag above four frames across thresholds in at least one attack at each edge. Missing crossings invalidate the comparison. No causal claim about transport time.

## Method and result

**Verified for this threshold detector.** On base `0a35645`, the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_lag_study.py) reproduced all 64 original RE04 phase-zero pressure and output crossings at 10%. It froze 40 paired settings with three signals and three levels. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_lag_trial.py) measures the first positive residual across all phases. For a first passing sample n with residuals a ≤ 0 then b > 0, the time in frames is n−1−a/(b−a). Each residual subtracts the squared RMS fraction from the weakest of three consecutive window energies divided by late mean energy.

Across 360 observations, summed distance to the one-frame brackets fell from 17,446 frames to zero. Bracket inclusion follows from interpolation. The separate analytical controls had worst error 0.0025 frame. A [rounded control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_lag.py) also landed inside all brackets but failed the analytical test. Neither result establishes the true onset between samples.

| Signal at 10% | Median range across hop phases (ms) | Maximum (ms) |
|---|---:|---:|
| Window pressure | 2.917 | 6.604 |
| Output without direct edge hiss | 1.719 | 4.854 |
| Output with direct edge hiss | 0.979 | 3.271 |

All paired pressure traces were identical. Subtracting the output with direct hiss disabled from its seeded counterpart produced a nonzero residual in every pair. Enabling direct hiss shifted an output crossing by up to 3.834 ms. Other turbulence remains enabled. The largest within-attack ranges of dry output minus pressure lag across levels were 6.03 ms at 6 mm and 51.03 ms at 10 mm. For example, at 10 mm, seed 17, zero aim and a 60 ms ramp, the 20% output threshold preceded its pressure counterpart by 47.48 ms. Different late levels and evolving spectra can invert this order. Do not interpret negative threshold lag as propagation time. [RE07](luthier2-lag-curve.md) tests whether the measured relationship transfers.

## Reproduction

The [local C++ probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_lag_reference.cc) calls [Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) under Apache-2.0. Set PJ to the pinned checkout. These [XA20 measurements](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/xa20-pajupilli.json) and [RE07 observations](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/re07-pajupilli.json) are scalar data generated locally. Each row contains aim in µm, seed, ramp ms, edge mm, maximum absolute paired pressure difference in Pa, RMS of the output difference, and three channel arrays (pressure, dry, with direct hiss). Each channel records phase-zero time, earliest time, latest time in frames, and left and right normalized energy residuals for 5%, 10% and 20%. RE07 appends two dominant output frequencies in Hz measured as in RE04. Each fixture replayed byte-identically twice on Linux with GCC 14.2.

```sh
mkdir -p build/luthier2/XA20 build/luthier2/RE07
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" scripts/luthier2_lag_reference.cc "$PJ"/src/{flute,tube,bore,designs,instruments}.cc -Wl,--gc-sections -o build/luthier2/XA20/probe
env -i build/luthier2/XA20/probe XA20 >build/luthier2/XA20/observations.json
cmp build/luthier2/XA20/observations.json src/submediant/data/luthier/xa20-pajupilli.json
```

For routine replay use the packaged fixture and fresh paths.

```sh
python scripts/instrument_study.py luthier lag-study --output build/luthier2/XA20/before.json
python scripts/instrument_study.py luthier lag-study --baseline build/luthier2/XA20/before.json --output build/luthier2/XA20/after.json
```

* Fixture `e1289628a0d6701cd357834a3f74ac5b2741dda399378df15ea99bfe0d156a93`
* Before `233b8b5dccce21adcb52e76045f2a911225902c96cfdc26ed9a1c449c59ded7e`
* After `cf497591dc3b2ca3e4dcc2ae9afd09c8133d9550222f344ead4972efbfaa6dca`
