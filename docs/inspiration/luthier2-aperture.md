# BODY02 — Changing neck length at fixed aperture area

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified in the undamped lumped limit.** Doubling effective neck length lowered the rigid-wall air resonance by 29.29% for both openings. Allowing the plate to move also shifted its upper resonance. A gain change alone cannot move these poles.

[OpenWInD](luthier2-sources.md#openwind) motivated separating aperture geometry from radiation. [FM1 Fimba](luthier2-sources.md#fm1-fimba) motivated a solid control. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_aperture_study.py) uses local Soundboard dimensions with 13 L volume, air density 1.2 kg/m³ and sound speed 343 m/s. Keep the end correction fixed at zero. The equivalent plate has mass 50 g, frequency 260 Hz and swept area 0.015 m². This reduced comparison isolates the geometry term. It does not resolve a specific cutout or measure muffling. P48a remains open.

Use neck mass equal to density times area times length. The enclosed air adds stiffness equal to bulk modulus divided by volume times the outer product of signed plate and plug areas. Freeze the roots of the two-coordinate dynamic determinant, bracketing every 1 Hz and again every 0.125 Hz. Require both roots and agreement within 1e−8 Hz. A fixed 50 mm neck at each area is the control.

Then [diagonalize the mass-normalized system](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_aperture_trial.py) using each actual neck length. Require the rigid frequency ratio within 1% of 1/√2 and both moving-plate roots within 0.01 Hz, with lower error for each doubled-length pole. The uncoupled solid control excludes cavity pressure entirely and must stay at 260 Hz. Loss remains zero. An injected fixed-neck solver failed.

| Area (cm²) | Neck (mm) | Rigid (Hz) | Coupled lower (Hz) | Coupled upper (Hz) |
|---|---|---|---|---|
| 30 | 50 | 117.278 | 115.961 | 262.955 |
| 30 | 100 | 82.928 | 82.098 | 262.631 |
| 50 | 50 | 151.406 | 149.378 | 263.530 |
| 50 | 100 | 107.060 | 105.904 | 262.839 |

Both rigid ratios were 0.707107 rounded. All eight pole errors were below 1e−9 Hz. The control missed the two longer-neck lower poles by 33.86 and 43.47 Hz.

## Replay

```sh
python scripts/instrument_study.py luthier aperture-study --output build/luthier2/BODY02/before.json
python scripts/instrument_study.py luthier aperture-study --baseline build/luthier2/BODY02/before.json --output build/luthier2/BODY02/after.json
```

Baseline SHA-256 `84fcf79e05c7fcbfc6b73fb59cc0b59460bbf5255a0fb18f89ac54e8b897231b`. Paired SHA-256 `2a5374612a82a5a81b3bb0445ae67ddb9f6d5cd7f0ddd81d6b75faa42f5cd3ee`.
