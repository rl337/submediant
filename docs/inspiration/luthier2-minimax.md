# RE06 — Can a phase-aware fault transition satisfy W01?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[CORE05](luthier2-fade.md) exposed relative failures that its absolute bound could not resolve. Freeze its 320 abrupt and cosine observations on the same two histories. Test whether an offline monotone transition can meet the original 90% reduction for all ten frame-601 switches and across all 320 starts. Retain the 0.0001 FS absolute budget. Require every peak no larger than the cosine within 1e−14 FS, at least one strict improvement above 1e−14 FS and exact endpoints. Limit each weight increment to 1/120, leave the starting sample unchanged and reach one on frame 480. Require the independent capacity check to agree with the candidate on feasibility at the historical bound within 1e−14 FS. Stop after one law. These tests address bounded crossfades with lookahead. Continuous physical retuning and perceived clicks remain open.

## Mechanism

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_minimax_study.py) uses the original [PMS-inspired](luthier2-sources.md#pms) guitar conditions and both unchanged CORE05 controls from base `e5f0fa7`. All signals are local. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_minimax_trial.py) regenerates both histories, checks their hashes and inspects the 480 differences after each start at 24 kHz. It allocates weight to zero-cost samples first, then distributes the remaining weight inversely to the absolute difference. When a step hits the cap, fix it there and redistribute the remainder. This minimizes the maximum absolute product of step and simultaneous difference under the stated constraints.

Independently, if the peak budget is B, a sample with difference magnitude d can contribute at most min(1/120, B/d) to the weight. At zero difference use 1/120. The sum of these capacities must reach one for a monotone transition. Test B equal to one tenth of the abrupt step. A separate [unit test](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_minimax.py) includes an infeasible budget, zero-cost frames, saturation and an injected uniform ramp.

## Decision

**Verified within this offline grid.** The original frame-601 result improved from 6/10 to 10/10 and the complete phase sweep from 185/320 to 320/320. All 320 capacities exceeded one, with a minimum of 1.633. The largest ratio to the abrupt step was 0.04684 or less, on the structure condition of string 1. The worst absolute peak fell from 5.366e−5 to 8.074e−9 FS or less. The uniform control failed the rule. The original W01 refutation stands for the cosine law.

This result measures the incremental mix contribution only. Weight can move preferentially during quiet samples. It does not establish acoustic continuity, smooth pitch, audibility or the ability to switch without 20 ms lookahead. A live method must track state and boundary work on one moving string. No playback implementation changed.

## Replay

Use fresh paths. Linux SHA-256 values identify the report pair.

```sh
python scripts/instrument_study.py luthier minimax-study --output build/luthier2/RE06/before.json
python scripts/instrument_study.py luthier minimax-study --baseline build/luthier2/RE06/before.json --output build/luthier2/RE06/after.json
```

* Before `2e95356d8dc2c5a87e96351a5ac70be7e527ed9afa8b81ea5d9eae1bba5acaab`
* After `2d50c14486227f33b23ee1ad93cc88c5f66a526e3437e116845da297d9bb299f`
