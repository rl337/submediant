# HIT08 — Two moving hi-hat rims

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for elastic point contact.** Five pedal-only impacts met both limits. Worst first-contact error was 10.42 µs and worst relative impulse error was under 0.000233%. Both positive-gap controls gave zero contact. At a fixed upper speed of 0.5 m/s, moving the lower rim away at 0.15 m/s reduced impulse from 0.024 to 0.0168 N s. Moving it toward the upper rim raised impulse to 0.0312 N s.

## Protocol

[Pajupilli's hi-hat](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/hihat.h) motivated separate motion. The equations and data are local. The native [two-plate assembly](../../src/submediant/percussion_models.py) describes a combined response without individual rim forces. This is absolute agreement with an independent numerical reference. It does not change playback.

Take the 4 mm gap and 40 g effective upper mass from [MOVE10](luthier2-pedal.md). Use a 60 g effective lower mass. Set initial velocities along one downward axis. Test upper speeds 0.25, 0.5 and 0.75 m/s with the bottom initially still, then 0.5 m/s against ±0.15 m/s. Test 0.1 m/s against rest and 0.25 against 0.4 m/s as no-impact controls over 30 ms. The pedal supplies initial motion only. No stick, restoring force, air, tilt or wobble. Apply 8 × 10⁶ N/m^1.5 times positive compression to the power 1.5.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_hats_study.py) finds the first encounter by relative travel. Solve compression with reduced mass and integrate force through first separation using DOP853. Require changes in time and impulse below 1e−6 relative when halving the step ceiling from 20 to 10 µs. Cross-check impulse against twice reduced mass times relative speed. After saving the target, the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_hats_trial.py) advances independent coordinates at 96 kHz using velocity Verlet. Require ≤1 ms first-contact error, ≤5% impulse error, zero impulse where the gap stays positive and momentum drift ≤1e−12 N s. Peak drift was below 1.4e−17 N s. An injected solver discarding initial lower velocity fails the moving-edge controls. Contact arcs and squeezed air remain open under XK22.

## Replay

```sh
python scripts/instrument_study.py luthier hats-study --output build/luthier2/HIT08/before.json
python scripts/instrument_study.py luthier hats-study --baseline build/luthier2/HIT08/before.json --output build/luthier2/HIT08/after.json
```

Use fresh paths. Baseline SHA-256 `16ca1e264422a29fd6b767641f9bdf5485058f959d3c0a53524de63214c80e23`. Paired SHA-256 `9101c43ab2f172bdc4a0dce799ee02445a23846f4ee4e1d8d5a81cf5b2e80cb2`.
