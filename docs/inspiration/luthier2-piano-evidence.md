# REF09 — Piano references and isolated wire experiments

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen before implementation on 134cd57

These local numerical hypotheses use assumed dimensions. No audio, measured tables, calibration or studio changes. Stop after one candidate per question.

* **XK04** — At constant 25 g/m, 1.65 m and 55 Hz, increasing steel core radius through 0.45, 0.60 and 0.75 mm should increase eighth-partial stretch and excess amplitude decay independently. Use the native piano stiffness and decay formulas with 8 s T60 and slope 0.001 as baseline. Add a 0.002 loss tangent weighted by bending energy. Resolve pinned partials 1 through 8 by a second-difference reference at 65536 and 131072 cells. Require coarse-to-fine changes below 0.0001 cent and 1e−5/s, first-partial tuning within 1e−8 cent, line density within 1e−12 kg/m, pitch error under 0.0001 cent and decay error under 1e−5/s with strictly smaller maximum decay error per radius. Preserve frequencies exactly.
* **XK05** — Couple the middle wire’s fundamental displacement q to one axial support coordinate z with spring extension z + π²q²/(4L), stiffness EA/L and support mass chosen for a 125 Hz uncoupled resonance. Use steel at 200 GPa. Launch transverse velocities 0.15, 0.30 and 0.60 m/s from rest in separate runs. A free transverse oscillator with quadratic output can show a 110 Hz component without transferring energy. Predict a nonzero axial reaction and a matching transverse energy deficit when the spring acts back. Record four cycles at 128 samples/cycle excluding the last endpoint. Compare the signed force trace against DOP853 by relative L2 and the transverse energy trace by maximum error divided by launch energy. Require reductions in both to below 1e−5, reference refinement below 1e−7 in both, total energy drift below 1e−7, peak transfer above 1e−6 of launch and a 110 Hz Fourier amplitude above 1e−5 N in the quadratic output and coupled reaction.
* **P02c** — Require both studies and a separate location sweep with no axial return or wound correction. Reuse [HIT05](luthier2-damper.md) on the half-pedal rows at 1/2, 1/4 and 1/8. Each must still pass its own convergence and decay gates. Predict that the fourth partial decays fastest at 1/8, with its rates at the two nodes agreeing within 1e−6/s.

## REF09 bibliography check

The five entries in [Resonant Grand’s reading list](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/docs/en/physics.md#L104-L108) agree with the bibliographic identifiers and subjects in the following pinned cross-checks. Retrieval of the primary texts and DOI metadata was blocked by HTTP 403. The checks establish citation mappings only. Independent authorship of the bibliographies, the reported measurements, their uncertainty and reuse rights remain unverified. No source tables, code, recordings or fitted coefficients were imported.

| Original | Cross-check | Use and outstanding question |
|---|---|---|
| Chabassier and Duruflé, [RT-0425](https://inria.hal.science/hal-00688679), 2012 | [unsampled-piano](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/docs/steinway_d.md#L12) | Distinguish homogenized wrapped wires from virtual all-steel lengths. Check which table supplies mass and diameter before computing core rigidity. |
| Horváth and Szalai, [ISMA 2016 paper 0229](https://past.isma-isaac.be/downloads/isma2016/papers/isma2016_0229.pdf) | [open_grand](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/src/methods.html#L146) | Copper-wound bending stiffness. Verify specimen sections and mass ratios before generalizing an effective diameter. |
| Stulov, [hammer felt](https://doi.org/10.1121/1.411912), 1995 | [forte](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/tines/README.md#L178-L180) | A hysteretic felt law needs a loading and unloading history. Verify force loops and speed range separately from static stiffness for XK02. |
| Bank and Sujbert, [longitudinal vibrations](https://doi.org/10.1121/1.1868212), 2005 | [forte](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/grand/README.md#L501-L505) | Confirm the boundary conditions and measured levels before using any longitudinal partial as a target. |
| Chabassier, Chaigne and Joly, [grand piano simulation](https://doi.org/10.1121/1.4809649), 2013 | [bBpiano](https://github.com/opus-arc/bBpiano/blob/3df959f310811a2c2cfcf6116568b697834ff8be/README.md#L45) | Require separate observations of bridge motion, soundboard motion and air pressure before attributing radiated energy to the wire. |

The MIT-licensed [Resonant Grand implementation](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L35-L93) distinguishes effective bending diameter, physical core diameter and wrap mass. It labels its winding correction specimen-specific. The [stress projection](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L636-L663) and [moving pad](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L766-L783) motivate separate controls. The local hypotheses use a core-only bending limit, one moving axial support and an independent steady pad. Each omits part of that upstream model.

SHA-256 of the inspected files, in the order above

* Reading list `f8fd4caa130d45a9414bd8658edc56e387a676ddaabfa20d959ec98277d68b1d`
* Scale citation `f05ca30e27d80ad90ddc3408e5c3378e1dabc56d8017c15cafdea7ad848ad1ca`
* Winding citation `2edd30f965ee8471d1327a8f2008dec67cb805d2d060f0229a273e82146f8759`
* Felt citation `aef6646811ffca8afb0787bdea6ba372e2b96966a27e8b6509523ff9fc59a00d`
* Longitudinal citation `ec96e8fa02efcc0a1af41c9af89ce64e202423f3cc1683439b34386de941c204`
* Coupled simulation citation `67cbf87e067e4ace5cff02e3a06f240bf47ffd689325ac080ae69fa75ca932a7`
* Resonant Grand piano.cpp `c680c779f27a381df475d7a52b8b5cbb0844146a5dd7e2c203c56e4765ee98a2`

## XK04 — Verified on the assumed wire

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_piano_scale_study.py) retunes tension for each radius, checks line density with [PianoStringScale](../../src/submediant/piano_string_scale.py) and evaluates the [native partial law](../../src/submediant/piano_physical_observation.py#L24-L27). The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_piano_scale_trial.py) preserves those frequencies and adds half the modal angular frequency times loss tangent times bending fraction. This compares modal rates before rendering.

| Radius mm | Eighth stretch cents | Eighth amplitude decay before → after (/s) |
|---|---|---|
| 0.45 | 1.545 | 0.917868 → 0.922880 |
| 0.60 | 4.873 | 0.917868 → 0.933679 |
| 0.75 | 11.849 | 0.917868 → 0.956313 |

Maximum pitch discrepancy stayed under 2.65e−6 cent. Worst decay discrepancy fell from 0.03845/s to under 1.77e−10/s. The winding supplies the residual line mass. Its own bending stiffness and interlayer slip remain unmeasured.

## XK05 — Verified for one support resonance

Use a sine mode with mass equal to half the speaking mass. Read the axial reaction directly from spring extension. Include its strain energy with support kinetic energy when accounting for work. A fourth-order Runge–Kutta solver advances the canonical momenta at four steps per sample. The independent reference uses velocities with DOP853 tolerances 1e−10 and 1e−12. Report twice the magnitude of the 110 Hz Fourier coefficient over the frozen interval. The quadratic baseline signal is scaled into newtons for comparison and exerts zero force.

| Launch m/s | Quadratic signal N | Coupled reaction N | Peak transverse energy transferred |
|---|---|---|---|
| 0.15 | 0.01931 | 0.06070 | 0.03147% |
| 0.30 | 0.07725 | 0.24245 | 0.12561% |
| 0.60 | 0.30899 | 0.96451 | 0.49844% |

Worst relative force error fell from 1 to 1.30e−7 or less. Maximum transverse discrepancy fell from 0.004985 of launch to below 7.09e−10. Total energy drift stayed below 1.19e−10. Energy can return in this conservative fixture. No microphone signal or longitudinal wire spectrum was validated.

## P02c — Verified in separate runs

At half pedal the fourth mode decayed at 3.000, 3.000 and 7.998/s in position order. These HIT05 results use its own four modes and damper law. The [injected control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_piano_scale.py) removed axial return, refuting XK05 and P02c while preserving XK04 and the damper checks. The combined result establishes isolation only. Interactions between the three mechanisms remain open.

## Replay

Use fresh output files in one environment. The baseline and trial replayed byte for byte on Linux.

```sh
python scripts/instrument_study.py luthier piano-scale-study --output build/luthier2/XK04/before.json
python scripts/instrument_study.py luthier piano-scale-study --baseline build/luthier2/XK04/before.json --output build/luthier2/XK04/after.json
```

* Baseline SHA-256 `72137016711089cae4dbdd08c6ac3d38900f04121ccffdfb53e5d78eae349683`
* Paired SHA-256 `db1bb56fdb0b0dd0c318c5d5de40301884f3fbef5cfa23485648fd9421f859e3`
