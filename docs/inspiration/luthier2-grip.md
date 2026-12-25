# MOVE22, XK12 and P38a — Where can a mallet land, and what does that excite?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen on 134cd57

One paired run per question with no fitting. All fixtures are local analytical or prescribed controls. Preserve [MAL-03](../requirements/mallet-performance.md#mal-03-strike-clock-and-scopes) and production playback. Use exact event labels and frame counts. Compare amplitudes in their stated units. Missing comparisons invalidate the study.

* **MOVE22** — Test whether independent hand recovery, center travel and grip opening predict playable transitions missed by the existing score validator. Start the left and right hands at −160 and 160 mm. Strike the left inner mallet first. Compare a second left strike to an alternating right strike on seven bars spaced 40 mm apart after 30, 70 or 140 ms at 24 kHz. In the two-mallet case each tip coincides with its hand. With four mallets open both hands initially to 80 mm and change the active span to 40, 80, 120 or 160 mm. Allow 20 ms recovery after a hit, 2400 mm/s hand travel and 800 mm/s span change concurrently after recovery. Require 16 mm projected separation of opposing shafts at equal depth throughout linear motion. Permit a free outer mallet on the moving hand to damp the first bar if aligned on arrival. Apply 20 ms of additional energy loss at 80/s. Require fewer wrong acceptance decisions, exact classification against the discretized travel and shaft reference, zero timing errors and residual energy fractions within 1e−9. Require both blocked and reachable transitions, a damping event and a collision.
* **XK12** — A torsional coordinate should reproduce the odd component missing from a bending-only response. Mirror lateral impacts at ±6 and ±12 mm across pickups at 0 and ±9 mm. Apply 1 mN·s to a section represented by two 20 g masses at ±12 mm. Use symmetric and antisymmetric modes at 440 and 1310 Hz and 96 samples at 24 kHz. Compare with an independent two-mass matrix evolution. Require lower peak absolute velocity error, all errors ≤1e−9 m/s, unchanged even response, zero centered odd response and opposite nonzero torsion off center.
* **P38a** — Predict that Submediant's free-bar shape weights recover nodal zeros more accurately than a rounded-ratio position rule. Compare the first four uniform bar modes at every internal node and ±1% of length. Use centered symmetric and antisymmetric free-beam solutions as targets. Require smaller worst error on each mode and maximum absolute squared weight error ≤1e−8, including flanks.

## MOVE22 — Verified on prescribed trajectories

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_grip_study.py) constructs [MalletScore](../../src/submediant/mallet_performance.py) pairs at 60 bpm. All 210 passed the existing simultaneous-strike and bar checks. The comparator assumes immediate readiness, no collision and no extra loss when the score contains no such semantics. These are deliberately simplified controls. The target expands allowed travel frame by frame and tests gaps on a 17 × 17 grid in travel time and projected shaft depth. Only the active hand moves. The opposing inner shafts are closest. Their signed separation is bilinear, so the grid includes every extremal corner.

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_grip_trial.py) uses [MOVE02](luthier2-reach.md) twice, taking the slower of the span and hand clocks. The resting right hand starts recovered. The first strike is at −160 mm with two mallets and −120 mm with four. The second strike ranges from −120 to 120 mm. The trial checks final inner spacing because the initial pose is clear and projected movement is linear. At the seven accepted landings where the moving outer tip aligned with the ringing bar, iterating the damping law for 480 frames left 0.201897 of the otherwise remaining energy. Unaligned and blocked moves preserved full energy.

| Mallets | Final span (mm) | Same hand feasible / 21 | Alternating feasible / 21 |
|---|---:|---:|---:|
| 2 | 0 | 10 | 12 |
| 4 | 40 | 9 | 10 |
| 4 | 80 | 11 | 13 |
| 4 | 120 | 10 | 11 |
| 4 | 160 | 6 | 6 |

Acceptance errors fell from 112 to zero. The solver agreed on all ready frames, 104 late moves and 24 projected collisions, including 16 with both issues. The assumptions omit height, wrist rotation and crossed grips. These findings establish internal timing and geometry consistency only.

## XK12 — Verified for a symmetric section

[Pajupilli's bars](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L108) motivated separating lateral torsion from bending. The local comparator excites translation alone. The target distributes the impulse linearly between the rails, propagates their coupled displacement and velocity by a matrix exponential and interpolates pickup velocity. The coupling spring gives the odd mode its higher frequency. The trial separates net impulse and angular impulse, then multiplies angular velocity by pickup offset. The moment of inertia is total mass times squared rail radius.

Across 12 traces, the peak error fell from 0.01875 to 8.47e−16 m/s or less. Mirroring the strike retained the even response within 3.47e−18 m/s. Odd velocity reversed on both offset pickups and vanished on the center pickup. This section omits flexural propagation along a full bar.

## P38a — Verified for a uniform beam

The [synxylo position rule](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/src/worklet.js#L117-L119) motivates the control cos²(πkx), where k rounds the mode frequency ratio minus one. All positions x are fractions of bar length. Use the same [native beam roots and frequency ratios](../../src/submediant/xylophone_compiler.py) for both paths. The target solves for zeros in a centered beam basis with endpoint weight one, alternating cosine and hyperbolic cosine with sine and hyperbolic sine. The trial calls Submediant's existing [endpoint-based weight](../../src/submediant/xylophone_runtime.py#L30).

| Mode | Nodes | Worst rounded error including flanks | Worst native error including flanks |
|---|---:|---:|---:|
| 1 | 2 | 1 | 1.05e−16 |
| 2 | 3 | 1 | 3.43e−15 |
| 3 | 4 | 0.228662 | 3.08e−13 |
| 4 | 5 | 1 | 4.12e−12 |

All 14 native nodal weights stayed below 2.12e−22. Rounded weights were at least 0.057. The agreement tests the spatial rule on a common assumed beam. It does not validate a fitted undercut profile or evaluate synxylo's other controls. Only the cited ideas were used. All targets and cases were generated locally, with no external code, samples or data incorporated.

## Replay

On fresh output paths run the following commands. [Tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_grip.py) independently disable readiness, twist and spatial weighting through Config replacement, and reject a changed baseline.

```sh
python scripts/instrument_study.py luthier grip-study --output build/luthier2/MOVE22/before.json
python scripts/instrument_study.py luthier grip-study --baseline build/luthier2/MOVE22/before.json --output build/luthier2/MOVE22/after.json
```

Linux SHA-256

* Baseline `71295de5a54bfa41f02d9511e927cbf9cac58dc33b08814ee0b033139ce9f564`
* Paired `87b28bfc7831a6ac610226c008ea216631133548213ec2addc41215406cd519a`
