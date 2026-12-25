# BODY03 — Does a surface mark recur in time or distance?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified on two seeded surfaces.** A clocked control triggered four times during the stop across both runs. The travel model triggered zero times then and matched all 18 actual crossings exactly. Reversing direction retraced the same marks. This measures position and timing, with no audio synthesis or wear-state changes to playback.

## Evidence order and limits

[Spatial events in DustyTable](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L69) motivated this local implementation. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_defect_study.py) borrows seeds 17 and 41 and the transition length from [W01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fault_study.py). No upstream code or recordings were used. The clock comparator is a local negative control. Native W01 switches between static conditions and has no moving coordinate.

At 24 kHz put one mark every 1200 µm at offsets 840 and 764 µm respectively. Count crossings after the start of a segment through its endpoint. Start at zero and move 1 µm/frame for 3000 frames, 2 µm/frame for 2400, stop for 1800, then reverse at −1 µm/frame for 4800. The clock control assumes 1 µm/frame throughout. The independent target intersects straight path segments with all copies of the mark. Save both before implementing [frame-wise surface tracking](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_defect_trial.py).

Require exactly one event per engaged crossing within one frame at the correct position and direction, no events at rest, and identical trajectories for blocks of 1, 127, 512 and 12000 frames. Score the switch separately against a frozen absolute step limit of 0.004 full scale and exact endpoints. All passed. Doubling speed reduced the spacing from 1200 to 600 frames. These two integral offsets both happen to land on frame boundaries. This does not establish subframe interpolation or physically model stylus inertia.

## P05b — Press and release

**Verified under the specified travel and pressure ramps.** Ramp pressure from zero to one in 1000 frames, hold and ramp back over the final 1000 frames. Engage at 0.6 and disengage at 0.4. Every run switched at frames 600 and 11600. The clock continued through frames 5401–7200 despite zero motion. Spatial gating suppressed both false triggers per seed and retained the three reverse crossings. In a separate unit-contrast switch probe the existing 480-frame W01 cosine reduced peak weight step from 1 to 0.00327247 full scale. This bound measures the switch only. Scraper friction and rattling pins remain open under XK28.

## Replay

```sh
python scripts/instrument_study.py luthier defect-study --output build/luthier2/BODY03/before.json
python scripts/instrument_study.py luthier defect-study --baseline build/luthier2/BODY03/before.json --output build/luthier2/BODY03/after.json
```

Use fresh paths. Baseline SHA-256 `a8c92d5d15763534a54e5be9161caf59f9977c006745bd78591c0ffb0d7e27c4`. Paired SHA-256 `f658dcb5ead0818897c94eb0a66507b696a009ba931f0266ad28466737759377`.
