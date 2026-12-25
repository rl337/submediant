# STR05 — Bass fingerboard clearance and decay

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for one damped mode.** A release of 1.03 mm struck a stationary board but missed one retreating at 5 mm/s. At 2 mm, impact removed an additional 37.17% of the starting energy by 80 ms with the fixed board and 29.51% with retreat. Seven free cases remained free. All seven crossings occurred within 0.176 frame of the analytical prediction.

## Frozen comparison

[PMS bass](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bass.rs#L1-L20) motivated separating the board from the pickup. [STR02](luthier2-landing.md) supplied the native damped coordinate. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_collision_study.py) used that unchanged free solution, with local synthetic controls and no recordings. The legacy bass recipe does not expose displacement at a fret.

Release 12 g at rest from the negative side of a 55 Hz mode with amplitude loss 1.5 per second. Sweep 0.50, 0.95, 1, 1.03, 1.12, 1.5 and 2 mm with 1 mm initial clearance. Run each against a fixed gap and a gap increasing by 5 mm/s. On the first positive lobe find the maximum of displacement minus gap, then solve for its first zero. Later lobes cannot exceed this maximum. Record energy and position at 80 ms without an obstacle.

Require first impact within one 24 kHz frame, positive impulse and less final energy than the free solution for every crossing. Require no contact and normalized position and energy errors below 1e−8 when free. No tensile force is permitted. Halving the step must move final energy by less than 1e−5 of starting energy. Reject an unresolved release at the observation boundary.

## Intervention

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_collision_trial.py) uses fourth-order Runge–Kutta at 48 and 96 kHz. Repulsion in newtons equals positive penetration in metres to power 1.5 times 10⁶, multiplied by one plus 1.8 s/m times positive relative approach speed. Read the first nonzero force and sum force times step for impulse. The largest refinement change was 1.11e−6 of starting energy. An injected 5 mm gap missed all seven predicted contacts.

The retreating stop moves normally at one location. Revisit with a spatially resolved two-axis string and measured board relief before interpreting slides, slap or behind-the-stop energy transfer. This does not complete P08a or change playback.

## Replay

```sh
python scripts/instrument_study.py luthier collision-study --output build/luthier2/STR05/before.json
python scripts/instrument_study.py luthier collision-study --baseline build/luthier2/STR05/before.json --output build/luthier2/STR05/after.json
```

Before SHA-256 `72e1840b51f629b1b8dd6bc82c2db277fccae2a9bcd3ecdfd5e972a8ec3509e2`. After SHA-256 `b75af560214acc10835ccecc0138bf10419a6daa281bf114be640983c7f46c5e`.
