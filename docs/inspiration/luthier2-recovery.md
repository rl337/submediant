# MOVE12 and MOVE26 — When can the next strike land?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Both verified against synthetic schedules.** Delaying hat closure until physical contact corrected all 24 early ring chokes. A separate effort state per hand reproduced all 288 movement targets. These tests check scheduling and numerical agreement. They do not establish human fatigue rates, perceived realism or changes to production playback.

The [technique comparisons](luthier2-technique.md#technique-comparisons) motivate both questions. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L594) motivates damping an already moving voice, via [MOVE10](luthier2-pedal.md). We reuse Submediant's pedal motion, [MOVE02 reach](luthier2-reach.md) and [MOVE05 rebound](luthier2-rebound.md). All movement schedules and effort coefficients are local assumptions. No external data, code or audio was imported.

## MOVE12 — Contact time versus command time

Hypothesis — Stepping the pedal through its 4 mm gap should resolve simultaneous controls and strikes and choke the ringing hat at physical contact without disturbing another hat. Require fewer wrong rows and exact agreement for voice profiles, spans, choke frames and event order.

At 24 kHz the primary hat first rings at frame 120. The baseline commands closure at frame 600. The independent target adds gap divided by speed, giving contact at frame 984 or 728 for 0.25 or 0.75 m/s. Hold for 5 or 60 ms. Strike both hats one frame before, at and one frame after contact or lift. Controls must take priority on ties even when strikes arrive first in the input. The hat is closed from contact up to but excluding lift. Allow 120 frames of choke decay.

The trial schedules native position events using the stepped MOVE10 silent trajectory. Wrong ring spans fell from 24 to zero, incorrect test voices and event orders each from 12 to zero. All 24 secondary voices stayed open in both runs.

## MOVE26 — Recovery across repeated movements

Hypothesis — A decaying effort state should predict range, lateness, rebound apex and first impulse better than a fresh hand on each command. Require fewer wrong rows, exact frame counts, absolute errors at most 1e−8 in mm, m and N s, identical results grouping commands into 127 and 512 frame blocks, and strictly increasing initial impulse with rest in every second bout.

Alternate hands at half the per-hand period of 100 or 140 ms. Each hand makes six movements, rests an additional 0, 240 or 960 ms and repeats. Swap the 240 and 180 mm assignments for the mirror. Keep the movement budget fixed even after rest. The baseline allows 480 frames for recovery, 3 m/s travel and 2 m/s incoming stick speed. The reference sums prior same-hand distances in metres times 0.5, each decaying exponentially with a 400 ms time constant. Divide both speeds by one plus this load. Compare analytical reach and ballistic predictions to recursive load updates driving the numerical rebound solver.

Wrong rows fell from 264 to zero. All eight combinations of hand, period and mirror recovered monotonically. For the first right-hand stroke after six 240 mm moves at 100 ms intervals, the baseline always gives 240 mm, zero lateness, 30 mm apex and 0.128 N s.

| Extra rest (ms) | Range (mm) | Late (frames) | Apex (mm) | Impulse (N s) |
|---:|---:|---:|---:|---:|
| 0 | 180.69 | 631 | 17.01 | 0.09637 |
| 240 | 203.37 | 346 | 21.54 | 0.10846 |
| 960 | 233.06 | 58 | 28.29 | 0.12430 |

## Replay

At base `494185c` the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_recovery_study.py) was frozen before implementing the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_recovery_trial.py). Native CLI replay matched the frozen bytes. The [injected control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_recovery.py) removes travel and effort memory, restoring both original error counts and refuting both hypotheses. Altered target evidence is rejected.

```sh
d=$(mktemp -d)
python scripts/instrument_study.py luthier recovery-study --help
python scripts/instrument_study.py luthier recovery-study --output "$d/before.json"
python scripts/instrument_study.py luthier recovery-study --baseline "$d/before.json" --output "$d/after.json"
sha256sum "$d"/*.json
```

Linux SHA-256 under `build/luthier2/MOVE12/`

- `before.json` — `30a0d3faf4dd3fb501df79ca433a4cfc0d640a6e0e890c8c482bf91502dd8051`
- `after.json` — `8c3b823f729611cabd661e5afc2c8457a7dd2e47631d831cefe5e8bcf98be1aa`
