# AIR02 — Does jet travel predict external attack timing?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[Batch six retest](luthier2-jet-growth.md) — RE01 recovered edge ordering but missed the onset gate. [RE04](luthier2-envelope.md) met its group gates with pressure calibration, but the short-edge error increased. The original refutation stands.

Before observing the target, freeze a prescribed delay from the half-ramp time on a 20 ms, 8 mm calibration. Test at 5, 25 and 50 ms to 500 Pa, crossed with 6 and 10 mm edges, all keys open. Repeat with direct edge hiss off. Fit each hiss condition separately. Predict that substituting distance divided by 0.175 times measured half-ramp jet speed for the constant transit term (keeping the same calibration residual) reduces median absolute onset error by more than one 1 ms bin in **each** group with no extra register misses. Refute if either fails. Missing observations are inconclusive. Both clocks predict the same late dominant frequency as their calibration. Count deviations greater than half an octave as register misses. This is a timing-only comparison. Neither clock simulates register switching.

Use Pajupilli's concert flute with default dispersion and turbulence. Take the first of three consecutive 1 ms RMS bins above 10% of final 100 ms RMS, starting at the lung command. Reject silence, nonpositive speed or absent onset. Estimate the strongest final 100 ms component on a 10 Hz grid from 100 to 3000 Hz. No tuning on the twelve held-out attacks. This excludes stopped pipes and vessels.

## Outcome

**Refuted.** Median absolute error rose from 6.000 to 7.201 ms. Both settings of direct hiss yielded identical rounded observations, so these are six paired cases repeated under a control. Neither clock missed a register under the coarse half-octave definition. The calibration peak was 1310 Hz. Holding it fixed cannot predict the observed shift between 1260 and 1820 Hz.

| Ramp (ms) | Edge (mm) | Speed (m/s) | Target onset (ms) | Fixed error (ms) | Travel error (ms) |
|---|---|---|---|---|---|
| 5 | 6 | 9.608 | 11 | 5.500 | 6.334 |
| 5 | 10 | 9.608 | 10 | 6.500 | 9.713 |
| 25 | 6 | 17.307 | 22 | 4.500 | 3.747 |
| 25 | 10 | 17.307 | 19 | 7.500 | 8.068 |
| 50 | 6 | 18.366 | 35 | 4.000 | 3.133 |
| 50 | 10 | 18.366 | 25 | 14.000 | 14.377 |

The longer edge produced earlier observed attacks on every ramp. Adding a positive travel time predicts the opposite ordering at matched speed. Keep the [prescribed clock](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_study.py) as a control. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_trial.py) uses a measured internal speed. It tests the timing rule in isolation, without estimating speed from sound or predicting feedback growth. There was no existing Submediant flute player to benchmark. The fixed comparator is a new analytical control. No conclusion follows about the existence of jet travel in real flutes.

## Reference and replay

The [diagnostic](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_reference.cc) uses [Pajupilli](luthier2-sources.md#pajupilli) at [066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf), Apache-2.0. Its [jet delay](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L706-L760) includes dispersion and its [direct hiss](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L869-L884) is downstream. Only scalar observations from local runs are retained. The lung set point changes every 0.5 ms, tongue open, each model fresh. Sample the internal speed immediately before the half-ramp update. Use 300 ms of output at 48 kHz. Speed is rounded to eight decimal places. Frequencies are rectangular-window peak estimates, susceptible to harmonic dominance. Timing precision is limited by the 1 ms envelope bins.

To check the external measurements, set `PJ` to that checkout's absolute directory. With Bash and GCC 14.2 on Linux, from the Submediant root run

```sh
mkdir -p build/luthier2/AIR02
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" scripts/luthier2_jet_reference.cc "$PJ"/src/{flute,tube,bore,designs,instruments}.cc -Wl,--gc-sections -o build/luthier2/AIR02/probe
env -i build/luthier2/AIR02/probe | sha256sum
```

CSV fields in order are edge hiss, ramp ms, distance mm, speed m/s, onset ms and peak Hz. SHA-256 was `3113ca6aaabd3d681f105f67c34a30b13a6fd78f06b406d1f2a61c8356e538cc`. Check differences before using another build. Luthier reconstructs and verifies this fixture independently of the checkout.

```sh
python scripts/instrument_study.py luthier jet-study --output build/luthier2/AIR02/before.json
python scripts/instrument_study.py luthier jet-study --baseline build/luthier2/AIR02/before.json --output build/luthier2/AIR02/after.json
```

The frozen baseline SHA-256 is `b84749a658ee591614faa02ea5bb1c19ad76620b6bf0e7e4b7c512b35fed03ed`. The paired result is `d982f16d860c6b6e968800e3fe89538f5829ab63c8c8ec9ba2de22d652d717bd`.
