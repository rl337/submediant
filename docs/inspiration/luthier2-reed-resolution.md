# RE02 — Can the progressive reed meet an absolute accuracy budget?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for the reduced numerical model.** [AIR03](luthier2-reed.md) remains **refuted**. Its point-contact error was 0.098804 dB, so the predicted improvement above 0.25 dB was impossible. RE02-v1 tests each spectrum against an absolute limit and compares both models at new pressures. The experiment reuses the AIR03 contact laws, bore and harmonic meter. It changes the pressure grid and integration protocol. Comparing the two studies' error magnitudes as a trend would be misleading.

## Resolution and predeclared decision

A development sweep at 550, 1250, 1550, 1850, 2150, 2450, 2750 and 3050 Pa and back with a sealed slit changed the upper ratio by up to 0.007661 dB when refining 128 to 512 contacting springs and tightening LSODA tolerances from 1e−8 to 1e−10. The 1250 Pa transition dominated. The point law missed by over 1 dB at 1550 Pa. We froze a 0.02 dB per-case limit, reserved 0.005 dB for reference refinement, and increased both resolutions. This numerical limit makes no perceptual claim.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reed_resolution_study.py) freezes a one-spring comparator and independent distributed contact calculations with 256 and 512 springs at respective absolute and relative tolerances 1e−9 and 1e−11. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reed_resolution_trial.py) substitutes the continuous lay through AIR03's injection hook. Both tested laws use the same tight LSODA settings with maximum step 1/24 period. All cases are local synthetic calculations. No external samples or source code were incorporated.

## P71b — Contact resolution and work

[ClarinetModelling](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_reed_models/Chatziioannou/calc_harmonic_osc_with_collision_newmark.m#L23-L69) motivates selective refinement. At unit closure the AIR03 lay supports 1.15 normalized pressure. Prescribe a drop exceeding this by `e + 0.5(cos(t−phase)−1)` and integrate only positive excess over one cycle. Time is in inverse angular frequencies. For `a = acos(1−2e)`, contact duration is 2a and normalized impulse is `2a(e−0.5) + sin(a)`. Use e of 0.0004 and 0.25, each at phases 0, 0.043 and 0.096 radians.

The fixed 32-midpoint comparator missed two grazing contacts. The adaptive rule checks each midpoint plus half the cell width times the slope bound 0.5. It refines every possible contact onto the 2048-point grid. **Verified** across all six cases. Aggregate absolute error fell, worst relative error was 0.072% against 0.2%, and 288–800 force evaluations including screening reproduced the 2048-point impulses. This measures quadrature cost for prescribed loads. It cannot predict runtime or convergence of a moving blade solver.

## P74b — Leakage and stop load

[Oscilla's oboe](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/physical/doublereed.ts#L512) motivates distinguishing smooth closure from physical contact. At normalized drops 0.65, 0.82, 0.96, 1.15 and 1.30, compare static residual gap against the 512-spring reference. Add a parallel opening of 0 or 0.015 times relaxed area to the Bernoulli flow. Require the same gap under both bypasses, bypass increment within 1e−12 of its separate flow, and positive leaking flow with zero sealed flow under stop load.

**Verified.** Total gap error fell, with worst individual error 7.96e−8 or less against 1e−6. At 1.15 the gap and reaction vanished. At 1.30 the gap stayed zero while reaction reached 0.15 and the bypass passed 0.006841 normalized flow. The reaction is the imposed quasi-static excess load on a rigid stop. Neither this static check nor the quadrature control resolves individual blade motion, inertia, impact velocity or restitution.

## Held pressure sweep

Start from rest separately for each bypass. Sweep 600, 1400, 1690, 2060 and 2700 Pa and back, carrying pressure and its integral between 40-period plateaus. Use the AIR03 Hann meter at 128 samples per period over the last 12 periods. Score combined harmonic 6–10 power relative to the fundamental. Preserve every silence and register label. Require at least one active peak within 0.05 of the stop and one plateau closed more than 20% of the window per bypass. Unresolved P71b or unstable reference measurements invalidate the comparison. A failed candidate gap check, label mismatch, missing spectrum, any error above 0.02 dB or failure to improve mean absolute error for either bypass refutes it.

| Bypass | Active / silent | Point MAE (dB) | Continuous MAE (dB) | Worst continuous error (dB) |
|---|---|---|---|---|
| 0 | 7 / 2 | 1.43546 | 0.00000301 | 0.00001038 |
| 0.015 | 7 / 2 | 1.50412 | 0.00000341 | 0.00001087 |

All 18 labels matched and refinement moved scored ratios by at most 0.00003573 dB. The 1690 Pa peak drops reached 1.164 and 1.158. At 2700 Pa both slits were closed for 41% of the observation. The bore evolves dynamically while reed position follows instantaneous pressure. The fixed-load quadrature control is independent of the bore integrator. The continuous law and the distributed reference assume the same lay geometry. These results establish numerical agreement only. A physical follow-up needs measured blade trajectories, leakage and contact impulses. The [injected point law](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_reed_resolution.py) reproduced both baseline errors exactly and refuted RE02.

## Replay

Use fresh paths in one numerical environment. Exact baseline replay includes solver output and source digests.

```sh
python scripts/instrument_study.py luthier reed-resolution-study --output build/luthier2/RE02/before.json
python scripts/instrument_study.py luthier reed-resolution-study --baseline build/luthier2/RE02/before.json --output build/luthier2/RE02/after.json
```

Linux, Python 3.13.18, NumPy 2.5.5, SciPy 1.18.1.

| Report | SHA-256 |
|---|---|
| Before | `e32b4458cca87bef6f1551d5a7cb01641a7a791561a784beb3bb7f38eb7c4adb` |
| Paired | `01528b7456430529a72f08be5ade980b58b6762e2bf7db1c4f770785310c9e0b` |
