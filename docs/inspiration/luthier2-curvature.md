# RE05 — Can pressure growth improve on equally calibrated output timing?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[XA20](luthier2-lag.md) resolved phase sensitivity. [RE07](luthier2-lag-curve.md) tested changing lag on fresh attacks and missed three short-edge gates. The original RE05 result stands.

## Protocol before capture

Retain the [RE04 regression](luthier2-envelope.md). Use its same upstream build, noise and signed offset controls, onset meter, peak and register rules. Promote all seed 17 data at 8, 18, 32, 46 and 60 ms to calibration. Compare RE04's original two-point pressure clock with shape-preserving piecewise cubic interpolation (PCHIP) of output onset at those five ramps. The candidate uses the same five attacks to interpolate the early pressure crossing and growth duration separately with PCHIP, then adds the median output minus late pressure crossing from those attacks. No validation pressure or output enters any prediction. Freeze one candidate, no fitting after capture.

Use fresh seeds 43, 71 and 101, held ramps 14, 22, 28, 38, 42 and 54 ms, both direct hiss settings, both aim settings and both edges. In each hiss × aim cell require the candidate to lower median absolute error against both clocks separately for each edge. Require at most 2 ms median error for 6 mm and 1 ms for 10 mm. Require median absolute error of the signed 10 mm lead at most 2 ms and lower than RE04. Require no more sign mistakes on non-tied pairs than the output model and no added half-octave misses. Keep all ties, silent or missing attacks invalidate the comparison. A single failed group refutes the hypothesis.

## Results

**Refuted.** [RE04](luthier2-envelope.md) remains verified for its original pooled gates. The 6 mm improvement against its two-point pressure clock did not carry over to the equally calibrated output comparison under both hiss conditions. The 10 mm edge regressed against both controls. The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_curvature_study.py) reruns P68b and P69a and verifies the original calibration and the new fixture before scoring. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_curvature_trial.py) receives calibration points and commanded ramp duration only through the prediction interface.

| Hiss | Edge | RE04 error (ms) | Output-only error (ms) | Candidate error (ms) | Limit (ms) |
|---|---|---|---|---|---|
| 4 | 6 mm | 8.115 | 2.685 | 3.845 | 2 |
| 4 | 10 mm | 0.500 | 0.776 | 1.701 | 1 |
| 0 | 6 mm | 8.115 | 2.721 | 2.112 | 2 |
| 0 | 10 mm | 0.500 | 0.776 | 1.701 | 1 |

Both 0 and 100 µm nominal aim settings gave the same medians. Each cell compares 18 attacks per edge. Median absolute error in the signed lead fell from 8.538 ms to 8.016 ms with hiss and 6.016 ms without. Output interpolation reached 2.081 and 2.360 ms. The candidate got the sign wrong on 6 of 18 pairs in each group, versus zero for output interpolation. There were no ties, missing attacks or register misses. These are repeated controls at 1 ms resolution, not independent estimates of human performance.

The candidate uses an extra pressure observable and a median lag from output. Matching calibration attacks does not equalize observation cost. Retain the simpler output-only curve for comparison. Before another retest measure time-varying pressure-to-output lag and onset uncertainty within bins. Keep the new attacks as development data.

## Reproduction

Base `e5f0fa7`. Use [Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) under Apache-2.0. The [RE04 probe](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_envelope_reference.cc) and its [measurement conventions](luthier2-envelope.md#evidence-and-replay) are unchanged except for seeds and ramps. The [fixture](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/re05-pajupilli.json) contains local scalar observations only. Repeated captures produced identical bytes. Use PJ pointing at that checkout and GCC 14.2 on Linux for the optional regeneration.

```sh
mkdir -p build/luthier2/RE05
sed -e 's/{17, 29}/{43, 71, 101}/' -e 's/{8, 60, 18, 32, 46}/{14, 22, 28, 38, 42, 54}/' -e '/if (seed != 17/d' scripts/luthier2_envelope_reference.cc >build/luthier2/RE05/probe.cc
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" build/luthier2/RE05/probe.cc "$PJ"/src/{flute,tube,bore,designs,instruments}.cc -Wl,--gc-sections -o build/luthier2/RE05/probe
env -i build/luthier2/RE05/probe >build/luthier2/RE05/observations.json
cmp build/luthier2/RE05/observations.json src/submediant/data/luthier/re05-pajupilli.json
```

Run the following in a fresh report directory. The published digests identify this Linux comparison.

```sh
python scripts/instrument_study.py luthier curvature-study --output build/luthier2/RE05/before.json
python scripts/instrument_study.py luthier curvature-study --baseline build/luthier2/RE05/before.json --output build/luthier2/RE05/after.json
```

* Fixture `731c945b6f0a865bb641ef2cd1e455c0eef872606c6018bf3616652d7701bf42`
* Before `5dd541a5af3e64c54265ea71a7e819d231b151f97cd25a4bccc6af5ffeee0a2e`
* After `57de5c3fbffd0db5c8865d56a511f2786de97906073d2cce307fa446012434d9`
