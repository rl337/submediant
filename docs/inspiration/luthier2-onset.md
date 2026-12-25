# WIND02 — Does a growing oscillation guarantee an attack?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for two linearized players and synthetic register controls.** Pressure peaks recovered both growth thresholds within 1.24 Pa. At the smaller seed, every trial missed the attack gate within 160 ms, including all 22 growing cases at each sample rate. A quiet attack alone cannot establish stability.

## Frozen comparison

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_onset_study.py) compares independent characteristic roots and labeled pressure windows with the [time-domain trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_onset_trial.py). This is an agreement test. The single-lag classifier is a local analytical control. There was no existing native lip player to benchmark. All parameters and numerical fixtures are local. The source ideas came from [Hopkins](luthier2-sources.md#margaret-hopkins-trumpet-continuation-examples) for equilibrium stability, [Tamburlin](luthier2-sources.md#dynamics-of-a-cylindrical-reed-instrument) for incremental flow versus loss and [Openhorn](luthier2-sources.md#openhorn) for false locks. No upstream code or recordings were used.

Use the 200 Hz quarter-wave frequency of [WIND01](luthier2-bore.md)'s 430 mm cylinder. Keep only one bore mode. Let p and q be pressure and quadrature in Pa, w = 2π × 200 rad/s and b the mouth pressure divided by 3000 Pa. Sweep 0.10 through 0.90 in 0.05 steps, holding each pressure constant for one independent trial. Start at p = 10 or 100 µPa with other states zero.

* Both players use p′ = wq − 40p + drive and q′ = −wp.
* The inward reed adds 60(3b − 1)p/√b, the incremental slope for a scaled Bernoulli opening. The reference growth is half the net pressure coefficient.
* The outward lip adds 100bx. Its pressure-equivalent opening obeys x″ + 0.24Lx′ + L²x = −L²p with L = 2π × 160 rad/s. The reference takes the largest real root component of (s² + 40s + w²)(s² + 0.24Ls + L²) + 100bL²s = 0.
* Find each reference zero with a bracketed root solve. Independently propagate the states at 24 and 48 kHz by a fourth-order Taylor step. Fit log pressure maxima over 100–160 ms with parabolic peak interpolation. Interpolate the zero between measured pressures. Require every sign correct, growth error ≤0.02 per second, crossing error ≤2 Pa and change on step halving ≤0.2 Pa. This checks small perturbations only. Nonlinear saturation, pressure ramps and actual trumpet continuation remain open.

## Growth and failed starts

| Player | Root (Pa) | 24 kHz crossing (Pa) | 48 kHz crossing (Pa) | Largest growth error (per second) |
|---|---:|---:|---:|---:|
| Reed | 1466.037 | 1467.274 | 1467.274 | 0.000029 |
| Lip | 892.553 | 892.649 | 892.648 | 0.000036 |

**P73a.** All 68 reed estimates agreed in sign with the reduced condition. The 150 Pa pressure grid brackets the crossing between 1350 and 1500 Pa. Halving the time step moved the estimate by less than 0.000090 Pa. Pressure interpolation dominates the remaining error. All 68 lip estimates also agreed in sign.

**P73b.** Keep all four consecutive 40 ms labels and the growth rate for every pressure and seed. Count an attack as failed when none of its windows registers the intended period. Both rates produced these counts per 17 pressures.

| Player | Seed (µPa) | Failed | Growing among failures |
|---|---:|---:|---:|
| Reed | 10 | 17 | 9 |
| Reed | 100 | 12 | 4 |
| Lip | 10 | 17 | 13 |
| Lip | 100 | 11 | 7 |

The reports retain the seed-specific window trajectories. To inspect individual pressure samples, inject OnsetTrial through LuthierConfig and call its player.traces(player, pressures, rate) using the report's relative pressures. The axes are sample, pressure and seed. Linear growth is seed-independent. The finite observation gate is sensitive to initial amplitude.

## Register controls

**P41a.** Compare normalized pressure correlation at the intended period with the same detector also checking a third and half of that period for false locks. Require fewer missed locks at each rate, no false alarms and every window label correct. Per rate, the single-lag control missed all eight wrong windows. The additional lags caught all eight. These include sustained octave and twelfth errors plus one 40 ms wrong start of each kind followed by 80 ms at the intended period. Both recoveries were detected at the 40 ms boundary. The strong second harmonic at three times the fundamental amplitude triggered no false alarms.

**P41b.** Classify RMS below 0.001 Pa as quiet. Otherwise correlation below 0.96 at the intended lag is unstable. A shorter lag reaching 0.96 identifies a twelfth or octave. The remainder is intended. Across two rates, all 48 labeled windows matched, including silence and a swept-frequency instability control. These are aligned diagnostic fixtures. They do not test spontaneous register switching in a nonlinear instrument.

## Replay

Use fresh output paths with the same numerical libraries. The baseline includes the measurement source hash. The paired report checks the entire baseline before scoring.

```sh
python scripts/instrument_study.py luthier onset-study --output build/luthier2/WIND02/before.json
python scripts/instrument_study.py luthier onset-study --baseline build/luthier2/WIND02/before.json --output build/luthier2/WIND02/after.json
```

| Report | SHA-256 |
|---|---|
| Before | `3d72c167f1d2f63a819324afd2c986fc334ab29dbf38e1d0ee9fb715f68c5206` |
| Paired | `5124a8700d862c43094dfc2707851ef4d597cb059a7fac3bfb9dc030d9616325` |
