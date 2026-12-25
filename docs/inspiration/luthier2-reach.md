# MOVE02 — How soon can a stick arrive?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for 48 synthetic cases.** The [MOVE01](luthier2-limb.md)
allocator with a constant 2,880-frame interval accepted four infeasible
pairs and refused six feasible pairs. Computing that interval from distance
removed both errors. All 144 block comparisons matched the reference,
including every feasible alternative.

## Hypothesis and controls

[Measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reach_study.py) froze a
fixed-delay comparison and an independent reference before implementing
the intervention. We predicted fewer false acceptances and false refusals
with geometry. Require both reductions, zero error in earliest same-hand
frame and identical assignment sets for every case at block sizes 1, 127
and 4096. Count verdict errors per pair, so a feasible alternate can mask
a wrong same-hand prediction in those counts.

Each pair starts on the snare at frame 100. The second strike repeats
the snare or hits a floor tom in a different authored layout. Coordinates
are integer millimetres from snare centre, positive right, forward and up.
Mirror x and swap hands. Test each gap with the first hand compulsory
for both hits and again with a prepared alternate allowed on the second.
Keep IDs, velocities and timestamps fixed across policies.

| Target offset before mirroring (mm) | Tested gaps (frames) | Earliest same hand |
|---|---|---|
| 0, 0, 0 | 479, 480 | 480 |
| 90, 120, 0 | 1679, 1680 | 1680 |
| 300, 0, 0 | 2879, 2880, 2881 | 2880 |
| 360, 0, 270 | 2880, 4079, 4080 | 4080 |
| 100, 100, 100 | 1865, 1866 | 1866 |

The [technique control](luthier2-technique.md) specifies 20 ms recovery
followed by straight travel at up to 3 m/s. At 24 kHz, 300 mm needs
480 + 2400 frames. The reference counts frames until squared available
distance covers the offset and constructs allowed hand pairs directly.
The [intervention](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reach_trial.py) uses an
integer square root with upward rounding and passes the resulting occupancy
to the unchanged MOVE01 planner. The prepared alternate needs no transfer.

This checks timing arithmetic on two strikes. It assumes instantaneous
acceleration and clear paths. It does not infer reach from anatomy, solve
a longer phrase with hand-dependent targets or change kit playback.

## Replay

Use fresh paths. [Tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_reach.py) include an
injected fixed policy that refutes the hypothesis.

```sh
luthier reach-study --output build/luthier2/MOVE02/baseline.json
luthier reach-study --baseline build/luthier2/MOVE02/baseline.json --output build/luthier2/MOVE02/trial.json
```

| Report | SHA-256 |
|---|---|
| Baseline | `34d93d25c1d3fda355126390001708cd343f76a0949dcaefaa9a7a1176343503` |
| Trial | `40621f036cdf209c034cc6abd92a068c2347e1b85e9d798431e957f55bd25ced` |
