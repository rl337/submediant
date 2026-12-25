# HIT06 — Does the tube change bar motion?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in a two-mode model.** A prescribed bar drove the tube most strongly at matched tuning, yet the bar itself retained its single 440 Hz peak. Returning the tube force split that peak into 422 and 457.375 Hz. The amplitude decay rates changed from 6 per second to approximately 14 per second on both branches.

The [PMS cavity drive](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1400) and [Pajupilli's tube tuning](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L93) inspired the distinction. Equations, constants and data are local. This tests agreement against synthetic impedances. It leaves equipment playback unchanged.

## Frozen reference and test

Use mass 0.05 kg for the bar and effective air mass 0.002 kg. Let each dynamic stiffness be m(s² + rs + ω²) at s = 2πif with r = 12 and 44 per second respectively. Use the magnitude g = 0.08√(m₁m₂)ω₁ω₂ for cross stiffness. In the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_resonator_study.py), the bare bar mobility is s/D₁ and the one-way receiver mobility is that value times g/D₂. Eliminate tube motion to get reference bar mobility s/(D₁ − g²/D₂). Take amplitude decay from negative real parts of the positive-frequency roots of D₁D₂ − g², sorted by increasing oscillation frequency.

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_resonator_trial.py) constructs a native MechanicalSystem with symmetric off-diagonals −g, evaluates bar velocity per unit sinusoidal force and diagonalizes its first-order generator. Require all split peaks within 1%, both decay rates within 5%, complex relative L2 error below 1e−9 and restoration of the bare response at zero coupling. Compare strict sampled maxima at 370–510 Hz every 0.125 Hz. At zero coupling only the bar pole is visible at the bar, so check one peak and the two internal decays.

| Tube (Hz) | Loaded bar peaks (Hz) | Decays (1/s) |
|---|---|---|
| 410 | 401.25, 447.375 | 19.303, 8.697 |
| 425 | 413, 451 | 17.191, 10.809 |
| 440 | 422, 457.375 | 14.003, 13.997 |
| 455 | 427.75, 466.875 | 10.904, 17.096 |
| 470 | 431, 479 | 8.906, 19.094 |

All peak bins matched. Worst complex relative error including the disconnected control was under 1.6e−14. An injected disconnected solver failed all five coupled cases. Revisit as a physical validation when measured impedances include losses, aperture and radiation for the same bar under several tube lengths.

## Replay

```sh
python scripts/instrument_study.py luthier resonator-study --output build/luthier2/HIT06/before.json
python scripts/instrument_study.py luthier resonator-study --baseline build/luthier2/HIT06/before.json --output build/luthier2/HIT06/after.json
```

Baseline SHA-256 `990edf1c1b06010d676229a5f36e216a5332cce2e02b935432eb040403c93f0f`. Paired SHA-256 `421c1f30e321d67da259f417f9e3fe96970b095d68b22becb4485bd792e69dd1`.
