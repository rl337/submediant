# MOVE17–19 — Hair travel, coordination and bow lift

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for 31 local numerical cases.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bow_travel_study.py) on base `e5f0fa7` preserves the [native cello performer](../../src/submediant/bowed_performance.py) assignments, shared gestures and transitions. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bow_travel_trial.py) adds motion diagnostics following the [technique questions](luthier2-technique.md#technique-comparisons). It uses the [RB01 ribbon](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_ribbon_trial.py) also used by [STR06](luthier2-shear.md). The [MOVE15](luthier2-fretting.md) distinction between an accepted event and a feasible finger schedule motivates the landing check. No external data, code or recordings were imported. Playback is unchanged.

Freeze the native plans and synthetic reference before implementing the motion sweep. Stop after one implementation. Require exact event labels and frame counts, equal position in mm, agreement within 1e−9 for angles in radians, load vectors in N, duty and normalized quadrature, and identical outputs at 127, 512 and 9600 frame partitions. Use 24 kHz throughout. The first two tests establish agreement with hand-calculated controls. Native event acceptance supplies no position or fingering estimate.

## MOVE17 — Nine travel cases

Use a 600 mm hair span from frog to tip. Start at 60, 300 or 540 mm. Each of two consecutive 4800-frame gates travels 120 mm at 600 mm/s, with down positive. Keep native pressure at 0.6. A velocity drop from 0.8 to 0.2 within the same stroke tests an amplitude change. A separate up stroke tests a reversal.

The slur and dip both ended 240 mm farther along the hair. Reversals ended where they started. All three tip starts exceeded the available length on the first step beyond frame 2400, even the reversal that ended back inside the span. No other start exceeded the span. Retain the requested path after overrun to expose that difference. There is no automatic repositioning or claim about frog-to-tip sound changes.

## MOVE18 — Six two-hand schedules

Use one stroke across two notes with velocities 0.8 and 0.2. Sequential notes have a native 216-frame handoff. Prescribe 0.14 radians per adjacent string and a maximum of 20 radians/s, so 0.18 radians are available. The adjacent crossing passed, but skipping a string required 0.28 radians. Require a second finger to land at least 120 frames before contact. A 24-frame delay and a 119-frame lead both failed. For a double stop use different stopped intervals on adjacent strings and require distinct fingers. Reusing the first finger failed. These are authored limits, without a full hand span or force model.

All six schedules passed native event assignment. The motion check identified the four expected conflicts. Simultaneous adjacent notes used one 120 mm trajectory, with 0.3 N per support at equal gaps and equal stiffness of 2000 N/m. The 0.6 N total is a fixture assumption independent of note strength. Crossings used 240 mm and a single loaded support at a time.

## MOVE19 — Sixteen lift and transfer cases

Resolve a 240-frame sautillé gate and a later pizzicato on the same string. Compare two lift heights and two additional transfer delays at four initial phases spaced by a quarter cycle. For prescribed gravity 10 m/s² the analytical flight duration is twice the square root of twice height divided by gravity. At 0.5 and 2 mm this gives 480 and 960 frames. The candidate steps height and velocity until the first return within 1e−12 m. Contact duty counts the 240 frames of dwell divided by dwell plus flight, independent of the subsequent hand transfer. Measured duty fell from one third to one fifth.

After flight allow another 288 or 576 frames before the pluck. During this entire free interval a 110 Hz mode decays at 4 per second in amplitude. Compare the per-frame complex rotation and decay to the exact final sine and cosine quadratures. The reset comparator discards both quadratures. Require lower Euclidean error than reset in every cell. The reset error was at least 0.774 and the carried error below 5e−14. [Injecting a reset](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_bow_travel.py) refuted MOVE19 alone.

This is prescribed free motion up to the instant before the pluck. The landing ends the bow flight without another impulse. It does not simulate recapture, acoustic radiation, pluck force, or a trained player's coordination.

## Replay

Use a fresh report directory. SHA-256 values identify this Linux run.

```sh
python scripts/instrument_study.py luthier bow-travel-study --output build/luthier2/MOVE17/before.json
python scripts/instrument_study.py luthier bow-travel-study --baseline build/luthier2/MOVE17/before.json --output build/luthier2/MOVE17/after.json
```

* Before `5adfc40433a729e31501459eeb243da215808375df70157bd48cecb41411ac04`
* After `a693f381f3344e415aea69996238285f58d2d168d8d1ae6ffee7366a2299e4d7`
