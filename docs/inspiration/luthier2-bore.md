# WIND01 · Passive cylinder impedance

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for three ideal cylinders.** Doubling radius reduced absolute input impedance fourfold without moving the peaks. Increasing length by 25% instead shifted all three peaks down by 20%. This verifies agreement with an analytical limit. No existing instrument improved in this test.

## Frozen question and measurement

Following [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments), the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bore_study.py) and synthetic reference were frozen before implementing the [transfer matrix](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bore_trial.py). No native wind player was required. [SlideGuide](luthier2-sources.md#slideguide) motivated the area control and the [column audit](luthier2-sources.md#brass-geometry-and-response-data) motivated checking the full complex response. All generated numbers are local. No external table or implementation was imported.

At the inlet measure pressure divided by inward volume flow in Pa s/m³. Use exp(+iωt), density 1.2 kg/m³ and sound speed 344 m/s. The ideal tube has no wall loss. The outlet absorbs energy with pressure reflection −0.8, avoiding singular poles. The independent traveling-wave reference uses Z₀ = ρc/(πr²), R = −0.8 exp(−2ikL) and Z = Z₀(1+R)/(1−R). At a quarter wavelength the ratio Z/Z₀ is 9 and at half a wavelength it is 1/9. The candidate instead propagates terminal pressure and flow from a resistive load Z₀/9. The load scales with area so the reflection stays fixed.

Use every integer frequency from 20 through 1100 Hz without fitting or smoothing. At every point require complex error ≤ 1e−6 Pa s/m³ and absolute phase error ≤ 1e−12 rad. Require identical strict interior maxima of magnitude, area ratio error ≤ 1e−12 and rejection of undeclared columns. These tolerances cover floating-point arithmetic only. The reader accepts three whitespace columns in ascending frequency with an explicit choice of real and imaginary parts, magnitude and degrees, or magnitude and radians. It cannot infer units, detect false declarations or qualify the ambiguous trumpet file.

## Paired results

Errors below are maxima across direct evaluation and all three column round trips.

| Length (m) | Radius (m) | Reference and candidate peaks (Hz) | Complex error (Pa s/m³) | Phase error (rad) |
| --- | --- | --- | --- | --- |
| 0.4300 | 0.008 | 200, 600, 1000 | 1.4513e−7 | 7.869e−15 |
| 0.4300 | 0.016 | 200, 600, 1000 | 3.629e−8 | 7.869e−15 |
| 0.5375 | 0.008 | 160, 480, 800 | 6.340e−8 | 7.039e−15 |

Area ratio error was zero. Missing conventions were rejected. The [negative control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_bore.py) conjugated the response, preserving all magnitudes and peak locations, and failed the phase comparison. A changed reference sample prevented publication of a verdict.

## Replay

Use a fresh output directory. Reports are exclusive-create. The original baseline was saved through the measurement service before CLI integration. The comparison ran through the native CLI with the default injected solver.

```sh
luthier bore-study --output build/luthier2/WIND01/baseline.json
luthier bore-study --baseline build/luthier2/WIND01/baseline.json --output build/luthier2/WIND01/results.json
```

Original baseline SHA-256 `68f74cb5016965e0bb9300e987b7aec49c9c3846b69678838fa90c9337f9d673`. Results SHA-256 `4174f8f2fc6d631b3bdac47736f9dab33cba68f66241838edff6af59f37bd896`. Replay validates the exact measurement source and recomputed reference arrays. Different numerical environments can invalidate pairing. Keep subsequent baselines separate.
