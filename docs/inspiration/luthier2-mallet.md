# HIT02 — Moving mallet on a flexible bar

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Prediction before measurement.** With four fixed modes, a moving contact will reduce the absolute error in upper-to-first energy ratio (dB) by at least 25% against the fitted exponential pulse and predict duration within 5% on every held-out strike. Fail either gate on any strike and refute the prediction. Incompatible evidence or unresolved numerical targets leave it inconclusive.

Use the first four free-free bending roots at a 440 Hz fundamental with endpoint-normalized modal masses of 0.05 kg each. Omit rigid motion, damping, hysteresis and subsequent impacts. Start at rest except for a 24 g mallet. Measure from first touch until the first downward crossing of compression through zero. Force is positive compression in metres raised to 1.5 times either 500,000 or 6,000,000 N/m^1.5. At each tip fit the native [contact pulse](../../src/submediant/struck_bar_response.py) time constant once at 1.4 m/s and position 0.37 to minimize absolute dB error among 201 logarithmically spaced values from 10 µs to 1 ms. Break ties toward shorter pulses. Hold out both positions 0.32 and 0.44 and all three speeds 0.6, 1.2 and 2.4 m/s. Reject positions with fundamental participation squared below 0.01 before scoring.

Use a converged DOP853 initial-value solution as a numerical target. Halving its maximum step from 20 to 10 µs must change the ratio by at most 0.00001 dB and duration by at most 0.000001 relative. Require total mechanical energy conservation to 0.000001 relative at separation for the reference. Measure 10 log10 of summed modal energies 2–4 over mode 1 at separation. For the normalized pulse, score the same undamped modes after its last impulse and report finite kernel support separately as a proxy. The ratio is invariant to force scale. Use one fixed-step candidate at 1.536 MHz with no tuning.

## Outcome

**Verified on the twelve synthetic strikes.** Both fitted pulses selected the largest available time constant (1 ms). Its 12 ms support describes a truncated kernel and carries no measured contact duration. The baseline missed the energy ratio by 2.391 to 24.635 dB. Moving contact reduced every error to less than 0.000139 dB. Maximum relative duration error was below 0.00002%. A 10% slow clock fails the duration gate despite retaining the predicted energies.

The table shows absolute ratio errors in dB for the pulse and moving contact. Columns increase in speed from left to right.

| Tip | Position | 0.6 m/s | 1.2 m/s | 2.4 m/s |
|---|---|---:|---:|---:|
| Soft | 0.32 | 2.391 → 0.000011 | 13.019 → 0.000103 | 22.755 → 0.000139 |
| Soft | 0.44 | 7.349 → 0.000017 | 14.878 → 0.000108 | 23.040 → 0.000135 |
| Hard | 0.32 | 21.191 → 0.000060 | 19.993 → 0.000138 | 8.950 → 0.000048 |
| Hard | 0.44 | 24.635 → 0.000047 | 17.976 → 0.000100 | 10.006 → 0.000033 |

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_mallet_study.py) froze the pulse and target before implementing the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_mallet_trial.py). Velocity Verlet integrates the mallet and four oscillators. Each oscillator sees unit modal participation. Its displacement contributes to the contact point with the squared mode shape, accounting for force projection and observation at the same position. Linearly interpolate the separating crossing and evaluate kinetic plus potential energy there. The independent adaptive solver uses separate modal coordinates with the shape applied on both paths.

[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1322) motivated comparing a prescribed pulse with a moving hammer. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L1276) motivated testing bar motion separately from hysteresis. All calculations and inputs are local. No upstream source or data was incorporated. This verifies the numerical approximation under the same contact law used to generate the target. It leaves physical validity, perceptual effects and playback integration open. No studio defaults changed.

## Replay

Run on fresh paths. Preserve the original report bytes and use the same numerical environment for strict baseline replay (Python 3.12.14, NumPy 2.5.5, SciPy 1.18.1).

```sh
python scripts/instrument_study.py luthier mallet-study --output build/luthier2/HIT02/before.json
python scripts/instrument_study.py luthier mallet-study --baseline build/luthier2/HIT02/before.json --output build/luthier2/HIT02/after.json
```

| Evidence | SHA-256 |
|---|---|
| Before | `a07ffc783e20d150437b9db5f96877664eb59455f2ebaf52df7ae4dff74bf4f1` |
| After | `0080400f96c101aae1dffa4f32a15e27fdc52cdda39f4afd4539ce0d741cc0c1` |
