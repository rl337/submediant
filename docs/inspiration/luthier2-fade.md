# CORE05 — Can a fault switch meet an absolute step budget?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[RE06](luthier2-minimax.md) met both step limits with 20 ms of lookahead. The original cosine result stands.

**Verified for 320 switch positions under a new absolute criterion.** The largest switch contribution fell from 0.0150972 to 0.00005366 full scale (FS). The [original W01 hypothesis](luthier2-experiments.md#l2-w01--switching-component-faults) remains **refuted**. Only 6 of the 10 original positions passed its 90% reduction rule. Across this sweep, 185 of 320 met that rule and 85 of 320 actually had larger contributions than the splice.

## Why repeat W01?

The original [PMS](luthier2-sources.md#pms)-inspired guitar study sampled only one frame. Two histories can nearly coincide at a splice but diverge while a fade runs. The resulting ratio is sensitive to phase. We have added a phase sweep and an absolute meter. The switching law and endpoint banks are unchanged, so this result cannot establish any improvement in the algorithm since W01.

## Frozen design

Recheck all ten pairs of native static condition hashes against the original W01 baseline (SHA-256 `7ebf8152c8f03a413dfd305c7a243f6d59e7ed6c6f61d81511f89a64959b0feb`). Its original paired report is `45bc7837f6cabb1965178edb1e4fccbcb031b07d9ebee0411f94f00f29dd47b7`. Both endpoints and the frame-601 abrupt measurements matched. All data are local numerical probes. Keep the existing single-domain severity 0.8, seeds 17 and 41 on strings 1 and 4 respectively, velocity 0.45, duration 3600 frames, 6144-frame support and 24 kHz sample rate.

Before running the fade, the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fade_study.py) froze the abrupt comparator at 16 evenly spaced nominal open-string phases starting at frames 601 and 2401. Round offsets to whole frames. Require the peak absolute incremental weight times the simultaneous target-minus-mint difference to stay at or below 0.0001 FS (−80 dBFS) in every case. This engineering budget is independent of splice magnitude. Also require a lower worst step within each string and fault group, monotone weights, exact endpoints, repeated condition identity and unchanged mint probes. No gain normalization, phase alignment or recording data.

Then the [paired trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fade_trial.py) applied the unchanged [480-frame cosine](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fault_trial.py) to the same differences. Keep both gates per position. The historical ratio is scored by multiplication to avoid division by zero.

| Domain | String 1 worst fade (FS) | String 4 worst fade (FS) | Historical passes / 64 |
|---|---:|---:|---:|
| Tuning | 4.5912e−5 | 5.3660e−5 | 19 |
| Loss | 1.3502e−6 | 3.1498e−6 | 27 |
| Exciter | 3.3154e−6 | 1.2730e−6 | 14 |
| Noise | 1.6266e−11 | 2.3682e−12 | 63 |
| Structure | 2.4052e−11 | 5.5363e−12 | 62 |

The worst fade occurred at frame 2447 on string 4 with tuning drift. An injected abrupt switch failed the new rule. The switch contribution alone excludes natural signal motion, and this gate does not predict audibility. Keep the fade experimental. Revisit with continuous state when retuning can change tension and loss on one already moving string while reporting boundary work and filter state. Compare energy and pitch trajectories against the two-history control. Keep any perceptual test separate.

## Replay

Use fresh paths and the same numerical environment for byte-exact comparisons. Original W01 evidence stays separate.

```sh
python scripts/instrument_study.py luthier fade-study --output build/luthier2/CORE05/before.json
python scripts/instrument_study.py luthier fade-study --baseline build/luthier2/CORE05/before.json --output build/luthier2/CORE05/after.json
```

Baseline SHA-256 `e03207b2ebaebc151ffaaba41871096d1c832e0ffc5fea58aa8ffc260c065275`. Paired SHA-256 `ada4ec5c15ae6034935d6e547aea3ba9991c3df3e4465a92776e006ac658fada`.
