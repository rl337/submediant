# Double reeds — pressure recovery, compliance and bore geometry

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen on 97972f5

One comparison per question. Synthetic SI fixtures only. Air density 1.2 kg/m³, sound speed 344 m/s, harmonic convention exp(+iωt). No fitting, transposition of a played note, tonal scoring or studio changes. Use separate targets and score every case without choosing a winner. Require valid controls before scoring.

**P74a — Oscilla.** Predict that two quadratic series losses recover flow better than the fixed-opening Bernoulli law. Use the pressure span from [AIR03](luthier2-reed.md) with imposed signed drops ±300 and ±1200 Pa. Keep the opening clamped at 1 mm² for control, hold out 0.55 and 1.6 mm². Use ψ = 0 or 4×10¹¹ m⁻⁴. Find target flow by bracketing the sum of pressure losses. Require relative flow error ≤1e−10 per row, strict improvement for positive ψ and exact sign reversal. Require recovery of the zero-loss law within the same tolerance.

Independently isolate reactive loading at unit pressure and 150, 650, 900 and 1250 Hz. Use a blade resonance of 900 Hz and damping ratio 0.12. Cross a 0 or 0.4 cm³ missing cone with a moving blade of 0 or 0.4 cm³ equivalent static volume. The baseline lumps both as air. Solve coupled displacement and velocity equations for the target blade branch and integrate a linear taper for the air volume. Require normalized admittance error ≤1e−10, lower than the baseline with moving blades. A rigid blade and a missing cone must give a different complex response at 900 Hz from a flexible blade with the same static compliance and no missing cone. Require separation greater than unity in units of the reference air admittance at resonance. Hold cone shape and mouthpiece compliance fixed in every flow sweep.

**P75b — Breathz.** Predict that modeling a bocal, a boot joint or long chimneys individually beats transposing the response of a uniform instrument. Retain a 2.4 m path of radius 7 mm with two 2.5 mm radius side holes at 0.65 and 1.45 m. Compare both closed and only the second open. The neutral chimney length is 15 mm. Test a 0.25 m inlet narrowed to 3 mm radius, a 0.20 m middle return widened to 10 mm radius from 1.10 m, 45 and 65 mm chimneys, and the combination. The boot is an unfolded centerline step with no bend loss. End load equals the foot characteristic impedance divided by nine.

Measure complex inlet impedance at 20.125–1043.875 Hz by 0.25 Hz. Keep drive and termination fixed. The AIR01 control samples its uniform response after matching the first peak by frequency scaling alone. Score against a nodal flow balance. Require relative complex L2 error ≤1e−8 and first five peaks within one bin. Require strict reductions in both complex error and mean absolute cents error of peaks 2–5 for each nonneutral case. Require neutral agreement with AIR01. No use of frequencies above the first for matching.

**P84a — cantus-daw.** Predict that moving a static tap can reverse the sign of an inferred loss even while total pressure falls. Impose steady positive flow of 20 and 40 cm³/s through a diffuser of area π(1 mm)² at the inlet and linearly doubling radius along normalized distance x. At x = 0, 0.25, 0.5, 0.75 and 1 compare a lossless branch with a branch losing 0.6 times the local dynamic pressure per unit x. Independently integrate the static pressure gradient. The control treats static rise as negative loss. Require pressure agreement within 1e−9 Pa for both static rise and total loss, strict loss-error improvement at all nonzero taps, static rise increasing along each branch and positive increasing total loss in the dissipative branch. Require zero loss to tolerance on the lossless control.

## P74a — Verified against separate flow and storage controls

[Oscilla](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/physical/doublereed.ts#L512) motivated keeping staple loss separate from missing tip loading. Its [oboe preset](https://github.com/Oscilla-Sound/Oscilla/blob/10a1536a099b9601a8738211aa1c56ee79a46e5b/src/model/instruments/oboe_phys.ts#L76) sets the loss parameter to zero. Our nonzero value is a stress test.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reed_geometry_study.py) solves Δp = ρ Q |Q| (1/A² + ψ)/2 by a bracketed scalar root. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reed_geometry_trial.py) uses effective area A/√(1 + ψA²) in the signed Bernoulli law. At 1200 Pa with the imposed staple loss, all three openings show the effect. Error is relative to the bracketed target.

| Opening mm² | No staple loss cm³/s | With staple loss cm³/s | Initial relative error |
|---|---:|---:|---:|
| 0.55 held out | 24.597 | 23.231 | 5.88% |
| 1.00 control | 44.721 | 37.796 | 18.32% |
| 1.60 held out | 71.554 | 50.296 | 42.27% |

Worst final relative error across 24 rows was 2.23e−16 or less. Reversal preserved magnitude exactly. The static law cannot reveal how much of the parallel reactive loading belongs to the blade.

For stored volume, the target solves a first-order displacement and velocity system and integrates the cone's quadratic area profile. The trial uses air compliance V/(ρc²) and blade compliance C/(1−r²+2iζr) at frequency ratio r. Multiply the sum by iω to obtain volume flow per unit pressure in m³/(Pa·s). Normalize errors by ω times the 0.4 cm³ air compliance, including at zero loading. Across 16 rows the maximum error was 2.10e−15. Equal static compliance produced a normalized separation of 4.285 at resonance. This isolates two parallel storage terms under prescribed pressure. The tests do not infer blade motion from sound or fit a moving aperture.

## P75b — Verified for a stepped cylindrical surrogate

[Breathz](https://github.com/GreasyCratez/Breathz/blob/669972be48e3e12126bcf7a1333180e7420f772e/src/bz_engine.h#L568) uses a shared feedback law for several reed voices with separate output coloration. The question here is how much a frequency scale can explain when the passive return changes. The [AIR01](luthier2-holes.md) comparator matched the first observed peak exactly in all ten cases. The target solves all seven junction pressures simultaneously. The trial propagates reflection from the foot and adds side admittances at the holes. Both ends use the same pressure and inward volume flow convention. The first chimney stays closed.

| Change | Initial mean absolute cents, both closed | Initial mean absolute cents, second open |
|---|---:|---:|
| Bocal | 34.33 | 158.61 |
| Boot | 27.17 | 132.46 |
| Long chimneys | 8.72 | 170.56 |
| All three | 64.07 | 98.96 |

The final peak errors were zero **on this grid**, with half-bin resolution of 0.125 Hz per peak. Relative complex L2 errors for the eight changed cases fell from 0.573–2.322 to at most 1.85e−13. The neutral cylinder also agreed with AIR01 within 1.10e−13. These results concern isolated steps on a straight equivalent path. A measured bassoon would require a calibrated taper, losses, bend scattering and actual vent geometry.

## P84a — Verified for a prescribed diffuser

The [cantus-daw wind review](https://github.com/luis314159/cantus-daw/blob/9a0a1cdde5173cf0b9a34ac7ba7b0d210a3e5d01/research/instruments-next/winds-design.md#L292-L301) suggested separating pressure recovery and loss. Define H = ρ(Q/A₀)²/2. Local dynamic pressure is H/(1+x)⁴. Integrate total pressure loss and static pressure gradient separately by quadrature for the target. The trial gives cumulative loss ηH[1−(1+x)⁻³]/3 and static rise H[1−(1+x)⁻⁴] minus that loss. This is a steady, prescribed-flow check.

| Flow cm³/s | Tap | Static rise Pa | Total loss Pa |
|---|---:|---:|---:|
| 20 | 0.5 | 16.09 | 3.42 |
| 20 | 1 | 18.54 | 4.26 |
| 40 | 0.5 | 64.37 | 13.69 |
| 40 | 1 | 74.17 | 17.02 |

At 40 cm³/s the outlet static tap alone would imply a loss of −74.17 Pa. The energy balance instead gives +17.02 Pa. Across 20 taps, including the lossless branch, maximum absolute error after correction was 1.43e−14 Pa or less. In a physical instrument, tap areas, local velocities and flow history would have to be measured.

## REF07 — Empirical calibration remains open

A repeat request for the [Almeida preprint](https://arxiv.org/pdf/physics/0607011), [article](https://doi.org/10.1121/1.2390668), [DAGA paper](https://pub.dega-akustik.de/DAGA_2016/data/articles/000484.pdf) and [UNSW guide](https://newt.phys.unsw.edu.au/jw/double-reed-acoustics.html) returned HTTP 403. GitHub citation search located [synthetic-instruments](https://github.com/iieo/synthetic-instruments/tree/a4edc872ce74caff52389d9623d206e1c4aef9d2). Its [oboe](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/instruments/oboe.mjs#L146-L152) and [bassoon documentation](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/docs/bassoon.md#L35-L66) suggest a delayed apex return for P86a. The [tuning correction](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/instruments/bassoon.mjs#L21-L23) estimates departures of the simulation from target pitch. It supplies no calibrated pressure and volume-flow pairs. Keep [WIND06 blocked](luthier2-reference-qualification.md#ref07--double-reeds) pending reference-plane, uncertainty, flow and reuse evidence. No measured coefficient was adopted.

## Replay

Only concepts from the cited projects were used. All fixtures, models and target data are local. No third-party code or audio is packaged. The [tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_reed_geometry.py) independently disable staple loss, blade motion, chimney length and total pressure correction through Config hooks. Each substitute refuted only its assigned hypothesis. Changed evidence was rejected.

Use fresh output paths. Reproduce both reports in one environment. The Linux CLI replay matched the original frozen baseline and trial byte for byte.

```sh
python scripts/instrument_study.py luthier reed-geometry-study --help
python scripts/instrument_study.py luthier reed-geometry-study --output build/luthier2/P74a/before.json
python scripts/instrument_study.py luthier reed-geometry-study --baseline build/luthier2/P74a/before.json --output build/luthier2/P74a/after.json
```

* Baseline SHA-256 `f789d659339e2fe56837be1e6e078991a12225225050918c30513d635e7458e9`
* Paired SHA-256 `92452bd717d4d4849e039cc8d0caade9e73ecd02bd2813f52d0d1225209450a1`
