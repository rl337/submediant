# P69 — Separating edge offset from transfer symmetry

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**P69a and P69b verified for prescribed static deflections and the first return.** [FlutePhysicalModel](luthier2-sources.md#flutephysicalmodel) motivated testing a centered sigmoid and an independent allpass. See joshprewer’s [Max patch at 7dda205](https://github.com/joshprewer/FlutePhysicalModel/blob/7dda205a7796a7e5fd679e133a98abdec45c4eec/patchers/fluteModel~.maxpat#L242-L352) and [return routing](https://github.com/joshprewer/FlutePhysicalModel/blob/7dda205a7796a7e5fd679e133a98abdec45c4eec/patchers/fluteModel~.maxpat#L530-L621). Source inspection only. Submediant generated all inputs, equations and observations locally. The study does not reproduce the patch’s table, fit a physical flute or change studio playback.

## Frozen comparison

On `58ee04c`, the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_offset_study.py) freezes [RE01](luthier2-jet-growth.md) through-drive pressure at positive and negative impulses of magnitude 0.5. Its first sample follows the centered hyperbolic tangent. The first return passes through the same law with gain 0.45 on the returning pressure. Hold bore delay at 37 frames and use jet delays of 13 and 21 frames at 48 kHz. The original launch pair is ±0.46211716 and the first positive echo starts at 0.20500609.

Predict that explicit input scale, transfer law, edge offset and allpass preserve signed response and first return better than that fixed comparator. Cross scales 0.5 and 1, offsets −0.2, 0 and 0.2, laws tanh and cubic, and bypass or allpass coefficient 0.4. These 24 cells use dimensionless deflections, offset in normalized argument units and normalized pressure. Before running the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_offset_trial.py), freeze independent targets from logistic differences, the expanded cubic and direct convolution of the first echo. Require maximum absolute error within 1e−10 for each observable and lower worst pair and echo errors. Stop after one candidate.

## P69a — Signed deflections

With no noise or feedback at launch, let x be the positive deflection times input scale and b the offset. Evaluate f(b±x)−f(b). Both f(u) = tanh(u) and f(u) = u−u³/3 have unit slope at the origin. Their difference at x = 0.5 and b = 0 was 0.003784, exceeding the required 0.001. Both had zero even response at center. At b = 0.2, the half-sum of opposite outputs was −0.040848 for tanh and −0.05 for cubic at unit scale. Reversing the offset reversed the sign in every pair.

For tanh, divide the negative half-sum by the half-difference and by tanh(x), then take the inverse hyperbolic tangent. A common positive output gain cancels. For the cubic divide the negative half-sum by x² at unit output gain. These inversions assume the transfer law and input scale are known. A signed pair alone cannot identify all parameters. Approximate sigmoid implementations require a separate calibration uncertainty check.

The largest signed response error fell from 0.23983 to 2.23e−16 or less. Maximum offset error was below 3.34e−16. A deliberately centered estimator failed P69a while retaining P69b.

## P69b — Filter memory and independent controls

Serialize the four fields to JSON and restore a typed JetSettings for each trial. Require exact field equality. Start with fresh filter state and feed the first impulse back after the combined bore and jet delay. Implement y[n] = x[n−1] + a(x[n]−y[n−1]) on returning pressure only. Compare the first six feedback samples against direct convolution with coefficients a and (1−a²)(−a)ⁱ for i starting at zero. Keep the coefficient fixed across delays. Bypass explicitly omits the filter, while a coefficient of zero would add one sample of delay.

Across 48 probes the worst echo error fell from 0.18589 or less to below 1.71e−16. The centered bypass at unit scale retained the original launch and echo samples exactly. Dropping the allpass on reload failed P69b while retaining P69a. These tests cover the first return. Sustained stability and register selection remain separate questions.

## Replay

Use a fresh output directory. Linux SHA-256 values identify this run. Pair both stages in the same numerical environment.

```sh
python scripts/instrument_study.py luthier offset-study --output build/luthier2/P69/before.json
python scripts/instrument_study.py luthier offset-study --baseline build/luthier2/P69/before.json --output build/luthier2/P69/after.json
```

* Before `3614af242c829480c9425b5dcbd76a8a5a567bcf82b156615ca421c3be5f6a09`
* After `f992f4b71babc811cda32769e5824a3c937b93cb52c8684eddb6276f5bf5f9af`
