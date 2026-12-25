# Synthetic piano wire sections and measurement rights

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Protocol frozen on f83f0a8

These are local synthetic fixtures. All dimensions and material constants are assumptions. No imported scale, fitting, audio, soundboard or studio changes. Compare once per case with [PianoWire and PianoStringScale](../../src/submediant/piano_string_scale.py), using [XK04](luthier2-piano-evidence.md) for pinned uniform bending. Keep empirical P78a and P79a open pending REF19.

**P82a.** Predict that checking independent line mass and tension detects unit and density faults that a range check accepts. At 1.45 m use equal-tempered MIDI 38–41 at A440. All cores measure 1.20 mm, steel density 7850 kg/m³, Young's modulus 200 GPa. On 38–39 use an equivalent diameter of 1.50 mm and effective density 7000 kg/m³ for mass only. For each correct row test diameter in mm passed as metres, length in mm passed as metres, and a 3% high tension. Also substitute bulk steel density in the two equivalent rows. Use the native wire constructor for the range comparator. Require correct classification in every case, fewer errors than the comparator, and consistency to 1e−8 relative for both mass per length and tension on clean rows. Known mass and core are independent inputs.

**Synthetic P78a.** Predict that treating the equivalent diameter as a bending diameter biases partials 2–8 even with matched total mass and tuning. Hold out keys 39 and 40 next to the break. Compute a pinned core-only reference by second differences at 65536 cells. Use the same line mass and retune tension for both diameter choices. Require maximum error below 0.001 cent per key, strict improvement on wound keys, unchanged plain keys and line mass within 1e−10 kg/m. No parameters learned from the outer keys.

**Synthetic P79a.** Predict that resolving both winding joins improves bridge reaction and transverse motion compared with smearing the same mass uniformly over a core-only wire. Use the same length and core at MIDI 39. Winding occupies 75% of length, with 1.6 times bare line mass and 1.4 times bare rigidity. Start at 1/16, 2/16 or 3/16 of the length. Pin both ends, retune tension to the same fundamental, then drive the left support by 0.1 mm at 0.35, 1.35 and 2.35 times that frequency. Observe the signed holding force at the fixed right support and displacement at both joins. Use an independent cubic Hermite beam reference with 64 and 128 equal elements. Compare each sweep by relative L2 separately per channel. Require reference refinement below 0.001, candidate error below 0.001 and strict improvement over the uniform case at each channel and placement. Require tension within 1e−5 relative, mass within 1e−10 kg, and continuity of displacement, slope, moment and transverse force across both joins to 1e−8 absolute SI. Require at least 1% difference in reaction between the central and offset cases and mirror reciprocity to 1e−6 relative.

## P82a verified on synthetic imports

The [soundgen transcription](https://github.com/blal1/soundgen/blob/4f2723c5537361810bc9f29f0a066acadd210516/soundgen/physical/piano_data.py#L1-L16) motivated a separate density check. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_piano_wire_study.py) generated 18 inputs. Native constructor bounds rejected all eight mm/m faults but accepted two density substitutions and four tension changes. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_piano_wire_trial.py) compared ρπd²/4 to independent line mass μ and 4μL²f² − EIπ²/L² to reported tension. It rejected all 14 faults and retained all four clean rows. The 1e−8 gate requires exact synthetic inputs. A real importer needs uncertainty and rounding bounds. The constructor has no independent density input.

## P78a and P79a synthetic controls verified

[unsampled-piano](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/docs/steinway_d.md#L12) distinguishes equivalent diameter from physical construction. With equivalent mass retained, switching to the physical core for bending changed maximum partial error on key 38 from 13.154 to under 0.000011 cent and on held-out key 39 from 11.742 to under 0.000011 cent. Both plain keys, including held-out 40, were unchanged within the same bound.

[open_grand](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/src/methods.html#L93) motivated testing two bare ends. The reference finds the highest generalized tension eigenvalue at the imposed pitch, then solves for displacement and support reaction. The trial uses oscillatory and evanescent solutions of EI y'''' − T y'' − μω²y = 0 on each segment. It zeros the pinned determinant for tuning and solves the forced system with signed force T y′ − EI y‴. The uniform comparator uses the same forcing with uniform core bending and mean mass.

| Start | Tension N | Left join error before → after | Right join error before → after | Bridge force error before → after |
|---|---:|---:|---:|---:|
| 1/16 | 711.592 | 0.08126 → 2.38e−7 | 0.02842 → 5.18e−7 | 0.03895 → 2.45e−9 |
| 2/16 | 715.971 | 0.05842 → 1.02e−7 | 0.10005 → 5.58e−7 | 0.06461 → 9.36e−9 |
| 3/16 | 711.592 | 0.06517 → 2.22e−7 | 0.11076 → 6.31e−7 | 0.03895 → 2.45e−9 |

At 18.6663 g and fixed pitch, shifting from the center changed the bridge force vector by 2.621%. Mirroring the offset preserved the reaction within 2e−16 relative. Worst refinement was under 3.52e−6, and worst interface residual under 6e−17 in the respective SI units. Position matters even at matched mass and tuning. These tests assume a perfectly bonded, lossless winding and exclude hammer contact. There is no empirical test of the assumed rigidity ratio.

## REF19 and P81a still open

The proxy returned HTTP 403 on all five [REF19 primary links](luthier2-reference-qualification.md#ref19--piano-parameters), [Plath DOI](https://doi.org/10.5281/zenodo.3271370), [archive metadata](https://zenodo.org/api/records/3271370) and [DataCite](https://api.datacite.org/dois/10.5281/zenodo.3271370). The [bBpiano citation](https://github.com/opus-arc/bBpiano/blob/3df959f310811a2c2cfcf6116568b697834ff8be/README.md#L41-L47) led to an independent search by DOI. No new primary measurements or permissions verified.

[algo-piano’s treble report](https://github.com/CWBudde/algo-piano/blob/a1fe3bec922261665a15d028dd836febe9bc1f2b/docs/experiments/plath-treble.md#L84-L109) attributes Niko Plath's data to CC BY 4.0. Its [reader](https://github.com/CWBudde/algo-piano/blob/a1fe3bec922261665a15d028dd836febe9bc1f2b/internal/study/prediction/reports/plath.go#L155-L190) checks five columns, 50 kHz spacing and alignment to maximum absolute key force. Git blob IDs are `e2d4f967d632d380af27a1d32228fca3b2a018cf` and `de41351914888b751dc0e75deb9bf7c1e381f3ed` respectively. This secondary evidence suggests comparing bridge acceleration integrated to velocity with left and right dummy-head pressure on the same strike. Keep stages 7 and 8 separate, compare each channel's late/attack power ratio before differencing and retain individual ears and all repeats. Key force cannot establish bridge input force. One local accelerometer cannot identify a distributed board response. Confirm file identity, column order, instrument state, calibration, delays and original grant before scoring any channel. No raw archive, upstream source code or reported take scores imported.

## Replay

Use fresh outputs and one numerical environment. Both reports replayed byte for byte on Linux. Replacing the injected solver with the original comparator refuted all three synthetic hypotheses.

```sh
export OPENBLAS_NUM_THREADS=1
python scripts/instrument_study.py luthier piano-wire-study --help
python scripts/instrument_study.py luthier piano-wire-study --output build/luthier2/P82a/before.json
python scripts/instrument_study.py luthier piano-wire-study --baseline build/luthier2/P82a/before.json --output build/luthier2/P82a/after.json
```

* Baseline SHA-256 `7f2fadb7c363d026a0cf230ec91bfbf2c47189bff43bafc8c32b571ef3051a8c`
* Paired SHA-256 `5aaf7195c691ceadf27ff16b239ba1eb23a255e9c8c379c2ddbcfc89cd34ae53`
