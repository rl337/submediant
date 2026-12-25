# HIT05 — Selective damping with fractional pedal

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for four modes at three contact locations and three pedal settings.** At mid-string the second and fourth partials have nodes and kept their free decay. With the pedal halfway down, the first and third rates each increased by approximately 5 per second. The scalar comparator increased all four by 5 per second.

[Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L771) motivated a localized pad and [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.h#L20) modal projection. Parameters and numerical solutions are local.

## Frozen experiment

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_damper_study.py) extends the native [scalar release envelope](../../src/submediant/piano_action.py#L148-L149) to a held pedal fraction. A fully engaged steady contact adds 10 per second to every decay. Half contact adds 5. The comparison isolates the spatial assumption and makes no performance claim about an existing fractional pedal renderer.

* Keep the board fixed. Use four 3 g modal coordinates at 110, 220, 330 and 440 Hz with free amplitude loss rates of 1.5, 2, 2.5 and 3 per second. Launch each separately from zero displacement at 1 m/s. Read the launched coordinate's own mechanical energy after 50 ms and compute −log(Efinal/Einitial)/(2 × 0.05 s).
* At position x the contact velocity is the sum of modal velocities weighted by sin(nπx). The massless pad opposes this velocity with resistance 0.06 × (1 − pedal) N s/m. Return its force through the same signed weights. Compare x = 1/2, 1/4 and 1/8 at pedal 1 (open), 0.5 and 0.
* Solve by DOP853 with maximum steps 250 and 125 µs. Require refinement change below 0.001 per second. Require all trial rates within 5% of the refined rates, open rates within 1e−6 per second of free decay and smaller mean absolute error at every engaged setting.

After saving the baseline, the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_damper_trial.py) added the outer product of the shape weights to the damping matrix scaled by the pad resistance. The native BridgeSolver advanced 1200 frames at 24 kHz.

| Position | Pedal | Rates for partials 1–4 (/s) |
|---|---|---|
| All | 1 | 1.500, 2.000, 2.500, 3.000 |
| 1/2 | 0.5 | 6.500, 2.000, 7.500, 3.000 |
| 1/2 | 0 | 11.500, 2.000, 12.498, 3.000 |
| 1/4 | 0.5 | 3.998, 6.998, 4.999, 3.000 |
| 1/4 | 0 | 6.494, 11.992, 7.495, 3.000 |
| 1/8 | 0.5 | 2.232, 4.499, 6.765, 7.998 |
| 1/8 | 0 | 2.963, 6.995, 11.027, 12.991 |

Largest reference change was below 1.81e−7 per second. Worst trial relative error was below 1.35e−9. The injected lifted pad failed all six engaged settings. Repeat with moving felt, pedal travel and adjacent sustained wires when a common clock carries those states through release. This experiment covers steady positions only.

## Replay

Use fresh paths. The native study uses LuthierConfig and leaves equipment playback unchanged.

```sh
python scripts/instrument_study.py luthier damper-study --output build/luthier2/HIT05/before.json
python scripts/instrument_study.py luthier damper-study --baseline build/luthier2/HIT05/before.json --output build/luthier2/HIT05/after.json
```

Baseline SHA-256 `2dab334f379d4b5290d824526df8c944f38779fbc1ca11bed10e1591fdcb463d`. Paired SHA-256 `1c86da0c1c93f052afe88d52522f59b91b29087d739e920d58715495eff68207`.
