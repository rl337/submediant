# MOVE10 — A silent closure, a chick or a splash?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in 34 synthetic foot trajectories.** At 0.75 m/s, reopening after 5 ms left 4.342 mJ at 60 ms. Holding full pressure for 60 ms left 0.394 mJ. Both impulses were 0.030 N s. A silent command moved the gap without injecting energy. This separates mechanisms in a numerical model. The residual is a splash proxy. It does not identify a real performance or predict perceived loudness.

## Frozen comparison

[Player technique](luthier2-technique.md) calls for separate speed, pressure and release controls. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L594) motivates damping existing motion. [Los Platos](luthier2-sources.md#los-platos) motivates differentiated damping and direction memory. Inputs and equations are local. No recordings or upstream code were imported.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_pedal_study.py) froze the [Rock hat](../../src/submediant/percussion_models.py) open at frame zero with a stick event at 1, closure at 2400 and reopening at 2520. Its 3.2 s nominal span truncated to 2519 frames with the native 120-frame choke. Position alone launches no voice. Native profiles provide no SI collision observable. Compare against an independent analytical target and a local gain-only control at fixed equal energy split and no added pressure loss. Nothing is fitted.

Drive a 40 g effective mass across 4 mm at 0.25 and 0.75 m/s. Ideal arrest gives impulse mv and available energy mv²/2. Cross normalized grips 0, 0.1, 0.6 and 1 with reopening at 5 or 60 ms at matching speed. Add one silent fast movement. The wash share starts at 0.25 + 0.5v with v in m/s. The remainder is ping. Unloaded energy decay rates are 12 and 8 per second. Add 96 and 32 per second respectively times max(0, (grip − 0.2)/0.8) while held. Solve the exponential energy balance and find E90 when 10% remains. This is dissipated mechanical energy, distinct from the archived microphone E90.

After freezing, the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_pedal_trial.py) advanced gap and energy at 24 and 48 kHz. Require absolute errors ≤0.05 ms for contact and E90 and ≤1e−9 in SI units for gap, impulse and residual energies. Require silence for position alone and greater residual for rapid reopening at full grip. At 24 kHz, full pressure gave E90 of 46.46 and 36.38 ms for slow and fast closure respectively with a 60 ms hold. Rapid release gave 229.17 and 199.58 ms. Reopening restored the 4 mm gap by 60 ms in the rapid cases.

## P46a — Sustained grip

**Verified for separate energy reservoirs.** Light grip produced the same decay as zero grip. At 0.75 m/s with a 60 ms hold, full pressure reduced remaining wash from 3.422 to 0.0108 mJ and ping from 2.610 to 0.383 mJ. The gain-only control left 6.219 mJ total at either grip. The rate changes continuously at 0.2 grip. A grip step changes the decay rate while carrying forward both energy states. There is no pressure-based reset.

## P46b — Noisy ramps

**Verified in both clocks.** Add 200 Hz sinusoidal jitter of amplitude 0.06 to a triangular grip rising from 0 to 1 in 200 ms and falling over 200 ms, clipped to [0,1]. The raw 0.5 comparator switched 20 times. With 5 ms exponential smoothing, close at 0.55 and reopen at 0.45. Require one switch each way, fewer than the raw count and agreement between rates within 0.1 ms. Both switched at 115.792 and 314.042 ms. These are synthetic controls for sensing, independent of impact timing.

## Replay

```sh
python scripts/instrument_study.py luthier pedal-study --output build/luthier2/MOVE10/before.json
python scripts/instrument_study.py luthier pedal-study --baseline build/luthier2/MOVE10/before.json --output build/luthier2/MOVE10/after.json
```

Use fresh paths. Baseline SHA-256 `1d51b18cfd5ff998828338756f54d3ca1d9f59e0291ba4fd5850f1e96957299d`. Paired SHA-256 `54b7ff0f7e61abc170d4d531b1a51b6a3e5e6d98c2f79b2f8b0cb96d89902a2c`.
