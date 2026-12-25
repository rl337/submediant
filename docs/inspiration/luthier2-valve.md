# AIR04 — Where does the missing valve power go?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

See [RE03](luthier2-peak.md) for the subsequent detector study on unchanged responses.

## Frozen hypothesis

A lossless junction that returns differential branch motion will conserve power at every opening. It will also reduce aggregate peak error against an independently solved two-route bore compared with crossfading the two endpoint responses. This compares numerical models of a specified geometry. Submediant has no production trumpet valve to benchmark.

* Sweep 101 static slide area fractions in increments of 0.01. A 6 mm radius main bore splits after 310 mm into a 200 mm bypass and a 400 mm slide, then rejoins for 490 mm. Scale each route's entire area by its fraction. Treat a zero-area route as disconnected. Use 344 m/s, 1.2 kg/m³, a resistive load of one ninth the main characteristic impedance and no wall losses.
* At an isolated merge apply branch pressures (1, 1), (1, −1), (1, 0.5) and (1, −0.5) Pa RMS with no incident main wave. Compare the absolute relative change in summed incident power with and without retaining returned waves. Require residual at most 1e−9 for every trial.
* Drive the full bore with unit volume flow. Compare the first three strict inlet impedance magnitude peaks in frequency order, 20.25–999.75 Hz every 0.5 Hz. Require exact sampled peak bins, complex relative L2 error at most 1e−8 at every opening, and reduced mean absolute peak error over the 99 intermediate openings. Require the reference at both endpoints to agree with the native single cylinder within 1e−9 relative L2 before comparing. Missing peaks or incompatible evidence leave the study inconclusive.

## Evidence and intervention

[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/trumpet.rs#L1100-L1116) motivated the power test. [Chimera Brass](https://github.com/Alchemist-Aloha/Chimera-Brass/blob/bae38435424bce955c88c377db1a4185c93597cd/src/dsp/bore.js#L64-L86) prompted separate common and differential inputs. The [calcimp-python example](https://github.com/Yoshinobu-Ishizaki/calcimp-python/blob/2f31dd9bf51315858ff46847012564eece89e164/sample/trumpet_valve.xmen#L1-L32) suggested splitting and rejoining the routes. All dimensions, observations and solvers are local.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_valve_study.py) first used the [unchanged cylinder solver](luthier2-bore.md) on each endpoint. We added a control that linearly mixes those impedances by area fraction. At the isolated merge it passes the weighted sum of pressures to the main line and discards the remaining motion. The independent geometry calculation solves all four pressures simultaneously by summing outward volume flow at each node. The inlet convention follows [AIR01](luthier2-holes.md). Both endpoint impedances agreed with the straight cylinder within 1e−9 relative L2.

After freezing these observations the [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_valve_trial.py) used traveling waves with pressure divided by the square root of characteristic impedance. Their squared magnitude is power in watts. At each junction let d contain the square roots of the three port areas relative to the main bore. Since their relative areas sum to two, the scattering matrix d dᵀ − I is orthogonal. Propagate waves through both paths and solve for all repeated returns including the foot reflection of −0.8.

## Outcome

**Refuted under the frozen rule.** Both endpoints failed exact peak matching. The other 99 openings met all criteria. The 404 power tests passed with worst residual 4.44e−16. At half opening the crossfade discarded 100% of the power of equal and opposite inputs. The candidate returned it to the two routes, keeping the main port silent. The largest complex relative L2 error over all 101 openings was 1.51e−12 or less. Interior peak mean absolute error fell from 87.99 Hz to zero on this grid. This metric counts peaks in order, so a spurious early peak can displace all later matches.

| Slide fraction | Reference peaks (Hz) | Candidate peaks (Hz) |
|---|---|---|
| 0 | 86.25, 258.25, 429.75 | 257.75, 601.75, 774.25 |
| 0.5 | 78.75, 239.25, 371.75 | 78.75, 239.25, 371.75 |
| 1 | 71.75, 215.25, 358.25 | 71.75, 214.75, 358.25 |

**Exploratory sensitivity check.** The 1 m tube has true maxima at 86, 258 and 430 Hz. The 1.2 m tube has its second maximum at 215 Hz. Each sits exactly between two grid points. A strict maximum detector can choose either bin or skip the peak entirely under floating point rounding. The [grid test](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_valve.py) translated the grid down by 0.125 Hz with both solvers unchanged. All 303 peak bins then matched, including 86.125, 258.125 and 430.125 Hz at zero travel. Worst complex error was below 2.77e−12. This check explains the failure without revising the verdict. A subsequent protocol should explicitly handle tied maxima before testing fixed-valve lip sweeps.

This comparison excludes loss at real constrictions, air trapped during switching, transient motion and lip feedback. Use the conservation control for follow-ups. Playback is unchanged.

## P54a — Common and differential power

**Verified for static constrictions.** Each equal-magnitude input pair supplies 0.274 µW. With common pressure the crossfade passed all power to the main port at 25%, 50% and 75% slide area within 3e−16 relative error. With opposite pressure it lost 75%, 100% and 75% respectively. The lossless junction sent those fractions back along the branches and transmitted the remainder. The total power residual at these three settings stayed below 3e−16. This checks the differential cancellation suggested by Chimera Brass. We did not simulate Chimera’s closure timing.

## P61a — Individual assembled tubes

**Verified for both route endpoints.** Compare the full complex inlet curve against [WIND01](luthier2-bore.md) on a single cylinder assembled from lead, selected route and tail. At 0% the 1.00 m bypass assembly gave relative L2 errors of 4.78e−15 for the nodal reference and 2.20e−15 for scattering. At 100% the 1.20 m slide assembly gave 8.23e−15 and 7.94e−15 respectively. All meet the 1e−9 endpoint tolerance. The [endpoint test](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_valve.py) additionally compares each complex sample. This addresses connectivity independently of peak detection and does not validate the upstream file parser.

## Replay

Use fresh paths. The strict ties make the exact verdict sensitive to floating point libraries. Report hashes identify the original run.

```sh
python scripts/instrument_study.py luthier valve-study --output build/luthier2/AIR04/before.json
python scripts/instrument_study.py luthier valve-study --baseline build/luthier2/AIR04/before.json --output build/luthier2/AIR04/after.json
```

| Report | SHA-256 |
|---|---|
| Before | `afebeb18c474e8b841e2b5376b3589e6f5f0258d6f2050f2753578cbfedd1b19` |
| After | `b6e92df29581eff4403c515f386f7e8e3c1c1cb28ab0a988e5e43d02ce2f72cd` |
