# STR07 — Paired courses and harp pedal

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Frozen prediction.** The two independent equal-gain strings at 220 and 222 Hz should produce four envelope nulls in two seconds at intervals of 0.500 ± 0.005 s. Require each null below 1e−7 of initial gain. With both strings at 220 Hz the normalized envelope must stay within 1e−9 of one. In a separate pedal trial, require every eligible string to settle within one cent of the target, all other trajectories to remain bit-identical, normalized state error throughout the move below 2e−5 and retuning work to match the energy change within 1e−9 of initial energy. A single failure refutes the hypothesis. Missing data make it inconclusive.

**Verified for these lossless oscillators.** The detuned pair cancelled at 0.25, 0.75, 1.25 and 1.75 seconds. Both eligible strings reached their targets with less than 0.000073 cent error. Four other strings stayed unchanged. The [negative control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_harp.py) locked the frequencies together and inverted the phase immediately after the pedal started. Both predictions failed even though settled tuning and work still passed.

## Source and comparison

[PMS world strings](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_plucked.rs#L1-L31) motivated the paired course. [PMS harp](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L1614-L1630) and [Pajupilli pedal selection](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/harp.cc#L313-L346) inspired the persistent string identities and disc eligibility. All measurements and equations are local. No upstream code or recordings were used.

There was no general harp instrument. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_harp_study.py) froze the existing [BridgeSolver](../../src/submediant/luthier_bridge.py) with a constant stiffness for each coordinate. It ran before introducing [HarpAction](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_harp_trial.py). Each oscillator starts at 0.1 mm displacement and zero velocity with modal mass 3 g. There is no coupling or damping. This tests agreement with ideal predictions at 24 kHz. It makes no claim about recorded performances.

* Pair control. Use one frequency at unit gain, equivalent to two coincident oscillators at half gain. The control had no nulls. The trial combines the two independent displacement phasors with quadrature from velocity divided by angular frequency. Measure the magnitude relative to initial gain. Detect local minima below half gain. Timing resolution is one frame. The expected interval is the reciprocal of the frequency difference. Unison gain stayed within 7e−12 of one.
* Pedal control. Start from six freely ringing strings. At frame 913 raise letter zero by 100 cents over 240 frames. Only indices divisible by seven with discs may change. Indices 0 and 21 lack discs. Indices 1 and 8 have discs on a different letter. Compare all four against their free trajectories through the full 100 ms observation after travel. Estimate frequency by linearly interpolating positive displacement crossings.
* During travel advance each eligible coordinate using a constant stiffness at each frame midpoint along a linear stiffness ramp. Carry displacement and velocity across switches. At every stiffness change add half the stiffness change times squared displacement to the work. Check against final minus initial energy. Compare every travel frame against a continuous ramp integrated with DOP853 at relative tolerance 1e−12 and absolute tolerance 1e−16. Use the Euclidean error in displacement and velocity scaled by initial peak displacement and free peak speed respectively. The free controls agreed with the continuous solution within 5e−12.

| Index | Original Hz | Free error (cents) | Settled Hz | Trial error (cents) | Peak state error | Work (µJ) |
|---|---|---|---|---|---|---|
| 7 | 110 | −100.000009 | 116.540940 | −0.0000044 | 1.213e−6 | 0.38028 |
| 14 | 220 | −100.000011 | 233.081871 | −0.0000727 | 2.447e−6 | 1.82756 |

Maximum work residual across the six strings was below 3.1e−13 of initial energy. Disc grazing, release offsets, and octave courses remain separate [XS16 and XS17 investigations](luthier2-plan.md#strings-and-bows). No playback settings changed.

## Replay

Use fresh paths. The reference hashes cover the entire travel trajectory as little-endian float64 pairs of displacement in metres and velocity in metres per second. Numerical library or architecture changes may require a separate baseline.

```sh
python scripts/instrument_study.py luthier harp-study --output build/luthier2/STR07/before.json
python scripts/instrument_study.py luthier harp-study --baseline build/luthier2/STR07/before.json --output build/luthier2/STR07/after.json
```

| Report | SHA-256 |
|---|---|
| Before | `e976cefc032a305b8de0608235ed1a72ec7a66397b0f6c471d6dedc829cea11d` |
| After | `56f6ccf5a823d939d7b03efd823588afd50cf30ec492f3dd837a92b1a08010e9` |
