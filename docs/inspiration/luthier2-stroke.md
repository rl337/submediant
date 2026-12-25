# MOVE04, MOVE06 and MOVE07 — Which strokes produce which contacts?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in 32 synthetic cases.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_stroke_study.py) at base `0a35645` freezes three reduced controls and independent targets. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_stroke_trial.py) evaluates one candidate per question at 24 kHz. All inputs are local. The [technique plan](luthier2-technique.md#technique-comparisons), [HIT03 membrane](luthier2-contact-results.md#hit03--finite-tom-strike) and [MOVE05 rebound](luthier2-rebound.md) supply the questions and existing numerical components. No external implementation, recording or human measurement entered the study. Playback is unchanged.

Require fewer incorrect cases in each grid and no remaining differences beyond the declared tolerances. Preserve exact command identities, contact counts, rounded frames and conflict labels. Allow 1e−9 m or rad on posture observables, 1e−8 on signed modal projections and 1e−6 N·s on impulses. Repeated contacts must agree across 127 and 512 frame blocks.

| Comparison | Cases | Incorrect before | Incorrect after |
|---|---:|---:|---:|
| Projected crossing versus 3D shaft collision | 8 | 3 | 0 |
| Head and independent rim triggers versus one- and two-stick geometry | 18 | 9 | 0 |
| Authored contacts versus repeated tip flights | 6 | 3 | 0 |

## MOVE04 — Shaft clearance

Use x right, y forward and z up, with the origin between the open-handed grips at snare level. Both 300 mm long shafts have 7 mm radius. The hat and snare tips are at x = −90 and +90 mm respectively, y = 300 mm. Open-handed grips lie directly behind each target at y = 0. Crossed grips lie at the other target's x and y = 60 mm. Each shaft translates vertically over 1200 frames. The hat descends from 80 mm to a stand height of 8, 14, 20 or 60 mm. The snare descends from 40 mm to zero. Track wrist travel at the grips. Assign half the hat shaft's horizontal bearing to torso yaw as a prescribed sharing rule.

The control flags all projected crossings. The candidate finds closest points in plan by least squares and sweeps their 3D distance. The independent check uses midpoint separation at a crossing and the 180 mm lateral spacing for parallel sticks. Minimum height difference is the smaller of stand height and 40 mm. Crossed clearances after subtracting diameters were −6, 0, 6 and 26 mm. Only negative clearance counted as overlap. The open paths were clear. Hat travel decreased from 72 to 20 mm as the stand rose, snare travel stayed 40 mm, and yaw was −0.321751 rad crossed and zero open. These fixed approaches exclude horizontal transitions, arm collisions and individualized posture.

## MOVE06 — Head and rim timing

Move the tip along one radius of a 180 mm head to 0, 50 and 85 percent of radius. Hold normal speed at 2 m/s. Use a circular contact patch of radius 5 percent of head radius. Compare HIT03's eight signed mode pairs against order-20 disk quadrature. Vary shaft angle separately, using rise/run slopes of 0, 0.1 and 0.2. The lower surface runs radially outward toward a rim 5.4 mm above the head. At nominal head contact the shaft's vertical gap is slope times remaining radial distance minus rim height. Divide by normal speed for signed rim delay.

| Radius fraction | Slope 0 | Slope 0.1 | Slope 0.2 |
|---|---:|---:|---:|
| 0 | −65 | 151 | 367 |
| 0.50 | −65 | 43 | 151 |
| 0.85 | −65 | −32 | 0 |

Entries are rounded frames after head contact. The control only reports an explicitly triggered rim. At every position and slope repeat with an independent coincident rim command on a second stick, treating the first as head-only. These controls and the one-stick zero-delay case coincide in time yet retain different stick counts. Modal weights varied with position and were unchanged by shaft slope at fixed footprint. These are nominal plane intersections. Negative delay means the rim would intercept the descent first. Whether both contacts occur under reaction forces remains open.

## MOVE07 — Tap ancestry

Each command declares a hand, initial frame, speed and drive duration. The comparator schedules one hit per command. The trial chains MOVE05 flights at zero drag while elapsed frames remain below the drive duration. A 40 g tip rebounds at 0.6 of incoming speed and accelerates down at 24 m/s². The independent reference at incoming speed v in m/s gives contact n starting at n = 0 after 3000v(1−0.6ⁿ) frames, with impulse 0.064v × 0.6ⁿ N·s. Overlap is the shared part of adjacent 20 ms observation windows. It measures temporal proximity only.

A single stroke stopped after 120 frames. A 0.6 m/s left grace stroke followed by a 1 m/s right accent 240 frames later produced 240 frames of overlap. Two independent commands 1200 frames apart at 1 and 0.6 m/s reproduced the timing and impulses of one 1 m/s command held for 1440 frames. Source indices remained [0, 1] versus [0, 0]. Holding for 2520 frames produced a four-contact buzz with gaps 1200, 720 and 432 frames. Impulses fell from 0.064 to 0.013824 N·s and the final windows overlapped by 48 frames. Starting the other hand's buzz 600 frames later yielded eight contacts with two commands. The [injected drive cutoff](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_stroke.py) failed MOVE07 alone.

## Replay

Use fresh output paths. SHA-256 values identify the Linux run.

```sh
python scripts/instrument_study.py luthier stroke-study --output build/luthier2/MOVE04/before.json
python scripts/instrument_study.py luthier stroke-study --baseline build/luthier2/MOVE04/before.json --output build/luthier2/MOVE04/after.json
```

* Before `592adbaf42a8aede59bed0919e95be0f2ef0bf14403234ebe53a9d0b9246d32f`
* After `555b61b2ac02f26def1a5894a28393085d8fd4ebf4ff3c01cb37e954f07db8bf`
