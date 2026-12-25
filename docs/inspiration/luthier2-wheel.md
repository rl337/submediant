# AIR08 — Tonewheel phase across staggered contacts

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified on a synthetic dry bus.** A shared rotating bank reduced maximum phase error from 0.72324 rad to 6.0e−15 rad and peak leakage-level error from 4.2071 dB to 1.8e−13 dB. Both improved in all 18 observations. This is an analytical study, with no changes to equipment or chip playback.

## Prediction and comparison

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tonewheel.h#L5-L20) motivated continuous rotation and separate defects. [setBfree](luthier2-sources.md#setbfree) motivated leakage location and foldback. Inputs and reference are local. The existing [chip path](../../src/submediant/chip_music_studio.py) starts a phase trajectory per event. It has no tonewheel bank. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_wheel_study.py) uses a local per-contact reset control with the same wiring as the target.

Compare a direct analytical complex sum on the global clock with the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_wheel_trial.py) advancing 24 rotating phasors by multiplication at 24 kHz. Frequency is 110 Hz times 2 raised to (wheel − 12)/12. All start at phase zero. Mix gains 1 and 0.7 for contacts sharing a wheel, with leakage gain 0.02 per physical donor. Open the second contact at frame 11, 43 or 127. Sample the overlap at ages 0, 31 and 511 frames. Require both absolute phase difference of the main component and absolute level difference of the leak to fall below 1e−9 rad and dB respectively and beat reset at every point. Component levels are measured separately, before equipment. No recordings were used.

## XA17 and P26a — Foldback and leakage

**Verified.** At the low and high edge keys, the three drawbars request offsets −12, 0 and 12. Fold out-of-range indices by octaves into 12–35. The local installation puts the next physical wheel seven slots ahead cyclically. This layout tests address identity without asserting a specific commercial wiring diagram.

| Key | Requested | Physical | Donor |
|---|---|---|---|
| 12 | 0, 12, 24 | 12, 12, 24 | 19, 19, 31 |
| 35 | 23, 35, 47 | 23, 35, 35 | 30, 18, 18 |

All six addresses matched before mixing. Requests 0 and 47 reuse the same physical donors as 12 and 35 respectively. Pair key 12 with 24 using the low drawbar, then key 35 with 23 using the high drawbar. The staggered gates above retain the same donor on each pair. Substituting an adjacent pitch for physical adjacency failed all 18 routing checks.

## XA16 — Wheel-local and common defects

**Verified for phase ripple.** Disconnect leakage. On wheels 12 and 35 integrate speed ripple at sample midpoints over one second with phase amplitude 0.015 rad. Subtract ideal unwrapped phase. The common 5 Hz shaft control yielded residual correlation 1.000 (require >0.999). Independent 3 and 7 Hz eccentricity proxies gave −1.53e−10 (require absolute correlation <0.001). Actual eccentricity can also affect pickup amplitude. This fixture isolates timing.

## Replay

Use fresh output paths.

```sh
python scripts/instrument_study.py luthier wheel-study --output build/luthier2/AIR08/before.json
python scripts/instrument_study.py luthier wheel-study --baseline build/luthier2/AIR08/before.json --output build/luthier2/AIR08/after.json
```

Baseline SHA-256 `e4fc8f57eed6f5fe192d8f817e33836620021f5024b9a7602bc93211e988d55d`. Paired SHA-256 `a5ab620117c384b49ab97f09b2b4048e8449c4ed52173dc15b32e69d60141b60`.
