# WIND03 — Energy during reopening and slide reversal

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**WIND03, P54b, P13a and XA08 verified for isolated ideal packets and junctions.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_trombone_study.py) and [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_trombone_trial.py) use the same local fixtures on base `58ee04c`. [AIR04](luthier2-valve.md) retains its original verdict. Its static scattering junction is used only at fully open ports. All tests are opt-in numerical probes, with no changes to playback.

[Chimera Brass](luthier2-sources.md#chimera-brass) motivated the sealed path and twice-hand-travel check. [NESS Brass Interface](luthier2-sources.md#ness-brass-interface) suggested separating the bore and valve timeline. [PMS](luthier2-sources.md#pms) motivated the scattering power check. All three are concept references. No external code, geometry measurements or recordings were imported. [cppBrass](luthier2-sources.md#cppbrass) remains a separate moving-grid investigation.

## Frozen controls

Use 344 m/s, density 1.2 kg/m³ and 34,400 frames/s. These are fixed numerical assumptions with no temperature model. The reference planes are the two ends of the isolated route. All port powers are positive inward. Impedance is pressure divided by volume flow. These are time-domain calculations with real waves. The reference uses exact integer paths for the valve, pressure and flow continuity for the area step, and an analytical moving reflector for the slide.

Predict that storage and moving-boundary work account for the lost return and timing errors of stationary snapshots. Require correct exit end and frame, pressure and Doppler ratios within 1e−8, energy errors within 1e−12 J, time errors within 1e−10 s and port power errors within 1e−16 W. Require reduced errors on each comparison, preserve stationary and equal-area cases, and stop after one implementation.

## P13a and P54b — Stored return

Inject one 1 W frame at frame zero from the lead. Seal both ends from frame one until reopening at 95 or 155. Replay these same two gestures with 400 mm length and 6 mm radius, then 600 mm length and 8 mm radius. Compare zero loss with an amplitude decay rate of 85/s. A stationary AIR04 query on silent inputs at reopening reports zero stored energy, return and loss. The candidate advances one packet by one frame at a time, reflecting pressure with positive sign at a rigid seal. No valve actuation work or transition ramp is modeled.

The independent return time is the first whole traversal multiple at or after reopening. Odd traversals exit at the tail. At elapsed time t and amplitude loss rate b, remaining energy is exp(−2bt) divided by the frame rate in joules. Compare both the stored energy just before reopening and the energy delivered to the matched outlet. Every lossless case returned the full 29.070 µJ.

| Length (mm) | Reopen frame | Exit frame and end | Stored (µJ) at 85/s | Returned (µJ) | Lost (µJ) |
|---|---|---|---|---|---|
| 400 | 95 | 120 tail | 18.178 | 16.066 | 13.004 |
| 600 | 95 | 120 lead | 18.178 | 16.066 | 13.004 |
| 400 | 155 | 160 lead | 13.514 | 13.184 | 15.886 |
| 600 | 155 | 180 tail | 13.514 | 11.943 | 17.127 |

The same first exit frame can conceal opposite directions. The first two cases differ in pressure despite equal returned energy because their areas differ. Injecting a cleared return refuted the storage checks.

## XA08 — Unequal port areas

Set bypass-to-main area ratios to 0.25, 1 and 4 at 6 mm main radius. Pair a 1 Pa RMS incident wave at the main port with +1, −1, +0.5 and −0.5 Pa at the bypass. The equal-area control swaps pressures. The candidate scales each incident pressure by the inverse square root of its own characteristic impedance before orthogonal scattering and restores pressure afterward. For each port the difference of squared incident and outgoing pressures divided by local impedance must equal junction pressure times inward flow. The largest absolute net inward power fell from 6.165e−7 W to 2.118e−22 W. Equal-area controls agreed. Injecting the pressure swap failed only XA08.

## WIND03 and P54b — Moving boundary

Use a separate lossless ideal reflector at half the 1.2 m folded path plus hand displacement. A stationary 10 mm extension added 20 mm of travel. Move at 1 m/s for 10 ms then reverse for 10 ms. Launch 0.2 ms packets at 3, 7, 9 and 14 ms. Repeat with the hand fixed at zero. Each packet hits wholly within one constant-velocity segment. The 9 ms launch reaches the elbow after the reversal.

The stationary control freezes length at launch and assigns zero work. The reference solves the linear interception analytically. For elbow speed v positive away from the source and sound speed c, an action-conserving reflected packet has energy ratio (c−v)/(c+v). The candidate interpolates the crossing of the acoustic front and elbow on the frame grid, takes the ratio of incident to returned duration, and calculates work independently from the change in packet momentum multiplied by elbow speed. Require the packet energy change to equal that work.

Worst travel error fell from 10.29 µs to below 1e−16 s. Work on the packet changed from −1.159 µJ during extension to +1.166 µJ during contraction. Energy balance residuals stayed below 1.75e−18 J. These errors characterize the ideal linear-segment fixture. It omits air displaced by the slide, area changes at the bend, lip loading, packets straddling reversal and moving-grid artifacts. An interacting valve and slide under continuous excitation remains unmeasured.

## Replay

Use a fresh directory for each pair. Linux digests identify this run. The [tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_trombone.py) check deterministic replay, changed gesture rejection and independent solver replacements.

```sh
python scripts/instrument_study.py luthier trombone-study --output build/luthier2/WIND03/before.json
python scripts/instrument_study.py luthier trombone-study --baseline build/luthier2/WIND03/before.json --output build/luthier2/WIND03/after.json
```

* Before `0dce4161e1b009817258ec61d29524a817f16e21a282ff69ef9f9ee0352596a9`
* After `78e02bbbc60d1327fd3c16a0b302e8206c3db0d89d5b19fd0e7e68b3c2efe872`
