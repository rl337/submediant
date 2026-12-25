# MOVE20, MOVE21 and XK06 — hand substitution and pedal timing

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Scope and frozen inputs

Base `0a35645`. [Player technique](luthier2-technique.md#technique-comparisons) motivates contact before release and tracking which foot is available. [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L771) motivated local damper load and [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.h#L20) the undamped treble control. All movement, geometry and energy fixtures are synthetic Submediant inputs. No upstream implementation, recordings or physiological observations were imported. These native Luthier studies leave playback unchanged.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_keyboard_study.py) freezes the native keyboard note validator and the C5 profile's [binary pedal intervals and per-key availability](../../src/submediant/piano_action.py#L162). The proposed motion solver should lower incorrect hand acceptances and pedal timing mismatches. Require exact discrete matches, hammer speed within 1e−9 m/s, and absolute errors within 1e−10 J separately for board energy, the sum of absolute per-key energy errors and the sum of absolute per-key damper work errors in every case. Require aggregate key and board errors to decrease separately. The [initial trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_keyboard_trial.py) uses one implicit midpoint step per frame. One candidate per protocol. All positions and tests use the 24 kHz clock.

## MOVE20 — Hand and reset

**Verified under the prescribed geometry.** On a held C4 and D5 or E5 chord, require a span of at most 190 mm at 23.5 mm between white keys. Hold the upper key with finger five. Finger two lands on C4 at frame 1119, 1120 or 1121 as the thumb leaves at 1120. A simultaneous substitution maintains contact. Release at 1200, return at 200 mm/s and require at least 3 mm return before initiating a repeat, tested at 359, 360 and 480 frames after release.

For a struck approach use 0.4 m/s throughout 10 mm of travel. For pressed, accelerate from rest at 10 m/s² up to 0.4 m/s over 8 mm, then coast for 2 mm. At 8 mm a prescribed 5:1 speed ratio gives the same 2 m/s hammer speed. The sampled velocity integral agreed with the analytical bottom times of frames 600 and 1080. All cases reset at 1560. The three independent constraints admitted eight of 36 schedules. The event-only validator admits all 36. The trial found the 28 conflicts, including premature repeats despite nonoverlapping key gates. These are forward checks of specified fingerings. Hammer speed is kinematic and the test does not model escapement dynamics.

## MOVE21 and XK06 — Pedal motion and energy

**Both refuted at one step per frame.** For MIDI keys 60, 61 and 96 starting at 600, release at 1200, 1201 and 1202. Preserve the native undamped boundary at 91. Sweep sostenuto and soft pedal threshold crossings by −1, 0 and +1 frame about 1200 and 600 respectively, varying them together. Full strokes take 120 frames in either direction. At a half-depth crossing on depression, latch keys held immediately before the frame. The late capture retains only 61 among the damped pair. Soft shift applies on the strike frame when already at threshold. It is a timing flag only. Start soft return at 960 or 1200. The left foot remains unavailable until return completes, so the latter overlaps the sostenuto request. Record the conflict and still simulate the commanded motion. Sostenuto returns from 1920, crossing at 1980.

The right foot re-pedals with sustain from 1440 until return begins at 1920. Cross depths 0.25, 0.75 and 1 with 240 or 480 frames per full stroke. Switch on at half depth and off at half depth on release. The shallowest motion never opens a damper. The speeds and depth vary independently across the 36 cases. All 78 mismatched timing or occupancy fields in the binary command comparator were resolved.

Use a reduced one-way energy model from frame 1200 to 2400. Start each key at 1 mJ and the board at 0.1 mJ. Each key transfers 4/s of its energy to the board and loses an additional 80/s to the pad when closed. The board loses 12/s. Integrate pad work separately. The reference uses exact exponential decay on each constant-contact interval with the analytical convolution of key transfer into board decay. The native gate comparator uses this same energy calculation with its own binary availability. It does not represent a measured physical board or a native rendered energy trace.

At one midpoint step all 36 rows exceeded the key or work tolerance, even though the timing labels passed. This failure is retained in both reports.

## RE08 frozen refinement

After the initial midpoint failure, test only timestep resolution. Freeze the MOVE20-v1 report as the RE08 comparator. Advance the same implicit midpoint equations with four substeps per frame and constant contact within that frame. Keep all input clocks at 24 kHz, all 36 pedal rows including failed cases, every threshold and the original exact target. Require unchanged hand results and pedal labels, 1e−10 J absolute bounds for every board error and summed per-row key and damper work errors, and at least eightfold reduction of each maximum. Stop after one refinement. This is numerical convergence on inspected development data.

## RE08 — Same limits with finer energy integration

**Verified for numerical resolution.** The [refinement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_keyboard_refinement.py) revalidates the frozen paired report and consumes its capture, sustain and foot controls unchanged. For each rate r and step h, the implicit midpoint factor is (1−rh/2)/(1+rh/2). Raise it to the fourth power with h equal to a quarter frame. Compute board transfer using the difference between the key and board factors divided by the difference between their opposite decay rates, multiplied by 4/s and the starting key energy. This composes four updates without changing the contact clock.

| Maximum absolute error | Original (J) | Refined (J) |
|---|---:|---:|
| Keys summed | 6.3491e−10 | 3.9683e−11 |
| Board | 4.2071e−11 | 2.6291e−12 |
| Pad work summed | 6.0378e−10 | 3.7736e−11 |

Every maximum fell by about 16×. With capture at 1201 and a 240-frame full stroke, increasing sustain depth from 0.25 to 1 left 15.00 versus 74.27 µJ on key 60. Board energy increased from 329.30 to 349.48 µJ. Key 96 retained 818.73 µJ with zero pad work in every case. [Injected negative controls](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_keyboard.py) remove repeat readiness or board energy. Both fail their respective targets.

## Replay

Use new output paths. The refinement expects the paired CLI report with the original baseline's byte digest. Use one environment per replay.

```sh
python scripts/instrument_study.py luthier keyboard-study --output build/luthier2/MOVE20/before.json
python scripts/instrument_study.py luthier keyboard-study --baseline build/luthier2/MOVE20/before.json --output build/luthier2/MOVE20/after.json
python scripts/instrument_study.py luthier keyboard-study --refine --baseline build/luthier2/MOVE20/after.json --output build/luthier2/RE08/after.json
```

Linux SHA-256 values for the frozen comparisons follow.

* MOVE20 before `b9d3c14578b31749c7403a3bd99ecc76ce13de1fe691435d0cb495c0f2676a39`
* MOVE20 after and RE08 before `701b3e295285467982c1415c36a69b893908ca6d39edb341bc7ff446131655bb`
* RE08 after `7fdc8bcabf7925cbd10900079b28467af4e40ca6f686b6a15769293dfbc7b907`
