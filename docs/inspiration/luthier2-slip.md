# STR04 — When does a bowed string slip?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for 24 idealized drives.** At 0.127 N and 0.11 m/s, the string slipped once per period at all three bow positions. Doubling the speed approximately, to 0.23 m/s, eliminated sustained stick–slip. Raising the force to 0.413 N produced multiple releases at both speeds. A prescribed harmonic source lacks the contact state to predict these transitions.

## Hypothesis and frozen comparison

Following [strings trial 4](luthier2-review-strings.md#ranked-experiments), predict at least 90% agreement with an independently refined solution on sustained slip regime. Require at least 75% of cells to retain their labels under reference refinement and exactly zero tangential drive throughout the first period after lift. Keep all failures. This is an absolute agreement test under [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments).

[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L1-L32) motivated the separate returns from bridge and nut. The numerical methods, control values and data are local. We used no upstream code, recordings or fitted constants.

* Start from rest on a fixed, lossless string at 220 Hz, with transverse wave impedance 0.4 N s/m. Apply constant bow speed and normal force for 30 periods, then lift for period 31. The table gives the entire grid.
* Use an ideal point contact. Allow sticking up to 0.8 times normal force. Beyond that bound apply sliding friction of 0.31 times normal force in the direction of relative motion.
* Count transitions from stick to relative speed above 1e−9 m/s in cycles 10–30 inclusive. Fewer than 11 releases means no sustained onset. For the one-slip band require 19–23 releases with exactly one release in at least 18 cycles. More than 23 means multiple. Keep the rest as irregular.
* The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_slip_study.py) advances displacement on a unit Courant grid with fixed ends, applying the contact force to a single node using centered velocity. Repeat at 160 and 320 steps per period. Before reflected waves return, a 0.1 m/s sticking bow requires 0.08 N. At one tenth of the length the first bridge reaction must arrive after 1/20 period with that same force.
* Freeze the unchanged [scratch cello](../../src/submediant/bowed_physics.py) open A string at the same positions. Its native arco weights describe steady input to the body. No SI bow force, speed or internal slip labels exist in this path. Compare the normalized power in the first eight harmonics to those of the bridge reaction over the measured window using total variation distance. Report this shape diagnostic separately, without attributing physical force to the native signal.

## Intervention and results

After saving the comparison, the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_slip_trial.py) replaced the grid with two reflected velocity delays at 80 steps per period. Subtract both returning waves from bow speed. The force needed for sticking is twice the impedance times this difference. Apply the friction law and send half the force divided by impedance down each side in addition to the transmitted wave. The bridge reaction is twice the impedance times the incoming wave. Lifting releases the contact while the string continues to move.

| Normal force (N) | Speed (m/s) | 10% from bridge | 15% | 20% |
|---|---|---|---|---|
| 0.033 | 0.11 | No onset | No onset | No onset |
| 0.033 | 0.23 | No onset | No onset | No onset |
| 0.127 | 0.11 | One | One | One |
| 0.127 | 0.23 | No onset | No onset | No onset |
| 0.413 | 0.11 | Multiple | Multiple | Multiple |
| 0.413 | 0.23 | Multiple | Multiple | Multiple |
| 1.17 | 0.11 | Multiple | One | Irregular |
| 1.17 | 0.23 | Multiple | Multiple | Irregular |

All 24 labels were stable and matched. No exclusions. Peak drive after lift was 0 N. At 1.17 N, 0.11 m/s and 15%, two cycles depart from exactly one release. One has two and one has none. The worst absolute bridge RMS difference from the fine grid was 2.73e−15 N or less. The largest harmonic distance was 0.82814 for the prescribed source and 0.00264 or less for the waveguide. Replacing the observed relative velocity with the constant bow speed through an injected control scored only 9/24.

The aligned contact points, exact travel times and shared friction law make close numerical agreement possible. These cases do not establish stability between grid points, realistic attack thresholds, torsional behavior, thermal memory or the sound of a player. Playback stays unchanged.

## Replay

Run in a fresh output directory. The [tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_slip.py) cover propagation time, force units, retained motion after lift, rejected baseline edits and the injected negative control.

```sh
python scripts/instrument_study.py luthier slip-study --output build/luthier2/STR04/before.json
python scripts/instrument_study.py luthier slip-study --baseline build/luthier2/STR04/before.json --output build/luthier2/STR04/after.json
```

Baseline SHA-256 `3f90569ba41fbe45bc2017e1f239f9ef0e88ff35c39309911696b74c26deb734`

Paired SHA-256 `ac3ad4f2c371a8d1bf02bf813cf63d00ad53bced42829025f592b0477b3654a2`
