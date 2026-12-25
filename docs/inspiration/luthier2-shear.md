# STR06 — Where does a finite ribbon slip first?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for monotonic imposed travel.** The faster edge released first. At 16 bands the two edges separated by 11 frames at 0.45 N total load and 25 frames at 1 N. Reversing the speed gradient reversed the order. Uniform velocity gave simultaneous release at every resolution.

## Frozen measurement

[PMS common contact](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2599-L2640) and [Pajupilli hair bands](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bass.cc#L927-L947) suggested the comparison. The mechanical fixture and implementations are local. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_shear_study.py) runs the native [RB01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_ribbon_trial.py) normal solver on two supports with zero gap and stiffnesses 1000 and 3000 N/m. Verify against active-set enumeration before studying shear along the first string. Its shares were 0.14625 and 0.325 N. Preserve these loads and 10 mm ribbon width throughout.

Use [STR04](luthier2-slip.md)'s 0.8 static coefficient and 0.11 m/s mean speed. Run 192 frames at 24 kHz. The one-contact analytical control stretches a 2000 N/m spring until capped by static friction. Slip starts at frames 13 and 29. Vary imposed relative speed linearly across the ribbon, from 60% to 140% of mean, its reverse and a uniform control.

## P04b — Local shear

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_shear_trial.py) divides axial stiffness and normal load equally over n bands. For band spacing h, multiply axial stiffness per band by (0.5 mm / h)² for each neighboring spring. Add each prescribed increment to the previous extension. Solve coupled extensions on bands that exceed their traction caps, retaining the other extensions. Repeat until no further caps bind. Sliding traction stays at the limiting value. No dynamic drop or rosin memory is assumed.

Require summed normal force and total tangential reaction against axial stretch within 1e−8 N. Require RMS tangential change below 2% at 8 to 16 bands. For nonzero gradients require the edges to straddle the control slip by at least one frame each, faster edge first. Uniform motion must reproduce the common force within 1e−8 N and timing within one frame.

| Total load | 4 bands | 8 bands | 16 bands |
|---|---|---|---|
| 0.45 N | −3, +6 | −3, +7 | −3, +8 |
| 1 N | −7, +12 | −8, +15 | −8, +17 |

Entries are fast and slow edge offsets from the common release, in frames. Worst force imbalance was 1.12e−16 N or less and worst RMS refinement change was 0.00837% or less. The injected uniform-speed control missed all four nonuniform cases. A lag under imposed relative motion does not show that a real string produces that gradient. Repeat when spatial return waves can drive individual hair bands. The separate [STR07 disc trial](luthier2-harp.md) checks continuity on ringing harp strings. Neither study changes playback.

## Replay

```sh
python scripts/instrument_study.py luthier shear-study --output build/luthier2/STR06/before.json
python scripts/instrument_study.py luthier shear-study --baseline build/luthier2/STR06/before.json --output build/luthier2/STR06/after.json
```

Before SHA-256 `47b9875ec5b50c1ff49fc15658516fc28535e0f8e15cfa5560990d38e541e69d`. After SHA-256 `199f775a0d02d39eeb85085a50a1a65af788d2123ea37685adcc4129a6ff017f`.
