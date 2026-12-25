# MOVE23, MOVE24 and P43 — wind gestures between events

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in 44 local synthetic cases.** [MOVE23 and MOVE24](luthier2-technique.md#technique-comparisons) motivate independent control trajectories. [OpenWInD](luthier2-sources.md#openwind) inspired following multiple bore peaks. [Chimera Brass](luthier2-sources.md#chimera-brass) suggested separating slide travel from acoustic path change. [Aulos](luthier2-sources.md#aulos) motivated retaining pressure during re-entry. These are concept references only. No upstream code, geometry, recordings or measured player motions entered the study.

On base `0a35645`, the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_wind_gesture_study.py) freezes three explicit event-only controls. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_wind_gesture_trial.py) uses separate motion clocks. Require fewer erroneous rows per question, all observations within tolerance, exact register labels and frames, reproducible pad snapshots and identical envelope measurements with 127-frame and whole-run partitions. Stop after one candidate. All state is per probe. No playback path changed.

## MOVE23 — Pad order

At steady unit volume flow, reuse [WIND04](luthier2-vent.md) at 344 m/s with a cylindrical 430 mm tube, zero inlet compliance and 4 mm hole radii. Open the port at 75 mm and close the one at 280 mm with 8 ms linear area ramps. Start both together or stagger either by 8 ms. Keep the two remaining holes open. Observe at 2 ms intervals from 0 through 16 ms. The instantaneous comparator uses the destination state at every snapshot.

Compare the two moving ports' combined open area within 1e−9 mm² and first impedance peak within one 0.5 Hz bin of the independent nodal solution. Use hand-tabulated quarter-area checkpoints for the reference. The candidate uses elapsed time and upstream pressure-flow transfer. At a fixed 600 Hz excitation, label the closer of the first two impedance maxima as a register proxy. These are passive snapshots. They do not establish played pitch, lock or dynamic leakage flow.

| At 8 ms | Moving open area (mm²) | First peak (Hz) | Closest register |
|---|---:|---:|---:|
| Open first | 100.531 | 590.625 | 1 |
| Together | 50.265 | 570.125 | 1 |
| Close first | 0 | 319.125 | 2 |

All paths ended at 570.125 Hz. Only closing first selected the upper peak, at 4, 6 and 8 ms. Incorrect rows fell from 20 to zero out of 27.

## MOVE24 — Slide return and attack

Move the hand 35 mm at 0.875 m/s over 40 ms. With twice that path increment the 430 mm tube reaches 500 mm at frame 960 of the 24 kHz clock. The destination quarter-wave frequency is 172 Hz. Cross immediate versus 40 ms tongue release, continuous versus interrupted breath until 40 ms, and immediate versus 40 ms lip retuning. The control snaps to the final length and plays the intended register immediately.

The first packet launches when both tongue and breath permit. Compare [WIND03](luthier2-trombone.md) front tracking to the analytic return from a moving or stationary elbow within 1e−9 s. A separate reduced model advances two modal pressure amplitudes, each relaxing toward 1 Pa when selected or zero otherwise with 8 ms time constant. Before the lip change drive the upper mode, then drive the fundamental. Reference crossings occur 8 ln(2) ms after selection for an initially empty mode. Measure the first frame reaching 0.5 Pa and the upper envelope at physical arrival within 1e−8 Pa. An intermediate lock here means only an upper threshold crossing. No autonomous lip feedback, slide radiation or pitch capture is implied.

Continuous supply and immediate tongue release gave first return at 1.25319 ms. Delaying either gave 41.45349 ms. Only an immediate launch with late lip retuning reached the upper threshold. Its first onset was frame 134 and intended onset 1094, with 0.99326 Pa left in the upper mode at arrival. Immediate retuning without interruption reached the intended threshold at frame 134. All interrupted cases reached it at 1094. Incorrect rows fell from eight to zero.

## P43a and P43b — Pipe memory

Start from steady 1 Pa mouth and pipe envelopes. Compare gaps of 4, 16 and 160 ms at fixed fingering. The cold control starts a fresh 20 ms pipe envelope with full supply at release. For P43a retain the previous state with the tongue shut and breath held. The residual is exp(−gap/20 ms) Pa. Check pressure immediately before release and 4 ms after. For P43b compare this gesture with suppressing breath or muting only the output. Supply targets 1 or 0 Pa, mouth pressure follows it with a 5 ms time constant, pipe pressure follows gated mouth pressure with a 20 ms time constant. Gain affects only the observed pressure.

The candidate integrates both envelopes by fourth-order Runge–Kutta at 24 kHz. Compare within 1e−8 Pa against the two-pole step response 1 − (20 exp(−t/20) − 5 exp(−t/5))/15 for time t in ms and superpose the falling and rising steps. At a 16 ms gap, mouth and pipe pressures were respectively 1 and 0.44933 Pa with tongue closure, 0.04076 and 0.58552 Pa under breath interruption, and 1 and 1 Pa under muting with observed pressure zero. At 160 ms of closure the retained pressure was still 0.00033546 Pa. Incorrect tongue rows fell from three to zero, and over all three gestures from nine to zero. The model omits phase and oscillatory reed motion. It cannot predict a real discontinuity or determine an acceptable reset threshold.

The [injected control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_wind_gesture.py) substitutes final pads, immediate lip timing and output muting. All four questions refute that substitution.

## Replay

Use fresh paths. The hashes identify the Linux reports.

```sh
python scripts/instrument_study.py luthier wind-gesture-study --output build/luthier2/MOVE23/before.json
python scripts/instrument_study.py luthier wind-gesture-study --baseline build/luthier2/MOVE23/before.json --output build/luthier2/MOVE23/after.json
```

* Before `f3fe85764b6a7f044b8f4a64c119c90caa31e38d06d778400f19f434ec6fd193`
* After `a03c0aa9e736e2fe9505cbdc61be29887a9f08b66c60b5e4c4e29ea15f098543`
