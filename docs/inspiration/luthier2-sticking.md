# MOVE03 — Preparing the next accent

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified on 18 synthetic sequences.** Planning through the last stroke reduced total conflicts from six to three. At a 75 ms interval the alternating preference left 110 mm of preparation for the last left-hand stroke. Reassigning the sixth stroke to the right hand provided 150 mm, exceeding the 130 mm accent requirement. The remaining three conflicts are retained. At 60 ms the best assignments can trade an earlier miss for a better prepared accent.

## Protocol

Following the [player technique plan](luthier2-technique.md), hold the first right-hand contact fixed and compare three preferred eight-stroke patterns, RLRLRLRL, RRLLRRLL and RLRRLRLL. Allow reassignment after the first stroke. Sweep 60, 75, 90, 110, 140 and 180 ms intervals. Start each hand prepared at 150 mm. Allow 40 ms recovery after its own stroke and symmetric lift and descent at 2 mm/ms. Cap available preparation height at 150 mm. Require 30 mm for ordinary strokes and 130 mm for the last accent. These are local test inputs. No human performance limits are inferred.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_sticking_study.py) saved the preferred-hand greedy control and all optimal labels from 128 assignments per case. Minimize misses, then maximize accent preparation, then minimize preference changes and break ties lexicographically. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_sticking_trial.py) keeps only the best prefix for each pair of last-contact times and scores both final hands. Require exact agreement in every case, no additional misses per case, fewer aggregate misses and greater summed preparation. All labels matched and total available final height increased by 500 mm across the 18 cases. An injected greedy planner failed. Spatial travel, rebound and feet are excluded from this vertical preparation test.

## Replay

```sh
python scripts/instrument_study.py luthier sticking-study --output build/luthier2/MOVE03/before.json
python scripts/instrument_study.py luthier sticking-study --baseline build/luthier2/MOVE03/before.json --output build/luthier2/MOVE03/after.json
```

Baseline SHA-256 `78126c9ff4ee98254aa780a5b149fed8c6ef64678149e04a48bab7b2caf3ad18`. Paired SHA-256 `18e6cbbc2bdc5c43059571c6dbcc3fdd08daed6182b42bfea77bd838127c799a`.
