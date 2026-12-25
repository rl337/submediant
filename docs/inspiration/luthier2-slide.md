# P30 — Fret crossings inside a Cedar slide

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**P30a and P30b verified for the prescribed trajectories.** Five interior crossing events survive segmentation of a linked slide. Matching the pitch trajectory with a bend produces none. Damping at those events changes the upper modal envelopes differently along two assumed transverse axes. This study leaves Cedar playback untouched.

## Origin and baseline

[GuitarPhys](luthier2-sources.md#guitarphys) by puchinya inspired the [crossing detector](https://github.com/puchinya/guitar-phys/blob/5b77d47ded7709cd9669490c80773e662463b63a/crates/guitar-phys-core/src/string_wg.rs#L1287-L1303) and transient directional loss. We used the ideas only. All measurements come from local synthetic controls and the existing Cedar release at base `6c6f2e8`. No upstream code, coefficients or recordings were imported.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_slide_study.py) freezes ExpressiveCedarBank's pitch knots and original modal velocity envelopes at 24 kHz. On string 1, follow 480 frames at MIDI 45 with 750 frames sliding to 50. Repeat in reverse. Compare one linked transition with five consecutive 150-frame transitions and a continuous bend spanning the same endpoints and duration. All six cases use velocity 0.5. The two slide paths differ slightly between sample positions because each link includes its endpoints. The independently counted half-semitone thresholds first occur at frames 75, 225, 375, 525 and 675 on both paths.

Native handling schedules movement at frame 0 on the single transition and at 0, 150, 300, 450 and 600 on the linked path. Neither applies interior crossing loss. Exclude all handling, squeak, tap and electrical filtering from the modal probes. Sum squared normalized velocity envelopes at partials 8, 12 and 16 and separately track the fundamental, before any terminal taper. This measures a pickup-weighted energy proxy. Absolute string energy and perceptual effects remain unknown.

## Trial and verdicts

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_slide_trial.py) tracks distance to the last fret during authored slide travel, skipping bends. Each crossing triggers a 34-frame rectangular command smoothed by a one-pole filter with a 2 ms time constant. For each transverse axis integrate the filtered command times an assumed amplitude decay of 40 or 16 per second at partial 12, scaled by squared harmonic number relative to 12. Both axes start with identical Cedar envelopes. The rate returns toward zero while accumulated damping persists.

**P30a.** Between frames −1 and +60 about every crossing, subtract the native attenuation from the trial attenuation in dB. Require at least 0.05 dB extra upper loss per axis, at least 0.05 dB stronger loss in the first axis and less than 0.01 dB fundamental change. Require a positive falling command after every pulse. All 20 slide windows passed.

| Metric | Observed range |
|---|---|
| First axis extra upper loss | 0.15355–0.16272 dB |
| Second axis extra upper loss | 0.06151–0.06547 dB |
| Maximum absolute fundamental change | 0.00220 dB |
| Smoothed command at pulse end | 0.508–0.531 |
| Smoothed command at frame +60 | 0.289–0.302 |

**P30b.** Require exact event times, unchanged traces across segmentation and 127, 150 and 750-frame partitions, plus zero events and attenuation on bends. All six cases passed. Injecting a pitch-only detector refuted P30b alone. Disabling the damping integral refuted P30a alone.

The conditions cover monotonic slides and separate bends. Combined finger travel and tension modulation, physical contact calibration, hammer-ons, pull-offs and palm muting remain outside this comparison.

## Replay

```sh
python scripts/instrument_study.py luthier slide-study --output build/luthier2/P30/before.json
python scripts/instrument_study.py luthier slide-study --baseline build/luthier2/P30/before.json --output build/luthier2/P30/after.json
```

The Linux baseline SHA-256 was `43594120a9d29b214ac6687c1b2d2c97bf7bb9a7133ce7f7ba2479aa1cae5b0f`. The paired report SHA-256 was `b52237be401481bbd5d94c044c955bb35992bc8d6c7a0f58d411c682c8571528`. Replay in a fresh directory on the same host reproduced both byte for byte. The trial regenerates the local baseline and rejects mismatched evidence.
