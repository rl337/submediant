# CORE04 — What did the original rosin clock hide?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified under the subframe protocol.** The original [S01 result](luthier2-experiments.md#l2-s01-and-s02--rosin-memory-and-slip-onset) remains inconclusive. Counting only the first capped frame concealed fractional timing differences. Changing the observation let us distinguish the two integrators without choosing easier reversal speeds or changing the 24 kHz state update.

## Retest trigger and frozen baseline

[PMS](luthier2-sources.md#pms) motivated the original thermal contact. This test uses the local S01 and S02 implementations and synthetic data only. [STR04](luthier2-slip.md) can observe slip and returning waves independently. Here retain prescribed constant reverse motion so torsional admittance and thermal history can be isolated without introducing feedback. S01 and S02 are both development evidence.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_cold_study.py) regenerated and verified the original S01 report at SHA-256 `3d3161ca50534abf29a9d68db05873d01b193c1bbe34f4d82bc05c8ad694403b`. Its 16 cases cross heating gain 0 or 6, admittance 0 or 0.08, reverse speed 0.09 or 0.14 m/s and rest 10 or 480 ms. Warm up for 400 ms at 0.6 m/s under 1 N. Lift for the chosen rest, then reverse for 20 ms.

Freeze the zero-admittance recovered heat separately for each speed, rest and heating gain. Give both admittances and both solvers this same starting heat when measuring slip time. The baseline uses the native implicit sticking update. Reuse the independent continuous sticking force and exponentially cooling cap intersection with 1e−12 s timing allowance. Evaluate the uncapped force at each frame, subtract the cooling cap and linearly interpolate the first sign change. The cold 0.14 m/s zero-admittance case crosses at exactly 15 frames by direct division of 0.7 N by 1120 N/s. Do not round that result to a ceiling.

## Gates and results

After freezing this comparison the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_cold_trial.py) substituted S02's exponential sticking update. Keep the same interpolation. Require at least a halving of summed absolute torsion error separately with and without heating, positive matched-heat torsion delays, maximum individual error 0.01 frame and zero-admittance timing change within 1e−8 frame. An original group error no larger than 1e−6 frame is inconclusive. Require at least one frame of delay after longer rest with heating and no shift within 1e−8 frame without heating.

| Heating gain | Absolute torsion error before (frames) | After (frames) | Extra delay after longer rest, with torsion (frames) |
|---|---|---|---|
| 0 | 1.484424 | 0.010187 | 0 |
| 6 | 1.354463 | 0.009225 | 2.856–6.660 |

The largest individual error was 0.003333 frame, about 0.139 µs. Zero-admittance timing was unchanged. Torsional admittance delayed the onset even when heating was disabled, by 4.158–13.174 frames relative to the matched analytical no-torsion crossing. Separately, warm up each model independently and apply S01's work and cooling safeguards to the full reverse stroke. Maximum relative work change was 0.04337% against a 2% limit. Maximum normalized cooling error was below 2.75e−15 against 1e−10. Injecting the original solver left both group errors unchanged and refuted the improvement claim.

This resolves a clock limitation in a numerical comparison. The next physical test needs independently calibrated torsional impedance and temperature or force observations during reversal. Link returning transverse and torsional waves only after measuring those quantities. There is no playback change.

## Replay

```sh
python scripts/instrument_study.py luthier cold-study --output build/luthier2/CORE04-v2/before.json
python scripts/instrument_study.py luthier cold-study --baseline build/luthier2/CORE04-v2/before.json --output build/luthier2/CORE04-v2/after.json
```

Original CORE04-v1 baseline SHA-256 `1fae004817941e856abdbc25f245c50e26b8552d775334d65e16eb49abcd1340`. Paired SHA-256 `da2ec165824718002b0571654e7ad7a6460d39ed17f09524724c53367e3f0afe`. Exact checks include the native measurement source and floating-point traces. If the historical digest differs, recover the original numerical environment before drawing conclusions.

CORE04-v2 uses the [frozen S01 input](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/s01-before.json) because the macOS runner could not regenerate the Linux report byte for byte. The loader verifies the original digest, measurement source, protocol and implementation identity. Live S01 measurements are checked separately against the archive with exact inputs and frame counts and an absolute tolerance of 1e−12 for continuous quantities in their original units. Force trace hashes identify the archived traces only. A successful v2 run does not establish bitwise native S01 replay.

On Linux the v2 baseline was `21ab72bfa4d590bd2fe499b3af9a47216dac4d6f10549afb8cddfcd79fa6249f` and the paired report was `97f84ef24a83f2bec5edf1ab03912b686ff681c23bdf4ef5b15966d05f747812`. All 16 paired measurements, thresholds and the verdict were unchanged. Keep before and after reports from the same protocol and environment together.
