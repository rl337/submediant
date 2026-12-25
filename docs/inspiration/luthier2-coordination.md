# MOVE08, MOVE11, MOVE25 and P45a — which contacts need a free limb?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for synthetic actuator schedules and a reduced modal loss law.** Base `e5f0fa7`. [Player technique](luthier2-technique.md) motivates keeping authored frames separate from predicted contacts. [Darbuka Plugin](luthier2-sources.md#darbuka-plugin) inspired independent touch position and pressure. No upstream source, coefficients, recordings or motion capture entered the study. The figures below are local numerical checks. The exercise makes no claim about human limits or a real drum's attenuation.

## Frozen comparison

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_coordination_study.py) uses the [MOVE01 planner](luthier2-limb.md) on event-only triggers at 24 kHz. It keeps the initial right-hand cycle in MOVE25. A left tap with a subsequent hold and a pedal closure each occupy just one frame in the comparator. Preserve every requested event and assignment. The independent reference enumerates every allowed combination with pairwise interval tests. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_coordination_trial.py) derives occupied intervals and predicts contact times in a diagnostic copy, then runs the existing planner in blocks of 1, 127, 512 and 8192 frames. No automatic retiming or playback changes.

Predict fewer incorrect feasibility decisions separately for hands, feet and joint timing. Require every assignment and first conflicting ID to agree across blocks. Require exact free frames, overlap and the complete joint timing vector. For P45a reduce incorrect modal rows and meet the absolute 1e−9 energy bound for every partial, including zero pressure. MOVE08 also requires P45a. Run one candidate.

| Check | Cases | Incorrect before | Incorrect after |
|---|---:|---:|---:|
| MOVE08 hand availability | 6 | 2 | 0 |
| MOVE11 pedal transfer | 8 | 4 | 0 |
| MOVE25 joint timing and feasibility | 12 | 3 | 0 |
| P45a partial energy | 12 | 8 | 0 |

## Hand damping and partial energy

A left tap at frame zero remains on the head for 480 or 1920 frames. A right-hand strike follows at frame 120. Allow 240 frames of recovery after the hold. Left-hand release for a new stroke is therefore at frame 720 or 2160. Both one-frame-early attempts failed. Both exact-boundary and both one-frame-late attempts succeeded.

Measure the right-hand impulse alone at radius 0.45. Ignore any excitation from the initiating left tap. Independently place a finger at radius zero or 0.75. Both patches have radius 0.05 in head radii at angle zero. Retain the eight cosine projections of [HIT03](luthier2-contact-results.md#hit03--finite-tom-strike) at that angle. For touch projection q and normalized load L of 0, 0.5 or 1, assume amplitude decay of 2 + 20 L q² per second, independently per mode. Compare squared amplitudes at release against order-20 disk quadrature with analytical decay. The comparator uses zero added damping at identical elapsed time. The candidate uses the injected analytic disk projection and advances each amplitude once per frame. Coupling between partials, static detuning and pressure calibration remain open.

The maximum absolute error was below 3.18e−13. After 75 ms of decay the unloaded lowest mode retained 0.4620 normalized energy. Full central loading left 0.0135 while the outer touch left 0.3087. For the first angular order the center preserved 0.9659 and the outer touch left 0.1720. The same dwell thus changed two partials differently depending on position.

## Shared feet

Close the hat at zero with the left foot. Keep pressure for 720 frames. The right foot strikes the first kick at frame 120. The left foot needs 720 additional frames to transfer to an independent secondary kick pedal. A co-located linked control needs zero transfer frames after releasing pressure. This declares the linkage capability without modeling its dynamics. Test secondary strikes at frames 719, 720, 1439 and 1440. The time still required was respectively 721, 720, 1 and 0 frames on separate pedals and 1, 0, 0 and 0 on the linked setup. [Injecting instant transfer](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_coordination.py) refuted only MOVE11.

## Coordinated repetitions

Start with a prepared right-hand stroke at zero and a 1200-frame recovery. Author a left-foot closure, a right-foot kick and a second hand stroke at 1080, 1140 and 1200. Change only that hand between left and right. Calibration gives neutral-clock actuator delays of +4, +8, +12 and −4 frames for left foot, right foot, left hand and right hand. The comparator assumes zero delay. Supply a common measured clock displacement for the last three events in each synthetic repetition. Hold out six displacements of −12, −4, 0, +4, +8 and +16 frames. The frozen joint target vectors use this same additive law. This tests propagation and occupancy rather than learning a player model.

All twelve predicted triples matched exactly. The kick lagged the hat by 64 frames under both stickings. The second hand lagged the kick by 64 frames on the left and 48 on the right, against an authored offset of 60. The first three right-hand repetitions missed recovery. No left-hand repetition did. The diagnostic preserves these conflicts without deleting strokes. Calibrating common timing errors or their covariance for performers needs synchronized independent data.

## Replay

Use fresh output paths. The SHA-256 values below identify the Linux reports.

```sh
python scripts/instrument_study.py luthier coordination-study --output build/luthier2/MOVE25/before.json
python scripts/instrument_study.py luthier coordination-study --baseline build/luthier2/MOVE25/before.json --output build/luthier2/MOVE25/after.json
```

* Before `130e826154aec1483ca79f2723e71af7ee779f863cb38c39e0d44028a64da682`
* After `e65eb0cf3af04d864d2028a5cd49484e4d67c2602e9c9050992410b9b2eff0da`
