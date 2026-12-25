# BODY04 — Directional cancellation before reflections

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for two ideal patches.** Separating the propagation paths reduced the worst complex error relative to the first patch from 3.228 to 1.71e−14. Equal distances gave exact cancellation for opposite signs and double pressure for matching signs. All 54 unequal-distance comparisons improved.

## Hypothesis and baseline

[Pajupilli’s directional components](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tube.h#L77-L85) motivated testing direction before room effects. Geometry, signed source controls and targets are local. Reuse [A01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_room_study.py)'s fixed front microphone at (3, 3, 2) m with an omnidirectional pattern. Disable reflections and the room field. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_direction_study.py) sums two signed unit volume velocities at the center and sends the result through the existing RoomCaptureCompiler. This models a collapsed source. Compare with two independent free-field terms exp(−2πifr/343)/r at 137, 681 and 2100 Hz. Omit the common pressure scale. Errors are complex difference magnitudes divided by the first source magnitude. Preserve the signed dry tuple throughout.

Set the center at (2, 3 + y, 2) m. Use y = −0.50, −0.25, 0, 0.25 and 0.50 m and patch offsets of ±0.125 m along y. Test both sign patterns with velocities of 0 and +0.5 m/s along y. Require every relative error below 1e−9 and improvement over the collapsed control at every unequal distance. For the stationary centerline require the null below −80 dB relative to a single patch and same-sign amplitude within 1e−9 of two. Missing or mismatched baselines preclude a verdict.

## P04e — Fixed microphone and translating source

**Verified at five reception positions.** At reception the source can be centered even though the two contributions were emitted at unequal distances. At 0.5 m/s the opposite-sign centerline residual relative to the first patch measured 0.000984, 0.004561 and 0.014026 in ascending frequency order. The collapsed control predicted a null at all three. An injected control using instantaneous positions passed all stationary cases and failed all moving cases.

For patch offset u from the microphone's y coordinate at reception, solve r² = 1 + (u − vr/343)² analytically for the positive radius. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_direction_trial.py) instead iterates the retarded position six times and compiles both direct paths. Weight the dry tuple by the resulting inverse distances and full-precision delays. This kinematic observation isolates propagation phase and spreading. It omits motion-dependent amplitude corrections, finite aperture, material motion, reflections and equipment playback.

## Replay

Use fresh paths.

```sh
python scripts/instrument_study.py luthier direction-study --output build/luthier2/BODY04/before.json
python scripts/instrument_study.py luthier direction-study --baseline build/luthier2/BODY04/before.json --output build/luthier2/BODY04/after.json
```

Baseline SHA-256 `f08c3078569db91c1d01b54efcd030d6ed4f79cd57136c822592f749fc975110`. Paired SHA-256 `ebf792bbf522cf4ee10d44c19669dd241f32f5257623f8fc73edf478d3b34ac5`.
