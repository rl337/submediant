# MOVE05 — How does checking a rebound change the next contact?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for six ideal tip flights.** At 3 m/s incoming speed the checked tip returned 28.52 ms sooner, with a second impulse 38% smaller than the free tip. Grip changes began after separation, so first impact impulse stayed fixed.

## Frozen experiment

The [player technique proposal](luthier2-technique.md#technique-comparisons) asks how much preparation remains after a hit. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_rebound_study.py) uses local analytical controls. Authored [percussion events](../../src/submediant/percussion_events.py) carry no comparable tip trajectory. No player motion measurements or upstream assets were used.

* Strike vertically at the same point on a fixed plane with a 40 g effective tip, incoming speeds 1, 2 and 3 m/s, and restitution 0.6. Both first and second contact impulses are mass times change in normal velocity.
* After lift, apply maximum downward acceleration 24 m/s² plus linear drag opposing velocity. The free case has zero drag. The checked case has drag rate 12 per second. Maximum downward drive throughout gives the earliest return under this bound because any smaller command raises velocity and height under the same linear drag. This bound excludes actuator lag and obstacles.
* Freeze a free-flight comparator and an independent continuous solution. For positive drag k and upward launch u, height is (u + 24/k)(1 − exp(−kt))/k − 24t/k. Find the analytical apex and bracket the next zero after it. Grip impulse magnitude to apex equals mass times drag rate times height. The zero-drag control uses constant acceleration.
* Require a lower apex, earlier return and weaker second impulse with the first impulse unchanged. Require smaller checked timing error than free flight, timing within one 24 kHz frame, height within 1 µm and all impulse errors within 1 µN s.

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_rebound_trial.py) uses an implicit midpoint step, locates the apex within the step from velocity and interpolates the downward crossing. An injected no-drag control failed all checked cases.

| Incoming (m/s) | First impulse (mN s) | Height free / checked (mm) | Return free / checked (ms) | Second impulse free / checked (mN s) |
|---|---|---|---|---|
| 1 | 64 | 7.50 / 6.27 | 50 / 45.82 | 38.40 / 31.98 |
| 2 | 128 | 30.00 / 21.67 | 100 / 85.60 | 76.80 / 54.68 |
| 3 | 192 | 67.50 / 43.02 | 150 / 121.48 | 115.20 / 71.39 |

Revisit when the hand, pivot and moving head exchange forces at each contact. Match tip velocity, position and angle on observed players before interpreting this bound as a human timing limit. The result cannot distinguish controlled rolls from passive multiple rebounds.

## Replay

Use fresh paths. The native study uses LuthierConfig and leaves equipment playback unchanged.

```sh
python scripts/instrument_study.py luthier rebound-study --output build/luthier2/MOVE05/before.json
python scripts/instrument_study.py luthier rebound-study --baseline build/luthier2/MOVE05/before.json --output build/luthier2/MOVE05/after.json
```

Baseline SHA-256 `ad8221e7d6082aa5face2085eba8dabdd50ea78d3fb833281d0489b119bf40b1`. Paired SHA-256 `8a242e398788f533bc8cb7213749c3ed61e2ef0955a738194df42a272ab2dfa1`.
