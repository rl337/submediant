# RE04 — Does internal pressure growth predict a fresh flute attack?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[RE05](luthier2-curvature.md) refuted the follow-up with separate edge limits and an equally calibrated output clock. The original group verdict stands.

## Frozen question

Keep [RE01](luthier2-jet-growth.md) and AIR02 refuted. Compare the unchanged RE01 pressure-integral proxy with a clock calibrated on the growth of Pajupilli window pressure. Stop after one candidate. Require P68b fixed-noise and P69a offset controls to pass before scoring. Use the same calibration peak for both clocks. Test a timing hypothesis only.

Use the pinned concert flute at 48 kHz and 500 Pa with the AIR02 key state, half-ramp speed, onset and register meter. Fix the requested aim at 0 or 100 µm. Calibrate the normalized signed aim by probing the upstream transfer at zero and ±0.5 around its nominal argument. Require recovery within 0.0001 of the commanded ratio at each edge. This characterizes the nominal steady transfer, separate from any embouchure glide. Hold the internal noise stream fixed by reseeding every attack and record both direct edge hiss settings, 0 and 4.

At each aim and edge distance (6 and 10 mm), use only the 8 and 60 ms ramps at seed 17 to train. Compute the AC pressure RMS in 1 ms bins by removing each bin's mean. Measure the first three successive bins above 1% and 10% of the last 100 ms AC RMS. Their separation measures growth duration. Linearly interpolate the early crossing and duration separately in commanded ramp time. Predict output onset as their sum. No output correction, target pressure, target onset or reference peak enters the candidate. Pressure includes forced and feedback components. This is a calibration study, not causal isolation of feedback.

Validate 18, 32 and 46 ms ramps with paired seeds 17 and 29. Keep every tie and register miss. In each hiss × aim group, require median absolute error reduction above 1 ms, correct direction for every non-tied edge pair, and no additional half-octave misses. Treat missing crossings or silence as inconclusive. Retain the original RE01 20 ms calibration and transit law. The new clock receives additional calibration data, so success cannot isolate the value of pressure alone.

## Decision

**Verified for the declared four groups.** The two [excitation](luthier2-excitation.md) and [offset](luthier2-offset.md) prerequisites passed before the external runs. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_envelope_study.py) replays both controls, checks the reference digest and recovers the normalized nominal aim within 1.29e−12. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_envelope_trial.py) receives only the two training pressure rises and ramp duration for the selected geometry. It cannot see held output, speed or pressure through its predictor interface.

| Direct hiss | Aim (µm) | RE01 median error (ms) | RE04 median error (ms) | Reduction (ms) | Correct edge orders |
|---|---|---|---|---|---|
| 4 | 0 | 6.487 | 1.269 | 5.218 | 6/6 |
| 4 | 100 | 6.487 | 1.269 | 5.218 | 6/6 |
| 0 | 0 | 6.081 | 1.769 | 4.312 | 6/6 |
| 0 | 100 | 6.081 | 1.769 | 4.312 | 6/6 |

Neither clock missed a register under the broad half-octave gate. Neither predicted the frequency difference between edges. All attacks sounded and there were no edge ties. Aim settings yielded identical binned onset scores, so the groups are repeated controls. We cannot infer that physical aim is irrelevant.

At 6 mm the 1% pressure crossing and growth interval were respectively 5 and 8 ms on the short ramp and 21 and 12 ms on the long ramp. At 10 mm those pairs were 7 and 6 ms and 23 and 6 ms. Interpolating their sum is algebraically equivalent to interpolating the 10% crossing. The experiment does not show that the two components are independently necessary.

**The gain was concentrated at 10 mm.** An exploratory breakdown within each group gives 7.078 → 0.346 ms median absolute error there. At 6 mm it actually rose from 5.494 to 5.577 ms. The 46 ms ramp led by 9–10 ms at the longer edge while the model predicted 2.92 ms. Keep those errors for the next [retest](luthier2-plan.md#retests). Compare against an equally calibrated output-only model and freeze a separate threshold per edge before using new data. The [negative controls](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_envelope.py) refute a clock delayed by 20 ms and reject an unmatched excitation.

## Evidence and replay

Base `58ee04c`. We used [Pajupilli at 066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) under Apache-2.0. The [probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_envelope_reference.cc) calls the simulator directly. The [fixture](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/re04-pajupilli.json) contains local numerical observations. Each row records direct hiss, aim in µm, seed, ramp ms, edge mm, half-ramp speed m/s, output onset ms, late peak Hz, pressure 1% and 10% crossing ms and the two signed transfer probes. The transfer uses the commanded offset divided by the negative of the nominal width in µm, 320 + 100 times edge in mm. The calibration samples the simulator's transfer function at this setting, without estimating live jet displacement.

Rebuild from a pinned checkout at PJ with GCC 14.2 on Linux. Start a new seeded flute for every 300 ms trial. Change the pressure command every 24 frames. Measure the strongest 100–3000 Hz output component on the final 100 ms, in 10 Hz bins. Onsets have 1 ms resolution. The two complete runs produced identical bytes.

```sh
mkdir -p build/luthier2/RE04
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" scripts/luthier2_envelope_reference.cc "$PJ"/src/{flute,tube,bore,designs,instruments}.cc -Wl,--gc-sections -o build/luthier2/RE04/probe
env -i build/luthier2/RE04/probe > build/luthier2/RE04/observations.json
cmp build/luthier2/RE04/observations.json src/submediant/data/luthier/re04-pajupilli.json
```

The packaged fixture suffices for routine replay. Use fresh report paths. Linux SHA-256 values identify this run.

```sh
python scripts/instrument_study.py luthier envelope-study --output build/luthier2/RE04/before.json
python scripts/instrument_study.py luthier envelope-study --baseline build/luthier2/RE04/before.json --output build/luthier2/RE04/after.json
```

* Fixture `51ea3fe6883dbe9f76b08a260bf005202c9c9068489f3f7787cd84197a7646ed`
* Before `ed283b815e2ad065ae99b03d29369d41eca89651655adf29a95a4f3e25a12c47`
* After `a077b56d885fc50bb30370bd28e0856e1b72f563012f0e3ce361ed38096d1b50`
